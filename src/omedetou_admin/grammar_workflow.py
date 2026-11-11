"""Per-grammar workflow diagnostics and explicitly scoped repair actions."""
from math import ceil
from threading import RLock
from urllib.parse import urlencode
from datetime import datetime, timezone
from sqlalchemy import select
from jsonschema import Draft202012Validator
from omedetou_cards.schema import load_schema
from omedetou_exercises.eligibility import eligible_usage
from .models import (Card,Textbook,WorkflowStatus,ProcessingJob,ImportBatch,SourceFile,
    ConnectionCandidate,AudioAssetStatus,JobStatus)
from .textbooks import book_scope
from .textbook_materials import material_card_active,material_for_source
from .connection_repository import candidate_uses_current_publication
from .audio_assets import DEFAULT_AUDIO_PRESET,_desired_assets,sync_published_audio_assets
from .private_audio import _assets,AUTO_SCOPE
from .input_checks import input_blocked
from .review_policy import advisory_issue, blocking_issue, effective_card_status

_action_lock=RLock()

LABELS={'card':'知识卡片','connection':'接续练习','audio':'卡片音频'}
ELIGIBILITY={'connection_empty':'缺少接续规则','example_empty':'缺少日文例句','usage_missing':'用法不存在','card_not_published':'知识卡片尚未发布'}


def _action(key,label):return {'key':key,'label':label}
def _stage(key,status,message='',errors=None,actions=None,items=None):
    return {'key':key,'label':LABELS[key],'status':status,'message':message,'errors':errors or [],'actions':actions or [],'items':items or []}

def _aggregate(items):
    states={item['status'] for item in items}
    return next((value for value in ['failed','blocked','waiting_review','processing','pending'] if value in states),'ready')


def _validation_errors(card):
    from .card_service import _reading_issues,_highlight_issues
    payload=card.draft_payload if isinstance(card.draft_payload,dict) else {};source=payload.get('source') or {}
    if not isinstance(source,dict):source={}
    wrapper={'schema_version':'1.2','generated_at':datetime.now(timezone.utc).isoformat(),'document':{'title':source.get('document_title',''),'type':source.get('document_type','ordinary_pdf')},'cards':[payload]}
    errors=[]
    names={'content':'内容','usages':'用法','meaning':'含义','connection':'接续规则','grammar':'语法标题','reading':'读音','example':'例句','ja':'日文','zh':'中文翻译','source':'来源','document_title':'材料名称','document_type':'资料类型','level':'等级','highlights':'高亮'}
    def leaves(error):
        if error.validator in {'oneOf','anyOf'} and error.context:
            branches={}
            for child in error.context:
                branches.setdefault(next(iter(child.schema_path),0),[]).append(child)
            # Show the closest matching branch, not a repr of the whole example.
            branch=min(branches.values(),key=len)
            return [leaf for child in branch for leaf in leaves(child)]
        return [error]
    for outer in Draft202012Validator(load_schema('1.2'),format_checker=Draft202012Validator.FORMAT_CHECKER).iter_errors(wrapper):
        for error in leaves(outer):
            path=[part for part in error.absolute_path if part!='cards'];path=path[1:] if path and path[0]==0 else path
            label=' / '.join(str(part+1) if isinstance(part,int) else names.get(part,part) for part in path)
            if error.validator=='minLength' or error.validator=='type' and error.instance is None:
                message='不能为空'
            elif error.validator=='required':
                missing=[names.get(key,key) for key in error.validator_value if isinstance(error.instance,dict) and key not in error.instance]
                message='缺少必填字段：'+'、'.join(missing)
            else:
                message={'type':'字段类型不正确','enum':'请选择有效选项','const':'字段值不符合要求','additionalProperties':'包含不支持的字段','minItems':'至少填写一项','maxItems':'项目数量超出限制','pattern':'格式不符合要求','uniqueItems':'存在重复项目'}.get(error.validator,'字段未通过校验，请检查格式与内容')
            errors.append(f'{label or "卡片"}：{message}')
    try:errors.extend(message for _,message in _reading_issues(payload)+_highlight_issues(payload))
    except (AttributeError,TypeError,KeyError,IndexError):
        errors.append('卡片字段结构不完整，请先修正字段类型与用法内容')
    return list(dict.fromkeys(errors))


