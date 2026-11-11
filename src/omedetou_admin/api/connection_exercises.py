import copy
from jsonschema import ValidationError

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select

from ..connection_jobs import ConnectionJobService
from ..connection_repository import ConnectionCandidateRepository, candidate_uses_current_publication
from ..connection_service import ConnectionConflict, ConnectionExerciseService
from ..models import Card, ConnectionCandidate, ConnectionExercise, ConnectionGenerationJob

router = APIRouter(tags=["connection-exercises"])

class GenerateRequest(BaseModel):
    candidate_ids: list[int]
    regenerate: bool = False

class ExerciseDraftRequest(BaseModel):
    payload: dict
    expected_version: int

def _candidate(item, card):
    usage = card.published_payload["content"]["usages"][item.usage_index]
    return {"id":item.id,"card_id":item.card_id,"source_usage_key":item.source_usage_key,"usage_index":item.usage_index,"status":item.status,"exercise_id":item.exercise.id if item.exercise else None,"grammar":card.published_payload["content"]["grammar"],"connection":usage.get("connection"),"example_ja":(usage.get("example") or {}).get("ja"),"source":card.published_payload.get("source",{}),"import_batch_id":item.import_batch_id}

def _exercise_payload(session, item):
    if not item.versions:
        return None
    payload = copy.deepcopy(item.versions[-1].payload)
    source = payload.get("source", {})
    card = session.get(Card, source.get("card_id"))
    usage_index = source.get("usage_index")
    if card is None or not isinstance(usage_index, int):
        return payload
    source_payload = card.published_payload or card.draft_payload
    usages = source_payload.get("content", {}).get("usages", [])
    if usage_index < 0 or usage_index >= len(usages):
        return payload
    usage = usages[usage_index]
    example = usage.get("example") or {}
    card_source = source_payload.get("source", {})
    source.update({
        "document_type": card_source.get("document_type"),
        "display": card_source.get("display"),
        "level": card_source.get("level"),
    })
    question = payload.setdefault("question", {})
    question.setdefault("reading", example.get("reading"))
    question.setdefault("translation_zh", example.get("zh"))
    payload.setdefault("grammar_meaning_zh", usage.get("meaning"))
    group = question.get("target_highlight_group")
    question.setdefault("grammar_highlights", [dict(highlight) for highlight in example.get("highlights", []) if highlight.get("group") == group])
    return payload

@router.get("/api/connection-candidates")
def list_candidates(request: Request, card_id: str | None = None, status: str | None = None, import_batch_id: int | None = None, document_type: str | None = None, book_title: str | None = None):
    with request.app.state.session_factory() as session:
        items=[]
        for row in session.scalars(select(ConnectionCandidate).order_by(ConnectionCandidate.id)):
            card=session.get(Card,row.card_id)
            if not candidate_uses_current_publication(row,card) or (card_id and card.id!=card_id) or (status and row.status!=status) or (import_batch_id is not None and row.import_batch_id!=import_batch_id): continue
            if document_type and card.published_payload.get("source",{}).get("document_type")!=document_type: continue
            if book_title:
                from ..textbooks import book_scope
                if book_scope(card.published_payload) != book_title: continue
            items.append(_candidate(row,card))
        return {"items":items,"total":len(items)}

@router.post("/api/connection-candidates/{candidate_id}/restore")
def restore_candidate(candidate_id:int,request:Request):
    with request.app.state.session_factory() as session:
        try: item=ConnectionCandidateRepository(session).restore(candidate_id)
        except KeyError as exc: raise HTTPException(404,"候选不存在") from exc
        session.commit(); return {"id":item.id,"status":item.status}

@router.post("/api/connection-generation-jobs")
def generate(update:GenerateRequest,request:Request):
    if not request.app.state.secret_store.get_connection_dify_key():
        raise HTTPException(409, "请先配置接续练习 Dify API 密钥")
    try:
        with request.app.state.session_factory() as session:
            result=ConnectionJobService(session,request.app.state.connection_dify_client).enqueue(update.candidate_ids,update.regenerate)
            for job_id in result.job_ids:
                request.app.state.connection_job_runner.enqueue(job_id)
            return {"job_ids":result.job_ids,"configured":True}
    except KeyError as exc:
        raise HTTPException(404,"候选不存在") from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc

@router.get("/api/connection-generation-jobs")
def list_generation_jobs(request:Request,book_title:str|None=None):
    with request.app.state.session_factory() as session:
        rows=session.scalars(select(ConnectionGenerationJob).order_by(ConnectionGenerationJob.id.desc())).all()
        if book_title:
            from ..textbooks import book_scope
            rows = [row for row in rows if book_scope(session.get(Card, row.candidate.card_id).published_payload) == book_title]
        return {"items":[{"id":item.id,"candidate_id":item.candidate_id,"status":item.status,"retry_count":item.retry_count,"error_summary":item.error_summary} for item in rows],"total":len(rows)}

