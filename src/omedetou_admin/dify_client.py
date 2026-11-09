from pathlib import Path
from typing import Callable
import httpx
from .input_checks import InputCheckError, parse_input_check, readable_input


class DifyError(RuntimeError): pass


class DifyClient:
    def __init__(self, base_url: str, key_provider: Callable[[], str | None], client: httpx.Client | None = None):
        self.key_provider = key_provider
        self.client = client or httpx.Client(base_url=base_url.rstrip("/"), timeout=httpx.Timeout(180, connect=10))
    def _headers(self):
        key = self.key_provider()
        if not key: raise DifyError("尚未配置 Dify API 密钥")
        return {"Authorization": f"Bearer {key}"}
    def ping(self) -> bool:
        try:
            response = self.client.get("/parameters", headers=self._headers(), timeout=8)
            return response.status_code < 500 and response.status_code != 401
        except (httpx.HTTPError, DifyError): return False
    def run(self, intermediate_path: Path, user_id: str) -> str:
        return self.run_checked(intermediate_path,user_id)[0]
    def run_checked(self, intermediate_path: Path, user_id: str, *, input_review_approved=False):
        readable_input(Path(intermediate_path))
        headers = self._headers()
        try:
            with Path(intermediate_path).open("rb") as handle:
                upload = self.client.post("/files/upload", headers=headers, data={"user": user_id}, files={"file": ("intermediate.txt", handle, "text/plain")})
            if upload.status_code >= 400: raise DifyError("Dify 文件上传失败，请检查密钥和服务状态")
            upload_id = upload.json().get("id")
            if not upload_id: raise DifyError("Dify 文件上传成功但没有返回文件编号")
            response = self.client.post("/workflows/run", headers=headers, json={"inputs": {"intermediate_file": {"transfer_method": "local_file", "upload_file_id": upload_id, "type": "document"}, "input_review_approved": "yes" if input_review_approved else "no"}, "response_mode": "blocking", "user": user_id})
            if response.status_code >= 400: raise DifyError("Dify 工作流运行失败，请检查工作流配置和密钥")
            outputs = response.json().get("data", {}).get("outputs") or {}
            try:verdict = parse_input_check(outputs.get('input_check'))
            except InputCheckError:raise
            except ValueError as exc:raise DifyError(str(exc)) from exc
            candidate = outputs.get("candidate_json")
            if not isinstance(candidate, str) or not candidate.strip(): raise DifyError("Dify 工作流没有输出 candidate_json")
            return candidate, verdict
        except InputCheckError: raise
        except DifyError: raise
        except (httpx.TimeoutException, httpx.NetworkError) as exc: raise DifyError("无法连接 Dify 服务，请确认本地 Dify 已启动") from exc
        except (ValueError, KeyError, httpx.HTTPError) as exc: raise DifyError("Dify 返回了无法识别的结果") from exc