def _source_guard(db,book,card):
    latest=max(card.versions,key=lambda version:version.version_number).action if card.versions else None
    if card.workflow_status==WorkflowStatus.ARCHIVED and latest!='review_complete':raise KeyError('语法已归档')
    if book_scope(card.draft_payload or card.published_payload)!=book.scope_title or not material_card_active(db,card):raise KeyError('语法不属于此教材或材料已移除')
    batch=None
    if card.import_batch_id:
        batch=db.get(ImportBatch,card.import_batch_id)
        if batch and batch.deleted_at is not None:raise KeyError('语法批次已删除')
    # One file can contain independently processed page ranges/lessons.
    # Only the job that actually imported this card may block its repair.
    jobs=[db.get(ProcessingJob,batch.processing_job_id)] if batch and batch.processing_job_id else []
    for job in jobs:
        if job and input_blocked(job):return (job.result_summary or {})['input_check']['message']
    return None


def grammar_item(db,book,card,*,connection_configured=True):
    blocked=_source_guard(db,book,card)
    validation=_validation_errors(card)
    unresolved=[issue.message for issue in card.issues if not issue.resolved and not advisory_issue(issue)]
    published=card.workflow_status==WorkflowStatus.PUBLISHED and card.published_payload is not None
    latest=max(card.versions,key=lambda v:v.version_number).action if card.versions else None
    if blocked:card_stage=_stage('card','blocked',blocked,[blocked])
    elif published and not validation and not unresolved:card_stage=_stage('card','ready','当前卡片内容已校验，可继续生成或发布')
    else:
        errors=list(dict.fromkeys(validation+unresolved))
        status='failed' if validation or card.workflow_status in {WorkflowStatus.HAS_ISSUES,WorkflowStatus.PROCESSING_FAILED} else 'waiting_review'
        actions=[]
        if not validation and (not any(blocking_issue(issue) for issue in card.issues) or latest in {'draft','draft_split'}):
            actions=[_action('prepare','运行完整流程')]
        card_stage=_stage('card',status,'请先校验卡片内容后继续' if not errors else '知识卡片尚未通过发布校验',errors,actions)
    if card_stage['status']!='ready':
        stages=[card_stage,_stage('connection','blocked','等待卡片内容校验'),_stage('audio','blocked','等待卡片内容校验')]
    else:
        candidates=list(db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id==card.id).order_by(ConnectionCandidate.id.desc())))
        current={}
        for candidate in candidates:
            if candidate_uses_current_publication(candidate,card):current.setdefault(candidate.usage_index,candidate)
        connections=[]
        for index,usage in enumerate(card.published_payload.get('content',{}).get('usages',[])):
            candidate=current.get(index);exercise=candidate.exercise if candidate else None
            row={'usage_index':index,'candidate_id':candidate.id if candidate else None,'exercise_id':exercise.id if exercise else None}
            if exercise and exercise.versions:row['preview']=exercise.versions[-1].payload
            eligibility=eligible_usage(card,index)
            if not eligibility.eligible:
                row.update(status='blocked',message='；'.join(ELIGIBILITY.get(code,'例句高亮不符合要求：'+code) for code in eligibility.issues))
            elif exercise and exercise.status=='published' and any(pub.id==exercise.current_publication_id and pub.withdrawn_at is None for pub in exercise.publications):
                row.update(status='ready',message='当前用法的接续题已发布')
            elif candidate and any(job.status in {'queued','generating'} for job in candidate.generation_jobs):
                row.update(status='processing',message='接续题正在排队或生成')
            elif candidate and candidate.status=='generation_failed':
                failed=sorted((j for j in candidate.generation_jobs if j.status=='generation_failed'),key=lambda j:j.id)
                row.update(status='failed',message=failed[-1].error_summary if failed else '接续题生成失败')
            elif exercise and exercise.status in {'needs_review','approved'}:
                issues=[issue.message for issue in exercise.issues if not issue.resolved]
                row.update(status='failed' if any(not issue.resolved and issue.blocking for issue in exercise.issues) else 'pending',message='；'.join(issues) or '接续题已生成，运行完整流程后自动校验完成')
            elif candidate and candidate.status=='skipped':row.update(status='blocked',message=candidate.skip_reason or '此用法已被标记跳过，请先核对知识卡片')
            else:row.update(status='pending',message='知识卡片已更新，需生成对应接续题' if exercise else '尚未生成接续题')
            connections.append(row)
        state=_aggregate(connections) if connections else 'blocked'
        actions=[]
        if any(row['status'] in {'pending','failed'} for row in connections):actions.append(_action('retry_connection','只补未完成接续'))
        if any(row['status'] in {'waiting_review','pending'} and row.get('exercise_id') for row in connections):actions.append(_action('prepare','运行完整流程'))
        if not connection_configured and any(row['status'] in {'pending','failed'} for row in connections):
            state='blocked';message='请先在资料解析配置接续服务'
        else:message='当前全部用法的接续题已发布' if state=='ready' else '按用法定位接续问题；已完成的题目保留'
        connection_stage=_stage('connection',state,message,[f'用法 {row["usage_index"]+1}：{row["message"]}' for row in connections if row['status'] not in {'ready','processing','pending'}],actions,connections)
        assets=_assets(db,card);audio_rows=[]
        for desired in _desired_assets(card,DEFAULT_AUDIO_PRESET):
            asset=assets.get(desired['slot_key']);status=asset.status if asset else None
            row={'asset_id':asset.id if asset else None,'kind':desired['kind'],'usage_index':desired['usage_index'],'can_retry':asset is None or status in {AudioAssetStatus.PENDING,AudioAssetStatus.FAILED}}
            if asset:row.update(preview_url=f'/api/audio/assets/{asset.id}/preview' if asset.mp3_relative_path else None,style_id=asset.style_id,text=asset.synthesis_text_override or asset.adapted_text)
            if status==AudioAssetStatus.PUBLISHED and asset.mp3_relative_path:row.update(status='ready',message='已发布')
            elif status==AudioAssetStatus.FAILED:row.update(status='failed',message=asset.error_summary or '音频生成失败')
            elif status in {AudioAssetStatus.QUEUED,AudioAssetStatus.GENERATING}:row.update(status='processing',message='音频正在排队或生成')
            elif status in {AudioAssetStatus.GENERATED,AudioAssetStatus.APPROVED}:row.update(status='waiting_review',message='音频已生成，等待核对发布')
            elif status==AudioAssetStatus.PUBLISHED:row.update(status='failed',message='已发布音频缺少文件，请在音频管理重新生成')
            else:row.update(status='pending',message='尚未生成音频' if not asset else asset.error_summary or '等待生成音频')
            audio_rows.append(row)
        state=_aggregate(audio_rows) if audio_rows else 'blocked'
        actions=[_action('retry_audio','只补未完成音频')] if any(row['can_retry'] for row in audio_rows) else []
        audio_stage=_stage('audio',state,'标题和每条例句分别生成；成功音频保留' if state!='ready' else '当前标题和例句音频均已发布',[('标题' if row['kind']=='title' else f'用法 {row["usage_index"]+1} 例句')+'：'+row['message'] for row in audio_rows if row['status'] in {'failed','waiting_review'}],actions,audio_rows)
        stages=[card_stage,connection_stage,audio_stage]
    payload=card.draft_payload or card.published_payload or {};source=payload.get('source') or {};content=payload.get('content') or {}
    if not isinstance(source,dict):source={}
    if not isinstance(content,dict):content={}
    from .learning_modes import modes
    selected=modes(payload)
    if selected is not None:
        if 'connection' not in selected:stages[1]=_stage('connection','not_applicable','未开放接续，不影响其它学习类型')
        if not set(selected)&{'title_audio','example_audio'}:stages[2]=_stage('audio','not_applicable','未选择音频，不影响发布')
    from .grammar_release import release_state
    release=release_state(db,card)
    actions=[_action('publish_selected','发布所选类型'),_action('prepare','一站式生成（可选）')]
    if release['can_publish'] and (not release['automatic'] or release['status']=='unpublished'):actions.append(_action('publish_grammar','发布已准备内容'))
    if blocked:actions=[]
    if release['status']!='unpublished':actions.append(_action('store_grammar','放入仓库'))
    actions.append(_action('delete_grammar','删除语法'))
    if release['managed'] and card_stage['status']=='ready':
        card_stage['message']='当前知识卡片已通过核验；对用户开放由整条发布控制'
    return {'card_id':card.id,'card_preview':content,'exam_frequency':source.get('exam_frequency'),'learning_modes':[mode for mode in ('cards','meaning','connection','title_audio','example_audio') if mode in selected],'grammar':content.get('grammar') or '未命名语法',
        'version_number':card.version_number,'source_label':source.get('display') or source.get('document_title') or '未标注来源',
        'has_problem':any(stage['status'] not in {'ready','not_applicable'} for stage in stages),'completed_stages':sum(stage['status']=='ready' for stage in stages),'total_stages':sum(stage['status']!='not_applicable' for stage in stages),'stages':stages,'advisories':[issue.message for issue in card.issues if not issue.resolved and advisory_issue(issue)],'release':release,'actions':actions}