@router.post("/api/connection-generation-jobs/{job_id}/retry")
def retry_generation_job(job_id:int,request:Request):
    if not request.app.state.secret_store.get_connection_dify_key():
        raise HTTPException(409, "请先配置接续练习 Dify API 密钥")
    try:
        with request.app.state.session_factory() as session:
            job=ConnectionJobService(session,request.app.state.connection_dify_client).retry(job_id)
            request.app.state.connection_job_runner.enqueue(job.id)
            return {"id":job.id,"status":job.status}
    except KeyError as exc:
        raise HTTPException(404,"生成任务不存在") from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc

@router.delete("/api/connection-generation-jobs/{job_id}")
def delete_generation_job(job_id:int,request:Request):
    with request.app.state.session_factory() as session:
        job=session.get(ConnectionGenerationJob,job_id)
        if job is None:
            raise HTTPException(404,"生成任务不存在")
        if job.status != "generation_failed":
            raise HTTPException(409,"只有生成失败的记录可以删除")
        candidate_id=job.candidate_id
        candidate=job.candidate
        session.delete(job)
        candidate.status="eligible"
        candidate.skip_reason=None
        session.commit()
        return {"deleted":True,"candidate_id":candidate_id}

@router.get("/api/connection-exercises")
def list_exercises(request:Request,status:str|None=None,book_title:str|None=None):
    with request.app.state.session_factory() as session:
        rows=list(session.scalars(select(ConnectionExercise).order_by(ConnectionExercise.updated_at.desc())))
        if status: rows=[item for item in rows if item.status==status]
        if book_title:
            from ..textbooks import book_scope
            rows = [row for row in rows if book_scope(session.get(Card, row.candidate.card_id).published_payload) == book_title]
        return {"items":[{"id":item.id,"status":item.status,"version_number":item.current_version_number,"payload":_exercise_payload(session,item)} for item in rows]}

@router.get("/api/connection-exercises/{exercise_id}")
def get_exercise(exercise_id:str,request:Request):
    with request.app.state.session_factory() as session:
        item=session.get(ConnectionExercise,exercise_id)
        if item is None: raise HTTPException(404,"接续练习不存在")
        payload=_exercise_payload(session,item)
        return {"id":item.id,"status":item.status,"version_number":item.current_version_number,"payload":payload}

@router.put("/api/connection-exercises/{exercise_id}/draft")
def save_exercise(exercise_id:str,update:ExerciseDraftRequest,request:Request):
    try:
        payload = copy.deepcopy(update.payload)
        # GET enriches the review view with card metadata. These fields are
        # presentation-only and are not part of the persisted exercise schema.
        source = payload.get("source")
        if isinstance(source, dict):
            for field in ("document_type", "display", "level"):
                source.pop(field, None)
        with request.app.state.session_factory() as session:
            item=ConnectionExerciseService(session).save_draft(exercise_id,payload,update.expected_version)
            return {"id":item.id,"status":item.status,"version_number":item.current_version_number}
    except ConnectionConflict as exc: raise HTTPException(409,str(exc)) from exc
    except KeyError as exc: raise HTTPException(404,"接续练习不存在") from exc
    except ValidationError as exc: raise HTTPException(422,exc.message) from exc

def _transition(exercise_id,request,action,expected_version):
    try:
        with request.app.state.session_factory() as session:
            item=getattr(ConnectionExerciseService(session),action)(exercise_id,expected_version)
            return {"id":item.id,"status":item.status,"version_number":item.current_version_number}
    except ConnectionConflict as exc: raise HTTPException(409,str(exc)) from exc

@router.post("/api/connection-exercises/{exercise_id}/approve")
def approve_exercise(exercise_id:str,expected_version:int,request:Request): return _transition(exercise_id,request,"approve",expected_version)
@router.post("/api/connection-exercises/{exercise_id}/approve-and-publish")
def approve_and_publish_exercise(exercise_id:str,expected_version:int,request:Request): return _transition(exercise_id,request,"approve_and_publish",expected_version)
@router.post("/api/connection-exercises/{exercise_id}/publish")
def publish_exercise(exercise_id:str,expected_version:int,request:Request): return _transition(exercise_id,request,"publish",expected_version)
@router.post("/api/connection-exercises/{exercise_id}/return-to-approved")
def return_to_approved_exercise(exercise_id:str,expected_version:int,request:Request): return _transition(exercise_id,request,"return_to_approved",expected_version)
@router.post("/api/connection-exercises/{exercise_id}/archive")
def archive_exercise(exercise_id:str,expected_version:int,request:Request): return _transition(exercise_id,request,"archive",expected_version)

@router.delete("/api/connection-exercises/{exercise_id}")
def delete_exercise(exercise_id:str,request:Request):
    try:
        with request.app.state.session_factory() as session:
            candidate_id=ConnectionExerciseService(session).delete(exercise_id)
            return {"deleted":True,"candidate_id":candidate_id}
    except KeyError as exc:
        raise HTTPException(404,"接续练习不存在") from exc
