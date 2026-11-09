from __future__ import annotations

import httpx


class RetryableTtsError(RuntimeError):
    pass


class TtsResponseError(RuntimeError):
    pass


class AivisSpeechEngine:
    def __init__(self, base_url: str, *, timeout: float = 180, transport=None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.transport = transport

    def health(self) -> bool:
        try:
            with httpx.Client(base_url=self.base_url, timeout=5, transport=self.transport) as client:
                return client.get("/version").is_success
        except httpx.HTTPError:
            return False

    def voices(self) -> list[dict]:
        try:
            with httpx.Client(base_url=self.base_url, timeout=15, transport=self.transport) as client:
                speakers_response = client.get("/speakers")
                speakers_response.raise_for_status()
                models_response = client.get("/aivm_models")
                models_response.raise_for_status()
                model_by_speaker: dict[str, str] = {}
                for model_uuid, model in models_response.json().items():
                    for speaker in (model.get("manifest") or {}).get("speakers") or []:
                        model_by_speaker.setdefault(speaker.get("name", ""), model_uuid)
                voices = []
                for speaker in speakers_response.json():
                    speaker_name = speaker.get("name", "")
                    model_uuid = model_by_speaker.get(speaker_name, speaker.get("speaker_uuid", ""))
                    for style in speaker.get("styles") or []:
                        voices.append({
                            "style_id": int(style["id"]),
                            "voice_name": f"{speaker_name} / {style.get('name', '')}",
                            "model_uuid": model_uuid,
                        })
                return voices
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise TtsResponseError(f"无法读取 AivisSpeech 声音列表：{exc}") from exc

    def synthesize(self, text: str, style_id: int, speed: float, pitch: float) -> bytes:
        try:
            with httpx.Client(base_url=self.base_url, timeout=self.timeout, transport=self.transport) as client:
                query_response = client.post("/audio_query", params={"text": text, "speaker": style_id})
                query_response.raise_for_status()
                query = query_response.json()
                query["speedScale"] = speed
                query["pitchScale"] = pitch
                audio_response = client.post("/synthesis", params={"speaker": style_id}, json=query)
                audio_response.raise_for_status()
                return audio_response.content
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise RetryableTtsError("AivisSpeech 连接失败，请确认本地语音引擎已启动") from exc
        except (httpx.HTTPStatusError, ValueError) as exc:
            raise TtsResponseError(f"AivisSpeech 返回无效响应：{exc}") from exc
