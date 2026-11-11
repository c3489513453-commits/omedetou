"""Read-only administrative projection of processing tasks and import batches."""
from math import ceil
from sqlalchemy import select
from .models import Card, ImportBatch, LearningUser, ProcessingJob, ReviewIssue, SourceFile, Textbook, TextbookUploadAttempt
from .textbook_materials import material_for_source, material_feedback


def processing_records(db, *, origin=None, owner_user_id=None, book_id=None, status=None,
        document_type=None, q=None, page=1, page_size=20, configured=False, connection_configured=False):
    books={b.id:b for b in db.scalars(select(Textbook))}
    scopes={b.scope_title:b for b in books.values()}
    users={u.id:u for u in db.scalars(select(LearningUser))}
    sources={s.id:s for s in db.scalars(select(SourceFile))}
    batches=list(db.scalars(select(ImportBatch)))
    cards={}
    for card in db.scalars(select(Card)):
        cards.setdefault(card.import_batch_id,[]).append(card)
    issues={}
    for issue in db.scalars(select(ReviewIssue).where(ReviewIssue.resolved.is_(False))):
        issues[issue.card_id]=issues.get(issue.card_id,0)+1
    by_job={}
    for batch in batches:
        if batch.processing_job_id:by_job.setdefault(batch.processing_job_id,[]).append(batch)

    def batch_view(batch):
        rows=cards.get(batch.id,[])
        return {'id':batch.id,'filename':batch.filename,'kind':batch.kind,'deleted':batch.deleted_at is not None,
            'card_count':len(rows),'issue_count':sum(issues.get(c.id,0) for c in rows)}

    def base(record_id, record_type, title, created, book=None, scope=None):
        owner=book.owner_user_id if book else None
        user=users.get(owner)
        key=book.id if book else 'scope:'+scope if scope else None
        return {'id':record_id,'record_type':record_type,'document_title':title,'filename':title,'created_at':created,
            'origin':'user' if owner else 'local','owner_user_id':owner,'owner_email':user.email if user else None,
            'book_id':key,'book_ids':[key] if key else [],'book_title':book.title if book else scope,
            'book_scope':book.scope_title if book else scope,'job_id':None,'material':None,'batches':[],
            'card_count':0,'issue_count':0,'error_summary':None,'can_retry':False,'can_resume':False,
            'busy':False,'auto_complete':False,'full_workflow':None,'document_type':'json'}

    rows=[]
    represented=set()
    from .automatic_content import processing_workflow
    for job in db.scalars(select(ProcessingJob)):
        book=books.get(job.textbook_id) or scopes.get(job.book_title)
        source=sources.get(job.source_file_id)
        material=material_for_source(db,book.id,job.source_file_id) if book and book.owner_user_id else None
        job_batches=by_job.get(job.id,[]);represented.update(b.id for b in job_batches)
        active_batches=[b for b in job_batches if b.deleted_at is None]
        # Keep removed user materials as history, while hiding fully deleted imports.
        if job_batches and not active_batches and not (material and material.removed_at is not None):
            continue
        row=base('job:'+str(job.id),'job',job.document_title,job.created_at,book,job.book_title)
        row.update(job_id=job.id,document_type=job.document_type,source_id=job.source_file_id,
            filename=material.filename if material else job.document_title or (source.filename if source else ''),
            source_size=source.size_bytes if source else None,raw_status=job.status.value,status=job.status.value,
            error_summary=job.error_summary,auto_complete=job.auto_complete,
            pdf_start=job.pdf_start,pdf_end=job.pdf_end,lesson=job.xmind_lesson_path[-1] if job.xmind_lesson_path else None,
            batches=[batch_view(b) for b in active_batches])
        row['card_count']=sum(b['card_count'] for b in row['batches'] if not b['deleted'])
        row['issue_count']=sum(b['issue_count'] for b in row['batches'] if not b['deleted'])
        if row['status'] in {'queued','parsing','generating','validating'}:
            row['status']='waiting_configuration' if not configured and row['status']=='queued' else 'processing'
            row['busy']=True
        if job.auto_complete:
            row['full_workflow']=processing_workflow(db,job,configured=configured,connection_configured=connection_configured)
            row['status']=row['full_workflow']['status']
            row['busy']|=row['status']=='processing'
        if material:
            feedback=material_feedback(db,material)
            row['material']={'id':material.id,'version':material.version,**feedback}
            row['status']=feedback['status'] if row['status']!='waiting_configuration' else row['status']
            row['busy']=feedback['busy']
            if material.removed_at is not None:row['status']='removed'
        inactive=row['status'] in {'removed','deleted'}
        from .input_checks import input_blocked
        blocked=input_blocked(job)
        row['input_check']=(job.result_summary or {}).get('input_check')
        row['can_review_input']=bool(not inactive and blocked and row['input_check'].get('decision')=='review' and job.status.value=='waiting_review')
        if blocked and not inactive:
            row['status']='input_review' if row['input_check']['decision']=='review' else 'input_rejected'
            row['error_summary']=row['input_check']['message']
        from .processing_service import empty_completed_job
        empty_result = empty_completed_job(job) and row['card_count'] == 0
        if empty_result and not inactive:
            row['status'] = 'failed'
            row['error_summary'] = '本次未提取到语法，未创建卡片。可重新处理以恢复正文及表格内容。'
        row['can_retry']=not blocked and not inactive and not row['busy'] and ((job.status.value=='failed' and job.last_safe_stage!='imported') or empty_result)
        row['can_resume']=not empty_result and not blocked and not inactive and not row['busy'] and bool(book and (book.owner_user_id or job.auto_complete)) and row['status'] not in {'ready','completed'}
        rows.append(row)
    for batch in batches:
        if batch.id in represented or batch.deleted_at is not None:continue
        row=base('batch:'+str(batch.id),'batch',batch.filename,batch.created_at)
        batch_cards=cards.get(batch.id,[])
        batch_scopes={((c.draft_payload or {}).get('source',{}).get('book_title') or (c.draft_payload or {}).get('source',{}).get('display') or '').strip() for c in batch_cards}
        batch_scopes.discard('')
        row['book_ids']=[scopes[s].id if s in scopes else 'scope:'+s for s in sorted(batch_scopes)]
        row['book_id']=row['book_ids'][0] if len(row['book_ids'])==1 else None
        row['book_title']=' · '.join(scopes[s].title if s in scopes else s for s in sorted(batch_scopes)) or None
        if len(batch_scopes)==1:
            scope=next(iter(batch_scopes));book=scopes.get(scope)
            row['book_scope']=scope
            if book and book.owner_user_id:
                row['origin']='user';row['owner_user_id']=book.owner_user_id
                row['owner_email']=users[book.owner_user_id].email if book.owner_user_id in users else None
        row.update(status='deleted' if batch.deleted_at else 'imported',batches=[batch_view(batch)],
            card_count=len(batch_cards),issue_count=sum(issues.get(c.id,0) for c in batch_cards),document_type='historical' if batch.kind=='historical' else 'json')
        rows.append(row)
    for attempt in db.scalars(select(TextbookUploadAttempt).where(TextbookUploadAttempt.status!='accepted')):
        book=books.get(attempt.textbook_id)
        row=base('upload:'+attempt.id,'upload',attempt.textbook_name or '未命名教材',attempt.created_at,book)
        user=users.get(attempt.owner_user_id)
        row.update(origin='user',owner_user_id=attempt.owner_user_id,owner_email=user.email if user else None,
            filename=' · '.join(f.get('filename','') for f in attempt.files),document_type='upload',
            status='processing' if attempt.status=='receiving' else 'upload_failed',busy=attempt.status=='receiving',error_summary=attempt.error_summary)
        rows.append(row)
    options={'users':sorted([{'id':u.id,'email':u.email or u.id} for u in users.values() if any(r['owner_user_id']==u.id for r in rows)],key=lambda u:u['email']),
        'books':[{'id':b.id,'title':b.title,'owner_user_id':b.owner_user_id,'owner_email':users[b.owner_user_id].email if b.owner_user_id in users else None} for b in books.values()]}
    known={b['id'] for b in options['books']}
    for row in rows:
        for key in row['book_ids']:
            if key not in known:
                options['books'].append({'id':key,'title':key.removeprefix('scope:'),'owner_user_id':None,'owner_email':None});known.add(key)
    options['books'].sort(key=lambda b:(b['title'],b['id']))
    has_running=any(r['busy'] for r in rows)
    filtered=[r for r in rows if (not origin or r['origin']==origin) and (not owner_user_id or r['owner_user_id']==owner_user_id)
        and (not book_id or book_id in r['book_ids']) and (not status or r['status']==status)
        and (not document_type or r['document_type']==document_type)
        and (not q or q.casefold() in ' '.join(str(r.get(key) or '') for key in ('document_title','filename','owner_email','owner_user_id','book_title')).casefold())]
    filtered.sort(key=lambda r:(r['created_at'].isoformat(),r['id']),reverse=True)
    total=len(filtered);pages=max(1,ceil(total/page_size));page=min(page,pages)
    return {'items':filtered[(page-1)*page_size:page*page_size],'total':total,'page':page,'page_size':page_size,'pages':pages,'options':options,'has_running':has_running}
