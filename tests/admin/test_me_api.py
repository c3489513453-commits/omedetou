import pytest
from fastapi.testclient import TestClient

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from test_auth_service import PASSWORD, mail_tokens, register_active


DEFAULTS = {"sound_enabled": True, "volume": 70, "show_reading": True,
            "autoplay_title_audio": False, "autoplay_example_audio": False, "theme": "system"}


@pytest.fixture
def me(runtime_root):
    app = create_app(Settings.from_env(runtime_root))
    user = register_active(app.state.auth_service)
    with TestClient(app) as client:
        client.post("/api/auth/login", json={"email": user.email, "password": PASSWORD})
        client.headers["X-CSRF-Token"] = client.cookies["omedetou_csrf"]
        yield app, client


def test_current_user_masks_email_and_never_returns_secrets(me):
    _, client = me
    response = client.get("/api/me")
    assert response.status_code == 200
    user = response.json()["user"]
    assert user["masked_email"] == "T***@example.com"
    assert user["deletion_requested_at"] is None
    assert user["created_at"].endswith("+00:00") and user["updated_at"].endswith("+00:00")
    assert "hash" not in response.text and "csrf" not in response.text
    client.cookies.clear()
    assert client.get("/api/me").status_code == 401


@pytest.mark.parametrize("avatar", [f"avatar_0{i}" for i in range(1, 7)])
def test_profile_accepts_allowed_avatars_and_trims_nickname(me, avatar):
    _, client = me
    response = client.patch("/api/me/profile", json={"nickname": " 次郎 ", "avatar_key": avatar})
    assert response.status_code == 200
    assert response.json()["user"]["nickname"] == "次郎"
    assert client.get("/api/me").json()["user"]["avatar_key"] == avatar


@pytest.mark.parametrize("body", [{"nickname": " "}, {"nickname": "a" * 31}, {"nickname": "a\x00b"},
    {"avatar_key": "avatar_07"}, {"nickname": None}, {"user_id": "another"}, {}])
def test_profile_rejects_invalid_or_owner_fields(me, body):
    _, client = me
    response = client.patch("/api/me/profile", json=body)
    assert response.status_code == 422 and response.json()["code"] == "validation_error"


def test_preferences_defaults_updates_and_summary_contract(me):
    _, client = me
    result = client.get("/api/me/preferences")
    assert result.status_code == 200
    values = result.json()["preferences"]
    assert values.pop("updated_at").endswith("+00:00")
    assert values == DEFAULTS
    for volume in (0, 100):
        replacement = {**DEFAULTS, "volume": volume, "theme": "light", "show_reading": False}
        assert client.put("/api/me/preferences", json=replacement).status_code == 200
        saved = client.get("/api/me/preferences").json()["preferences"]
        saved.pop("updated_at")
        assert saved == replacement
    assert client.get("/api/me/summary").json() == {"cumulative_learning_days": 0, "puzzle_reward_count": 0, "memorized_grammar_count": 0}


@pytest.mark.parametrize("changes", [{"volume": -1}, {"volume": 101}, {"volume": 1.5}, {"volume": True},
    {"theme": "dark"}, {"sound_enabled": 1}, {"user_id": "other"}])
def test_invalid_preferences_are_rejected(me, changes):
    _, client = me
    response = client.put("/api/me/preferences", json={**DEFAULTS, **changes})
    assert response.status_code == 422 and response.json()["code"] == "validation_error"


def test_sensitive_routes_require_csrf_and_pending_session_is_restricted(me):
    _, client = me
    mutations = [("patch", "profile", {"nickname": "next"}), ("put", "preferences", DEFAULTS),
        ("post", "change-email", {"email": "new@example.com", "password": PASSWORD}),
        ("post", "confirm-email-change", {"token": "bad"}),
        ("post", "change-password", {"current_password": PASSWORD, "new_password": "different password"}),
        ("post", "clear-learning-data", {"password": PASSWORD, "confirm": True}),
        ("post", "request-deletion", {"password": PASSWORD, "confirm": True}),
        ("post", "cancel-deletion", {"confirm": True})]
    for method, route, body in mutations:
        response = getattr(client, method)("/api/me/" + route, json=body, headers={"X-CSRF-Token": "wrong"})
        assert response.status_code == 403 and response.json()["code"] == "csrf_failed"
    assert client.post("/api/me/request-deletion", json={"password": PASSWORD, "confirm": True}).status_code == 202
    assert client.get("/api/me").json()["user"]["status"] == "pending_deletion"
    for method, route, body in mutations[:-1]:
        response = getattr(client, method)("/api/me/" + route, json=body)
        assert response.status_code == 403 and response.json()["code"] == "account_pending_deletion"
    for route in ("preferences", "summary"):
        assert client.get("/api/me/" + route).status_code == 403
    assert client.post("/api/me/cancel-deletion", json={"confirm": True}).status_code == 200
    assert client.get("/api/me/summary").status_code == 200


def test_email_change_and_password_change_reuse_auth_and_revoke_session(me):
    app, client = me
    response = client.post("/api/me/change-email", json={"email": "new@example.com", "password": PASSWORD})
    assert response.status_code == 202 and response.json()["pending_email"] == "n***@example.com"
    assert client.get("/api/me").json()["user"]["email"] == "Taro@example.com"
    token = mail_tokens(app.state.auth_service, "change_email")[-1]
    response = client.post("/api/me/confirm-email-change", json={"token": token})
    assert response.status_code == 200 and response.json()["user"]["email"] == "new@example.com"
    response = client.post("/api/me/change-password", json={"current_password": "wrong", "new_password": "different password"})
    assert response.status_code == 403 and response.json()["code"] == "invalid_password"
    response = client.post("/api/me/change-password", json={"current_password": PASSWORD, "new_password": "different password"})
    assert response.status_code == 200 and not client.cookies
    assert client.get("/api/me").status_code == 401
    assert client.post("/api/auth/login", json={"email": "new@example.com", "password": "different password"}).status_code == 200


@pytest.mark.parametrize("route", ["clear-learning-data", "request-deletion"])
def test_destructive_route_password_and_confirmation_errors(me, route):
    _, client = me
    for body, status, code in [({"password": "wrong", "confirm": True}, 403, "invalid_password"),
                              ({"password": PASSWORD}, 422, "confirmation_required"),
                              ({"password": PASSWORD, "confirm": False}, 422, "confirmation_required")]:
        response = client.post("/api/me/" + route, json=body)
        assert response.status_code == status and response.json()["code"] == code
