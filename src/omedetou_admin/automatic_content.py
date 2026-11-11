"""Automatic production is a per-import opt-in, never a whole public book flag."""
from sqlalchemy import select
from .models import AudioAsset,AudioJob,AudioJobItem,AudioJobItemStatus,AudioJobStatus,Card,ConnectionCandidate,ImportBatch,ProcessingJob,Textbook,WorkflowStatus


def automatic_card(db, card):
    if not card:
        return False
    from .textbook_materials import material_card_active
    if not material_card_active(db, card):
        return False
    from .models import GrammarRelease
    if db.get(GrammarRelease,card.id) is not None:
        return True
    source=(card.published_payload or card.draft_payload or {}).get('source',{})
    scope=(source.get('book_title') or source.get('display') or '').strip()
    book=db.scalar(select(Textbook).where(Textbook.scope_title==scope))
    if book and book.owner_user_id:
        return True
    batch=db.get(ImportBatch,card.import_batch_id) if card.import_batch_id else None
    job=db.get(ProcessingJob,batch.processing_job_id) if batch and batch.processing_job_id else None
    return bool(job and job.auto_complete)


def processing_workflow(db,job,*,configured=True,connection_configured=True):
    if not job.auto_complete:
        return None
    from .private_audio import private_audio_state
    from .connection_repository import candidate_uses_current_publication
    from .learning_modes import enabled
    cards=list(db.scalars(select(Card).join(ImportBatch,Card.import_batch_id==ImportBatch.id).where(ImportBatch.processing_job_id==job.id)))
    published=[card for card in cards if card.published_payload and card.workflow_status==WorkflowStatus.PUBLISHED]
    required={(card.id,index) for card in published if enabled(card.published_payload,'connection')
        for index in range(len(card.published_payload.get('content',{}).get('usages',[])))}
    units=len(required)
    current={}
    for card in published:
        for candidate in db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id==card.id).order_by(ConnectionCandidate.id.desc())):
            key=(card.id,candidate.usage_index)
            if key in required and candidate_uses_current_publication(candidate,card):
                current.setdefault(key,candidate)
    candidates=list(current.values())
    completed=sum(bool(c.exercise and c.exercise.status=='published' and c.exercise.current_publication_id and any(p.id==c.exercise.current_publication_id and p.withdrawn_at is None for p in c.exercise.publications)) for c in candidates)
    audio=private_audio_state(db,published)
    connection_active=any(j.status in ('queued','generating') for c in candidates for j in c.generation_jobs)
    audio_active=bool(published and db.scalar(select(AudioJobItem.id).join(AudioAsset,AudioAsset.id==AudioJobItem.asset_id).join(AudioJob,AudioJob.id==AudioJobItem.job_id).where(
        AudioAsset.card_id.in_([card.id for card in published]),AudioJob.status.in_([AudioJobStatus.QUEUED,AudioJobStatus.RUNNING]),
        AudioJobItem.status.in_([AudioJobItemStatus.QUEUED,AudioJobItemStatus.GENERATING])).limit(1)))
    state=job.status.value
    message=job.error_summary or ''
    if state=='queued' and not configured:
        state='waiting_configuration';message='请先配置语法解析 Dify 工作流'
    if state=='completed':
        if audio['audio_status']=='failed' or any(c.status=='generation_failed' for c in candidates):
            state='failed'
        elif not published or len(published)!=len(cards) or len(candidates)<units or (job.result_summary or {}).get('conflicts'):
            state='waiting_review'
        elif completed<units and not connection_active and any(c.exercise and c.exercise.status in ('needs_review','approved') for c in candidates):
            state='waiting_review';message='接续已生成，恢复完整流程后将自动校验并完成发布'
        elif completed<units and not connection_configured:
            state='waiting_configuration';message='请先配置接续练习 Dify 工作流'
        elif completed==units and audio['audio_status']=='ready':
            state='ready'
        elif audio['audio_status']=='waiting_review':
            state='waiting_review'
        elif completed<units and not connection_active:
            state='waiting_review';message='接续流程尚未完成，请恢复完整流程；有校验问题时请修正对应内容'
        elif audio['audio_status'] in ('processing','unavailable') and not audio_active:
            state='failed';message='音频尚未生成或已被移除，请在教材管理中恢复生成'
        else:
            state='processing'
    if state=='failed' and not message:
        errors=[f['error_summary'] for f in audio['audio_failures']]
        errors.extend(j.error_summary for c in candidates for j in c.generation_jobs if j.status=='generation_failed' and j.error_summary)
        message='；'.join(errors[:3])
    if state=='waiting_review' and not message:
        message='内容需人工核对，请在知识卡片、接续练习或音频管理中修正'
    from .grammar_release import release_state,released_payload
    released=sum(released_payload(db,card) is not None for card in published)
    if state=='ready' and any((release:=release_state(db,card))['managed'] and release['status']!='published' for card in published):
        state='waiting_review';message='仍有语法等待所选学习类型就绪或核对，请在教材管理中恢复完整流程'
    return {'status':state,'message':message,'card_count':len(published),'imported_count':len(cards),
        'released_count':released,'review_count':len(cards)-len(published),
        'usage_count':sum(len(card.published_payload.get('content',{}).get('usages',[])) for card in published),
        'total':units,'connection_count':completed,**audio}
