from .review_policy import advisory_issue, effective_card_status
"""Textbook catalogue and the shared ownership boundary for learning content."""
from uuid import uuid4
from sqlalchemy import select
from .models import AudioAsset, AudioAssetStatus, Card, ComprehensiveRound, ConnectionCandidate, ConnectionExercise, JobStatus, ProcessingJob, Textbook, UserTextbookPlan, WorkflowStatus
from .comprehensive import completed_units, round_finished
from .textbook_materials import material_card_active, material_for_source, material_feedback, refresh_material_levels

BLUE_DESCRIPTION = "从基础句型到进阶表达，按等级梳理日语语法。通过含义、接续与例句，逐步建立完整的语法知识体系。"


def book_scope(payload):
    source = (payload or {}).get("source", {})
    return (source.get("book_title") or source.get("display") or "").strip()


def sync_legacy_textbooks(db):
    """Register real source names without changing legacy progress or card identity."""
    known = {book.scope_title: book for book in db.scalars(select(Textbook))}
    found = {}
    for card in db.scalars(select(Card).where(Card.workflow_status != WorkflowStatus.ARCHIVED)):
        source = (card.published_payload or card.draft_payload or {}).get("source", {})
        scope = book_scope(card.published_payload or card.draft_payload)
        if not scope or scope.startswith("private:"):
            continue
        found.setdefault(scope, set())
        if source.get("level") in {"N1", "N2", "N3", "N4", "N5"}:
            found[scope].add(source["level"])
    for job in db.scalars(select(ProcessingJob).where(ProcessingJob.textbook_id.is_(None))):
        scope = (job.book_title or job.document_title or "").strip()
        if not scope or scope.startswith("private:"):
            continue
        found.setdefault(scope, set()).update(job.coverage_levels or ([job.declared_level] if job.declared_level else []))
    for title, levels in found.items():
        if title not in known:
            book = Textbook(id=uuid4().hex, title=title, scope_title=title, owner_user_id=None, listed=True,
                description=BLUE_DESCRIPTION if "蓝宝书" in title else "", color="#687e87", levels=sorted(levels))
            db.add(book); known[title] = book
    db.flush()
    return known


def can_access(book, user_id):
    return (book.owner_user_id is None and book.listed) or (book.owner_user_id is not None and book.owner_user_id == user_id)


def visible_card(db, card, user_id):
    if card is None or card.workflow_status == WorkflowStatus.ARCHIVED:
        return False
    from .grammar_release import released_payload
    from .models import ImportBatch
    payload = released_payload(db, card)
    if payload is None:
        return False
    batch = db.get(ImportBatch, card.import_batch_id) if card.import_batch_id else None
    if batch and batch.deleted_at is not None:
        return False
    scope = book_scope(payload)
    if not scope.startswith("private:"):
        book = db.scalar(select(Textbook).where(Textbook.scope_title == scope))
        return book is None or book.listed
    book = db.scalar(select(Textbook).where(Textbook.scope_title == scope))
    material = material_for_source(db, book.id, card.source_file_id) if book else None
    return (book is not None and user_id is not None and book.owner_user_id == user_id
            and (material is None or material.removed_at is None))


def learning_card_payload(db, card):
    """Project the live revision and the independently managed material grade."""
    from .grammar_release import released_payload
    payload = released_payload(db, card)
    if payload is None:
        return None
    scope = book_scope(payload)
    if scope.startswith('private:'):
        book = db.scalar(select(Textbook).where(Textbook.scope_title == scope))
        material = material_for_source(db, book.id, card.source_file_id) if book else None
        if material:
            if material.removed_at is not None:
                return None
            if material.level_managed:
                payload['source']['level'] = material.level
    return payload


def request_user_id(request):
    # Direct calls from comprehensive/practice must cross the same boundary.
    from .auth_context import require_active_verified_user
    return require_active_verified_user(request).user.id


