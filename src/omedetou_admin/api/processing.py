from __future__ import annotations

from pathlib import Path
import io, zipfile
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse

from omedetou_cards.xmind import list_xmind_lessons

from ..models import ProcessingJob, SourceFile, JobStatus, utc_now
from pydantic import BaseModel, Field
from sqlalchemy import update
from ..processing_service import ProcessingService
from ..schemas import ProcessingJobCreate, ProcessingJobCreated, ProcessingJobList, ProcessingJobView, SourceUploadView
from ..source_store import SourceStorageError, SourceStore


router = APIRouter(tags=["processing"])
ARTIFACT_KINDS = {"intermediate", "candidate", "final", "review_candidates"}


@router.get('/api/processing-capabilities')
def processing_capabilities():
    return {'auto_complete': True}


def _job_view(session,job,request):
    from ..automatic_content import processing_workflow
    return ProcessingJobView.model_validate(job).model_copy(update={'full_workflow':processing_workflow(session,job,configured=bool(request.app.state.secret_store.get_dify_key()),connection_configured=bool(request.app.state.secret_store.get_connection_dify_key()))})


@router.post("/api/sources", response_model=SourceUploadView)
async def upload_source(
    request: Request,
    file: UploadFile = File(...),
    document_type: Literal["ordinary_pdf", "scanned_pdf", "xmind"] = Form(...),
):
    if not file.filename:
        raise HTTPException(400, "文件名不能为空")
    try:
        from .textbooks import prepare_upload
        maximum=request.app.state.settings.max_upload_bytes
        data=await file.read(maximum+1)
        if not data or len(data)>maximum:raise SourceStorageError('上传资料为空或超过大小限制')
        suffix=Path(file.filename).suffix.lower()
        if document_type=='xmind' and suffix!='.xmind' or document_type=='scanned_pdf' and suffix!='.pdf':
            raise ValueError('所选资料类型与文件格式不一致，请重新选择')
        filename,data,media,detected=prepare_upload(file.filename,data)
        if document_type=='ordinary_pdf' and detected=='xmind':raise ValueError('XMind 材料请选择 XMind 类型')
        with request.app.state.session_factory() as session:
            stored = SourceStore(
                session,
                request.app.state.settings.upload_root,
                chunk_bytes=request.app.state.settings.upload_chunk_bytes,
            ).save(io.BytesIO(data), filename, media, request.app.state.settings.max_upload_bytes)
            record = stored.record
            return SourceUploadView(
                id=record.id,
                filename=record.filename,
                stored_path=record.stored_path,
                sha256=record.sha256,
                media_type=record.media_type,
                size_bytes=record.size_bytes,
                reused=stored.reused,
            )
    except (SourceStorageError,ValueError,OSError,KeyError,zipfile.BadZipFile) as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/api/processing-jobs", response_model=ProcessingJobCreated)
def create_processing_job(
    payload: ProcessingJobCreate,
    request: Request,
    reprocess: bool = Query(False),
):
    try:
        with request.app.state.session_factory() as session:
            job, reused = ProcessingService(session).create_job(payload.source_file_id, payload, reprocess,commit=False)
            from ..models import Textbook,TextbookUploadAttempt
            book=session.get(Textbook,job.textbook_id)
            if book and book.owner_user_id:
                from .textbooks import register_material
                from ..textbook_materials import material_for_source
                from uuid import uuid4
                previous=material_for_source(session,book.id,job.source_file_id)
                restoring=bool(previous and previous.removed_at is not None)
                register_material(session,book,job.source_file_id,payload.document_title,payload.declared_level or '')
                if not reused or restoring:
                    source=session.get(SourceFile,job.source_file_id)
                    session.add(TextbookUploadAttempt(id=uuid4().hex,owner_user_id=book.owner_user_id,textbook_id=book.id,
                        textbook_name=book.title,files=[{'filename':payload.document_title,'size_bytes':source.size_bytes}],
                        status='accepted',stage='append_queued'))
            session.commit()
            view = ProcessingJobCreated(job=_job_view(session,job,request), reused=reused)
            if not reused and request.app.state.secret_store.get_dify_key():
                request.app.state.job_runner.enqueue(job.id)
            return view
    except KeyError as exc:
        raise HTTPException(404, "原始资料不存在") from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc


@router.get("/api/sources/{source_id}/xmind-lessons")
def get_xmind_lessons(source_id: int, request: Request):
    with request.app.state.session_factory() as session:
        source = session.get(SourceFile, source_id)
        if source is None:
            raise HTTPException(404, "原始资料不存在")
        if source.media_type != "application/xmind":
            raise HTTPException(422, "只有 XMind 资料可以读取课次")
        try:
            path = SourceStore(session, request.app.state.settings.upload_root).path_for(source)
            return {"items": list_xmind_lessons(path)}
        except (ValueError, OSError) as exc:
            raise HTTPException(422, f"无法读取 XMind 课次：{exc}") from exc


