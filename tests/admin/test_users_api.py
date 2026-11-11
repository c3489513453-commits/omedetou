import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import AccountToken, LearningUser, SecurityAuditEvent, UserSession
from test_auth_service import PASSWORD, register_active


NOW = datetime(2026, 10, 10, 8, tzinfo=timezone.utc)


@pytest.fixture
def admin(runtime_root):
    app = create_app(Settings.from_env(runtime_root))
    user = register_active(app.state.auth_service)
    app.state.auth_service.clock = lambda: NOW
    with app.state.session_factory.begin() as db:
        stored = db.get(LearningUser, user.id)
        stored.created_at = NOW
        db.add_all([
            LearningUser(id="a-pending", email="Alice@example.com", normalized_email="alice@example.com",
                         nickname="Alice", status="pending_verification", created_at=NOW, updated_at=NOW),
            LearningUser(id="b-disabled", email="bob@example.com", normalized_email="bob@example.com",
                         nickname="Bobby", status="disabled", email_verified_at=NOW, created_at=NOW, updated_at=NOW),
            LearningUser(id="c-deleting", email="bye@example.com", normalized_email="bye@example.com",
                         nickname="Bye", status="pending_deletion", email_verified_at=NOW,
                         deletion_requested_at=NOW, created_at=NOW, updated_at=NOW),
            LearningUser(id="d-unicode", email="Straße@example.com", normalized_email="strasse@example.com",
                         nickname="Änne", status="pending_verification", created_at=NOW, updated_at=NOW),
            LearningUser(id="e-literal", email="literal@example.com", normalized_email="literal@example.com",
                         nickname="100%_done", status="pending_verification", created_at=NOW, updated_at=NOW),
        ])
    with TestClient(app) as client:
        yield app, client, user.id


def test_users_search_status_and_stable_pagination(admin):
    _, client, user_id = admin
    response = client.get("/api/users")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1 and data["page_size"] == 50 and data["total"] == 6
    assert [item["id"] for item in data["items"]] == [
        "a-pending", "b-disabled", "c-deleting", "d-unicode", "e-literal", user_id,
    ]
    pages = [client.get("/api/users", params={"page": n, "page_size": 2}).json() for n in (1, 2, 3, 4)]
    assert [item["id"] for page in pages for item in page["items"]] == [item["id"] for item in data["items"]]
    assert pages[-1]["items"] == [] and pages[-1]["total"] == 6
    for query, expected in [("TARO", user_id), ("bObBy", "b-disabled"), ("STRASSE", "d-unicode"),
                            ("änNe", "d-unicode"), ("%_", "e-literal")]:
        found = client.get("/api/users", params={"q": query}).json()
        assert [item["id"] for item in found["items"]] == [expected]
    filtered = client.get("/api/users", params={"status": "disabled", "q": "bob"}).json()
    assert filtered["total"] == 1 and filtered["items"][0]["id"] == "b-disabled"


@pytest.mark.parametrize("path", ["/api/users", "/api/dev-mail"])
@pytest.mark.parametrize("params", [{"page": 0}, {"page_size": 0}, {"page_size": 101}, {"page": "bad"}])
def test_pagination_rejects_invalid_values(admin, path, params):
    response = admin[1].get(path, params=params)
    assert response.status_code == 422 and response.json()["code"] == "validation_error"


def test_users_invalid_status_and_missing_user(admin):
    _, client, _ = admin
    assert client.get("/api/users?status=unknown").json()["code"] == "validation_error"
    for method, path in [("GET", "/api/users/missing"), ("POST", "/api/users/missing/disable"),
                         ("POST", "/api/users/missing/restore")]:
        response = client.request(method, path, **({"json": {}} if method == "POST" else {}))
        assert response.status_code == 404 and response.json()["code"] == "user_not_found"


