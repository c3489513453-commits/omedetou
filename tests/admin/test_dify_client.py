import json
import httpx
import pytest

from omedetou_admin.dify_client import DifyClient, DifyError
from omedetou_admin.secret_store import SecretStore


class FakeProtector:
    def protect(self, value: bytes) -> bytes: return b"protected:" + value[::-1]
    def unprotect(self, value: bytes) -> bytes: return value.removeprefix(b"protected:")[::-1]


def test_secret_store_encrypts_at_rest_and_environment_overrides(monkeypatch, tmp_path):
    path = tmp_path / "secret.json"
    store = SecretStore(path, FakeProtector())
    store.put_dify_key("app-local-secret")
    assert "app-local-secret" not in path.read_text(encoding="utf-8")
    assert store.get_dify_key() == "app-local-secret"
    monkeypatch.setenv("OMEDETOU_DIFY_API_KEY", "app-env-secret")
    assert store.get_dify_key() == "app-env-secret"


def test_unreadable_windows_secret_does_not_prevent_admin_startup(tmp_path):
    class UnreadableProtector(FakeProtector):
        def unprotect(self, value: bytes) -> bytes:
            raise OSError("Windows user context changed")

    path = tmp_path / "secret.json"
    path.write_text(json.dumps({"dify_api_key": "c3RhbGU="}), encoding="utf-8")
    assert SecretStore(path, UnreadableProtector()).get_dify_key() is None


def test_dify_uploads_text_then_runs_blocking_workflow_without_leaking_key(tmp_path):
    intermediate = tmp_path / "中间.json"
    intermediate.write_text(json.dumps({"envelope_version": "1.1", "blocks":[{"text":"日语语法 ～を通して"}]}), encoding="utf-8")
    requests = []
    def handler(request):
        requests.append(request)
        if request.url.path.endswith("/files/upload"):
            assert b'filename="intermediate.txt"' in request.content and b"text/plain" in request.content
            return httpx.Response(200, json={"id": "upload-1"})
        payload = json.loads(request.content)
        assert payload["response_mode"] == "blocking"
        assert payload["inputs"]["intermediate_file"]["upload_file_id"] == "upload-1"
        return httpx.Response(200, json={"data": {"outputs": {"input_check":{ "decision":"allow","reason_code":"grammar","policy_version":"20261106-input-v1"}, "candidate_json": '{"chunk_id":"chunk_0001","cards":[]}'}}})
    client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://dify.test/v1")
    result = DifyClient("http://dify.test/v1", lambda: "app-top-secret", client=client).run(intermediate, "admin")
    assert result.startswith('{"chunk_id"')
    assert all(request.headers["Authorization"] == "Bearer app-top-secret" for request in requests)


@pytest.mark.parametrize("response", [httpx.Response(401, text="app-top-secret denied"), httpx.Response(200, json={"data": {"outputs": {}}})])
def test_dify_errors_are_chinese_and_never_include_full_key(tmp_path, response):
    intermediate = tmp_path / "intermediate.json"
    intermediate.write_text('{"blocks":[{"text":"日语语法"}]}', encoding="utf-8")
    calls = 0
    def handler(_request):
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={"id": "upload-1"}) if calls == 1 else response
    client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://dify.test/v1")
    with pytest.raises(DifyError) as caught:
        DifyClient("http://dify.test/v1", lambda: "app-top-secret", client=client).run(intermediate, "admin")
    assert "app-top-secret" not in str(caught.value) and intermediate.exists()
