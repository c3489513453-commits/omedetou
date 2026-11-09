import json

import httpx
import pytest

from omedetou_admin.connection_dify_client import ConnectionDifyClient
from omedetou_admin.dify_client import DifyError
from omedetou_admin.secret_store import SecretStore


class FakeProtector:
    def protect(self, value: bytes) -> bytes: return value[::-1]
    def unprotect(self, value: bytes) -> bytes: return value[::-1]


def test_connection_secret_is_independent(monkeypatch, tmp_path):
    store = SecretStore(tmp_path / "secrets.json", FakeProtector())
    store.put_dify_key("app-card")
    store.put_connection_dify_key("app-connection")
    assert store.get_dify_key() == "app-card"
    assert store.get_connection_dify_key() == "app-connection"
    monkeypatch.setenv("OMEDETOU_CONNECTION_DIFY_API_KEY", "app-env")
    assert store.get_connection_dify_key() == "app-env"


def test_connection_client_posts_explicit_json_and_returns_candidate():
    seen = {}
    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"data":{"outputs":{"candidate_json":"{\"schema_version\":\"1.0\"}"}}})
    client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://dify.test/v1")
    result = ConnectionDifyClient("http://dify.test/v1", lambda: "app-secret", client).run({"card_id":"card_1"}, "admin")
    assert seen["inputs"]["card_id"] == "card_1"
    assert seen["response_mode"] == "blocking"
    assert result.startswith("{")


def test_connection_client_serializes_structured_inputs_for_dify_paragraph_fields():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"data":{"outputs":{"candidate_json":"{}"}}})

    client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://dify.test/v1")
    payload = {
        "grammar": "〜甲斐があって",
        "grammar_highlights": [{"start": 0, "end": 7}],
        "morphology": [{"surface": "努力", "pos": "名詞"}],
    }
    ConnectionDifyClient("http://dify.test/v1", lambda: "app-secret", client).run(payload, "admin")

    assert seen["inputs"]["grammar"] == "〜甲斐があって"
    assert json.loads(seen["inputs"]["grammar_highlights"]) == payload["grammar_highlights"]
    assert json.loads(seen["inputs"]["morphology"]) == payload["morphology"]


def test_connection_client_surfaces_safe_dify_validation_message():
    def handler(_request):
        return httpx.Response(400, json={"code": "invalid_param", "message": "grammar_highlights must be a string"})

    client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://dify.test/v1")
    with pytest.raises(DifyError) as caught:
        ConnectionDifyClient("http://dify.test/v1", lambda: "app-secret", client).run({}, "admin")

    assert "grammar_highlights must be a string" in str(caught.value)
    assert "app-secret" not in str(caught.value)


@pytest.mark.parametrize("exception", [httpx.ReadTimeout("late"), httpx.ConnectError("offline")])
def test_connection_client_redacts_network_failures(exception):
    def handler(_request): raise exception
    client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://dify.test/v1")
    with pytest.raises(DifyError) as caught:
        ConnectionDifyClient("http://dify.test/v1", lambda: "app-secret", client).run({}, "admin")
    assert "app-secret" not in str(caught.value)
