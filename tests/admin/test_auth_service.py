import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select

from omedetou_admin.auth_crypto import hash_token, verify_password
from omedetou_admin.config import Settings
from omedetou_admin.db import session_factory
from omedetou_admin.models import AccountToken, LearningUser, UserSession


PASSWORD = "correct horse battery"


@pytest.fixture
def auth(db_session, runtime_root):
    # Import inside the fixture so the initial RED names the missing feature.
    from omedetou_admin.auth_service import AuthService

    now = [datetime(2026, 10, 9, 10, 0, tzinfo=timezone.utc)]
    service = AuthService(session_factory(db_session.bind), Settings.from_env(runtime_root), clock=lambda: now[0])
    return service, now


def mail_tokens(service, template):
    messages = [json.loads(path.read_text(encoding="utf-8")) for path in service.settings.mail_outbox_root.glob("*.json")]
    return [message["text"].split("token=")[1] for message in messages if message["template"] == template]


def register_active(service, email="Taro@example.com"):
    before = set(mail_tokens(service, "verify_email"))
    service.register(email, PASSWORD, " 太郎 ", "127.0.0.1")
    token, = set(mail_tokens(service, "verify_email")) - before
    return service.verify_email(token)


def error(code):
    from omedetou_admin.auth_service import AuthError

    return pytest.raises(AuthError, match=code)


def test_registration_normalizes_and_never_discloses_existing_account(auth, db_session):
    service, _ = auth
    first = service.register("  Straße@Example.com ", PASSWORD, " 太郎 ", "ip")
    second = service.register("STRASSE@example.com", "different password", "次郎", "ip")
    assert first == second == {"accepted": True, "message": "如果该邮箱可以注册，我们已发送验证邮件。"}
    users = db_session.scalars(select(LearningUser).where(LearningUser.normalized_email.is_not(None))).all()
    assert len(users) == 1
    assert users[0].email == "Straße@Example.com"
    assert users[0].normalized_email == "strasse@example.com"
    assert users[0].nickname == "太郎"
    assert verify_password(users[0].password_hash, PASSWORD)
    token = mail_tokens(service, "verify_email")[0]
    assert db_session.scalar(select(AccountToken)).token_hash == hash_token(token)


def test_verification_supersedes_expires_and_cannot_be_replayed(auth):
    service, now = auth
    service.register("taro@example.com", PASSWORD, "太郎", "ip")
    old = mail_tokens(service, "verify_email")[0]
    service.resend_verification("TARO@example.com", "ip")
    fresh = next(token for token in mail_tokens(service, "verify_email") if token != old)
    with error("invalid_or_expired_token"):
        service.verify_email(old)
    now[0] += timedelta(hours=24)
    with error("invalid_or_expired_token"):
        service.verify_email(fresh)
    service.resend_verification("taro@example.com", "ip")
    newest = next(token for token in mail_tokens(service, "verify_email") if token not in {old, fresh})
    user = service.verify_email(newest)
    assert user.status == "active" and user.email_verified_at is not None
    with error("token_already_used"):
        service.verify_email(newest)


@pytest.mark.parametrize("status,code", [("pending_verification", "email_not_verified"), ("disabled", "account_disabled")])
def test_login_rejects_unverified_and_disabled(auth, db_session, status, code):
    service, _ = auth
    user = register_active(service)
    stored = db_session.get(LearningUser, user.id)
    stored.status = status
    db_session.commit()
    with error(code):
        service.login("Taro@example.com", PASSWORD, "ip")
    with error("invalid_credentials"):
        service.login("Taro@example.com", "wrong password", "ip")


def test_pending_deletion_can_login_but_active_without_verification_cannot(auth, db_session):
    service, _ = auth
    user = register_active(service)
    stored = db_session.get(LearningUser, user.id)
    stored.status = "pending_deletion"
    db_session.commit()
    login = service.login("Taro@example.com", PASSWORD, "ip")
    assert service.authenticate(login.session_token).user.status == "pending_deletion"
    stored.status = "active"
    stored.email_verified_at = None
    db_session.commit()
    with error("email_not_verified"):
        service.login("Taro@example.com", PASSWORD, "ip")


