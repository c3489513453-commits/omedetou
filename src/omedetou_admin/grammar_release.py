from .review_policy import blocking_issue
"""Verified production may change; learners only see a complete release snapshot."""
from copy import deepcopy
from datetime import datetime, timezone
from threading import RLock

from sqlalchemy import select
from omedetou_exercises.schema import validate_exercise
from .models import (GrammarRelease, Card, WorkflowStatus, AudioAsset, AudioAssetStatus,
                     ConnectionCandidate, ImportBatch)

_release_lock = RLock()


def _resource_signature(db,card):
    from .connection_repository import candidate_uses_current_publication
    from .private_audio import _assets
    connections={}
    for candidate in db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id==card.id)):
        exercise=candidate.exercise
        if candidate_uses_current_publication(candidate,card) and exercise:
            connections[str(candidate.usage_index)]={'id':exercise.id,'version':exercise.current_version_number,'status':exercise.status}
    return {'connections':connections,'audio':{slot:{'id':asset.id,'version':asset.version_number,'status':asset.status.value}
        for slot,asset in _assets(db,card).items()}}


def _matches_live(db,card,record):
    snapshot=record.live_snapshot or {}
    return snapshot.get('card_version')==card.version_number and snapshot.get('resources')==_resource_signature(db,card)


def _active(db, card):
    if card is None:
        return False
    if card.workflow_status == WorkflowStatus.ARCHIVED:
        return False
    from .textbook_materials import material_card_active
    batch = db.get(ImportBatch, card.import_batch_id) if card.import_batch_id else None
    return material_card_active(db, card) and not (batch and batch.deleted_at is not None)


def released_payload(db, card):
    if not _active(db, card):
        return None
    record = db.get(GrammarRelease, card.id)
    if record:
        return deepcopy((record.live_snapshot or {}).get('card')) if not record.suspended else None
    return deepcopy(card.published_payload)


def released_connections(db, card):
    from .learning_modes import enabled
    if not enabled(released_payload(db,card),'connection'):return []
    record = db.get(GrammarRelease, card.id)
    if record is None:
        return None
    if not released_payload(db, card):
        return []
    return deepcopy((record.live_snapshot or {}).get('connections', []))


def released_audio_assets(db, card):
    record = db.get(GrammarRelease, card.id)
    if record:
        if not released_payload(db, card):
            return {}
        return {slot: asset for slot, ident in (record.live_snapshot or {}).get('audio', {}).items()
                if (asset := db.get(AudioAsset, ident)) and asset.mp3_relative_path}
    return {asset.slot_key: asset for asset in db.scalars(select(AudioAsset).where(
        AudioAsset.card_id == card.id, AudioAsset.status == AudioAssetStatus.PUBLISHED))}


def audio_is_live(db, asset_id):
    asset = db.get(AudioAsset, asset_id)
    record = db.get(GrammarRelease, asset.card_id) if asset else None
    return bool(record and asset_id in (record.live_snapshot or {}).get('audio', {}).values())


def audio_is_released(db, asset):
    card = db.get(Card, asset.card_id)
    record = db.get(GrammarRelease, asset.card_id)
    if record:
        return bool(released_payload(db, card) and audio_is_live(db, asset.id))
    return asset.status == AudioAssetStatus.PUBLISHED


def ensure_release(db, card, *, auto_release=False, preserve_live=True):
    record = db.get(GrammarRelease, card.id)
    if record is None:
        snapshot = None
        if preserve_live and card.published_payload and _active(db, card):
            connections = []
            for candidate in db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id == card.id)):
                exercise = candidate.exercise
                if exercise:
                    publication = next((p for p in exercise.publications if p.id == exercise.current_publication_id and p.withdrawn_at is None), None)
                    if publication:
                        connections.append(deepcopy(publication.payload))
            audio = {slot: asset.id for slot, asset in released_audio_assets(db, card).items()}
            from .connection_repository import latest_published_version
            snapshot = {'card': deepcopy(card.published_payload), 'card_version': latest_published_version(card),
                        'connections': connections, 'audio': audio, 'resources':_resource_signature(db,card),
                        'released_at': datetime.now(timezone.utc).isoformat()}
        record = GrammarRelease(card_id=card.id, live_snapshot=snapshot, auto_release=auto_release,
                                suspended=False, revision=1)
        db.add(record)
        if card.workflow_status==WorkflowStatus.PUBLISHED and card.published_payload and all(card.draft_payload.get(key)==card.published_payload.get(key) for key in ('content','source')):
            record.prepared_version=card.version_number
        db.flush()
    elif auto_release:
        record.auto_release = True
    return record