def grammar_issues(db,book,*,page=1,page_size=10,card_id=None,connection_configured=True,view='issues',q='',stage=''):
    cards=[card for card in db.scalars(select(Card).order_by(Card.updated_at.desc(),Card.id)) if book_scope(card.draft_payload or card.published_payload)==book.scope_title and material_card_active(db,card)]
    rows=[];active_ids=set()
    for card in cards:
        try:row=grammar_item(db,book,card,connection_configured=connection_configured)
        except KeyError:continue
        active_ids.add(card.id)
        status=row['release']['status']
        visible=(view=='all' or view=='issues' and row['has_problem'] or view=='pending_release' and status=='pending_release'
            or view=='warehouse' and status=='unpublished'
            or view=='published' and (status=='published' or status=='legacy' and card.workflow_status==WorkflowStatus.PUBLISHED))
        matches_query=not q.strip() or q.strip().casefold() in (row['grammar']+' '+row['source_label']).casefold()
        matches_stage=not stage or any(part['key']==stage and part['status']!='ready' for part in row['stages'])
        if (visible or card.id==card_id) and matches_query and matches_stage:rows.append(row)
    material_issues=[]
    jobs=db.scalars(select(ProcessingJob).where(ProcessingJob.textbook_id==book.id).order_by(ProcessingJob.id.desc()))
    for job in jobs:
        material=material_for_source(db,book.id,job.source_file_id)
        if material and material.removed_at is not None:continue
        batches=list(db.scalars(select(ImportBatch).where(ImportBatch.processing_job_id==job.id)))
        if batches and all(batch.deleted_at is not None for batch in batches):continue
        if any(card.id in active_ids and card.import_batch_id in {batch.id for batch in batches} for card in cards):continue
        if job.status==JobStatus.COMPLETED:continue
        check=(job.result_summary or {}).get('input_check') or {}
        material_issues.append({'job_id':job.id,'filename':job.document_title,'status':job.status.value,
            'message':check.get('message') if input_blocked(job) else job.error_summary or '尚未生成可核对的语法卡片',
            'link':'#/processing?'+urlencode({'book_id':book.id,'q':job.document_title})})
    total=len(rows);pages=max(1,ceil(total/page_size));page=max(1,min(page,pages))
    return {'book_id':book.id,'scope_title':book.scope_title,'items':rows[(page-1)*page_size:page*page_size],'total':total,'page':page,'pages':pages,'page_size':page_size,
        'has_running':any(stage['status']=='processing' or any(child['status']=='processing' for child in stage['items']) for row in rows for stage in row['stages']) or any(job['status'] in {'queued','parsing','generating','validating'} for job in material_issues),
        'material_issues':material_issues,'view':view}


