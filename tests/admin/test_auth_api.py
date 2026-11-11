from dataclasses import replace
from datetime import datetime, timezone

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import select

from omedetou_admin.app import create_app
from omedetou_admin.auth_crypto import hash_token
from omedetou_admin.config import Settings
from omedetou_admin.models import AccountToken, LearningUser, SecurityAuditEvent
from test_auth_service import PASSWORD, mail_tokens, register_active


@pytest.fixture
def api(runtime_root):
    from omedetou_admin.auth_context import require_user, require_active_verified_user

    app = create_app(Settings.from_env(runtime_root))

    @app.get("/auth-test/user")
    def current(context=Depends(require_user)):
        return {"id": context.user.id}

    @app.post("/auth-test/active")
    def active(context=Depends(require_active_verified_user)):
        return {"id": context.user.id}

    @app.get("/api/me")
    def me(context=Depends(require_user)):
        return {"status": context.user.status}

    register_active(app.state.auth_service)
    with TestClient(app) as client:
        yield app, client


def login(client, remember=False):
    return client.post("/api/auth/login", json={"email": "taro@example.com", "password": PASSWORD, "remember_me": remember})


@pytest.mark.parametrize("remember", [True, False])
def test_login_sets_double_submit_cookies_with_correct_lifetime(api, remember):
    app, client = api
    response = login(client, remember)
    assert response.status_code == 200
    cookies = response.headers.get_list("set-cookie")
    session = next(item for item in cookies if item.startswith("omedetou_session="))
    csrf = next(item for item in cookies if item.startswith("omedetou_csrf="))
    assert "HttpOnly" in session and "HttpOnly" not in csrf
    assert "SameSite=lax" in session and "SameSite=lax" in csrf
    assert "Secure" not in session and "Secure" not in csrf
    assert ("Max-Age=2592000" in session) is remember
    assert ("Max-Age=2592000" in csrf) is remember
    assert len(client.cookies["omedetou_session"]) > 43
    assert PASSWORD not in response.text and "hash" not in response.text
    assert response.json()["user"]["masked_email"] == "T***@example.com"
    assert response.json()["expires_at"].endswith("+00:00")
    assert client.get("/auth-test/user").status_code == 200


def test_https_config_controls_secure_cookies(runtime_root):
    app = create_app(replace(Settings.from_env(runtime_root), public_origin="https://learning.example.com"))
    register_active(app.state.auth_service)
    with TestClient(app, base_url="https://learning.example.com") as client:
        response = login(client)
        assert all("Secure" in cookie for cookie in response.headers.get_list("set-cookie"))


def test_unsafe_requests_require_cookie_header_hash_and_same_origin(api):
    _, client = api
    login(client)
    csrf = client.cookies["omedetou_csrf"]
    for headers in ({}, {"X-CSRF-Token": "wrong"}, {"X-CSRF-Token": csrf, "Origin": "https://evil.example"}):
        response = client.post("/auth-test/active", headers=headers)
        assert response.status_code == 403 and response.json()["code"] == "csrf_failed"
    response = client.post("/auth-test/active", headers={"X-CSRF-Token": csrf, "Origin": "http://127.0.0.1:4173"})
    assert response.status_code == 200
    client.cookies.set("omedetou_csrf", "forged", domain="testserver.local", path="/")
    response = client.post("/auth-test/active", headers={"X-CSRF-Token": "forged"})
    assert response.status_code == 403 and response.json()["code"] == "csrf_failed"


def test_phone_and_desktop_explicit_origins_keep_csrf_checks(api, monkeypatch):
    app, client = api
    monkeypatch.setenv('OMEDETOU_PUBLIC_ORIGIN', 'http://192.168.66.117:4173')
    monkeypatch.setenv('OMEDETOU_ADDITIONAL_PUBLIC_ORIGINS', 'http://127.0.0.1:4173')
    app.state.settings = Settings.from_env(app.state.settings.project_root)
    login(client)
    csrf = client.cookies['omedetou_csrf']
    for origin in ['http://192.168.66.117:4173', 'http://127.0.0.1:4173']:
        assert client.post('/auth-test/active', headers={'Origin':origin,'X-CSRF-Token':csrf}).status_code == 200
        assert client.post('/auth-test/active', headers={'Origin':origin}).status_code == 403
        assert client.post('/auth-test/active', headers={'Origin':origin,'X-CSRF-Token':'invalid'}).status_code == 403
    for origin in ['https://evil.example', 'http://127.0.0.1:4174', 'http://192.168.66.118:4173']:
        assert client.post('/auth-test/active', headers={'Origin':origin,'X-CSRF-Token':csrf}).status_code == 403