def has_appended_materials(db, book):
    from .models import TextbookUploadAttempt
    return db.scalar(select(TextbookUploadAttempt.id).where(TextbookUploadAttempt.textbook_id == book.id,
        TextbookUploadAttempt.status == 'accepted', TextbookUploadAttempt.stage == 'append_queued').limit(1)) is not None


def ready_private_cards(db, cards):
    from .connection_repository import candidate_uses_current_publication
    from .private_audio import private_audio_state
    ready = []
    for card in cards:
        from .models import GrammarRelease
        if db.get(GrammarRelease, card.id) is not None:
            if learning_card_payload(db, card) is not None:
                ready.append(card)
            continue
        if not card.published_payload or card.workflow_status == WorkflowStatus.ARCHIVED:
            continue
        candidates = list(db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id == card.id)))
        units = {candidate.usage_index for candidate in candidates
                 if candidate_uses_current_publication(candidate, card) and candidate.exercise
                 and candidate.exercise.status == 'published'
                 and any(pub.id == candidate.exercise.current_publication_id and pub.withdrawn_at is None for pub in candidate.exercise.publications)}
        if len(units) == len(card.published_payload.get('content', {}).get('usages', [])) and units and private_audio_state(db, [card])['audio_status'] == 'ready':
            ready.append(card)
    return ready


def learning_card_available(db, card, user_id):
    if not visible_card(db, card, user_id):
        return False
    payload = learning_card_payload(db, card)
    if payload is None:
        return False
    scope = book_scope(payload)
    if not scope.startswith('private:'):
        return True
    book = db.scalar(select(Textbook).where(Textbook.scope_title == scope))
    return bool(ready_private_cards(db, [card]))


