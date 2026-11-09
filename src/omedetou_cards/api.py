import json
import os
import secrets
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from jsonschema import Draft202012Validator
from pydantic import BaseModel

from .candidate import check_candidate
from .finalize import finalize_document
from .chunking import prepare_chunks
from .logging_config import configure_logging, log_event
from .result_store import ResultStore
from .schema import load_schema


configure_logging()
app = FastAPI(title="Omedetou Grammar Workflow", version="1.0")


class CandidateRequest(BaseModel):
    raw_output: str
    expected_chunk_id: str


class FinalizeRequest(BaseModel):
    document: dict
    candidates: list[dict]


class ValidateRequest(BaseModel):
    document: dict


def _result_store() -> ResultStore:
    root = os.getenv("OMEDETOU_WORKFLOW_RESULT_ROOT", "output/workflow/results")
    ttl = int(os.getenv("OMEDETOU_WORKFLOW_RESULT_TTL_SECONDS", "86400"))
    return ResultStore(Path(root), ttl)


def _json_path(parts) -> str:
    result = ""
    for part in parts:
        result += f"[{part}]" if isinstance(part, int) else ("." if result else "") + str(part)
    return result or "$"


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/v1/workflow/prepare")
async def prepare(intermediate_file: UploadFile = File(...)) -> dict:
    maximum = int(os.getenv("OMEDETOU_WORKFLOW_MAX_UPLOAD_BYTES", "5242880"))
    raw = await intermediate_file.read(maximum + 1)
    if len(raw) > maximum:
        raise HTTPException(413, {"stage": "prepare", "errors": [{"path": "$", "message": "文件过大"}]})
    try:
        envelope = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise HTTPException(400, {"stage": "prepare", "errors": [{"path": "$", "message": "文件不是合法 UTF-8 JSON"}]}) from None
    run_id = f"run_{secrets.token_urlsafe(12)}"
    try:
        document, chunks = prepare_chunks(envelope, int(os.getenv("OMEDETOU_WORKFLOW_MAX_CHARS", "12000")))
    except (TypeError, ValueError) as exc:
        raise HTTPException(422, {"stage": "prepare", "errors": [{"path": "$", "message": str(exc)}]}) from None
    log_event("prepare", run_id, chunk_count=len(chunks))
    return {
        "run_id": run_id,
        "document": document,
        "chunks": [chunk.to_dict() for chunk in chunks],
        "stats": {"chunk_count": len(chunks)},
    }


@app.post("/v1/workflow/check-candidate")
def check_candidate_route(request: CandidateRequest) -> dict:
    candidate, errors = check_candidate(request.raw_output, request.expected_chunk_id)
    if errors:
        return {"valid": False, "errors": [error.to_dict() for error in errors]}
    return {"valid": True, "candidate": candidate, "errors": []}


@app.post("/v1/workflow/finalize")
def finalize_route(request: FinalizeRequest) -> dict:
    checked: list[dict] = []
    errors: list[dict] = []
    for index, candidate in enumerate(request.candidates):
        expected = candidate.get("chunk_id", "") if isinstance(candidate, dict) else ""
        valid, candidate_errors = check_candidate(json.dumps(candidate, ensure_ascii=False), expected)
        if candidate_errors:
            errors.extend({"path": f"candidates[{index}].{error.path}", "message": error.message} for error in candidate_errors)
        else:
            checked.append(valid)
    if errors:
        raise HTTPException(422, {"stage": "finalize", "errors": errors})
    final, stats = finalize_document(request.document, checked, datetime.now().astimezone().isoformat(timespec="seconds"))
    return {"document": final, "stats": stats, "review_items": stats["review_items"]}


@app.post("/v1/workflow/validate")
def validate_route(payload: ValidateRequest, request: Request) -> dict:
    version = payload.document.get("schema_version")
    errors = [
        {"path": _json_path(error.absolute_path), "message": error.message}
        for error in Draft202012Validator(
            load_schema(version),
            format_checker=Draft202012Validator.FORMAT_CHECKER,
        ).iter_errors(payload.document)
    ]
    errors.sort(key=lambda item: (item["path"], item["message"]))
    if errors:
        return {"valid": False, "errors": errors}
    store = _result_store()
    result_id = store.save(payload.document)
    review_items = [
        {"id": card["id"], "grammar": card["content"]["grammar"], "source_display": card["source"]["display"], "issues": card["review"]["issues"]}
        for card in payload.document["cards"] if card["review"]["status"] == "needs_review"
    ]
    configured = os.getenv("OMEDETOU_WORKFLOW_PUBLIC_BASE_URL")
    base = configured.rstrip("/") if configured else str(request.base_url).rstrip("/")
    return {
        "valid": True,
        "result_id": result_id,
        "download_url": f"{base}/v1/results/{result_id}",
        "stats": {"card_count": len(payload.document["cards"]), "review_count": len(review_items)},
        "review_items": review_items,
    }


@app.get("/v1/results/{result_id}")
def download_result(result_id: str):
    path = _result_store().load(result_id)
    if path is None:
        raise HTTPException(404, "结果不存在或已过期")
    return FileResponse(path, media_type="application/json", filename="grammar-cards.json", headers={"Cache-Control": "no-store"})
