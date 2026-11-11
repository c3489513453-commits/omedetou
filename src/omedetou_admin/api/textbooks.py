from __future__ import annotations
import io
import json
import re
import zipfile
from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, Field, StrictBool, ConfigDict, field_validator
from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from ..auth_context import AuthContext, require_active_verified_user
from ..models import LearningUser, Textbook, TextbookMaterial, TextbookUploadAttempt, UserTextbookPlan, UserTextbookSelection, utc_now
from ..textbook_materials import material_for_source, material_busy, refresh_material_levels, retire_material_units
from ..schemas import ProcessingJobCreate
from ..processing_service import ProcessingService
from ..source_store import SourceStore, SourceStorageError
from ..textbooks import can_access, sync_legacy_textbooks, textbook_item

router = APIRouter(tags=["textbooks"])
LEVELS = {"N1", "N2", "N3", "N4", "N5"}


class Metadata(BaseModel):
    description: str = Field(default="", max_length=3000)
    color: str = "#687e87"
    levels: list[str] = Field(default_factory=list, max_length=5)

    @field_validator("color")
    @classmethod
    def color_valid(cls, value):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError("封面颜色格式无效")
        return value

    @field_validator("levels")
    @classmethod
    def levels_valid(cls, value):
        if any(level not in LEVELS for level in value):
            raise ValueError("教材等级必须为 N1–N5")
        return sorted(set(value))


class PublicCreate(Metadata):
    title: str = Field(min_length=1, max_length=512)


class Selection(BaseModel):
    textbook_id: str


class Plan(BaseModel):
    daily_goal: int = Field(ge=1, le=100000)


class MaterialVersion(BaseModel):
    expected_version: int = Field(ge=1)


class MaterialGrade(MaterialVersion):
    level: str | None

    @field_validator('level')
    @classmethod
    def valid_level(cls, value):
        if value is not None and value not in LEVELS:
            raise ValueError('请选择 N1–N5 或不归档等级')
        return value


def upload_level(value):
    if value not in (None, '') and value not in LEVELS:
        raise ValueError('本次上传只能选择一个 N1–N5 等级，也可以不选')
    return value or None


def upload_levels(value, fallback, count):
    if value is None:
        upload_level(fallback)
        return [fallback]*count
    try:
        levels=json.loads(value)
    except (ValueError,TypeError) as exc:
        raise ValueError('材料等级格式无效') from exc
    if not isinstance(levels,list) or len(levels)!=count:
        raise ValueError('每份上传材料须对应一个等级选择')
    if any(level is not None and not isinstance(level,str) for level in levels):
        raise ValueError('材料等级必须为 N1–N5 或无等级')
    for level in levels:
        upload_level(level)
    return [level or '' for level in levels]


def check_source_levels(stored_sources):
    seen={}
    for filename,source_id,kind,level in stored_sources:
        key=(source_id,kind)
        if key in seen and seen[key]!=level:
            raise ValueError('同一份资料本次只能设置一个等级，请移除重复文件或统一等级')
        seen[key]=level


def register_material(db, book, source_id, filename, value):
    material = material_for_source(db, book.id, source_id)
    if material is None:
        material = TextbookMaterial(id=uuid4().hex, textbook_id=book.id, source_file_id=source_id,
            filename=filename, level=upload_level(value), level_managed=value is not None)
        db.add(material)
    elif material.removed_at is not None:
        material.removed_at = None
        material.version += 1
        material.level = upload_level(value)
        material.level_managed = value is not None
    db.flush()
    return material


class UploadFileInfo(BaseModel):
    filename: str = Field(max_length=255)
    size_bytes: int = Field(ge=0, le=10**12)


class UploadFailureReport(BaseModel):
    textbook_name: str = Field(default="", max_length=512)
    files: list[UploadFileInfo] = Field(default_factory=list, max_length=20)
    upload_key: str | None = Field(default=None, max_length=128)


def _filename(value):
    return "".join(c for c in str(value or "").replace("\\", "/").split("/")[-1] if c.isprintable())[:255]


def _audit(request, owner, name, files, key, status="receiving", stage="validation", error=None):
    with request.app.state.session_factory.begin() as db:
        audit = TextbookUploadAttempt(id=uuid4().hex, owner_user_id=owner, textbook_name=name[:512],
            files=files[:20], upload_key=(key or "")[:128] or None, status=status, stage=stage, error_summary=error)
        db.add(audit)
        return audit.id


