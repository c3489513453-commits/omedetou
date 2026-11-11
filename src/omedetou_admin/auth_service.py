"""Database-backed credentials, one-time tokens, and bounded device sessions."""

from __future__ import annotations

import math
import re
import secrets
import unicodedata
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable, TYPE_CHECKING
from uuid import uuid4

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session, sessionmaker

from .auth_crypto import hash_password, hash_token, new_opaque_token, verify_password
from .config import Settings
from .mail_service import MailMessage, MailService
from .models import AccountToken, AuthRateLimit, LearningUser, SecurityAuditEvent, UserSession

if TYPE_CHECKING:
    from .auth_context import AuthContext


class AuthError(Exception):
    def __init__(self, code: str, status_code: int, detail: str | None = None, *, retry_after: int | None = None):
        super().__init__(code)
        self.code = code
        self.status_code = status_code
        self.detail = detail or code.replace("_", " ")
        self.retry_after = retry_after


def aware(value: datetime) -> datetime:
    """SQLite returns naive timestamps; persisted account times are UTC."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def clean_email(value: str) -> tuple[str, str]:
    display = value.strip()
    try:
        if len(display) > 254:
            raise ValueError("Email is too long")
        validate_email(display, check_deliverability=False)
    except (EmailNotValidError, ValueError) as exc:
        raise AuthError("validation_error", 422, "Invalid email address") from exc
    return display, display.casefold()


def validate_password(value: str) -> None:
    if not 10 <= len(value) <= 128:
        raise AuthError("validation_error", 422, "Password must contain 10 to 128 characters")


def user_payload(user: LearningUser) -> dict:
    result = {
        "id": user.id, "email": user.email,
        "masked_email": user.email[0] + "***@" + user.email.rsplit("@", 1)[1] if user.email else None,
        "nickname": user.nickname, "avatar_key": user.avatar_key, "status": user.status,
        "email_verified_at": aware(user.email_verified_at).isoformat() if user.email_verified_at else None,
    }
    if user.status == "pending_deletion":
        requested = aware(user.deletion_requested_at) if user.deletion_requested_at else None
        result.update(deletion_requested_at=requested.isoformat() if requested else None,
                      deletion_scheduled_at=(requested + timedelta(days=14)).isoformat() if requested else None)
    return result


@dataclass(frozen=True)
class LoginResult:
    user: LearningUser
    session_token: str
    csrf_token: str
    expires_at: datetime


class AuthService:
    MAX_DEVICE_SESSIONS = 3

    def __init__(self, session_factory: sessionmaker[Session], settings: Settings,
                 *, clock: Callable[[], datetime] | None = None):
        self.session_factory = session_factory
        self.settings = settings
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.mail = MailService(settings)

    @contextmanager
    def _transaction(self):
        with self.session_factory() as session:
            # SQLite has no SELECT FOR UPDATE. Acquire its write lock before
            # reading mutable credentials/counters so concurrent workers agree.
            if session.get_bind().dialect.name == "sqlite":
                session.execute(text("BEGIN IMMEDIATE"))
            try:
                yield session
                session.commit()
            except Exception:
                session.rollback()
                raise

    def check_rate_limit(self, purpose: str, email: str, ip: str) -> None:
        now = self.clock()
        key = hash_token(email.strip().casefold() + "\0" + ip)
        limit = 10 if purpose == "login" else 5
        with self._transaction() as session:
            row = session.scalar(select(AuthRateLimit).where(
                AuthRateLimit.key_hash == key, AuthRateLimit.purpose == purpose,
                AuthRateLimit.window_started_at > now - timedelta(minutes=15),
            ).order_by(AuthRateLimit.window_started_at.desc()).with_for_update())
            if row is None:
                session.add(AuthRateLimit(key_hash=key, purpose=purpose, window_started_at=now,
                                          attempt_count=1, updated_at=now))
            elif row.attempt_count >= limit:
                retry = max(1, math.ceil((aware(row.window_started_at) + timedelta(minutes=15) - now).total_seconds()))
                raise AuthError("rate_limited", 429, retry_after=retry)
            else:
                row.attempt_count += 1
                row.updated_at = now

    def _find_user(self, session: Session, normalized: str) -> LearningUser | None:
        return session.scalar(select(LearningUser).where(LearningUser.normalized_email == normalized).with_for_update())

    def _send_token(self, session: Session, user: LearningUser, purpose: str,
                    target_email: str | None = None) -> datetime:
        now = self.clock()
        # Supersession differs from consumption: superseded tokens are invalid,
        # while a consumed verification token reports token_already_used.
        for previous in session.scalars(select(AccountToken).where(
            AccountToken.user_id == user.id, AccountToken.purpose == purpose, AccountToken.used_at.is_(None),
        )):
            previous.expires_at = now
        raw, digest = new_opaque_token()
        expires = now + (timedelta(hours=24) if purpose == "verify_email" else timedelta(minutes=30))
        session.add(AccountToken(user_id=user.id, purpose=purpose, token_hash=digest,
                                 target_email=target_email, expires_at=expires, created_at=now))
        path = {"verify_email": "verify-email", "reset_password": "reset-password", "change_email": "confirm-email-change"}[purpose]
        message = MailMessage(to=target_email or user.email, template=purpose,
                              link=f"{self.settings.public_origin.rstrip('/')}/#/{path}?token={raw}", expires_at=expires)
        try:
            self.mail.send(message)
        except OSError:
            # Filesystem delivery failures must not disclose account existence.
            # Commit recoverable account/token state and sanitized evidence;
            # exception text can contain the recipient, raw token, or paths.
            session.add(SecurityAuditEvent(user_id=user.id, event="mail_delivery_failed",
                                           result="failure", created_at=now))
        return expires

    def _token(self, session: Session, raw: str, purpose: str, user_id: str | None = None) -> AccountToken:
        token = session.scalar(select(AccountToken).where(AccountToken.token_hash == hash_token(raw),
                                                          AccountToken.purpose == purpose).with_for_update())
        if token is None or (user_id is not None and token.user_id != user_id):
            raise AuthError("invalid_or_expired_token", 400)
        if token.used_at is not None:
            raise AuthError("token_already_used", 409) if purpose == "verify_email" else AuthError("invalid_or_expired_token", 400)
        if aware(token.expires_at) <= self.clock():
            raise AuthError("invalid_or_expired_token", 400)
        return token

    def register(self, email: str, password: str, nickname: str, ip: str) -> dict:
        display, normalized = clean_email(email)
        validate_password(password)
        nickname = nickname.strip()
        if not 1 <= len(nickname) <= 30 or any(unicodedata.category(char).startswith("C") for char in nickname):
            raise AuthError("validation_error", 422, "Invalid nickname")
        self.check_rate_limit("register", normalized, ip)
        # Hash even for known emails to avoid a cheap timing distinction.
        password_hash = hash_password(password)
        with self._transaction() as session:
            if self._find_user(session, normalized) is None:
                now = self.clock()
                user = LearningUser(id=f"usr_{uuid4().hex}", email=display, normalized_email=normalized,
                                    password_hash=password_hash, nickname=nickname, avatar_key="avatar_01",
                                    status="pending_verification", created_at=now, updated_at=now)
                session.add(user)
                session.flush()
                self._send_token(session, user, "verify_email")
        return {"accepted": True, "message": "如果该邮箱可以注册，我们已发送验证邮件。"}

    def verify_email(self, raw: str) -> LearningUser:
        with self._transaction() as session:
            token = self._token(session, raw, "verify_email")
            user = session.get(LearningUser, token.user_id)
            if user.status != "pending_verification":
                raise AuthError("invalid_or_expired_token", 400)
            token.used_at = self.clock()
            user.status = "active"
            user.email_verified_at = token.used_at
            user.updated_at = token.used_at
        return user

    def resend_verification(self, email: str, ip: str) -> dict:
        _, normalized = clean_email(email)
        self.check_rate_limit("resend_verification", normalized, ip)
        with self._transaction() as session:
            user = self._find_user(session, normalized)
            if user is not None and user.status == "pending_verification":
                self._send_token(session, user, "verify_email")
        return {"message": "対象のアカウントがある場合、確認メールを送信します。"}

    def login(self, email: str, password: str, ip: str, *, current_session: str | None = None) -> LoginResult:
        _, normalized = clean_email(email)
        self.check_rate_limit("login", normalized, ip)
        with self._transaction() as session:
            user = self._find_user(session, normalized)
            if user is None or not user.password_hash or not verify_password(user.password_hash, password):
                raise AuthError("invalid_credentials", 401)
            if user.status == "disabled":
                raise AuthError("account_disabled", 403)
            if user.status == "pending_verification" or user.email_verified_at is None:
                raise AuthError("email_not_verified", 403)
            now = self.clock()
            raw, digest = new_opaque_token()
            csrf, csrf_digest = new_opaque_token()
            # The user lock (and SQLite's write transaction) serializes capacity
            # checks across workers. An IP address is not a device identity.
            rows = list(session.scalars(select(UserSession).where(UserSession.user_id == user.id)
                        .order_by(UserSession.last_seen_at, UserSession.created_at, UserSession.id).with_for_update()))
            active = [item for item in rows if item.revoked_at is None and aware(item.expires_at) > now]
            match = re.fullmatch(r"([1-9][0-9]{0,18})\.([A-Za-z0-9_-]{43})", current_session or "")
            row = next((item for item in active if match and item.id == int(match[1])
                        and secrets.compare_digest(item.session_token_hash, hash_token(match[2]))), None)
            replaced = False
            if row is None:
                row = next((item for item in rows if item not in active), None)
            if row is None and len(active) >= self.MAX_DEVICE_SESSIONS:
                row = active[0]
                replaced = True
            if row is None:
                # Reusing an evicted selector retains precise replaced-session
                # errors without retaining the old credential.
                row = UserSession(id=secrets.randbelow(2**63 - 1) + 1, user_id=user.id)
                session.add(row)
            if replaced:
                session.add(SecurityAuditEvent(user_id=user.id, event="login_session_replaced", result="success", created_at=now))
            row.session_token_hash = digest
            row.csrf_token_hash = csrf_digest
            row.created_at = row.last_seen_at = now
            row.expires_at = now + timedelta(days=30)
            row.revoked_at = None
            result = LoginResult(user, f"{row.id}.{raw}", csrf, row.expires_at)
        return result

    def authenticate(self, credential: str | None) -> AuthContext:
        from .auth_context import AuthContext

        match = re.fullmatch(r"([1-9][0-9]{0,18})\.([A-Za-z0-9_-]{43})", credential or "")
        if match is None or int(match[1]) > 2**63 - 1:
            raise AuthError("unauthenticated", 401)
        with self._transaction() as session:
            row = session.get(UserSession, int(match[1]))
            if row is None or row.revoked_at is not None or aware(row.expires_at) <= self.clock():
                raise AuthError("unauthenticated", 401)
            if not secrets.compare_digest(row.session_token_hash, hash_token(match[2])):
                raise AuthError("session_replaced", 401)
            user = session.get(LearningUser, row.user_id)
            if user is None:
                raise AuthError("unauthenticated", 401)
            row.last_seen_at = self.clock()
        return AuthContext(user, row)

    def logout(self, context: AuthContext) -> None:
        with self._transaction() as session:
            # A concurrent new login must not be deleted by a stale request.
            session.execute(delete(UserSession).where(UserSession.id == context.session.id,
                            UserSession.session_token_hash == context.session.session_token_hash))

    def forgot_password(self, email: str, ip: str) -> dict:
        _, normalized = clean_email(email)
        self.check_rate_limit("forgot_password", normalized, ip)
        with self._transaction() as session:
            user = self._find_user(session, normalized)
            if user is not None and user.password_hash is not None:
                self._send_token(session, user, "reset_password")
        return {"message": "対象のアカウントがある場合、再設定メールを送信します。"}

    def revoke_authority_tokens(self, session, user_id):
        for token in session.scalars(select(AccountToken).where(
            AccountToken.user_id == user_id,
            AccountToken.purpose.in_(["reset_password", "change_email"]),
            AccountToken.used_at.is_(None),
        )):
            token.used_at = self.clock()

    def reset_password(self, raw: str, new_password: str, ip: str) -> dict:
        validate_password(new_password)
        with self.session_factory() as session:
            user = session.scalar(select(LearningUser).join(AccountToken, AccountToken.user_id == LearningUser.id).where(
                AccountToken.token_hash == hash_token(raw), AccountToken.purpose == "reset_password"))
            normalized = user.normalized_email if user else ""
        self.check_rate_limit("reset_password", normalized, ip)
        with self._transaction() as session:
            token = self._token(session, raw, "reset_password")
            user = session.get(LearningUser, token.user_id)
            user.password_hash = hash_password(new_password)
            token.used_at = user.updated_at = self.clock()
            self.revoke_authority_tokens(session, user.id)
            session.execute(delete(UserSession).where(UserSession.user_id == user.id))
            session.add(SecurityAuditEvent(user_id=user.id, event="password_reset", result="success", created_at=self.clock()))
        return {"message": "パスワードを更新しました。再度ログインしてください。"}

    def request_email_change(self, user_id: str, email: str, password: str, ip: str) -> dict:
        display, normalized = clean_email(email)
        self.check_rate_limit("change_email", normalized, ip)
        with self._transaction() as session:
            user = session.get(LearningUser, user_id)
            self._require_active(user)
            if not verify_password(user.password_hash or "", password):
                raise AuthError("invalid_password", 403)
            if self._find_user(session, normalized) is not None:
                raise AuthError("email_in_use", 409)
            expires = self._send_token(session, user, "change_email", display)
        return {"message": "新しいメールアドレスに確認リンクを送信しました。",
                "pending_email": display[0] + "***@" + display.rsplit("@", 1)[1], "expires_at": expires.isoformat()}

    def confirm_email_change(self, user_id: str, raw: str) -> LearningUser:
        with self._transaction() as session:
            token = self._token(session, raw, "change_email", user_id)
            user = session.get(LearningUser, user_id)
            self._require_active(user)
            display, normalized = clean_email(token.target_email)
            if self._find_user(session, normalized) is not None:
                raise AuthError("email_in_use", 409)
            user.email, user.normalized_email = display, normalized
            token.used_at = user.updated_at = user.email_verified_at = self.clock()
            self.revoke_authority_tokens(session, user.id)
            session.add(SecurityAuditEvent(user_id=user.id, event="email_changed", result="success", created_at=self.clock()))
        return user

    @staticmethod
    def _require_active(user: LearningUser | None) -> None:
        if user is None:
            raise AuthError("unauthenticated", 401)
        if user.status == "disabled":
            raise AuthError("account_disabled", 403)
        if user.status == "pending_deletion":
            raise AuthError("account_pending_deletion", 403)
        if user.status != "active" or user.email_verified_at is None:
            raise AuthError("email_not_verified", 403)
