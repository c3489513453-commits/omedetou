"""Automatic default speech for owner-only textbooks; public/manual work stays manual."""
from datetime import datetime, timezone
from threading import RLock
from sqlalchemy import select
from .audio_assets import DEFAULT_AUDIO_PRESET, _desired_assets
from .models import AudioAsset, AudioAssetStatus as Status, AudioJob, AudioJobItem, Card, Textbook, WorkflowStatus

_schedule_lock = RLock()
AUTO_SCOPE = 'private-auto'


def _assets(db, card):
    rows = list(db.scalars(select(AudioAsset).where(AudioAsset.card_id == card.id,
        AudioAsset.status.not_in([Status.STALE, Status.ARCHIVED])).order_by(AudioAsset.id.desc())))
    slots = {}
    for asset in rows:
        slots.setdefault(asset.slot_key, asset)
    return slots


def private_audio_state(db, cards):
    expected = published = 0
    states = []
    failures = []
    for card in cards:
        assets = _assets(db, card)
        for desired in _desired_assets(card, DEFAULT_AUDIO_PRESET):
            expected += 1
            asset = assets.get(desired['slot_key'])
            if asset and asset.status == Status.PUBLISHED and asset.mp3_relative_path:
                published += 1
            elif asset and asset.status == Status.FAILED:
                states.append('failed'); failures.append({'asset_id':asset.id,'card_id':card.id,'error_summary':asset.error_summary or '音频生成失败'})
            elif asset and (asset.synthesis_text_override or asset.style_id != DEFAULT_AUDIO_PRESET.style_id or asset.version_number > 1) and asset.status == Status.PENDING:
                states.append('waiting_review')
            elif asset and asset.status in (Status.GENERATED,Status.APPROVED):
                states.append('waiting_review')
            elif asset:
                states.append('processing')
            else:
                states.append('unavailable')
    status = 'ready' if expected and published == expected else next((value for value in ('failed','waiting_review','unavailable','processing') if value in states),'unavailable')
    return {'audio_status':status,'audio_count':published,'audio_total':expected,'audio_failures':failures}


def enqueue_private_audio(app, textbook_id=None, retry=False):
    """Schedule new default slots, or retry failures when requested. Never replace manual audio."""
    from .audio_jobs import AudioJobService
    from .textbooks import book_scope
    from .automatic_content import automatic_card
    with _schedule_lock, app.state.session_factory() as db:
        scopes = {book.scope_title for book in db.scalars(select(Textbook))
            if textbook_id is None or book.id == textbook_id}
        ids=[]
        for card in db.scalars(select(Card).where(Card.workflow_status == WorkflowStatus.PUBLISHED,Card.published_payload.is_not(None))):
            if book_scope(card.published_payload) not in scopes or not automatic_card(db,card):
                continue
            assets = _assets(db,card)
            # An administrator has taken responsibility for this card's voice/wording.
            if any(asset.synthesis_text_override or asset.style_id != DEFAULT_AUDIO_PRESET.style_id or
                   (asset.version_number > 1 and asset.status != Status.PUBLISHED) for asset in assets.values()):
                continue
            # Startup scheduling respects the previously stored policy; explicit actions prepare new required audio.
            desired = {item['slot_key'] for item in _desired_assets(card, DEFAULT_AUDIO_PRESET,require_card_audio=False)}
            ids.extend(asset.id for slot,asset in assets.items() if slot in desired and
                (asset.status == Status.PENDING or retry and asset.status == Status.FAILED))
        if not ids:
            return []
        job = AudioJobService(db,app.state.tts_engine,app.state.audio_storage).create_job(ids,scope=AUTO_SCOPE)
        if not getattr(job,'_audio_reused',False):
            app.state.audio_job_runner.enqueue(job.id)
        return [job.id]


def publish_automatic_audio(db, asset):
    """Only publish an unchanged default asset from the special automatic job scope."""
    from .audio_assets import fingerprint_audio_input
    from .textbooks import book_scope
    card=db.get(Card,asset.card_id)
    if not card or card.workflow_status != WorkflowStatus.PUBLISHED or not card.published_payload:
        return
    book=db.scalar(select(Textbook).where(Textbook.scope_title==book_scope(card.published_payload)))
    from .automatic_content import automatic_card
    if not automatic_card(db,card) or asset.status != Status.GENERATED or asset.version_number != 1 or asset.synthesis_text_override:
        return
    desired=next((item for item in _desired_assets(card,DEFAULT_AUDIO_PRESET) if item['slot_key']==asset.slot_key),None)
    if not desired or asset.input_fingerprint != fingerprint_audio_input(kind=desired['kind'],source_text=desired['source_text'],adapted_text=desired['adapted_text'],preset=DEFAULT_AUDIO_PRESET):
        return
    old=db.scalar(select(AudioAsset).where(AudioAsset.card_id==card.id,AudioAsset.slot_key==asset.slot_key,AudioAsset.status==Status.PUBLISHED))
    if old:
        automatic = db.scalar(select(AudioJobItem.id).join(AudioJob,AudioJob.id==AudioJobItem.job_id)
            .where(AudioJobItem.asset_id==old.id,AudioJob.scope==AUTO_SCOPE))
        # Replace only our untouched earlier rendition after source text changes.
        if not automatic or old.version_number != 2 or old.synthesis_text_override:
            return
        old.status=Status.ARCHIVED
        old.version_number+=1
        db.flush()
    asset.status=Status.PUBLISHED
    asset.published_at=datetime.now(timezone.utc)
    asset.version_number+=1
