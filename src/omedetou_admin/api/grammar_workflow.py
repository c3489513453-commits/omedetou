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
def issues(textbook_id: str,request: Request,page:int=Query(1,ge=1),page_size:int=Query(10,ge=1,le=30),card_id:str|None=None,view:Literal['issues','all','pending_release','published']='issues'):
    with request.app.state.session_factory() as db:
        book=db.get(Textbook,textbook_id)
        if not book:raise HTTPException(404,'教材不存在')
        return grammar_issues(db,book,page=page,page_size=page_size,card_id=card_id,connection_configured=bool(request.app.state.secret_store.get_connection_dify_key()),view=view)

class Action(BaseModel):
    action: Literal['publish_card','prepare','publish_grammar','unpublish_grammar','retry_connection','publish_connection','retry_audio','resume']
    expected_version:int=Field(ge=1)

@router.post('/api/textbooks/{textbook_id}/cards/{card_id}/workflow-action')
def operate(textbook_id:str,card_id:str,body:Action,request:Request):
    try:return run_grammar_action(request.app,textbook_id,card_id,body.action,body.expected_version)
    except KeyError as exc:raise HTTPException(404,'教材或语法不存在、已移除或归属不一致') from exc
    except (ValueError,PublishBlocked,ConnectionConflict) as exc:raise HTTPException(409,str(exc)) from exc
    except IntegrityError as exc:raise HTTPException(409,'任务已经改变或正在处理，请刷新流程后重试') from exc
