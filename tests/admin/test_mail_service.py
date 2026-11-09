import json
import re
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest

from omedetou_admin.config import Settings
from omedetou_admin.mail_service import MailMessage, MailService


def message() -> MailMessage:
    return MailMessage(to="Taro@example.com", template="verify_email",
                       link="http://127.0.0.1:8766/#/verify-email?token=opaque-test-token",
                       expires_at=datetime(2030, 1, 2, tzinfo=timezone.utc))


def test_default_settings_keep_outbox_in_runtime_data(tmp_path: Path) -> None:
    settings = Settings.from_env(tmp_path)
    assert settings.mail_outbox_root == tmp_path / "data/admin/mail-outbox"
    assert settings.public_origin == "http://127.0.0.1:4173"
    assert settings.mail_backend == "filesystem"
    legacy = Settings(tmp_path, "sqlite://", tmp_path, tmp_path, tmp_path, tmp_path, tmp_path, tmp_path)
    assert legacy.mail_outbox_root == tmp_path / "data/admin/mail-outbox"


def test_mail_environment_overrides(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OMEDETOU_PUBLIC_ORIGIN", "https://example.com")
    monkeypatch.setenv("OMEDETOU_MAIL_BACKEND", "filesystem")
    monkeypatch.setenv("OMEDETOU_MAIL_OUTBOX_ROOT", str(tmp_path / "data/admin/custom/outbox"))
    settings = Settings.from_env(tmp_path)
    assert settings.public_origin == "https://example.com"
    assert settings.mail_outbox_root == tmp_path / "data/admin/custom/outbox"
    MailService(settings).send(message())
    assert len(list(settings.mail_outbox_root.glob("*.json"))) == 1


def test_explicit_additional_origins_are_normalized_and_reject_wildcards(tmp_path, monkeypatch):
    monkeypatch.setenv('OMEDETOU_ADDITIONAL_PUBLIC_ORIGINS', ' http://127.0.0.1:4173/ , http://127.0.0.1:4173 ')
    assert Settings.from_env(tmp_path).additional_public_origins == ('http://127.0.0.1:4173',)
    for value in ['*', 'https://*.example.com', 'https://example.com/path', 'https://user:password@example.com', 'file:///tmp']:
        monkeypatch.setenv('OMEDETOU_ADDITIONAL_PUBLIC_ORIGINS', value)
        with pytest.raises(ValueError): Settings.from_env(tmp_path)


@pytest.mark.parametrize("relative", ["src/outbox", "public/outbox", "frontend/outbox", ".", "../outside", "data/admin/../../../escaped"])
def test_outbox_outside_admin_runtime_is_rejected_without_writing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, relative: str,
) -> None:
    project = tmp_path / "project"
    monkeypatch.setenv("OMEDETOU_MAIL_OUTBOX_ROOT", str(project / relative))
    settings = Settings.from_env(project)
    with pytest.raises(ValueError, match="mail_outbox_root.*data/admin"):
        MailService(settings).send(message())
    assert list(tmp_path.iterdir()) == []


def test_direct_settings_override_cannot_escape_runtime_boundary(tmp_path: Path) -> None:
    settings = replace(Settings.from_env(tmp_path), mail_outbox_root=tmp_path / "src/outbox")
    with pytest.raises(ValueError, match="mail_outbox_root.*data/admin"):
        MailService(settings)
    assert list(tmp_path.iterdir()) == []


def test_admin_runtime_directory_itself_is_permitted(tmp_path: Path) -> None:
    settings = replace(Settings.from_env(tmp_path), mail_outbox_root=tmp_path / "data/admin")
    MailService(settings).send(message())
    assert len(list((tmp_path / "data/admin").glob("*.json"))) == 1


def test_development_mail_contains_link_and_no_password_fields(tmp_path: Path) -> None:
    settings = Settings.from_env(tmp_path)
    service = MailService(settings)
    service.send(message())
    service.send(message())
    files = list(settings.mail_outbox_root.iterdir())
    assert len(files) == 2
    for file in files:
        assert re.fullmatch(r"mail_[a-f0-9]{32}\.json", file.name)
        payload = json.loads(file.read_text(encoding="utf-8"))
        assert set(payload) == {"id", "to", "template", "subject", "text", "created_at", "expires_at"}
        assert payload["to"] == "Taro@example.com"
        assert payload["template"] == "verify_email"
        assert message().link in payload["text"]
        assert payload["expires_at"] == "2030-01-02T00:00:00+00:00"
        assert datetime.fromisoformat(payload["created_at"]).tzinfo is not None
    assert not list(tmp_path.rglob("*.sqlite3"))


def test_outbox_publication_is_atomic_and_failed_write_leaves_no_mail(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import omedetou_admin.mail_service as module

    settings = Settings.from_env(tmp_path)
    def fail_replace(source: str, target: Path) -> None:
        assert not list(settings.mail_outbox_root.glob("*.json"))
        assert json.loads(Path(source).read_text(encoding="utf-8"))["to"] == "Taro@example.com"
        raise OSError("disk unavailable")
    monkeypatch.setattr(module.os, "replace", fail_replace)
    with pytest.raises(OSError, match="disk unavailable"):
        MailService(settings).send(message())
    assert list(settings.mail_outbox_root.iterdir()) == []


@pytest.mark.parametrize("template", ["../escape", "password_reset", "confirm_email_change"])
def test_unknown_templates_are_rejected(tmp_path: Path, template: str) -> None:
    with pytest.raises(ValueError):
        MailService(Settings.from_env(tmp_path)).send(replace(message(), template=template))


@pytest.mark.parametrize("template", ["reset_password", "change_email"])
def test_account_token_templates_render_links(tmp_path: Path, template: str) -> None:
    settings = Settings.from_env(tmp_path)
    MailService(settings).send(replace(message(), template=template))
    payload = json.loads(next(settings.mail_outbox_root.glob("*.json")).read_text(encoding="utf-8"))
    assert payload["template"] == template
    assert message().link in payload["text"]


def test_unsupported_backend_fails_before_writing(tmp_path: Path) -> None:
    settings = replace(Settings.from_env(tmp_path), mail_backend="smtp")
    with pytest.raises(ValueError):
        MailService(settings)
    assert not settings.mail_outbox_root.exists()


def test_recipient_cannot_control_filename(tmp_path: Path) -> None:
    settings = Settings.from_env(tmp_path)
    MailService(settings).send(replace(message(), to="../../outside@example.com"))
    files = list(settings.mail_outbox_root.iterdir())
    assert len(files) == 1
    assert re.fullmatch(r"mail_[a-f0-9]{32}\.json", files[0].name)
    assert not (tmp_path / "outside@example.com").exists()


def test_naive_expiry_is_rejected_before_writing(tmp_path: Path) -> None:
    settings = Settings.from_env(tmp_path)
    with pytest.raises(ValueError, match="timezone"):
        MailService(settings).send(replace(message(), expires_at=datetime(2030, 1, 2)))
    assert not settings.mail_outbox_root.exists()