def textbook_item(db, book, user_id=None, *, configured=False, connection_configured=False, admin=False):
    if book.owner_user_id:
        refresh_material_levels(db, book)
    cards = [card for card in db.scalars(select(Card).where(Card.workflow_status != WorkflowStatus.ARCHIVED, Card.published_payload.is_not(None)))
             if book_scope(card.published_payload) == book.scope_title and material_card_active(db, card)]
    total = sum(len(card.published_payload.get("content", {}).get("usages", [])) for card in cards)
    record = db.scalar(select(ComprehensiveRound).where(ComprehensiveRound.user_id == user_id, ComprehensiveRound.book_title == book.scope_title)) if user_id else None
    plan = db.get(UserTextbookPlan, (user_id, book.id)) if user_id else None
    jobs = list(db.scalars(select(ProcessingJob).where(ProcessingJob.textbook_id == book.id).order_by(ProcessingJob.id)))
    if not jobs:
        jobs = list(db.scalars(select(ProcessingJob).where(ProcessingJob.textbook_id.is_(None), ProcessingJob.book_title == book.scope_title).order_by(ProcessingJob.id)))
    jobs = [job for job in jobs if not (m := material_for_source(db, book.id, job.source_file_id)) or m.removed_at is None]
    if any(job.status == JobStatus.FAILED for job in jobs):
        status = "failed"
    elif any(job.status in (JobStatus.QUEUED, JobStatus.PARSING, JobStatus.GENERATING, JobStatus.VALIDATING) for job in jobs):
        status = "waiting_configuration" if not configured and all(job.status == JobStatus.QUEUED for job in jobs) else "processing"
    elif any(job.status == JobStatus.WAITING_REVIEW for job in jobs):
        status = "failed" if book.owner_user_id else "waiting_review"
    else:
        status = "ready" if total else "empty"
    ingestion_status = status
    if book.owner_user_id is None and total:
        status = "ready"
    card_ids = {card.id for card in cards}
    candidates = list(db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id.in_(card_ids)))) if card_ids else []
    from .connection_repository import candidate_uses_current_publication
    by_id = {card.id: card for card in cards}
    candidates = [candidate for candidate in candidates if candidate_uses_current_publication(candidate, by_id.get(candidate.card_id))]
    published_units = set()
    connection_jobs = []
    for candidate in candidates:
        exercise = candidate.exercise
        if exercise and exercise.status == "published" and any(pub.id == exercise.current_publication_id and pub.withdrawn_at is None for pub in exercise.publications):
            published_units.add((candidate.card_id, candidate.usage_index))
        connection_jobs.extend(candidate.generation_jobs)
    missing = max(0, total - len(published_units))
    connection_status = "ready" if total and not missing else "unavailable"
    if missing:
        if any(job.status == "generation_failed" for job in connection_jobs):
            connection_status = "failed"
        elif any(job.status in ("queued", "generating") for job in connection_jobs):
            connection_status = "processing"
        elif len(candidates) < total:
            connection_status = "failed"
        elif not connection_configured:
            connection_status = "waiting_configuration"
        elif any(candidate.status == "eligible" for candidate in candidates):
            connection_status = "processing"
        else:
            connection_status = "failed"
        if book.owner_user_id and status == "ready":
            status = connection_status
    from .private_audio import private_audio_state
    audio = private_audio_state(db, cards)
    audio_count = audio['audio_count']
    if book.owner_user_id and audio['audio_status'] == 'failed':
        status = 'failed'
    if book.owner_user_id and status == 'ready' and audio['audio_status'] != 'ready':
        status = audio['audio_status']
    material_status = status
    pending_total = 0
    has_append = bool(book.owner_user_id) and has_appended_materials(db, book)
    if has_append:
        available = ready_private_cards(db, cards)
        available_total = sum(len(card.published_payload['content']['usages']) for card in available)
        pending_total = total - available_total
        if available_total:
            status = 'ready'
            total = available_total
    result = {"id": book.id, "title": book.title, "scope_title": book.scope_title, "description": book.description,
        "color": book.color, "listed": book.listed if book.owner_user_id is None else None, "levels": book.levels, "custom": bool(book.owner_user_id), "total": total,
        "completed": completed_units(record.state) if record else 0, "round": record.state.get("number", 1) if record else 1,
        "finished": (round_finished(record.state) and (not has_append or completed_units(record.state) >= total)) if record else False, "daily_goal": plan.daily_goal if plan else min(50, total), "status": status,
        "card_count": len(cards), "connection_count": len(published_units), "audio_count": audio_count,
        "ingestion_status": ingestion_status,
        "material_status": material_status, "pending_total": pending_total,
        "updating": any(job.status in {JobStatus.QUEUED, JobStatus.PARSING, JobStatus.GENERATING, JobStatus.VALIDATING} for job in jobs)
            or any(job.status in {'queued', 'generating'} for job in connection_jobs) or audio['audio_status'] == 'processing',
        "missing_connections": missing, "connection_status": connection_status,
        **audio,
        "jobs": [{"id": job.id, "status": job.status.value, "filename": job.document_title, "error_summary": job.error_summary} for job in jobs]}
    from .models import SourceFile
    material_sources = {job.source_file_id for job in jobs}
    names = {}
    for job in jobs:
        names.setdefault(job.source_file_id, job.document_title)
    result['materials'] = [{"filename": names[source.id], "size_bytes": source.size_bytes} for source in
        db.scalars(select(SourceFile).where(SourceFile.id.in_(material_sources)).order_by(SourceFile.id))] if material_sources else []
    if book.owner_user_id:
        from .models import TextbookMaterial
        materials = list(db.scalars(select(TextbookMaterial).where(TextbookMaterial.textbook_id == book.id).order_by(TextbookMaterial.created_at, TextbookMaterial.source_file_id, TextbookMaterial.id)))
        if materials:
            result['materials'] = [{'id': m.id, 'filename': m.filename, 'size_bytes': db.get(SourceFile, m.source_file_id).size_bytes,
                'level': m.level, 'version': m.version, **material_feedback(db, m),
                **({'removed': m.removed_at is not None} if admin else {})}
                for m in materials if admin or m.removed_at is None]
    if book.owner_user_id:
        result["jobs"].extend({"id": f"connection:{job.id}", "status": job.status, "filename": "接续练习", "error_summary": job.error_summary} for job in connection_jobs)
        if missing and not connection_jobs and total:
            result["message"] = "接续练习服务尚未配置" if connection_status == "waiting_configuration" else "资料缺少可生成接续练习的例句或接续信息"
    if admin:
        from sqlalchemy.orm import selectinload
        managed_cards = [card for card in db.scalars(select(Card).options(selectinload(Card.issues)).where(Card.workflow_status != WorkflowStatus.ARCHIVED))
            if book_scope(card.draft_payload or card.published_payload) == book.scope_title and material_card_active(db, card)]
        problem_ids = {card.id for card in managed_cards if effective_card_status(card) in {WorkflowStatus.HAS_ISSUES, WorkflowStatus.PROCESSING_FAILED}
            or any(not issue.resolved and not advisory_issue(issue) for issue in card.issues)}
        problem_ids.update(candidate.card_id for candidate in candidates if candidate.status == 'generation_failed')
        problem_ids.update(failure['card_id'] for failure in audio['audio_failures'])
        result['management_summary'] = {
            'card_total': len(managed_cards),
            'published_cards': sum(card.workflow_status == WorkflowStatus.PUBLISHED and card.published_payload is not None for card in managed_cards),
            'problem_cards': len(problem_ids),
            'review_cards': sum(effective_card_status(card) in {WorkflowStatus.PENDING_REVIEW, WorkflowStatus.EDITED_PENDING_CONFIRMATION} for card in managed_cards),
            'connection_total': sum(bool(candidate.exercise and candidate.exercise.current_version_number is not None
                and candidate.exercise.status in {'needs_review', 'approved', 'published'} and candidate.exercise.archived_at is None) for candidate in candidates),
            'published_connections': len(published_units),
            'audio_published': audio_count, 'audio_total': audio['audio_total'], 'audio_failed': len(audio['audio_failures']),
            'missing_connections': missing,
        }
        from .grammar_release import release_state
        result['management_summary']['released_cards']=sum(learning_card_payload(db,card) is not None if book.owner_user_id is None else learning_card_available(db,card,book.owner_user_id) for card in managed_cards)
        result['management_summary']['pending_release_cards']=sum(release_state(db,card)['can_publish'] for card in managed_cards)
        result["owner_user_id"] = book.owner_user_id
        from .models import LearningUser
        owner=db.get(LearningUser,book.owner_user_id) if book.owner_user_id else None
        result['owner_email']=owner.email if owner else None
        from .automatic_content import processing_workflow
        result['full_workflows']=[{'job_id':job.id,**processing_workflow(db,job,configured=configured,connection_configured=connection_configured)} for job in jobs if job.auto_complete]
    else:
        # Administrative diagnostics describe production. The learner catalogue
        # must describe the same revisions exposed by the learning endpoints.
        from .models import GrammarRelease
        from .grammar_release import released_connections, released_audio_assets
        all_cards = list(db.scalars(select(Card).where(Card.workflow_status != WorkflowStatus.ARCHIVED)))
        releases = {release.card_id: release for release in db.scalars(select(GrammarRelease))}
        managed = [card for card in all_cards if card.id in releases and (
            book_scope(card.published_payload or card.draft_payload) == book.scope_title
            or book_scope((releases[card.id].live_snapshot or {}).get('card')) == book.scope_title)]
        if managed:
            live = []
            for card in all_cards:
                payload = learning_card_payload(db, card)
                if payload is not None and book_scope(payload) == book.scope_title and learning_card_available(db, card, user_id):
                    live.append((card, payload))
            live_total = sum(len(payload.get('content', {}).get('usages', [])) for _, payload in live)
            connection_units = set()
            audio_total = audio_published = 0
            for card, payload in live:
                snapshots = released_connections(db, card)
                if snapshots is None:
                    connection_units.update(unit for unit in published_units if unit[0] == card.id)
                else:
                    connection_units.update((card.id, exercise.get('source', {}).get('usage_index', 0)) for exercise in snapshots)
                content = payload.get('content', {})
                slots = {'title'} if (content.get('reading') or '').strip() else set()
                slots.update(f'example:{index}' for index, usage in enumerate(content.get('usages', []))
                    if (usage.get('example', {}).get('ja') or '').strip())
                assets = released_audio_assets(db, card)
                audio_total += len(slots)
                audio_published += sum(bool(assets.get(slot) and assets[slot].mp3_relative_path) for slot in slots)
            internal_total = sum(len(card.published_payload.get('content', {}).get('usages', [])) for card in cards)
            visible_ids = {card.id for card, _ in live}
            live_levels = {payload.get('source', {}).get('level') for _, payload in live}
            result.update(total=live_total, card_count=len(live), connection_count=len(connection_units),
                audio_count=audio_published, audio_total=audio_total,
                audio_status='ready' if audio_total and audio_published == audio_total else 'unavailable',
                audio_failures=[failure for failure in audio['audio_failures'] if failure['card_id'] in visible_ids and failure['card_id'] not in releases],
                missing_connections=max(0, live_total - len(connection_units)),
                connection_status='ready' if live_total and len(connection_units) == live_total else 'unavailable',
                levels=sorted(live_levels & {'N1', 'N2', 'N3', 'N4', 'N5'}),
                pending_total=max(0, internal_total - live_total),
                finished=round_finished(record.state) if record else False)
            if live_total:
                from .grammar_release import release_state
                revising_live = any(releases[card.id].live_snapshot and not releases[card.id].suspended
                    and release_state(db, card)['status'] in {'updating', 'pending_release'} for card in managed)
                # Released grammars are independently usable while siblings
                # continue processing or wait for review.
                result['status'] = 'ready'
            elif result['status'] == 'ready':
                result['status'] = 'waiting_review' if any(not releases[card.id].suspended for card in managed) else 'empty'
        from datetime import datetime
        import copy
        from .practice_service import SHANGHAI
        from .comprehensive import create_round
        from .comprehensive_batches import unit_grammar_keys, grouped_units, progress_fields
        from .learning_modes import requirements
        visible = []
        for card in all_cards:
            payload = learning_card_payload(db, card)
            if payload is not None and book_scope(payload) == book.scope_title and learning_card_available(db, card, user_id):
                visible.append({**payload, 'id': card.id})
        identities = unit_grammar_keys(visible)
        state = copy.deepcopy(record.state) if record else create_round(list(identities))
        state['units'] = list(dict.fromkeys(state['units'] + list(identities)))
        state['grammar_keys'] = {**state.get('grammar_keys', {}), **identities}
        state.setdefault('requirements', {}).update({f"{card['id']}::{i}": requirements(card)
            for card in visible if 'learning_modes' in card['source'] for i in range(len(card['content']['usages']))})
        goal = plan.daily_goal if plan else min(50, len(grouped_units(state)))
        result.update(progress_fields(state, goal, datetime.now(SHANGHAI).date().isoformat()))
        # Existing shelf plan editors use daily_goal as the saved uncapped plan.
        result['daily_goal'] = plan.daily_goal if plan else min(50, result['total'])
        result['round_finished'] = result['finished']
    return result


def enqueue_private_connections(app, textbook_id=None):
    """Schedule only owners' validated published sources; public review stays manual."""
    if not app.state.secret_store.get_connection_dify_key():
        return
    from .connection_jobs import ConnectionJobService
    from .connection_repository import candidate_uses_current_publication
    from .automatic_content import automatic_card
    from .learning_modes import enabled
    with app.state.session_factory() as db:
        books = list(db.scalars(select(Textbook)))
        scopes = {book.scope_title for book in books if textbook_id is None or book.id == textbook_id}
        ids = []
        for candidate in db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.status == "eligible")):
            card = db.get(Card, candidate.card_id)
            if candidate_uses_current_publication(candidate, card) and enabled(card.published_payload, 'connection') and book_scope(card.published_payload) in scopes and automatic_card(db,card):
                ids.append(candidate.id)
        if ids:
            result = ConnectionJobService(db, app.state.connection_dify_client).enqueue(ids)
            for job_id in result.job_ids:
                app.state.connection_job_runner.enqueue(job_id)