def test_three_clients_coexist_fourth_evicts_oldest_and_logout_only_affects_current(api):
    app, first = api
    login(first)
    with TestClient(app) as second, TestClient(app) as third, TestClient(app) as fourth:
        login(second)
        login(third)
        assert all(client.get('/auth-test/user').status_code == 200 for client in (first,second,third))
        login(fourth)
        response = first.get("/auth-test/user")
        assert response.status_code == 401 and response.json()["code"] == "session_replaced"
        response = second.post("/api/auth/logout", headers={"X-CSRF-Token": second.cookies["omedetou_csrf"]})
        assert response.status_code == 200
        assert not second.cookies
        assert second.get("/auth-test/user").status_code == 401
        assert third.get('/auth-test/user').status_code == 200
        assert fourth.get('/auth-test/user').status_code == 200


def test_repeated_login_from_same_browser_keeps_other_devices_logged_in(api):
    app, first = api
    login(first)
    with TestClient(app) as second, TestClient(app) as third:
        login(second)
        login(third)
        for _ in range(4):
            assert login(first).status_code == 200
        assert all(client.get('/auth-test/user').status_code == 200 for client in (first,second,third))
        assert first.post('/auth-test/active', headers={'X-CSRF-Token':second.cookies['omedetou_csrf']}).status_code == 403
        assert first.post('/auth-test/active', headers={'X-CSRF-Token':first.cookies['omedetou_csrf']}).status_code == 200


def test_pending_deletion_session_only_permits_status_cancel_and_logout(api):
    app, client = api
    with app.state.session_factory() as session:
        user = session.query(LearningUser).filter_by(normalized_email="taro@example.com").one()
        user.status = "pending_deletion"
        user.deletion_requested_at = datetime.now(timezone.utc)
        session.commit()
    response = login(client)
    assert response.status_code == 200
    assert response.json()["user"]["status"] == "pending_deletion"
    assert "deletion_scheduled_at" in response.json()["user"]
    csrf = {"X-CSRF-Token": client.cookies["omedetou_csrf"]}
    assert client.get("/api/me").status_code == 200
    assert client.get("/auth-test/user").json()["code"] == "account_pending_deletion"
    assert client.post("/auth-test/active", headers=csrf).status_code == 403
    assert client.post("/api/auth/logout", headers=csrf).status_code == 200


def test_public_routes_generic_responses_validation_and_token_errors(api):
    app, client = api
    known = client.post("/api/auth/register", json={"email": "taro@example.com", "password": PASSWORD, "nickname": "太郎"})
    new = client.post("/api/auth/register", json={"email": "new@example.com", "password": PASSWORD, "nickname": "次郎"})
    assert known.status_code == new.status_code == 202 and known.json() == new.json()
    for route in ("forgot-password", "resend-verification"):
        known = client.post("/api/auth/" + route, json={"email": "taro@example.com"})
        unknown = client.post("/api/auth/" + route, json={"email": "nobody@example.com"})
        assert known.status_code == unknown.status_code == 202 and known.json() == unknown.json()
    invalid = client.post("/api/auth/register", json={"email": "invalid"})
    assert invalid.status_code == 422 and invalid.json()["code"] == "validation_error"
    for route, payload in [("verify-email", {"token": "unknown"}), ("reset-password", {"token": "unknown", "new_password": PASSWORD})]:
        response = client.post("/api/auth/" + route, json=payload)
        assert response.status_code == 400 and response.json()["code"] == "invalid_or_expired_token"


