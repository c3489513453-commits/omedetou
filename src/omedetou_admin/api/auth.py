from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from ..auth_context import AuthContext, require_user
from ..auth_service import user_payload


router = APIRouter(prefix="/api/auth", tags=["authentication"])


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class EmailBody(Body):
    email: str = Field(max_length=1024)


class RegisterBody(EmailBody):
    password: str = Field(min_length=10, max_length=128)
    nickname: str = Field(max_length=1024)


class LoginBody(EmailBody):
    password: str = Field(max_length=128)
    remember_me: bool = False


class TokenBody(Body):
    token: str = Field(max_length=512)


class ResetBody(TokenBody):
    new_password: str = Field(min_length=10, max_length=128)


def client_ip(request: Request) -> str:
    # Forwarded headers must not let callers choose their rate-limit identity.
    return request.client.host if request.client else "unknown"


def clear_auth_cookies(response: Response, request: Request) -> None:
    secure = request.app.state.settings.public_origin.lower().startswith("https://")
    response.delete_cookie("omedetou_session", httponly=True, secure=secure, samesite="lax")
    response.delete_cookie("omedetou_csrf", secure=secure, samesite="lax")


@router.post("/register", status_code=202)
def register(body: RegisterBody, request: Request):
    return request.app.state.auth_service.register(body.email, body.password, body.nickname, client_ip(request))


@router.post("/verify-email")
def verify_email(body: TokenBody, request: Request):
    user = request.app.state.auth_service.verify_email(body.token)
    return {"message": "メールアドレスを確認しました。ログインしてください。", "user": user_payload(user)}


@router.post("/resend-verification", status_code=202)
def resend_verification(body: EmailBody, request: Request):
    return request.app.state.auth_service.resend_verification(body.email, client_ip(request))


@router.post("/login")
def login(body: LoginBody, request: Request, response: Response):
    result = request.app.state.auth_service.login(body.email, body.password, client_ip(request),
                                                 current_session=request.cookies.get("omedetou_session"))
    secure = request.app.state.settings.public_origin.lower().startswith("https://")
    max_age = 30 * 24 * 60 * 60 if body.remember_me else None
    response.set_cookie("omedetou_session", result.session_token, httponly=True, secure=secure,
                        samesite="lax", max_age=max_age)
    response.set_cookie("omedetou_csrf", result.csrf_token, secure=secure, samesite="lax", max_age=max_age)
    response.headers["Cache-Control"] = "no-store"
    return {"user": user_payload(result.user), "expires_at": result.expires_at.isoformat()}


@router.post("/logout")
def logout(request: Request, response: Response, context: AuthContext = Depends(require_user)):
    request.app.state.auth_service.logout(context)
    clear_auth_cookies(response, request)
    return {"message": "ログアウトしました。"}


@router.post("/forgot-password", status_code=202)
def forgot_password(body: EmailBody, request: Request):
    return request.app.state.auth_service.forgot_password(body.email, client_ip(request))


@router.post("/reset-password")
def reset_password(body: ResetBody, request: Request):
    return request.app.state.auth_service.reset_password(body.token, body.new_password, client_ip(request))
