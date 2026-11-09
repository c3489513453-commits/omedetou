"""Local development mail: explicit fields, atomic files, no real delivery."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4

from omedetou_admin.config import Settings


@dataclass(frozen=True)
class MailMessage:
    to: str
    template: Literal["verify_email", "reset_password", "change_email"]
    link: str
    expires_at: datetime


_SUBJECTS = {
    "verify_email": "メールアドレスの確認",
    "reset_password": "パスワードの再設定",
    "change_email": "新しいメールアドレスの確認",
}


class MailService:
    def __init__(self, settings: Settings) -> None:
        if settings.mail_backend != "filesystem":
            raise ValueError("Unsupported mail backend")
        outbox_root = Path(settings.mail_outbox_root).resolve()
        runtime_root = settings.project_root.resolve() / "data" / "admin"
        if not outbox_root.is_relative_to(runtime_root):
            raise ValueError("mail_outbox_root must resolve within project_root/data/admin")
        self.outbox_root = outbox_root

    def send(self, message: MailMessage) -> None:
        if message.template not in _SUBJECTS:
            raise ValueError("Unsupported mail template")
        if message.expires_at.utcoffset() is None:
            raise ValueError("Mail expiry must include a timezone")
        identifier = f"mail_{uuid4().hex}"
        payload = {
            "id": identifier,
            "to": message.to,
            "template": message.template,
            "subject": _SUBJECTS[message.template],
            "text": f"確認リンク: {message.link}",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": message.expires_at.isoformat(),
        }
        self.outbox_root.mkdir(parents=True, exist_ok=True)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.outbox_root,
                                             prefix=".mail-", suffix=".tmp", delete=False) as output:
                temporary_path = Path(output.name)
                json.dump(payload, output, ensure_ascii=False)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary_path, self.outbox_root / f"{identifier}.json")
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