def test_three_session_limit_is_atomic_for_concurrent_clients(auth, db_session):
    service, _ = auth
    register_active(service)
    first = service.login("Taro@example.com", PASSWORD, "first-ip")
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda ip: service.login("taro@example.com", PASSWORD, ip), ["ip2", "ip3", "ip4", "ip5", "ip6"]))
    assert db_session.scalar(select(func.count()).select_from(UserSession)) == 3
    accepted = []
    for result in [first, *results]:
        try:
            accepted.append(service.authenticate(result.session_token))
        except Exception as exc:
            assert exc.code == "session_replaced"
    assert len(accepted) == 3
    for row in db_session.scalars(select(UserSession)):
        winner = next(result for result in [first, *results] if hash_token(result.session_token.split(".", 1)[1]) == row.session_token_hash)
        assert row.csrf_token_hash == hash_token(winner.csrf_token)
        assert row.session_token_hash != winner.session_token.split(".", 1)[1]
        assert row.csrf_token_hash != winner.csrf_token


def test_three_devices_coexist_and_fourth_replaces_least_recently_used(auth, db_session):
    service, now = auth
    register_active(service)
    sessions=[]
    for i in range(3):
        now[0] += timedelta(seconds=1)
        sessions.append(service.login('taro@example.com', PASSWORD, f'device-{i}'))
    for login in sessions:service.authenticate(login.session_token)
    now[0] += timedelta(seconds=1)
    service.authenticate(sessions[0].session_token)
    now[0] += timedelta(seconds=1)
    fourth=service.login('taro@example.com', PASSWORD, 'device-4')
    with error('session_replaced'):service.authenticate(sessions[1].session_token)
    for login in (sessions[0],sessions[2],fourth):service.authenticate(login.session_token)
    assert db_session.scalar(select(func.count()).select_from(UserSession))==3


def test_relogin_reuses_valid_cookie_and_failed_password_does_not_evict(auth, db_session):
    service, _ = auth
    register_active(service)
    first=service.login('taro@example.com', PASSWORD, 'device-1')
    second=service.login('taro@example.com', PASSWORD, 'device-2')
    for _ in range(4):
        first=service.login('taro@example.com', PASSWORD, 'device-1',current_session=first.session_token)
    assert db_session.scalar(select(func.count()).select_from(UserSession))==2
    with error('invalid_credentials'):service.login('taro@example.com','wrong','device-3')
    service.authenticate(first.session_token);service.authenticate(second.session_token)


def test_reset_revokes_all_three_devices(auth):
    service,_=auth
    register_active(service)
    sessions=[service.login('taro@example.com',PASSWORD,f'device-{i}') for i in range(3)]
    service.forgot_password('taro@example.com','reset-ip')
    service.reset_password(mail_tokens(service,'reset_password')[-1],'a new secure password','reset-ip')
    for login in sessions:
        with error('unauthenticated'):service.authenticate(login.session_token)


def test_expired_slot_is_reused_and_foreign_cookie_cannot_claim_device(auth, db_session):
    service, now = auth
    register_active(service)
    first = service.login('taro@example.com', PASSWORD, 'ip-1')
    now[0] += timedelta(days=1)
    others = [service.login('taro@example.com', PASSWORD, f'ip-{i}') for i in (2,3)]
    now[0] += timedelta(days=29)
    fresh = service.login('taro@example.com', PASSWORD, 'ip-4', current_session='invalid')
    for result in [*others, fresh]:
        service.authenticate(result.session_token)
    assert db_session.scalar(select(func.count()).select_from(UserSession)) == 3
    register_active(service, 'other@example.com')
    other = service.login('other@example.com', PASSWORD, 'ip-5', current_session=fresh.session_token)
    assert service.authenticate(other.session_token).user.normalized_email == 'other@example.com'
    service.authenticate(fresh.session_token)


def test_stale_logout_after_same_device_relogin_does_not_revoke_new_login(auth):
    service, _ = auth
    register_active(service)
    previous = service.login('taro@example.com', PASSWORD, 'ip')
    stale_context = service.authenticate(previous.session_token)
    fresh = service.login('taro@example.com', PASSWORD, 'ip', current_session=previous.session_token)
    service.logout(stale_context)
    service.authenticate(fresh.session_token)
    with error('session_replaced'):
        service.authenticate(previous.session_token)