def _finish_audit(request, audit_id, status, *, textbook_id=None, error=None, stage=None):
    with request.app.state.session_factory.begin() as db:
        audit = db.get(TextbookUploadAttempt, audit_id)
        audit.status = status
        audit.stage = stage or ("queued" if status == "accepted" else "validation")
        audit.textbook_id = textbook_id
        audit.error_summary = str(error)[:1000] if error else None


@router.post("/api/learning/textbooks/upload-failures")
def report_upload_failure(body: UploadFailureReport, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    audit_id = _audit(request, context.user.id, body.textbook_name,
        [{"filename": _filename(file.filename), "size_bytes": file.size_bytes} for file in body.files], body.upload_key,
        status="client_reported_failure", stage="client_network", error="客户端报告上传连接失败；服务器是否收到材料尚未确认，请用户重试。")
    return {"id": audit_id}


@router.get("/api/textbook-uploads")
def admin_upload_attempts(request: Request, status: str | None = None, owner_user_id: str | None = None,
        page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200)):
    with request.app.state.session_factory() as db:
        statement = select(TextbookUploadAttempt)
        if status:
            statement = statement.where(TextbookUploadAttempt.status == status)
        if owner_user_id:
            statement = statement.where(TextbookUploadAttempt.owner_user_id == owner_user_id)
        total = db.scalar(select(func.count()).select_from(statement.subquery()))
        rows = list(db.scalars(statement.order_by(TextbookUploadAttempt.created_at.desc(), TextbookUploadAttempt.id).offset((page - 1) * page_size).limit(page_size)))
        items = []
        for row in rows:
            user = db.get(LearningUser, row.owner_user_id)
            items.append({"id": row.id, "owner_user_id": row.owner_user_id, "owner_email": user.email if user else None,
                "textbook_id": row.textbook_id, "textbook_name": row.textbook_name, "files": row.files,
                "status": row.status, "stage": row.stage, "error_summary": row.error_summary,
                "upload_key": row.upload_key, "created_at": row.created_at.isoformat()})
        return {"items": items, "total": total, "page": page, "page_size": page_size}


def owned(db, textbook_id, user_id):
    book = db.get(Textbook, textbook_id)
    if book is None or not can_access(book, user_id):
        raise HTTPException(404, "教材不存在")
    return book


def item(request, db, book, user_id=None, admin=False):
    return textbook_item(db, book, user_id, configured=bool(request.app.state.secret_store.get_dify_key()),
        connection_configured=bool(request.app.state.secret_store.get_connection_dify_key()), admin=admin)


@router.get("/api/learning/textbooks")
def learning_textbooks(request: Request, context: AuthContext = Depends(require_active_verified_user)):
    with request.app.state.session_factory.begin() as db:
        sync_legacy_textbooks(db)
        books = list(db.scalars(select(Textbook).where(or_(Textbook.owner_user_id.is_(None), Textbook.owner_user_id == context.user.id)).order_by(Textbook.created_at, Textbook.id)))
        selected = db.get(UserTextbookSelection, context.user.id)
        items = [item(request, db, book, context.user.id) for book in books if can_access(book, context.user.id)]
        ready = [book["id"] for book in items if book["status"] == "ready"]
        selected_id = selected.textbook_id if selected and selected.textbook_id in ready else next(iter(ready), None)
        if selected_id and selected is None:
            db.add(UserTextbookSelection(user_id=context.user.id, textbook_id=selected_id))
        elif selected_id and selected.textbook_id != selected_id:
            selected.textbook_id = selected_id
        return {"items": items, "selected_id": selected_id}