@router.get("/api/processing-jobs", response_model=ProcessingJobList)
def list_processing_jobs(request: Request):
    with request.app.state.session_factory() as session:
        jobs = ProcessingService(session).list_jobs()
        return ProcessingJobList(items=[_job_view(session,job,request) for job in jobs], total=len(jobs))


@router.get("/api/processing-jobs/{job_id}", response_model=ProcessingJobView)
def get_processing_job(job_id: int, request: Request):
    with request.app.state.session_factory() as session:
        job = session.get(ProcessingJob, job_id)
        if job is None:
            raise HTTPException(404, "处理任务不存在")
        return _job_view(session,job,request)


@router.post("/api/processing-jobs/{job_id}/retry", response_model=ProcessingJobView)
def retry_processing_job(job_id: int, request: Request):
    try:
        with request.app.state.session_factory() as session:
            job = ProcessingService(session).retry(job_id)
            if request.app.state.secret_store.get_dify_key():
                request.app.state.job_runner.enqueue(job.id)
            return _job_view(session,job,request)
    except KeyError as exc:
        raise HTTPException(404, "处理任务不存在") from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/api/processing-jobs/{job_id}/artifacts/{kind}")
def download_artifact(job_id: int, kind: str, request: Request):
    if kind not in ARTIFACT_KINDS:
        raise HTTPException(404, "处理产物不存在")
    with request.app.state.session_factory() as session:
        job = session.get(ProcessingJob, job_id)
        if job is None or kind not in (job.artifact_paths or {}):
            raise HTTPException(404, "处理产物不存在")
        path = Path(job.artifact_paths[kind]).resolve()
        root = (request.app.state.settings.generated_root / "jobs" / str(job_id)).resolve()
        if not path.is_relative_to(root):
            raise HTTPException(400, "处理产物路径无效")
        if not path.is_file():
            raise HTTPException(404, "处理产物不存在")
        return FileResponse(path, filename=path.name, media_type="application/json")


class InputReview(BaseModel):
    decision: Literal['allow','reject']
    source_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')


@router.post('/api/processing-jobs/{job_id}/input-review',response_model=ProcessingJobView)
def review_input(job_id: int, body: InputReview, request: Request):
    from ..input_checks import POLICY_VERSION,InputCheckError
    with request.app.state.session_factory.begin() as db:
        job=db.get(ProcessingJob,job_id)
        if job is None:raise HTTPException(404,'处理任务不存在')
        check=(job.result_summary or {}).get('input_check') or {}
        source=db.get(SourceFile,job.source_file_id)
        if not source or body.source_sha256!=source.sha256 or check.get('source_sha256')!=source.sha256:
            raise HTTPException(409,'材料内容已经改变，请刷新后重新核对')
        if check.get('decision')!='review' or check.get('policy_version')!=POLICY_VERSION or job.status!=JobStatus.WAITING_REVIEW:
            raise HTTPException(409,'仅等待输入核对的任务可在此处理，请刷新状态')
        from ..textbook_materials import material_for_source
        material=material_for_source(db,job.textbook_id,job.source_file_id)
        if material and material.removed_at is not None:raise HTTPException(409,'材料已经移除')
        if body.decision=='allow' and not request.app.state.secret_store.get_dify_key():
            raise HTTPException(409,'请先配置语法解析服务再继续')
        claimed=db.execute(update(ProcessingJob).where(ProcessingJob.id==job.id,ProcessingJob.status==JobStatus.WAITING_REVIEW).values(status=JobStatus.VALIDATING)).rowcount
        if not claimed:raise HTTPException(409,'任务状态已经改变，请刷新')
        job.result_summary={**(job.result_summary or {}),'input_check_override':{'decision':body.decision,'source_sha256':source.sha256,
            'policy_version':POLICY_VERSION,'reviewed_at':utc_now().isoformat(),'reviewer':'local_admin','previous_check':check}}
        if body.decision=='allow':
            job.status=JobStatus.QUEUED;job.error_summary=None
        else:
            rejected=InputCheckError('reject','manual_rejected')
            job.status=JobStatus.FAILED;job.error_summary=str(rejected)
            job.result_summary={**job.result_summary,'input_check':rejected.result(source.sha256)}
        db.flush();view=_job_view(db,job,request)
    if body.decision=='allow':request.app.state.job_runner.enqueue(job_id)
    return view