def _queue_connections(app,db,card):
    from .learning_modes import enabled
    if not enabled(card.published_payload,'connection'):return 0
    from .connection_repository import ConnectionCandidateRepository
    from .connection_jobs import ConnectionJobService
    if not app.state.secret_store.get_connection_dify_key():raise ValueError('请先在资料解析配置接续服务')
    repository=ConnectionCandidateRepository(db)
    existing=list(db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id==card.id).order_by(ConnectionCandidate.id.desc())))
    current={}
    for candidate in existing:
        if candidate_uses_current_publication(candidate,card):current.setdefault(candidate.usage_index,candidate)
    candidates=[]
    for index in range(len(card.published_payload.get('content',{}).get('usages',[]))):
        if index in current:candidates.append(current[index])
        elif eligible_usage(card,index).eligible:candidates.append(repository.add_usage(card,index))
    db.commit()
    service=ConnectionJobService(db,app.state.connection_dify_client);queued=[]
    for candidate in candidates:
        exercise=candidate.exercise
        if candidate.status=='skipped':continue
        if exercise and exercise.status in {'needs_review','approved'}:
            if any(not issue.resolved and issue.blocking for issue in exercise.issues):raise ValueError(f'用法 {candidate.usage_index+1} 的接续题未通过校验，请查看具体问题')
            from .connection_service import ConnectionExerciseService
            ConnectionExerciseService(db).approve_and_publish(exercise.id,exercise.current_version_number)
            continue
        if exercise and exercise.status=='published':continue
        if any(job.status in {'queued','generating'} for job in candidate.generation_jobs):continue
        failed=sorted((job for job in candidate.generation_jobs if job.status=='generation_failed'),key=lambda job:job.id)
        if failed and candidate.status=='generation_failed':ids=[service.retry(failed[-1].id).id]
        else:ids=list(service.enqueue([candidate.id],regenerate=bool(candidate.generation_jobs and candidate.exercise is None and any(job.status=='persisted' for job in candidate.generation_jobs))).job_ids)
        queued.extend(ids)
    for ident in queued:app.state.connection_job_runner.enqueue(ident)
    return len(queued)


