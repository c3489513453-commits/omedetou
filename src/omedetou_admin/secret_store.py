from __future__ import annotations
import base64, ctypes, json, os
from ctypes import wintypes
from pathlib import Path
from typing import Protocol


class Protector(Protocol):
    def protect(self, value: bytes) -> bytes: ...
    def unprotect(self, value: bytes) -> bytes: ...


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]


class WindowsDpapiProtector:
    def _run(self, name: str, value: bytes) -> bytes:
        if os.name != "nt": raise RuntimeError("本地密钥加密仅支持 Windows；云端请使用环境变量")
        buffer = ctypes.create_string_buffer(value)
        incoming = _Blob(len(value), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))
        outgoing = _Blob()
        if not getattr(ctypes.windll.crypt32, name)(ctypes.byref(incoming), None, None, None, None, 0, ctypes.byref(outgoing)):
            raise ctypes.WinError()
        try: return ctypes.string_at(outgoing.pbData, outgoing.cbData)
        finally: ctypes.windll.kernel32.LocalFree(outgoing.pbData)
    def protect(self, value: bytes) -> bytes: return self._run("CryptProtectData", value)
    def unprotect(self, value: bytes) -> bytes: return self._run("CryptUnprotectData", value)


class SecretStore:
    def __init__(self, path: Path, protector: Protector | None = None):
        self.path, self.protector = Path(path), protector or WindowsDpapiProtector()
    def _get(self, field: str, environment: str) -> str | None:
        override = os.getenv(environment)
        if override: return override
        if not self.path.exists(): return None
        try:
            encrypted = base64.b64decode(json.loads(self.path.read_text(encoding="utf-8"))[field])
            return self.protector.unprotect(encrypted).decode("utf-8")
        except (OSError, ValueError, KeyError, json.JSONDecodeError, UnicodeDecodeError):
            return None
    def _put(self, field: str, value: str) -> None:
        value = value.strip()
        if not value: raise ValueError("Dify API 密钥不能为空")
        encrypted = self.protector.protect(value.encode("utf-8"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            stored = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        except (OSError, ValueError, json.JSONDecodeError):
            stored = {}
        stored[field] = base64.b64encode(encrypted).decode("ascii")
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(stored), encoding="utf-8")
        temporary.replace(self.path)
    def get_dify_key(self) -> str | None:
        return self._get("dify_api_key", "OMEDETOU_DIFY_API_KEY")
    def put_dify_key(self, value: str) -> None:
        self._put("dify_api_key", value)
    def get_connection_dify_key(self) -> str | None:
        return self._get("connection_dify_api_key", "OMEDETOU_CONNECTION_DIFY_API_KEY")
    def put_connection_dify_key(self, value: str) -> None:
        self._put("connection_dify_api_key", value)