def test_login_limit_returns_retry_after_without_disclosing_existence(api):
    _, client = api
    for _ in range(10):
        response = client.post("/api/auth/login", json={"email": "unknown@example.com", "password": PASSWORD})
        assert response.status_code == 401 and response.json()["code"] == "invalid_credentials"
    response = client.post("/api/auth/login", json={"email": "UNKNOWN@example.com", "password": PASSWORD})
    assert response.status_code == 429 and response.json()["code"] == "rate_limited"
    assert 1 <= int(response.headers["Retry-After"]) <= 900


@pytest.mark.parametrize("route,expected", [
    ("register", {"accepted": True, "message": "如果该邮箱可以注册，我们已发送验证邮件。"}),
    ("resend-verification", {"message": "対象のアカウントがある場合、確認メールを送信します。"}),
    ("forgot-password", {"message": "対象のアカウントがある場合、再設定メールを送信します。"}),
])
def test_mail_io_failure_preserves_generic_response_audit_and_recovery(runtime_root, monkeypatch, caplog, route, expected):
    app = create_app(Settings.from_env(runtime_root))
    service = app.state.auth_service
    service.register("known@example.com", PASSWORD, "太郎", "setup-ip")
    failed_messages = []

    def fail_delivery(message):
        failed_messages.append(message)
        raise OSError(f"private-outbox-path/{message.to} {message.link} {PASSWORD}")

    with TestClient(app, raise_server_exceptions=False) as client:
        with monkeypatch.context() as patch:
            patch.setattr(service.mail, "send", fail_delivery)
            responses = []
            for email in ("known@example.com", "new@example.com"):
                payload = {"email": email}
                if route == "register":
                    payload.update(password=PASSWORD, nickname="太郎")
                responses.append(client.post("/api/auth/" + route, json=payload))
        assert [response.status_code for response in responses] == [202, 202]
        assert [response.json() for response in responses] == [expected, expected]

        affected_email = "new@example.com" if route == "register" else "known@example.com"
        purpose = "reset_password" if route == "forgot-password" else "verify_email"
        failed_token = failed_messages[0].link.split("token=")[1]
        with app.state.session_factory() as session:
            user = session.scalar(select(LearningUser).where(LearningUser.normalized_email == affected_email))
            assert user is not None and user.status == "pending_verification"
            token = session.scalar(select(AccountToken).where(AccountToken.token_hash == hash_token(failed_token)))
            assert token is not None and token.user_id == user.id and token.used_at is None
            events = session.scalars(select(SecurityAuditEvent)).all()
            assert [(event.user_id, event.event, event.result) for event in events] == [
                (user.id, "mail_delivery_failed", "failure"),
            ]
            audit_text = " ".join(event.event + " " + event.result for event in events)
        for secret in ("private-outbox-path", affected_email, failed_token, failed_messages[0].link, PASSWORD):
            assert secret not in audit_text and secret not in caplog.text

        # A later resend after the filesystem recovers must produce a usable
        # new token without requiring account recreation or manual DB repair.
        before = set(mail_tokens(service, purpose))
        recovery_route = "forgot-password" if route == "forgot-password" else "resend-verification"
        response = client.post("/api/auth/" + recovery_route, json={"email": affected_email})
        assert response.status_code == 202
        recovered_token, = set(mail_tokens(service, purpose)) - before
        if purpose == "verify_email":
            response = client.post("/api/auth/verify-email", json={"token": recovered_token})
            assert response.status_code == 200 and response.json()["user"]["status"] == "active"
        else:
            response = client.post("/api/auth/reset-password", json={"token": recovered_token, "new_password": "new secure password"})
            assert response.status_code == 200


@pytest.mark.parametrize("exception_type", [ValueError, RuntimeError])
def test_mail_programmer_errors_are_not_hidden(api, monkeypatch, exception_type):
    app, client = api

    def fail_delivery(_message):
        raise exception_type("mail implementation bug")

    monkeypatch.setattr(app.state.auth_service.mail, "send", fail_delivery)
    with pytest.raises(exception_type, match="mail implementation bug"):
        client.post("/api/auth/forgot-password", json={"email": "taro@example.com"})
