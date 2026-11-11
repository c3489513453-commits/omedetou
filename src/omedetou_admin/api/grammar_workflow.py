from typing import Literal
from fastapi import APIRouter,HTTPException,Query,Request
from pydantic import BaseModel,Field
from sqlalchemy.exc import IntegrityError
from ..models import Textbook
from ..grammar_workflow import grammar_issues,run_grammar_action
from ..card_service import PublishBlocked
from ..connection_service import ConnectionConflict

router=APIRouter(tags=['grammar-workflow'])

@router.get('/api/textbooks/{textbook_id}/workflow-issues')
def issues(textbook_id: str,request: Request,page:int=Query(1,ge=1),page_size:int=Query(10,ge=1,le=30),card_id:str|None=None,view:Literal['issues','all','pending_release','published','warehouse']='issues',q:str=Query('',max_length=512),stage:Literal['','card','connection','audio']=''):
    with request.app.state.session_factory() as db:
        book=db.get(Textbook,textbook_id)
        if not book:raise HTTPException(404,'教材不存在')
        return grammar_issues(db,book,page=page,page_size=page_size,card_id=card_id,connection_configured=bool(request.app.state.secret_store.get_connection_dify_key()),view=view,q=q,stage=stage)

class Action(BaseModel):
    action: Literal['store_grammar','delete_grammar','publish_card','prepare','publish_grammar','unpublish_grammar','retry_connection','publish_connection','retry_audio','resume','publish_basic','publish_cards_only','publish_selected']
    expected_version:int=Field(ge=1)

@router.post('/api/textbooks/{textbook_id}/cards/{card_id}/workflow-action')
def operate(textbook_id:str,card_id:str,body:Action,request:Request):
    try:return run_grammar_action(request.app,textbook_id,card_id,body.action,body.expected_version)
    except KeyError as exc:raise HTTPException(404,'教材或语法不存在、已移除或归属不一致') from exc
    except (ValueError,PublishBlocked,ConnectionConflict) as exc:raise HTTPException(409,str(exc)) from exc
    except IntegrityError as exc:raise HTTPException(409,'任务已经改变或正在处理，请刷新流程后重试') from exc


class Regenerate(BaseModel):
    expected_version:int=Field(ge=1)
    parts:list[Literal['connection','audio']]=Field(min_length=1,max_length=2)
    style_id:int|None=Field(default=None,ge=0)


@router.post('/api/textbooks/{textbook_id}/cards/{card_id}/regenerate',status_code=202)
def regenerate(textbook_id:str,card_id:str,body:Regenerate,request:Request):
    from ..models import Card,ConnectionCandidate
    from ..grammar_workflow import _source_guard
    from ..api.cards import review_only,CardReviewOnlyRequest
    from sqlalchemy import select
    with request.app.state.session_factory() as db:
        book=db.get(Textbook,textbook_id);card=db.get(Card,card_id)
        if not book or not card:raise HTTPException(404,'教材或语法不存在')
        try:blocked=_source_guard(db,book,card)
        except KeyError as exc:raise HTTPException(404,'教材与语法不匹配') from exc
        if blocked:raise HTTPException(409,blocked)
        if card.version_number!=body.expected_version:raise HTTPException(409,'卡片版本已变化，请刷新后重试')
    # Validate and prepare the current saved card only; do not run other generators.
    review_only(card_id,CardReviewOnlyRequest(expected_version=body.expected_version),request)
    results=[]
    for part in dict.fromkeys(body.parts):
        try:
            if part=='connection':
                from ..connection_jobs import ConnectionJobService
                from ..connection_repository import ConnectionCandidateRepository,candidate_uses_current_publication
                from omedetou_exercises.eligibility import eligible_usage
                if not request.app.state.secret_store.get_connection_dify_key():raise ValueError('请先配置接续 Dify')
                with request.app.state.session_factory() as db:
                    card=db.get(Card,card_id);repository=ConnectionCandidateRepository(db)
                    candidates=[]
                    for index in range(len(card.published_payload['content']['usages'])):
                        if not eligible_usage(card,index).eligible:raise ValueError(f'用法 {index+1} 缺少可生成接续的规则、例句或有效高亮')
                        item=next((item for item in db.scalars(select(ConnectionCandidate).where(ConnectionCandidate.card_id==card_id,ConnectionCandidate.usage_index==index).order_by(ConnectionCandidate.id.desc())) if candidate_uses_current_publication(item,card)),None)
                        candidates.append(item or repository.add_usage(card,index))
                    service=ConnectionJobService(db,request.app.state.connection_dify_client);ids=[]
                    for item in candidates:
                        active=next((job for job in item.generation_jobs if job.status in {'queued','generating'}),None)
                        ids.extend([active.id] if active else service.enqueue([item.id],regenerate=True).job_ids)
                    for ident in ids:request.app.state.connection_job_runner.enqueue(ident)
                results.append({'part':part,'status':'queued','job_ids':ids})
            else:
                from .audio import regenerate_card
                from ..schemas import AudioVoiceRequest
                if body.style_id is None:raise ValueError('请先选择声音')
                job=regenerate_card(card_id,AudioVoiceRequest(style_id=body.style_id),request)
                results.append({'part':part,'status':'queued','job':job})
        except (ValueError,HTTPException,ConnectionConflict) as exc:
            results.append({'part':part,'status':'failed','message':str(exc.detail if isinstance(exc,HTTPException) else exc)})
    return {'results':results,'message':'；'.join(('接续' if row['part']=='connection' else '音频')+('已排队' if row['status']=='queued' else '：'+row['message']) for row in results)}


class LearningModes(BaseModel):
    expected_version:int=Field(ge=1)
    learning_modes:list[Literal['cards','meaning','connection','title_audio','example_audio']]=Field(min_length=1,max_length=5)

@router.put('/api/textbooks/{textbook_id}/cards/{card_id}/learning-modes')
def update_learning_modes(textbook_id:str,card_id:str,body:LearningModes,request:Request):
    import copy
    from ..models import Card
    from ..grammar_workflow import _source_guard,grammar_item
    from ..grammar_release import ensure_release
    from ..card_service import CardService,VersionConflict
    if not set(body.learning_modes)&{'cards','meaning','connection'}:raise HTTPException(409,'至少选择一种学习类型')
    try:
        with request.app.state.session_factory() as db:
            book=db.get(Textbook,textbook_id);card=db.get(Card,card_id)
            if not book or not card:raise HTTPException(404,'教材或语法不存在')
            blocked=_source_guard(db,book,card)
            if blocked:raise HTTPException(409,blocked)
            if card.version_number!=body.expected_version:raise VersionConflict('卡片版本已变化，请刷新后重试')
            release=ensure_release(db,card);release.auto_release=False
            payload=copy.deepcopy(card.draft_payload)
            payload['source']['learning_modes']=list(dict.fromkeys(body.learning_modes))
            from ..learning_modes import modes,ALL_MODES
            payload['source']['learning_modes']=[mode for mode in ALL_MODES if mode in modes(payload)]
            CardService(db).save_draft(card_id,payload,body.expected_version,commit=False)
            db.commit()
            return {'message':'开放类型设置已保存；发布后对用户生效，未启动生成。','item':grammar_item(db,book,card,connection_configured=bool(request.app.state.secret_store.get_connection_dify_key()))}
    except KeyError as exc:raise HTTPException(404,'教材与语法不匹配或材料已移除') from exc
    except (VersionConflict,ValueError) as exc:raise HTTPException(409,str(exc)) from exc