def _queue_audio_locked(app,db,card):
    from .audio_jobs import AudioJobService
    sync_published_audio_assets(db,card,DEFAULT_AUDIO_PRESET,reuse_compatible=True);db.commit()
    slots=_assets(db,card)
    from .audio_assets import _desired_assets
    desired={item['slot_key'] for item in _desired_assets(card,DEFAULT_AUDIO_PRESET)}
    ids=[asset.id for slot,asset in slots.items() if slot in desired and asset.status in {AudioAssetStatus.PENDING,AudioAssetStatus.FAILED}]
    if not ids:return 0
    job=AudioJobService(db,app.state.tts_engine,app.state.audio_storage).create_job(ids,scope=AUTO_SCOPE)
    if not getattr(job,'_audio_reused',False):app.state.audio_job_runner.enqueue(job.id)
    return job.requested_count


def _queue_audio(app,db,card):
    from .private_audio import _schedule_lock
    with _schedule_lock:return _queue_audio_locked(app,db,card)


def run_grammar_action(app,book_id,card_id,action,expected_version):
    # A second click observes jobs created by the first action rather than duplicating them.
    with _action_lock:return _run_grammar_action(app,book_id,card_id,action,expected_version)


def _run_grammar_action(app,book_id,card_id,action,expected_version):
    from .card_service import CardService
    from .connection_service import ConnectionExerciseService
    with app.state.session_factory() as db:
        book=db.get(Textbook,book_id);card=db.get(Card,card_id)
        if not book or not card:raise KeyError('教材或语法不存在')
        blocked=_source_guard(db,book,card)
        if blocked and action not in {'store_grammar','delete_grammar'}:raise ValueError(blocked)
        if card.version_number!=expected_version:raise ValueError('知识卡片版本已经变化，请刷新流程后重试')
        if action in {'publish_basic','publish_cards_only','publish_selected'}:
            from .api.cards import CardDispositionRequest,set_card_disposition
            from types import SimpleNamespace
            selected=None if action=='publish_selected' else ['cards','meaning'] if action=='publish_basic' else ['cards']
            result=set_card_disposition(card_id,CardDispositionRequest(action='publish',expected_version=expected_version,learning_modes=selected),SimpleNamespace(app=app))
            db.expire_all()
            return {'message':result['message'],'item':grammar_item(db,book,db.get(Card,card_id),connection_configured=bool(app.state.secret_store.get_connection_dify_key()))}
        if action=='delete_grammar':
            from .deletion_service import DeletionService
            deleted=DeletionService(db,app.state.settings.backup_root).delete_card(card_id)
            return {'message':'语法及关联接续、音频已删除，删除前已自动备份；学习历史保留','item':None,'deleted_card_id':card_id,**deleted}
        if action=='retry_audio':
            # Audio is prepared from the current saved source; learner publication stays frozen.
            errors=_validation_errors(card)
            if errors:raise ValueError('知识卡片校验未通过：'+'；'.join(errors[:8]))
            from .grammar_release import ensure_release
            record=ensure_release(db,card);record.auto_release=False
            service=CardService(db)
            from .learning_modes import modes,ALL_MODES
            import copy
            normalized=copy.deepcopy(card.draft_payload)
            if normalized['source'].get('learning_modes') is not None:
                normalized['source']['learning_modes']=[mode for mode in ALL_MODES if mode in modes(normalized)]
            if normalized!=card.draft_payload:
                service.save_draft(card.id,normalized,card.version_number,commit=False)
            if not(card.workflow_status==WorkflowStatus.PUBLISHED and card.draft_payload==card.published_payload
                    and not service.cards.unresolved_blocking_issues(card.id)):
                if service.cards.unresolved_blocking_issues(card.id):
                    service.save_draft(card.id,card.draft_payload,card.version_number,commit=False)
                service.publish(card.id,commit=False)
            record.prepared_version=card.version_number
            db.commit()
        if action in {'publish_card','prepare'}:
            errors=_validation_errors(card)
            if errors:raise ValueError('知识卡片校验未通过：'+'；'.join(errors[:8]))
            blocking=[issue.message for issue in card.issues if blocking_issue(issue)]
            latest=max(card.versions,key=lambda version:version.version_number).action if card.versions else None
            if blocking and latest not in {'draft','draft_split','review_complete'}:
                raise ValueError('知识卡片有待修正的问题：'+'；'.join(blocking[:5])+'。请修正并保存卡片后继续。')
            from .grammar_release import ensure_release
            record=ensure_release(db,card,auto_release=True)
            if not(card.workflow_status==WorkflowStatus.PUBLISHED and card.published_payload==card.draft_payload
                and not any(not issue.resolved and not advisory_issue(issue) for issue in card.issues)):
                # The action explicitly confirms the reviewed source, but still validates it.
                if any(blocking_issue(issue) for issue in card.issues):
                    CardService(db).save_draft(card.id,card.draft_payload,card.version_number)
                CardService(db).publish(card.id)
            record.prepared_version=card.version_number
            db.commit()
            from .textbook_workflow import reconcile_reviewed_imports
            reconcile_reviewed_imports(db,book.id);db.commit()
        elif action=='publish_grammar':
            from .grammar_release import publish_release
            publish_release(db,card,getattr(app.state,'audio_storage',None));db.commit()
            return {'message':'已发布准备好的学习内容，学习端已更新','item':grammar_item(db,book,card,connection_configured=bool(app.state.secret_store.get_connection_dify_key()))}
        elif action in {'unpublish_grammar','store_grammar'}:
            from .grammar_release import ensure_release
            record=ensure_release(db,card);record.suspended=True;record.auto_release=False;record.revision+=1;db.commit()
            return {'message':'整条语法已放入仓库，内容与学习历史保留；核对后可重新整条发布','item':grammar_item(db,book,card,connection_configured=bool(app.state.secret_store.get_connection_dify_key()))}
        elif card.workflow_status!=WorkflowStatus.PUBLISHED or card.published_payload is None:
            raise ValueError('请先核对并发布知识卡片，再运行后续环节')
        counts=[]
        if action in {'publish_card','prepare','retry_connection','resume'}:
            if app.state.secret_store.get_connection_dify_key():counts.append(f'接续任务 {_queue_connections(app,db,card)} 项')
            elif action=='retry_connection':raise ValueError('请先配置接续服务')
        if action=='publish_connection':
            candidates=db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id==card.id))
            count=0
            for candidate in candidates:
                exercise=candidate.exercise
                if candidate_uses_current_publication(candidate,card) and exercise and exercise.status in {'needs_review','approved'}:
                    ConnectionExerciseService(db).approve_and_publish(exercise.id,exercise.current_version_number);count+=1
            counts.append(f'接续发布 {count} 项')
        if action in {'publish_card','prepare','retry_audio','resume'}:counts.append(f'音频任务 {_queue_audio(app,db,card)} 项')
        if action not in {'publish_card','prepare','retry_connection','publish_connection','retry_audio','resume'}:raise ValueError('不支持此流程操作')
        from .grammar_release import try_auto_release
        try_auto_release(db,card);db.commit()
        db.expire_all();card=db.get(Card,card_id)
        return {'message':'；'.join(counts) or '无需重复生成，已完成内容保持不变','item':grammar_item(db,book,card,connection_configured=bool(app.state.secret_store.get_connection_dify_key()))}
