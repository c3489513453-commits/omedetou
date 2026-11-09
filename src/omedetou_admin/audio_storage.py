from __future__ import annotations

import hashlib
import os
import subprocess
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path


class NonRetryableAudioError(RuntimeError):
    pass


@dataclass(frozen=True)
class StoredAudio:
    wav_relative_path: str
    mp3_relative_path: str
    duration_ms: int
    size_bytes: int
    sha256: str


def ffmpeg_transcoder(executable: Path, source: Path, target: Path) -> None:
    try:
        subprocess.run(
            [str(executable), "-y", "-loglevel", "error", "-i", str(source), "-codec:a", "libmp3lame", "-q:a", "3", str(target)],
            check=True,
            capture_output=True,
            timeout=180,
        )
    except (FileNotFoundError, subprocess.SubprocessError) as exc:
        raise NonRetryableAudioError("ffmpeg 转码失败，请检查本地 ffmpeg 配置") from exc


class AudioStorage:
    def __init__(self, root: Path, transcoder):
        self.root = root.resolve()
        self.transcoder = transcoder

    def _resolve(self, relative: str) -> Path:
        candidate = (self.root / relative).resolve()
        try:
            candidate.relative_to(self.root)
        except ValueError as exc:
            raise ValueError("audio path must remain relative to the managed root") from exc
        return candidate

    def resolve_public(self, relative: str) -> Path:
        if Path(relative).is_absolute():
            raise ValueError("audio path must remain relative to the managed root")
        return self._resolve(relative)

    def delete_files(self, *relative_paths: str | None) -> None:
        for relative in relative_paths:
            if relative:
                self._resolve(relative).unlink(missing_ok=True)

    def store(self, asset_id: int, fingerprint: str, wav_bytes: bytes) -> StoredAudio:
        try:
            import io
            with wave.open(io.BytesIO(wav_bytes), "rb") as source:
                frames = source.getnframes()
                rate = source.getframerate()
                if source.getnchannels() < 1 or source.getsampwidth() < 1 or frames < 1 or rate < 1:
                    raise wave.Error("empty")
                duration_ms = round(frames * 1000 / rate)
        except (wave.Error, EOFError) as exc:
            raise NonRetryableAudioError("AivisSpeech 返回的 WAV 音频无效") from exc

        prefix = fingerprint[:2]
        stem = f"{fingerprint}-{asset_id}"
        wav_relative = f"source/{prefix}/{stem}.wav"
        mp3_relative = f"public/{prefix}/{stem}.mp3"
        wav_path = self._resolve(wav_relative)
        mp3_path = self._resolve(mp3_relative)
        wav_path.parent.mkdir(parents=True, exist_ok=True)
        mp3_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=wav_path.parent, delete=False, suffix=".wav") as temporary:
            temporary.write(wav_bytes)
            temporary_wav = Path(temporary.name)
        temporary_mp3 = mp3_path.with_suffix(".tmp.mp3")
        try:
            self.transcoder(temporary_wav, temporary_mp3)
            if not temporary_mp3.exists() or temporary_mp3.stat().st_size == 0:
                raise NonRetryableAudioError("ffmpeg 未生成有效 MP3 文件")
            os.replace(temporary_wav, wav_path)
            os.replace(temporary_mp3, mp3_path)
        except Exception:
            temporary_wav.unlink(missing_ok=True)
            temporary_mp3.unlink(missing_ok=True)
            raise
        mp3_bytes = mp3_path.read_bytes()
        return StoredAudio(wav_relative, mp3_relative, duration_ms, len(mp3_bytes), hashlib.sha256(mp3_bytes).hexdigest())
