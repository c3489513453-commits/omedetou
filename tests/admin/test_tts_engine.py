from __future__ import annotations

import json

import httpx
import pytest

from omedetou_admin.tts_engine import AivisSpeechEngine, RetryableTtsError


def test_aivis_engine_sends_selected_style_language_text_and_preset() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path == "/audio_query":
            return httpx.Response(200, json={"speedScale": 1, "pitchScale": 0, "kana": ""})
        return httpx.Response(200, content=b"RIFFfake-wave")

    engine = AivisSpeechEngine("http://tts.test", transport=httpx.MockTransport(handler))

    result = engine.synthesize("ようが、ようと", 1937616896, 0.9, 0.0)

    assert result == b"RIFFfake-wave"
    assert dict(requests[0].url.params) == {"text": "ようが、ようと", "speaker": "1937616896"}
    body = json.loads(requests[1].content)
    assert body["speedScale"] == 0.9
    assert body["pitchScale"] == 0.0
    assert dict(requests[1].url.params) == {"speaker": "1937616896"}


def test_aivis_connection_failure_is_retryable() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline")

    engine = AivisSpeechEngine("http://tts.test", transport=httpx.MockTransport(handler))

    with pytest.raises(RetryableTtsError, match="AivisSpeech"):
        engine.synthesize("テスト", 1, 1.0, 0.0)


def test_aivis_voice_list_joins_style_ids_to_model_uuids() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/speakers":
            return httpx.Response(200, json=[{
                "name": "にせ", "speaker_uuid": "speaker-nise",
                "styles": [{"name": "ノーマル", "id": 1937616896}],
            }])
        return httpx.Response(200, json={
            "6d11c6c2-f4a4-4435-887e-23dd60f8b8dd": {
                "manifest": {"speakers": [{"name": "にせ"}]},
            },
        })

    engine = AivisSpeechEngine("http://tts.test", transport=httpx.MockTransport(handler))

    assert engine.voices() == [{
        "style_id": 1937616896,
        "voice_name": "にせ / ノーマル",
        "model_uuid": "6d11c6c2-f4a4-4435-887e-23dd60f8b8dd",
    }]
