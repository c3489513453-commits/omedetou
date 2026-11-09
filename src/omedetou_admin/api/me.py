from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import Field

from .auth import Body, TokenBody, clear_auth_cookies, client_ip
from ..auth_context import AuthContext, require_active_verified_user, require_user
from ..auth_service import aware, user_payload


router = APIRouter(prefix="/api/me", tags=["account"])


class ProfileBody(Body):
    nickname: str | None = Field(default=None, max_length=1024)
    avatar_key: str | None = Field(default=None, max_length=32)


class PreferencesBody(Body):
    sound_enabled: bool
    volume: int = Field(ge=0, le=100)
    show_reading: bool
    autoplay_title_audio: bool
    autoplay_example_audio: bool
    theme: Literal["system", "light"]


class EmailChangeBody(Body):
    email: str = Field(max_length=1024)
    password: str = Field(max_length=128)


class PasswordChangeBody(Body):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


class ConfirmBody(Body):
    confirm: bool = False


class DestructiveBody(ConfirmBody):
    password: str = Field(max_length=128)


@router.get("")
def me(request: Request, response: Response, context: AuthContext = Depends(require_user)):
    response.headers["Cache-Control"] = "no-store"
    return request.app.state.account_service.get_user(context.user.id)


@router.patch("/profile")
def profile(body: ProfileBody, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    return request.app.state.account_service.update_profile(context.user.id, body.model_dump(exclude_unset=True))


@router.get("/preferences")
def preferences(request: Request, context: AuthContext = Depends(require_active_verified_user)):
    return request.app.state.account_service.preferences(context.user.id)


@router.put("/preferences")
def save_preferences(body: PreferencesBody, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    return request.app.state.account_service.update_preferences(context.user.id, body.model_dump())


@router.get("/summary")
def summary(request: Request, context: AuthContext = Depends(require_active_verified_user)):
    return request.app.state.account_service.summary(context.user.id)


@router.post("/change-email", status_code=202)
def change_email(body: EmailChangeBody, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    return request.app.state.auth_service.request_email_change(context.user.id, body.email, body.password, client_ip(request))


@router.post("/confirm-email-change")
def confirm_email_change(body: TokenBody, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    user = request.app.state.auth_service.confirm_email_change(context.user.id, body.token)
    payload = user_payload(user)
    return {"user": {"id": user.id, "email": user.email, "masked_email": payload["masked_email"],
                     "updated_at": aware(user.updated_at).isoformat()}, "message": "メールアドレスを変更しました。"}


@router.post("/change-password")
def change_password(body: PasswordChangeBody, request: Request, response: Response,
                    context: AuthContext = Depends(require_active_verified_user)):
    result = request.app.state.account_service.change_password(context.user.id, body.current_password, body.new_password)
    clear_auth_cookies(response, request)
    return result


@router.post("/clear-learning-data")
def clear_learning_data(body: DestructiveBody, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    return request.app.state.account_service.clear_learning_data(context.user.id, body.password, body.confirm)


@router.post("/request-deletion", status_code=202)
def request_deletion(body: DestructiveBody, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    return request.app.state.account_service.request_deletion(context.user.id, body.password, body.confirm)


@router.post("/cancel-deletion")
def cancel_deletion(body: ConfirmBody, request: Request, context: AuthContext = Depends(require_user)):
    return request.app.state.account_service.cancel_deletion(context.user.id, body.confirm)
