from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Settings:
    project_root: Path
    database_url: str
    upload_root: Path
    generated_root: Path
    backup_root: Path
    mineru_root: Path
    audio_root: Path
    puzzle_root: Path
    tts_engine_url: str = "http://127.0.0.1:10101"
    ffmpeg_path: Path = Path("ffmpeg")
    host: str = "127.0.0.1"
    port: int = 8765
    max_upload_bytes: int = 100 * 1024 * 1024
    max_puzzle_upload_bytes: int = 20 * 1024 * 1024
    max_puzzle_pixels: int = 25_000_000
    upload_chunk_bytes: int = 1024 * 1024
    dify_base_url: str = "http://localhost/v1"
    dify_api_key: str | None = None
    connection_dify_base_url: str = "http://localhost/v1"
    connection_dify_api_key: str | None = None
    public_origin: str = "http://127.0.0.1:4173"
    additional_public_origins: tuple[str, ...] = ()
    mail_backend: str = "filesystem"
    mail_outbox_root: Path | None = None

    def __post_init__(self) -> None:
        origins = []
        for item in self.additional_public_origins:
            origin = item.strip().rstrip('/')
            parsed = urlsplit(origin)
            if (parsed.scheme not in {'http', 'https'} or not parsed.hostname
                    or parsed.username is not None or parsed.password is not None
                    or parsed.path or parsed.query or parsed.fragment or '*' in origin
                    or any(character.isspace() for character in origin)):
                raise ValueError('Additional public origins must be exact HTTP(S) origins')
            parsed.port  # Validate the optional port as well.
            origins.append(origin)
        object.__setattr__(self, 'additional_public_origins', tuple(dict.fromkeys(origins)))
        if self.mail_outbox_root is None:
            object.__setattr__(self, "mail_outbox_root", self.project_root / "data" / "admin" / "mail-outbox")

    @classmethod
    def from_env(cls, project_root: Path | None = None) -> "Settings":
        root = (project_root or Path(__file__).resolve().parents[2]).resolve()
        database_path = root / "data" / "admin" / "admin.sqlite3"
        default_mineru_root = root.parent.parent if root.parent.name == ".worktrees" else root
        return cls(
            project_root=root,
            database_url=os.getenv("OMEDETOU_ADMIN_DATABASE_URL", f"sqlite:///{database_path.as_posix()}"),
            upload_root=Path(os.getenv("OMEDETOU_ADMIN_UPLOAD_ROOT", root / "data" / "admin" / "uploads")),
            generated_root=Path(os.getenv("OMEDETOU_ADMIN_GENERATED_ROOT", root / "output" / "admin" / "generated")),
            backup_root=Path(os.getenv("OMEDETOU_ADMIN_BACKUP_ROOT", root / "output" / "admin" / "backups")),
            mineru_root=Path(os.getenv("OMEDETOU_MINERU_ROOT", default_mineru_root)),
            audio_root=Path(os.getenv("OMEDETOU_AUDIO_ROOT", root / "data" / "audio")),
            puzzle_root=Path(os.getenv("OMEDETOU_PUZZLE_ROOT", root / "data" / "puzzles")),
            tts_engine_url=os.getenv("OMEDETOU_TTS_ENGINE_URL", "http://127.0.0.1:10101"),
            ffmpeg_path=Path(os.getenv("OMEDETOU_FFMPEG_PATH", "ffmpeg")),
            host=os.getenv("OMEDETOU_ADMIN_HOST", "127.0.0.1"),
            port=int(os.getenv("OMEDETOU_ADMIN_PORT", "8765")),
            max_upload_bytes=int(os.getenv("OMEDETOU_ADMIN_MAX_UPLOAD_BYTES", str(100 * 1024 * 1024))),
            max_puzzle_upload_bytes=int(os.getenv("OMEDETOU_PUZZLE_MAX_UPLOAD_BYTES", str(20 * 1024 * 1024))),
            max_puzzle_pixels=int(os.getenv("OMEDETOU_PUZZLE_MAX_PIXELS", str(25_000_000))),
            upload_chunk_bytes=int(os.getenv("OMEDETOU_ADMIN_UPLOAD_CHUNK_BYTES", str(1024 * 1024))),
            dify_base_url=os.getenv("OMEDETOU_DIFY_BASE_URL", "http://localhost/v1"),
            dify_api_key=os.getenv("OMEDETOU_DIFY_API_KEY"),
            connection_dify_base_url=os.getenv("OMEDETOU_CONNECTION_DIFY_BASE_URL", os.getenv("OMEDETOU_DIFY_BASE_URL", "http://localhost/v1")),
            connection_dify_api_key=os.getenv("OMEDETOU_CONNECTION_DIFY_API_KEY"),
            public_origin=os.getenv("OMEDETOU_PUBLIC_ORIGIN", "http://127.0.0.1:4173"),
            additional_public_origins=tuple(value for value in os.getenv('OMEDETOU_ADDITIONAL_PUBLIC_ORIGINS', '').split(',') if value.strip()),
            mail_backend=os.getenv("OMEDETOU_MAIL_BACKEND", "filesystem"),
            mail_outbox_root=Path(os.getenv("OMEDETOU_MAIL_OUTBOX_ROOT", root / "data" / "admin" / "mail-outbox")),
        )