def test_user_detail_only_exposes_safe_fields_and_recent_audit(admin):
    app, client, user_id = admin
    login = client.post("/api/auth/login", json={"email": "taro@example.com", "password": PASSWORD})
    assert login.status_code == 200
    with app.state.session_factory.begin() as db:
        for i in range(25):
            db.add(SecurityAuditEvent(user_id=user_id, event="password_changed", result="success",
                                     created_at=NOW + timedelta(seconds=i)))
        db.add(SecurityAuditEvent(user_id="b-disabled", event="other_user_event", result="failure", created_at=NOW))
        db.add(SecurityAuditEvent(user_id=user_id, event=PASSWORD, result="secret-session",
                                 created_at=NOW + timedelta(days=1)))
        credentials = [db.get(LearningUser, user_id).password_hash]
        credentials += [db.scalar(select(UserSession)).session_token_hash, db.scalar(select(UserSession)).csrf_token_hash]
        credentials += list(db.scalars(select(AccountToken.token_hash)))
    response = client.get(f"/api/users/{user_id}")
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    data = response.json()
    assert data["user"]["masked_email"] == "T***@example.com"
    assert data["user"]["deletion_requested_at"] is None
    assert data["user"]["created_at"] == NOW.isoformat()
    events = data["recent_security_events"]
    assert len(events) == 20
    assert events[0]["created_at"] == (NOW + timedelta(seconds=24)).isoformat()
    assert all(set(event) == {"event", "result", "created_at"} for event in events)
    text = response.text + client.get("/api/users").text
    for secret in credentials + [PASSWORD, client.cookies["omedetou_session"], client.cookies["omedetou_csrf"]]:
        assert secret not in text
    for key in ["password_hash", "token_hash", "session_token", "csrf_token", "other_user_event"]:
        assert key not in text
    deleting = client.get("/api/users/c-deleting").json()["user"]
    assert deleting["deletion_requested_at"] == NOW.isoformat()
    assert deleting["deletion_scheduled_at"] == (NOW + timedelta(days=14)).isoformat()


def test_disable_revokes_session_restore_audits_and_drops_sensitive_reason(admin):
    app, client, user_id = admin
    assert client.post("/api/auth/login", json={"email": "taro@example.com", "password": PASSWORD}).status_code == 200
    response = client.post(f"/api/users/{user_id}/disable", json={"reason": PASSWORD})
    assert response.status_code == 200
    assert response.json() == {"user_id": user_id, "status": "disabled", "disabled_at": NOW.isoformat()}
    assert client.get("/api/me").status_code == 401
    response = client.post(f"/api/users/{user_id}/restore", json={})
    assert response.json() == {"user_id": user_id, "status": "active", "restored_at": NOW.isoformat()}
    assert client.get("/api/me").status_code == 401
    with app.state.session_factory() as db:
        assert db.scalar(select(UserSession).where(UserSession.user_id == user_id)) is None
        events = db.scalars(select(SecurityAuditEvent).where(SecurityAuditEvent.user_id == user_id)).all()
        assert [(event.event, event.result) for event in events] == [
            ("admin_user_disabled", "success"), ("admin_user_restored", "success"),
        ]
    assert PASSWORD not in client.get(f"/api/users/{user_id}").text


def test_admin_actions_reject_invalid_state_and_validate_optional_reason(admin):
    app, client, user_id = admin
    for path in ["c-deleting/restore", "c-deleting/disable", f"{user_id}/restore", "b-disabled/disable"]:
        response = client.post("/api/users/" + path, json={})
        assert response.status_code == 409 and response.json()["code"] == "invalid_state"
    for body in [{"reason": "x" * 201}, {"reason": 42}, {"user_id": "another"}]:
        response = client.post(f"/api/users/{user_id}/disable", json=body)
        assert response.status_code == 422 and response.json()["code"] == "validation_error"
    assert client.post("/api/users/a-pending/disable", json={}).json()["status"] == "disabled"
    assert client.post("/api/users/a-pending/restore", json={}).json()["status"] == "pending_verification"
    with app.state.session_factory() as db:
        assert db.get(LearningUser, "c-deleting").deletion_requested_at is not None


def test_dev_mail_projects_json_fields_paginates_and_preserves_usable_link(admin):
    app, client, _ = admin
    root = app.state.auth_service.mail.outbox_root
    path = next(root.glob("mail_*.json"))
    message = json.loads(path.read_text(encoding="utf-8"))
    message.update(password_hash="secret-password-hash", session_token="secret-session", token_hash="secret-token-hash")
    path.write_text(json.dumps(message), encoding="utf-8")
    response = client.get("/api/dev-mail")
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    assert response.json() == {"items": [{key: message[key] for key in
                                          ("id", "to", "template", "created_at", "expires_at")}],
                               "page": 1, "page_size": 50, "total": 1}
    assert "token=" not in response.text
    detail = client.get("/api/dev-mail/" + message["id"])
    assert detail.status_code == 200 and detail.headers["cache-control"] == "no-store"
    assert detail.json() == {key: message[key] for key in
                             ("id", "to", "template", "subject", "text", "created_at", "expires_at")}
    assert "secret-" not in detail.text
    assert client.get("/api/dev-mail?page=2&page_size=1").json()["items"] == []
    token = detail.json()["text"].split("token=")[1]
    assert client.post("/api/auth/verify-email", json={"token": token}).status_code == 409