def test_session_unknown_expired_and_logout_are_not_replacement(auth):
    service, now = auth
    register_active(service)
    for raw in (None, "bad", "1234567890123456789." + "a" * 43):
        with error("unauthenticated"):
            service.authenticate(raw)
    login = service.login("taro@example.com", PASSWORD, "ip")
    now[0] += timedelta(days=30)
    with error("unauthenticated"):
        service.authenticate(login.session_token)
    login = service.login("taro@example.com", PASSWORD, "ip")
    service.logout(service.authenticate(login.session_token))
    with error("unauthenticated"):
        service.authenticate(login.session_token)


def test_reset_expiry_replay_and_revocation(auth, db_session):
    service, now = auth
    user = register_active(service)
    login = service.login("taro@example.com", PASSWORD, "ip")
    assert service.forgot_password("missing@example.com", "ip") == service.forgot_password("taro@example.com", "ip")
    expired = mail_tokens(service, "reset_password")[0]
    now[0] += timedelta(minutes=30)
    with error("invalid_or_expired_token"):
        service.reset_password(expired, "new secure password", "ip")
    service.forgot_password("taro@example.com", "ip")
    fresh = next(token for token in mail_tokens(service, "reset_password") if token != expired)
    service.reset_password(fresh, "new secure password", "ip")
    with error("invalid_or_expired_token"):
        service.reset_password(fresh, "another password", "ip")
    with error("unauthenticated"):
        service.authenticate(login.session_token)
    assert verify_password(db_session.get(LearningUser, user.id).password_hash, "new secure password")


def test_email_change_confirms_only_for_owner_and_checks_uniqueness(auth, db_session):
    service, now = auth
    user = register_active(service)
    service.request_email_change(user.id, " New@example.com ", PASSWORD, "ip")
    token = mail_tokens(service, "change_email")[0]
    assert db_session.get(LearningUser, user.id).email == "Taro@example.com"
    with error("invalid_or_expired_token"):
        service.confirm_email_change("another-user", token)
    updated = service.confirm_email_change(user.id, token)
    assert updated.email == "New@example.com" and updated.normalized_email == "new@example.com"
    with error("invalid_or_expired_token"):
        service.confirm_email_change(user.id, token)
    with error("invalid_password"):
        service.request_email_change(user.id, "third@example.com", "wrong password", "ip")
    service.register("taken@example.com", PASSWORD, "二郎", "ip")
    with error("email_in_use"):
        service.request_email_change(user.id, "TAKEN@example.com", PASSWORD, "ip")
    service.request_email_change(user.id, "late@example.com", PASSWORD, "ip")
    late = next(item for item in mail_tokens(service, "change_email") if item != token)
    now[0] += timedelta(minutes=30)
    with error("invalid_or_expired_token"):
        service.confirm_email_change(user.id, late)


@pytest.mark.parametrize("purpose,limit", [("login", 10), ("register", 5), ("resend_verification", 5), ("forgot_password", 5), ("reset_password", 5), ("change_email", 5)])
def test_limits_are_database_backed_and_reset_at_exact_window(auth, purpose, limit):
    from omedetou_admin.auth_service import AuthService

    service, now = auth
    for _ in range(limit):
        service.check_rate_limit(purpose, "  TARO@example.com ", "ip")
    other_process = AuthService(service.session_factory, service.settings, clock=lambda: now[0])
    now[0] += timedelta(seconds=899)
    with error("rate_limited") as failure:
        other_process.check_rate_limit(purpose, "taro@example.com", "ip")
    assert failure.value.retry_after == 1
    other_process.check_rate_limit(purpose, "taro@example.com", "other-ip")
    other_process.check_rate_limit(purpose, "other@example.com", "ip")
    now[0] += timedelta(seconds=1)
    other_process.check_rate_limit(purpose, "taro@example.com", "ip")


@pytest.mark.parametrize("email,password,nickname", [("bad", PASSWORD, "太郎"), ("x@example.com", "short", "太郎"), ("x@example.com", PASSWORD, "\x00"), ("x@example.com", PASSWORD, " " * 3)])
def test_registration_validation(auth, email, password, nickname):
    with error("validation_error"):
        auth[0].register(email, password, nickname, "ip")
