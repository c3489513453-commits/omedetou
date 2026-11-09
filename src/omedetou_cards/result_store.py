import json
import os
import re
import secrets
import time
from pathlib import Path


VALID_ID = re.compile(r"^[A-Za-z0-9_-]{20,}$")


class ResultStore:
    def __init__(self, root: Path, ttl_seconds: int):
        self.root = root.resolve()
        self.ttl_seconds = ttl_seconds
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, document: dict) -> str:
        result_id = secrets.token_urlsafe(24)
        target = self.root / f"{result_id}.json"
        temporary = self.root / f".{result_id}.tmp"
        temporary.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, target)
        return result_id

    def load(self, result_id: str) -> Path | None:
        if not VALID_ID.fullmatch(result_id):
            return None
        path = (self.root / f"{result_id}.json").resolve()
        if path.parent != self.root or not path.is_file():
            return None
        if time.time() - path.stat().st_mtime > self.ttl_seconds:
            path.unlink(missing_ok=True)
            return None
        return path

    def purge_expired(self, now: float | None = None) -> int:
        current = time.time() if now is None else now
        removed = 0
        for path in self.root.glob("*.json"):
            if current - path.stat().st_mtime > self.ttl_seconds:
                path.unlink()
                removed += 1
        return removed
