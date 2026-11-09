"""Session identity and request guards shared by account and learning routes."""

from dataclasses import dataclass
import secrets

from fastapi import Request

from .auth_crypto import hash_token
from .auth_service import AuthError, AuthService
from .models import LearningUser, UserSession


@dataclass(frozen=True)
class AuthContext:
    user: LearningUser
    session: UserSession


def require_user(request: Request) -> AuthContext:
    context = request.app.state.auth_service.authenticate(request.cookies.get("omedetou_session"))
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        cookie = request.cookies.get("omedetou_csrf", "")
        header = request.headers.get("X-CSRF-Token", "")
        origin = request.headers.get("Origin")
        settings = request.app.state.settings
        allowed_origins = {settings.public_origin.rstrip('/'), *settings.additional_public_origins}
        if (not cookie or not header
                or not secrets.compare_digest(cookie.encode(), header.encode())
                or not secrets.compare_digest(hash_token(cookie), context.session.csrf_token_hash)
                or (origin is not None and origin not in allowed_origins)):
            raise AuthError("csrf_failed", 403)
    if context.user.status == "disabled":
        raise AuthError("account_disabled", 403)
    if context.user.status == "pending_verification" or context.user.email_verified_at is None:
        raise AuthError("email_not_verified", 403)
    if context.user.status == "pending_deletion" and (request.method, request.url.path) not in {
        ("GET", "/api/me"), ("POST", "/api/me/cancel-deletion"), ("POST", "/api/auth/logout"),
    }:
        raise AuthError("account_pending_deletion", 403)
    return context


def require_active_verified_user(request: Request) -> AuthContext:
    context = require_user(request)
    AuthService._require_active(context.user)
    return context
