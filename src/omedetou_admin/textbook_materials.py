"""Material ownership, classification and withdrawal without rewriting learning history."""
from copy import deepcopy
from sqlalchemy import select
from .models import (AudioAsset, AudioJob, AudioJobItem, AudioJobItemStatus, AudioJobStatus,
    Card, ComprehensiveRound, ConnectionCandidate, JobStatus, ProcessingJob, Textbook, TextbookMaterial)

LEVELS = {'N1', 'N2', 'N3', 'N4', 'N5'}
ACTIVE_IMPORT = {JobStatus.QUEUED, JobStatus.PARSING, JobStatus.GENERATING, JobStatus.VALIDATING}


def material_for_source(db, textbook_id, source_id):
    return db.scalar(select(TextbookMaterial).where(TextbookMaterial.textbook_id == textbook_id,
        TextbookMaterial.source_file_id == source_id)) if source_id else None


def card_material(db, card):
    if not card or not card.source_file_id:
        return None
    source = (card.published_payload or card.draft_payload or {}).get('source', {})
    scope = (source.get('book_title') or source.get('display') or '').strip()
    if not scope.startswith('private:'):
        return None
    book = db.scalar(select(Textbook).where(Textbook.scope_title == scope))
    return material_for_source(db, book.id, card.source_file_id) if book else None


def material_card_active(db, card):
    material = card_material(db, card)
    return not material or material.removed_at is None


def learning_payload(db, card):
    payload = deepcopy(card.published_payload)
    material = card_material(db, card)
    if material and material.level_managed:
        payload['source']['level'] = material.level
    return payload


def material_cards(db, book, source_id):
    return [card for card in db.scalars(select(Card).where(Card.source_file_id == source_id))
            if (card.published_payload or card.draft_payload or {}).get('source', {}).get('book_title') == book.scope_title]


def material_busy(db, material):
    if db.scalar(select(ProcessingJob.id).where(ProcessingJob.textbook_id == material.textbook_id,
            ProcessingJob.source_file_id == material.source_file_id, ProcessingJob.status.in_(ACTIVE_IMPORT)).limit(1)):
        return True
    book = db.get(Textbook, material.textbook_id)
    cards = material_cards(db, book, material.source_file_id)
    ids = [card.id for card in cards]
    if not ids:
        return False
    candidates = db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id.in_(ids)))
    if any(job.status in {'queued', 'generating'} for c in candidates for job in c.generation_jobs):
        return True
    return bool(db.scalar(select(AudioJobItem.id).join(AudioAsset, AudioAsset.id == AudioJobItem.asset_id)
        .join(AudioJob, AudioJob.id == AudioJobItem.job_id).where(AudioAsset.card_id.in_(ids),
        AudioJob.status.in_([AudioJobStatus.QUEUED, AudioJobStatus.RUNNING]),
        AudioJobItem.status.in_([AudioJobItemStatus.QUEUED, AudioJobItemStatus.GENERATING])).limit(1)))


def material_feedback(db, material):
    """Report only this source's ingestion, connection and speech production."""
    if material.removed_at is not None:
        return {'busy': False, 'status': 'removed'}
    busy = material_busy(db, material)
    if busy:
        return {'busy': True, 'status': 'processing'}
    jobs = list(db.scalars(select(ProcessingJob).where(ProcessingJob.textbook_id == material.textbook_id,
        ProcessingJob.source_file_id == material.source_file_id)))
    from .input_checks import input_blocked
    blocked=next((job for job in reversed(jobs) if input_blocked(job)),None)
    if blocked:
        check=blocked.result_summary['input_check']
        return {'busy':False,'status':'failed','input_check':check['decision'],'message':check['message']}
    if any(job.status in {JobStatus.FAILED, JobStatus.WAITING_REVIEW} for job in jobs):
        return {'busy': False, 'status': 'failed'}
    book = db.get(Textbook, material.textbook_id)
    cards = material_cards(db, book, material.source_file_id)
    from .textbooks import ready_private_cards
    published = [card for card in cards if card.published_payload]
    ready = bool(cards) and len(ready_private_cards(db, published)) == len(cards)
    return {'busy': False, 'status': 'ready' if ready else 'failed' if jobs or cards else 'empty'}


def refresh_material_levels(db, book):
    materials = list(db.scalars(select(TextbookMaterial).where(TextbookMaterial.textbook_id == book.id)))
    if not any(m.level_managed or m.removed_at for m in materials):
        return  # Preserve existing coverage metadata until the user manages materials.
    levels = {m.level for m in materials if m.removed_at is None and m.level in LEVELS}
    for m in materials:
        if m.removed_at is None and not m.level_managed:
            levels.update((c.published_payload or {}).get('source', {}).get('level') for c in material_cards(db, book, m.source_file_id))
    book.levels = sorted(levels & LEVELS)


def retire_material_units(db, book, material):
    from .comprehensive import memorized_unit_ids
    from .models import ConnectionExercise, PracticeSession
    ids = {card.id for card in material_cards(db, book, material.source_file_id)}
    if not ids:
        return
    exercises = set(db.scalars(select(ConnectionExercise.id).join(ConnectionCandidate,
        ConnectionCandidate.source_usage_key == ConnectionExercise.source_usage_key).where(ConnectionCandidate.card_id.in_(ids)))) if ids else set()
    for practice in db.scalars(select(PracticeSession).where(PracticeSession.user_id == book.owner_user_id,
            PracticeSession.status == 'active')):
        for item in practice.items:
            matching = item.question_id.split('::', 1)[0] in ids if practice.practice_type == 'meaning' else item.question_id in exercises
            if matching and item.status == 'pending':
                item.status = 'removed'
                item.removal_reason = 'material_removed'
    record = db.scalar(select(ComprehensiveRound).where(ComprehensiveRound.user_id == book.owner_user_id,
        ComprehensiveRound.book_title == book.scope_title))
    if record is None:
        return
    state = deepcopy(record.state)
    active = lambda unit: unit is None or unit.split('::', 1)[0] not in ids
    state['learned_units'] = sorted(memorized_unit_ids(state))
    state['units'] = [unit for unit in state['units'] if active(unit)]
    state['queue'] = [task for task in state['queue'] if active(task['unit'])]
    if not active(state.get('card')):
        state['card'] = None
    # Keep passed/introduced/study_dates for historical statistics and a future re-upload.
    if state != record.state:
        record.state = state
        record.version += 1