@pytest.mark.parametrize("field,value", [
    ("id", "mail_wrong"), ("template", "unknown"), ("created_at", "2026-10-10T00:00:00"),
    ("expires_at", "bad-date"), ("subject", "<script>alert(1)</script>"), ("to", "not-email"),
    ("text", "確認リンク: https://evil.example/#/verify-email?token=abc"),
    ("text", "確認リンク: http://127.0.0.1:8766/#/unexpected?token=abc"),
    ("text", "確認リンク: http://127.0.0.1:8766/#/verify-email?token=abc&password=secret"),
])
def test_dev_mail_ignores_malformed_or_unsafe_content(admin, field, value):
    app, client, _ = admin
    path = next(app.state.auth_service.mail.outbox_root.glob("mail_*.json"))
    message = json.loads(path.read_text(encoding="utf-8"))
    message_id = message["id"]
    message[field] = value
    path.write_text(json.dumps(message), encoding="utf-8")
    response = client.get("/api/dev-mail/" + message_id)
    assert response.status_code == 404 and response.json()["code"] == "message_not_found"
    assert client.get("/api/dev-mail").json()["total"] == 0


def test_dev_mail_rejects_unknown_ids_and_broken_json(admin):
    app, client, _ = admin
    path = next(app.state.auth_service.mail.outbox_root.glob("mail_*.json"))
    path.write_text("{broken-json", encoding="utf-8")
    for message_id in [path.stem, "missing", "..%5csecrets", "mail_" + "0" * 32]:
        response = client.get("/api/dev-mail/" + message_id)
        assert response.status_code == 404 and response.json()["code"] == "message_not_found"
    assert client.get("/api/dev-mail").json()["total"] == 0


@pytest.mark.parametrize("host", ["0.0.0.0", "192.168.1.10", "::", "admin.example.com"])
def test_nonloopback_hides_all_admin_routes_even_through_frontend_proxy(runtime_root, host):
    app = create_app(replace(Settings.from_env(runtime_root), host=host))
    admin_paths = ["/", "/static", "/static/index.html", "/api/users", "/api/users/missing",
                   "/api/users/missing/disable", "/api/dev-mail", "/api/dev-mail/missing",
                   "/api/cards", "/api/imports/json", "/api/puzzles", "/api/puzzle-assets", "/api/puzzles/versions/1/thumbnail",
                   "/api/audio/assets", "/api/audio/health", "/api/dashboard", "/api/integrations/dify"]
    registered = set(app.openapi()["paths"]) | {getattr(route, "path", "") for route in app.routes}
    assert not set(admin_paths) & registered
    assert {"/api/health", "/api/auth/login", "/api/me", "/api/learning/cards", "/api/audio/public/{asset_id}"} <= registered
    with TestClient(app) as client:
        for path in admin_paths:
            for method in ("GET", "POST"):
                response = client.request(method, path, headers={"Host": "localhost", "X-Forwarded-For": "127.0.0.1"})
                assert response.status_code == 404 and response.json() == {"detail": "Not Found"}
        assert client.get("/api/health").json() == {"status": "ok"}
        assert client.post("/api/auth/login", json={"email": "nobody@example.com", "password": PASSWORD}).status_code == 401
        for path in ["/api/me", "/api/learning/cards", "/api/learning/practice/sessions/missing", "/api/audio/public/1"]:
            assert client.get(path).status_code == 401
        register_active(app.state.auth_service)
        assert client.post("/api/auth/login", json={"email": "taro@example.com", "password": PASSWORD}).status_code == 200
        assert client.get("/api/me").status_code == 200
        assert client.get("/api/learning/cards").status_code == 200
        assert client.get("/api/audio/public/1").status_code == 404


@pytest.mark.parametrize("host", ["127.0.0.1", "127.0.0.2", "::1", "localhost"])
def test_loopback_keeps_admin_shell_and_existing_routes(runtime_root, host):
    app = create_app(replace(Settings.from_env(runtime_root), host=host))
    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        assert client.get("/static/index.html").status_code == 200
        assert client.post("/api/imports/json").status_code == 422
        for path in ["/api/cards", "/api/puzzles", "/api/audio/assets", "/api/users", "/api/dev-mail"]:
            assert client.get(path).status_code == 200


def test_dev_mail_not_registered_for_nonfilesystem_backend(runtime_root, monkeypatch):
    import omedetou_admin.auth_service as auth_module
    from omedetou_admin.mail_service import MailService

    # SMTP is intentionally unsupported. Isolate route policy from that earlier
    # constructor rejection without implementing or performing real delivery.
    filesystem_mail = MailService(Settings.from_env(runtime_root))
    monkeypatch.setattr(auth_module, "MailService", lambda _settings: filesystem_mail)
    app = create_app(replace(Settings.from_env(runtime_root), mail_backend="smtp"))
    assert "/api/dev-mail" not in app.openapi()["paths"]
    with TestClient(app) as client:
        assert client.get("/api/dev-mail").status_code == 404
        assert client.get("/api/dev-mail/missing").status_code == 404