def _ready_parts(db, card, storage=None):
    record = db.get(GrammarRelease, card.id)
    if not _active(db, card) or card.workflow_status != WorkflowStatus.PUBLISHED or not card.published_payload:
        raise ValueError('请先审核知识卡片并生成后续')
    if record and record.prepared_version != card.version_number:
        raise ValueError('卡片有尚未核验的修改，请先审核并生成后续')
    if any(card.draft_payload.get(key) != card.published_payload.get(key) for key in ('content', 'source')):
        raise ValueError('卡片有尚未核验的修改，请先审核并生成后续')
    from .grammar_workflow import _validation_errors
    errors = _validation_errors(card)
    if errors:
        raise ValueError('知识卡片校验未通过：' + '；'.join(errors[:5]))
    if any(blocking_issue(issue) for issue in card.issues):
        raise ValueError('知识卡片仍有未核对的问题')
    from .connection_repository import candidate_uses_current_publication
    from omedetou_exercises.eligibility import eligible_usage
    candidates = {}
    for candidate in db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id == card.id).order_by(ConnectionCandidate.id.desc())):
        if candidate_uses_current_publication(candidate, card):
            candidates.setdefault(candidate.usage_index, candidate)
    exercises = []
    usages = card.published_payload.get('content', {}).get('usages', [])
    if not usages:
        raise ValueError('知识卡片没有可学习用法')
    from .learning_modes import enabled
    for index in (range(len(usages)) if enabled(card.published_payload, 'connection') else []):
        candidate = candidates.get(index)
        exercise = candidate.exercise if candidate else None
        if not eligible_usage(card, index).eligible or not exercise or exercise.status not in {'needs_review', 'approved', 'published'}:
            raise ValueError(f'用法 {index + 1} 的接续尚未完成')
        if any(not issue.resolved and issue.blocking for issue in exercise.issues):
            raise ValueError(f'用法 {index + 1} 的接续仍有校验问题')
        validate_exercise(exercise.versions[-1].payload)
        exercises.append(exercise)
    from .private_audio import _assets
    from .audio_assets import _desired_assets, DEFAULT_AUDIO_PRESET
    current = _assets(db, card)
    assets = []
    desired_assets=_desired_assets(card, DEFAULT_AUDIO_PRESET)
    if enabled(card.published_payload,'title_audio') and not any(item['kind']=='title' for item in desired_assets):
        raise ValueError('标题读音缺失，请先填写语法 reading，再生成标题音频')
    for desired in desired_assets:
        asset = current.get(desired['slot_key'])
        if not asset or asset.status not in {AudioAssetStatus.GENERATED, AudioAssetStatus.APPROVED, AudioAssetStatus.PUBLISHED} or not asset.mp3_relative_path:
            raise ValueError(('标题' if desired['kind'] == 'title' else f'用法 {desired["usage_index"] + 1} 例句') + '音频尚未完成，请先批量生成未完成音频，再发布卡片')
        if storage and not storage.resolve_public(asset.mp3_relative_path).is_file():
            raise ValueError('音频文件不存在，请重新生成')
        assets.append(asset)
    if not assets and (enabled(card.published_payload, 'title_audio') or enabled(card.published_payload, 'example_audio')):
        raise ValueError('音频尚未完成')
    return exercises, assets


def release_ready(db, card, storage=None):
    try:
        _ready_parts(db, card, storage)
        return True, '所选学习类型已就绪，可发布'
    except Exception as exc:
        return False, str(exc)


def publish_release(db, card, storage=None):
    """Publish component snapshots behind the gate, then switch one learner manifest."""
    with _release_lock:
        record = db.get(GrammarRelease, card.id)
        if record is None:
            raise ValueError('请先审核并生成后续，纳入统一语法管理')
        expected = card.version_number
        exercises, assets = _ready_parts(db, card, storage)
        if not record.suspended and record.live_snapshot and _matches_live(db,card,record):
            return record
        from .connection_service import ConnectionExerciseService
        for exercise in exercises:
            if exercise.status != 'published' or not exercise.current_publication_id:
                ConnectionExerciseService(db).approve_and_publish(exercise.id, exercise.current_version_number)
        for asset in assets:
            if asset.status != AudioAssetStatus.PUBLISHED:
                for old in db.scalars(select(AudioAsset).where(AudioAsset.card_id == card.id,
                        AudioAsset.slot_key == asset.slot_key, AudioAsset.status == AudioAssetStatus.PUBLISHED, AudioAsset.id != asset.id)):
                    old.status = AudioAssetStatus.ARCHIVED
                db.flush()
                asset.status = AudioAssetStatus.PUBLISHED
                asset.published_at = datetime.now(timezone.utc)
                asset.version_number += 1
        db.refresh(card)
        if card.version_number != expected:
            raise ValueError('卡片版本已改变，请重新核对整体发布')
        snapshot = {'card': deepcopy(card.published_payload), 'card_version': expected,
                    'connections': [deepcopy(next(p.payload for p in e.publications if p.id == e.current_publication_id)) for e in exercises],
                    'audio': {asset.slot_key: asset.id for asset in assets},
                    'resources':_resource_signature(db,card),
                    'released_at': datetime.now(timezone.utc).isoformat()}
        record.live_snapshot = snapshot
        record.suspended = False
        record.revision += 1
        db.flush()
        return record


def try_auto_release(db, card):
    record = db.get(GrammarRelease, card.id)
    if record and record.auto_release and not record.suspended and release_ready(db, card)[0]:
        publish_release(db, card)
        return True
    return False


def release_state(db, card):
    record = db.get(GrammarRelease, card.id)
    if not record:
        return {'managed': False, 'automatic': False, 'status': 'legacy', 'message': '历史分项发布；审核并生成后纳入统一管理', 'can_publish': False,
                'live_version': None, 'prepared_version': None}
    ready, message = release_ready(db, card)
    live_version = (record.live_snapshot or {}).get('card_version')
    if record.suspended:
        status = 'unpublished';message = '整条语法已下架，重新发布需核对全部内容'
    elif _matches_live(db,card,record):
        status = 'published';message = '当前整条语法已发布给用户'
    elif ready:
        status = 'pending_release'
    else:
        status = 'updating' if record.live_snapshot else 'preparing'
    if record.live_snapshot and status in {'updating', 'pending_release'}:
        message += '；用户仍使用上次完整发布版本'
    return {'managed': True, 'automatic': record.auto_release, 'status': status, 'message': message, 'can_publish': ready and status != 'published',
            'live_version': live_version, 'prepared_version': record.prepared_version}
