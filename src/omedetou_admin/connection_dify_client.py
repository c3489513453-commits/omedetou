from __future__ import annotations

import json
from typing import Callable

import httpx

from .dify_client import DifyError


class ConnectionDifyClient:
    def __init__(self, base_url: str, key_provider: Callable[[], str | None], client: httpx.Client | None = None):
        self.key_provider = key_provider
        self.client = client or httpx.Client(base_url=base_url.rstrip("/"), timeout=httpx.Timeout(180, connect=10))

    def ping(self) -> bool:
        key = self.key_provider()
        if not key:
            return False
        try:
            response = self.client.get("/parameters", headers={"Authorization": f"Bearer {key}"}, timeout=8)
            return response.status_code < 500 and response.status_code != 401
        except httpx.HTTPError:
            return False

    def run(self, payload: dict, user_id: str) -> str:
        key = self.key_provider()
        if not key:
            raise DifyError("尚未配置接续练习 Dify API 密钥")
        try:
            inputs = {
                name: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value
                for name, value in payload.items()
            }
            response = self.client.post(
                "/workflows/run",
                headers={"Authorization": f"Bearer {key}"},
                json={"inputs": inputs, "response_mode": "blocking", "user": user_id},
            )
            if response.status_code >= 400:
                try:
                    detail = response.json().get("message")
                except ValueError:
                    detail = None
                if isinstance(detail, str) and detail.strip():
                    detail = detail.replace(key, "***")[:300]
                    raise DifyError(f"接续练习 Dify 工作流运行失败：{detail}")
                raise DifyError("接续练习 Dify 工作流运行失败，请检查工作流配置和密钥")
            candidate = response.json().get("data", {}).get("outputs", {}).get("candidate_json")
            if not isinstance(candidate, str) or not candidate.strip():
                raise DifyError("接续练习 Dify 工作流没有输出 candidate_json")
            return candidate
        except DifyError:
            raise
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            raise DifyError("无法连接接续练习 Dify 工作流") from exc
        except (ValueError, KeyError, httpx.HTTPError) as exc:
            raise DifyError("接续练习 Dify 返回了无法识别的结果") from exc
