"""Local user administration and validated filesystem development mail."""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from ..auth_service import AuthError, clean_email
from ..mail_service import _SUBJECTS


def no_store(response: Response):
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(prefix="/api/users", tags=["local-users"], dependencies=[Depends(no_store)])
mail_router = APIRouter(prefix="/api/dev-mail", tags=["development-mail"], dependencies=[Depends(no_store)])
Page = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=100)]
UserStatus = Literal["pending_verification", "active", "disabled", "pending_deletion"]


class AdminActionBody(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    reason: str | None = Field(default=None, max_length=200)


@router.get("")
def list_users(request: Request, q: Annotated[str | None, Query(max_length=254)] = None,
               status: UserStatus | None = None, page: Page = 1, page_size: PageSize = 50):
    return request.app.state.account_service.admin_list_users(q=q, status=status, page=page, page_size=page_size)


@router.get("/{user_id}")
def user_detail(user_id: str, request: Request):
    return request.app.state.account_service.admin_user_detail(user_id)


@router.post("/{user_id}/disable")
def disable_user(user_id: str, body: AdminActionBody, request: Request):
    # Reasons may contain pasted credentials. Validate but never persist or
    # reflect this free-form value in security audit evidence.
    return request.app.state.account_service.admin_disable_user(user_id)


@router.post("/{user_id}/restore")
def restore_user(user_id: str, body: AdminActionBody, request: Request):
    return request.app.state.account_service.admin_restore_user(user_id)


MAIL_FIELDS = ("id", "to", "template", "subject", "text", "created_at", "expires_at")
MAIL_LIST_FIELDS = ("id", "to", "template", "created_at", "expires_at")
MAIL_PATHS = {"verify_email": "verify-email", "reset_password": "reset-password", "change_email": "confirm-email-change"}
MESSAGE_ID = re.compile(r"mail_[a-f0-9]{32}")


def read_message(path: Path, origin: str):
    try:
        # IDs never choose directories, and symlinks may not expose other files.
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 16_384:
            return None
        stored = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(stored, dict) or any(not isinstance(stored.get(key), str) for key in MAIL_FIELDS):
            return None
        message = {key: stored[key] for key in MAIL_FIELDS}
        if message["id"] != path.stem or MESSAGE_ID.fullmatch(message["id"]) is None:
            return None
        template = message["template"]
        if template not in MAIL_PATHS or message["subject"] != _SUBJECTS[template]:
            return None
        clean_email(message["to"])
        for key in ("created_at", "expires_at"):
            if datetime.fromisoformat(message[key]).utcoffset() is None:
                return None
        configured = urlsplit(origin)
        if configured.scheme not in {"http", "https"} or not configured.netloc or configured.username or configured.password:
            return None
        prefix = f"確認リンク: {origin.rstrip('/')}/#/{MAIL_PATHS[template]}?token="
        if not message["text"].startswith(prefix):
            return None
        token = message["text"][len(prefix):]
        if re.fullmatch(r"[A-Za-z0-9_-]{43}", token) is None:
            return None
        return message
    except (OSError, UnicodeError, ValueError, AuthError):
        return None


@mail_router.get("")
def list_mail(request: Request, page: Page = 1, page_size: PageSize = 50):
    settings = request.app.state.settings
    root = request.app.state.auth_service.mail.outbox_root
    messages = [message for path in root.glob("mail_*.json")
                if (message := read_message(path, settings.public_origin)) is not None]
    messages.sort(key=lambda message: (datetime.fromisoformat(message["created_at"]), message["id"]), reverse=True)
    start = (page - 1) * page_size
    return {"items": [{key: message[key] for key in MAIL_LIST_FIELDS} for message in messages[start:start + page_size]],
            "page": page, "page_size": page_size, "total": len(messages)}


@mail_router.get("/{message_id}")
def mail_detail(message_id: str, request: Request):
    if MESSAGE_ID.fullmatch(message_id) is None:
        raise AuthError("message_not_found", 404)
    root = request.app.state.auth_service.mail.outbox_root
    message = read_message(root / f"{message_id}.json", request.app.state.settings.public_origin)
    if message is None:
        raise AuthError("message_not_found", 404)
    return message
