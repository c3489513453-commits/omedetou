from __future__ import annotations

import json

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from jsonschema import ValidationError

from ..card_service import CardService


router = APIRouter(prefix="/api/imports", tags=["imports"])


@router.post("/json")
async def import_json(
    request: Request,
    file: UploadFile = File(...),
    allow_candidate: bool = Form(False),
):
    if not file.filename or not file.filename.lower().endswith(".json"):
        raise HTTPException(status_code=415, detail="只支持 JSON 文件")
    raw = await file.read(request.app.state.settings.max_upload_bytes + 1)
    if len(raw) > request.app.state.settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="文件超过大小限制")
    try:
        document = json.loads(raw.decode("utf-8"))
        with request.app.state.session_factory() as session:
            return CardService(session).import_document(
                document, filename=file.filename, allow_candidate=allow_candidate
            )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="JSON 文件无法解析") from exc
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.message) from exc