@router.post("/api/learning/textbooks/selection")
def select_textbook(body: Selection, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    with request.app.state.session_factory.begin() as db:
        book = owned(db, body.textbook_id, context.user.id)
        if item(request, db, book, context.user.id)["status"] != "ready":
            raise HTTPException(409, "教材尚未处理完成，暂不能开始学习")
        selected = db.get(UserTextbookSelection, context.user.id)
        if selected:
            selected.textbook_id = body.textbook_id
        else:
            db.add(UserTextbookSelection(user_id=context.user.id, textbook_id=body.textbook_id))
        return {"selected_id": body.textbook_id}


@router.put("/api/learning/textbooks/{textbook_id}/plan")
def set_plan(textbook_id: str, body: Plan, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    with request.app.state.session_factory.begin() as db:
        book = owned(db, textbook_id, context.user.id)
        plan = db.get(UserTextbookPlan, (context.user.id, textbook_id))
        if plan:
            plan.daily_goal = body.daily_goal
        else:
            db.add(UserTextbookPlan(user_id=context.user.id, textbook_id=textbook_id, daily_goal=body.daily_goal))
        db.flush()
        selected = db.get(UserTextbookSelection, context.user.id)
        return {"item": item(request, db, book, context.user.id), "selected_id": selected.textbook_id if selected else None}


def prepare_upload(filename, data):
    suffix = Path(filename).suffix.lower()
    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
        from PIL import Image
        with Image.open(io.BytesIO(data)) as image:
            if image.width * image.height > 50_000_000:
                raise ValueError("图片尺寸过大")
            output = io.BytesIO()
            image.convert("RGB").save(output, format="PDF")
        return Path(filename).stem + ".pdf", output.getvalue(), "application/pdf", "ordinary_pdf"
    if suffix == ".pdf":
        from pypdf import PdfReader
        try:
            if not PdfReader(io.BytesIO(data)).pages:
                raise ValueError("PDF 没有页面")
        except Exception as exc:
            raise ValueError("PDF 无法读取，请检查文件是否损坏或加密") from exc
        return filename, data, "application/pdf", "ordinary_pdf"
    if suffix == ".xmind":
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(info.file_size for info in archive.infolist()) > 100 * 1024 * 1024:
                raise ValueError("XMind 解压后过大")
            if not any(name in archive.namelist() for name in ("content.json", "content.xml")):
                raise ValueError("XMind 文件中没有内容")
        return filename, data, "application/xmind", "xmind"
    if suffix == ".docx":
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if archive.getinfo("word/document.xml").file_size > 32 * 1024 * 1024:
                raise ValueError("Word 文档解压后过大")
        return filename, data, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "ordinary_pdf"
    raise ValueError("支持 PDF、图片、Word (.docx) 和 XMind；旧版 .doc 请另存为 .docx 或 PDF")


@router.post("/api/learning/textbooks")
async def upload_textbook(request: Request, name: str = Form(...), description: str = Form(""), color: str = Form("#687e87"), levels: str = Form("[]"), material_level: str | None = Form(None), material_levels: str | None = Form(None), files: list[UploadFile] = File(...), context: AuthContext = Depends(require_active_verified_user)):
    if material_level is None and 'material_level' in await request.form():
        material_level = ''
    audit_id = _audit(request, context.user.id, name,
        [{"filename": _filename(upload.filename), "size_bytes": upload.size or 0} for upload in files], request.headers.get("Idempotency-Key"))
    try:
        name = name.strip()
        if not name or len(name) > 512:
            raise ValueError("教材名称须为 1–512 个字符")
        metadata = Metadata(description=description, color=color, levels=json.loads(levels))
        file_levels=upload_levels(material_levels,material_level,len(files))
        key = request.headers.get("Idempotency-Key")
        if key and len(key) > 128:
            raise ValueError("上传标识过长")
        with request.app.state.session_factory() as db:
            existing = db.scalar(select(Textbook).where(Textbook.owner_user_id == context.user.id, Textbook.upload_key == key)) if key else None
            if existing:
                selected = db.get(UserTextbookSelection, context.user.id)
                _finish_audit(request, audit_id, "accepted", textbook_id=existing.id)
                return {"item": item(request, db, existing, context.user.id), "selected_id": selected.textbook_id if selected else None}
        if not 1 <= len(files) <= 20:
            raise ValueError("每次上传 1–20 份资料")
        prepared = []
        max_bytes = request.app.state.settings.max_upload_bytes
        total_bytes = 0
        for upload in files:
            data = await upload.read(max_bytes + 1)
            total_bytes += len(data)
            if not data or len(data) > max_bytes or total_bytes > max_bytes:
                raise ValueError("上传资料为空或超过大小限制")
            try:
                prepared.append(prepare_upload(upload.filename or "", data))
            except Exception as exc:
                raise ValueError(f"{upload.filename or '资料'}：{exc}") from exc
        with request.app.state.session_factory() as db:
            stored_sources = []
            for (filename, data, media, document_type),file_level in zip(prepared,file_levels):
                stored = SourceStore(db, request.app.state.settings.upload_root).save(io.BytesIO(data), filename, media, max_bytes)
                stored_sources.append((filename, stored.record.id, document_type,file_level))
            check_source_levels(stored_sources)
            book_id = uuid4().hex
            book = Textbook(id=book_id, title=name, scope_title="private:" + book_id, owner_user_id=context.user.id,
                description=metadata.description, color=metadata.color, levels=metadata.levels, upload_key=key)
            db.add(book); db.flush()
            created_jobs = []
            seen_sources = set()
            for filename, source_id, document_type,file_level in stored_sources:
                if (source_id, document_type) in seen_sources:
                    continue
                seen_sources.add((source_id, document_type))
                register_material(db, book, source_id, filename, file_level)
                job, reused = ProcessingService(db).create_job(source_id, ProcessingJobCreate(source_file_id=source_id,
                    document_title=filename, book_title=book.scope_title, textbook_id=book.id, coverage_levels=metadata.levels, document_type=document_type), commit=False)
                created_jobs.append(job.id)
            refresh_material_levels(db, book)
            selection = db.get(UserTextbookSelection, context.user.id)
            selected_id = selection.textbook_id if selection else None
            db.commit()
            _finish_audit(request, audit_id, "accepted", textbook_id=book.id)
            if request.app.state.secret_store.get_dify_key():
                for job_id in created_jobs:
                    request.app.state.job_runner.enqueue(job_id)
            return {"item": item(request, db, book, context.user.id), "selected_id": selected_id}
    except IntegrityError:
        key = request.headers.get("Idempotency-Key")
        with request.app.state.session_factory() as db:
            existing = db.scalar(select(Textbook).where(Textbook.owner_user_id == context.user.id, Textbook.upload_key == key)) if key else None
            if existing:
                selected = db.get(UserTextbookSelection, context.user.id)
                _finish_audit(request, audit_id, "accepted", textbook_id=existing.id)
                return {"item": item(request, db, existing, context.user.id), "selected_id": selected.textbook_id if selected else None}
        _finish_audit(request, audit_id, "failed", error="上传冲突，请重试")
        raise HTTPException(409, "上传冲突，请重试")
    except (ValueError, SourceStorageError, zipfile.BadZipFile, KeyError, OSError) as exc:
        _finish_audit(request, audit_id, "failed", error=exc)
        raise HTTPException(422, str(exc)) from exc
    except Exception:
        _finish_audit(request, audit_id, "failed", error="服务器处理上传时发生异常，请联系管理员。")
        raise


@router.post("/api/learning/textbooks/{textbook_id}/materials")
async def append_materials(textbook_id: str, request: Request, material_level: str | None = Form(None), material_levels: str | None = Form(None), files: list[UploadFile] = File(...), context: AuthContext = Depends(require_active_verified_user)):
    from ..models import ProcessingJob
    if material_level is None and 'material_level' in await request.form():
        material_level = ''
    with request.app.state.session_factory() as db:
        book = db.get(Textbook, textbook_id)
        if book is None or book.owner_user_id != context.user.id:
            raise HTTPException(404, "教材不存在")
        title = book.title
    key = request.headers.get("Idempotency-Key")
    audit_id = _audit(request, context.user.id, title,
        [{"filename": _filename(upload.filename), "size_bytes": upload.size or 0} for upload in files], key)
    try:
        file_levels=upload_levels(material_levels,material_level,len(files))
        if key and len(key) > 128:
            raise ValueError("上传标识过长")
        if not 1 <= len(files) <= 20:
            raise ValueError("每次上传 1–20 份资料")
        prepared, total_bytes = [], 0
        maximum = request.app.state.settings.max_upload_bytes
        for upload in files:
            data = await upload.read(maximum + 1)
            total_bytes += len(data)
            if not data or total_bytes > maximum:
                raise ValueError("上传资料为空或超过大小限制")
            try:
                prepared.append(prepare_upload(upload.filename or "", data))
            except Exception as exc:
                raise ValueError(f"{upload.filename or '资料'}：{exc}") from exc
        with request.app.state.session_factory() as db:
            book = db.get(Textbook, textbook_id)
            if book is None or book.owner_user_id != context.user.id:
                raise HTTPException(404, "教材不存在")
            created, duplicates, restored = [], 0, 0
            stored_sources = []
            for (filename, data, media, document_type),file_level in zip(prepared,file_levels):
                stored = SourceStore(db, request.app.state.settings.upload_root).save(io.BytesIO(data), filename, media, maximum)
                stored_sources.append((filename, stored.record.id, document_type,file_level))
            check_source_levels(stored_sources)
            # Deduplicate against every job, including queued/failed imports.
            # A failed source is resumed from its existing task, never reimported.
            # Stage all source files before adding jobs: SourceStore commits its
            # cache entries, but failed storage must not commit a partial append.
            for filename, source_id, document_type,file_level in stored_sources:
                previous_material = material_for_source(db, book.id, source_id)
                was_removed = previous_material is not None and previous_material.removed_at is not None
                register_material(db, book, source_id, filename, file_level)
                existing = db.scalar(select(ProcessingJob).where(ProcessingJob.textbook_id == book.id,
                    ProcessingJob.source_file_id == source_id, ProcessingJob.document_type == document_type))
                if existing is not None:
                    if was_removed:
                        restored += 1
                    else:
                        duplicates += 1
                    continue
                job, _ = ProcessingService(db).create_job(source_id, ProcessingJobCreate(
                    source_file_id=source_id, document_title=filename, book_title=book.scope_title,
                    textbook_id=book.id, document_type=document_type), commit=False)
                created.append(job.id)
            refresh_material_levels(db, book)
            selected = db.get(UserTextbookSelection, context.user.id)
            selected_id = selected.textbook_id if selected else None
            db.commit()
            _finish_audit(request, audit_id, "accepted", textbook_id=book.id, stage="append_queued")
            if request.app.state.secret_store.get_dify_key():
                for job_id in created:
                    request.app.state.job_runner.enqueue(job_id)
            message = f"已追加 {len(created)} 份材料，将自动生成学习内容。" if created else "这些材料已经添加过，无需重复上传。"
            if restored:
                message = (message if created else '') + f"已恢复 {restored} 份材料记录，原有学习记录保留。"
            if duplicates and created:
                message += f"已跳过 {duplicates} 份重复材料。"
            return {"item": item(request, db, book, context.user.id), "selected_id": selected_id,
                "added_files": len(created), "duplicate_files": duplicates, "restored_files": restored, "message": message}
    except HTTPException:
        _finish_audit(request, audit_id, "failed", textbook_id=textbook_id, error="教材不存在", stage="append_validation")
        raise
    except (ValueError, SourceStorageError, zipfile.BadZipFile, KeyError, OSError) as exc:
        _finish_audit(request, audit_id, "failed", textbook_id=textbook_id, error=exc, stage="append_validation")
        raise HTTPException(422, str(exc)) from exc
    except Exception:
        _finish_audit(request, audit_id, "failed", textbook_id=textbook_id, error="服务器处理追加材料时发生异常，请联系管理员。", stage="append_validation")
        raise


def editable_material(db, textbook_id, material_id, user_id, version):
    book = db.get(Textbook, textbook_id)
    material = db.get(TextbookMaterial, material_id)
    if not book or book.owner_user_id != user_id or not material or material.textbook_id != book.id or material.removed_at is not None:
        raise HTTPException(404, '材料不存在')
    # Claim the version before inspecting worker state, within the same write transaction.
    claimed = db.execute(update(TextbookMaterial).where(TextbookMaterial.id == material.id,
        TextbookMaterial.version == version, TextbookMaterial.removed_at.is_(None)).values(version=version + 1)).rowcount
    if not claimed:
        raise HTTPException(409, '材料已改变，请刷新后重试')
    db.refresh(material)
    if material_busy(db, material):
        raise HTTPException(409, '这份材料正在处理，请完成后再修改或移除')
    return book, material


@router.patch('/api/learning/textbooks/{textbook_id}/materials/{material_id}')
def change_material_grade(textbook_id: str, material_id: str, body: MaterialGrade, request: Request,
        context: AuthContext = Depends(require_active_verified_user)):
    with request.app.state.session_factory.begin() as db:
        book, material = editable_material(db, textbook_id, material_id, context.user.id, body.expected_version)
        material.level = body.level
        material.level_managed = True
        db.flush()
        refresh_material_levels(db, book)
        return {'item': item(request, db, book, context.user.id)}


@router.delete('/api/learning/textbooks/{textbook_id}/materials/{material_id}')
def remove_material(textbook_id: str, material_id: str, body: MaterialVersion, request: Request,
        context: AuthContext = Depends(require_active_verified_user)):
    with request.app.state.session_factory.begin() as db:
        book, material = editable_material(db, textbook_id, material_id, context.user.id, body.expected_version)
        material.removed_at = utc_now()
        retire_material_units(db, book, material)
        db.flush()
        refresh_material_levels(db, book)
        return {'item': item(request, db, book, context.user.id)}


@router.get("/api/textbooks")
def admin_textbooks(request: Request):
    with request.app.state.session_factory.begin() as db:
        sync_legacy_textbooks(db)
        return {"items": [item(request, db, book, admin=True) for book in db.scalars(select(Textbook).order_by(Textbook.created_at))]}


@router.get('/api/textbook-options')
def textbook_options(request: Request):
    with request.app.state.session_factory.begin() as db:
        sync_legacy_textbooks(db)
        users={u.id:u for u in db.scalars(select(LearningUser))}
        return {'items':[{'id':book.id,'title':book.title,'scope_title':book.scope_title,
            'custom':bool(book.owner_user_id),'owner_user_id':book.owner_user_id,
            'owner_email':users[book.owner_user_id].email if book.owner_user_id in users else None}
            for book in db.scalars(select(Textbook).order_by(Textbook.created_at,Textbook.id))]}


@router.delete('/api/textbooks/{textbook_id}/materials/{material_id}')
def admin_remove_material(textbook_id: str, material_id: str, body: MaterialVersion, request: Request):
    from ..deletion_service import DeletionService
    from ..textbook_materials import material_cards
    with request.app.state.session_factory.begin() as db:
        book=db.get(Textbook,textbook_id)
        if not book or not book.owner_user_id:
            raise HTTPException(404,'用户材料不存在')
        book,material=editable_material(db,textbook_id,material_id,book.owner_user_id,body.expected_version)
        cards=material_cards(db,book,material.source_file_id)
        backup=DeletionService(db,request.app.state.settings.backup_root)._backup('material-'+material.id,cards)
        material.removed_at=utc_now()
        retire_material_units(db,book,material);db.flush();refresh_material_levels(db,book)
        return {'item':item(request,db,book,admin=True),'backup_path':str(backup),'removed_cards':len(cards)}


@router.post("/api/textbooks")
def create_public(body: PublicCreate, request: Request):
    title = body.title.strip()
    if not title or title.startswith("private:"):
        raise HTTPException(422, "教材名称无效")
    with request.app.state.session_factory.begin() as db:
        sync_legacy_textbooks(db)
        if db.scalar(select(Textbook).where(Textbook.scope_title == title)):
            raise HTTPException(409, "同名公共教材已存在")
        book = Textbook(id=uuid4().hex, title=title, scope_title=title, listed=False, **body.model_dump(exclude={"title"}))
        db.add(book); db.flush()
        return {"item": item(request, db, book, admin=True)}


@router.patch("/api/textbooks/{textbook_id}")
def edit_textbook(textbook_id: str, body: Metadata, request: Request):
    with request.app.state.session_factory.begin() as db:
        book = db.get(Textbook, textbook_id)
        if book is None:
            raise HTTPException(404, "教材不存在")
        for key, value in body.model_dump(exclude_unset=True).items():
            setattr(book, key, value)
        db.flush()
        return {"item": item(request, db, book, admin=True)}


@router.post("/api/textbooks/{textbook_id}/retry")
def retry_textbook(textbook_id: str, request: Request):
    from ..textbook_workflow import retry_textbook as retry_workflow
    try:
        return retry_workflow(request.app, textbook_id)
    except KeyError as exc:
        raise HTTPException(404, "教材不存在") from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


class Listing(BaseModel):
    model_config=ConfigDict(extra='forbid')
    listed: StrictBool


@router.put('/api/textbooks/{textbook_id}/listing')
def set_listing(textbook_id: str, body: Listing, request: Request):
    with request.app.state.session_factory.begin() as db:
        book=db.get(Textbook,textbook_id)
        if book is None:raise HTTPException(404,'教材不存在')
        if book.owner_user_id is not None:raise HTTPException(409,'用户自建教材仅本人可见，无需公共上架')
        book.listed=body.listed
        db.flush()
        return {'item':item(request,db,book,admin=True)}
