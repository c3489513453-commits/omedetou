import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "docs" / "backend" / "contracts"


def test_account_and_user_data_contracts_freeze_shared_interfaces():
    account_path = CONTRACTS / "account-auth-api.md"
    learning_data_path = CONTRACTS / "user-learning-data.md"

    assert account_path.is_file()
    assert learning_data_path.is_file()

    account = account_path.read_text(encoding="utf-8")
    learning_data = learning_data_path.read_text(encoding="utf-8")
    combined = account + "\n" + learning_data

    for state in (
        "pending_verification",
        "active",
        "disabled",
        "pending_deletion",
    ):
        assert state in combined

    for endpoint in (
        "/api/auth/register",
        "/api/auth/verify-email",
        "/api/auth/resend-verification",
        "/api/auth/login",
        "/api/auth/logout",
        "/api/auth/forgot-password",
        "/api/auth/reset-password",
        "/api/me",
        "/api/me/profile",
        "/api/me/change-email",
        "/api/me/confirm-email-change",
        "/api/me/change-password",
        "/api/me/preferences",
        "/api/me/summary",
        "/api/me/clear-learning-data",
        "/api/me/request-deletion",
        "/api/me/cancel-deletion",
        "/api/users?q=&status=&page=&page_size=",
        "/api/users/{user_id}",
        "/api/users/{user_id}/disable",
        "/api/users/{user_id}/restore",
        "/api/dev-mail",
        "/api/dev-mail/{message_id}",
    ):
        assert endpoint in combined

    for contract_term in (
        "card_id + usage_index",
        "exercise_id",
        "three active device sessions",
        "earned puzzle rewards, and reward-qualified days",
        "omedetou_session",
        "X-CSRF-Token",
    ):
        assert contract_term in combined

    assert "`puzzle_rewards.practice_session_id` nullable with `ON DELETE SET NULL`" in learning_data
    assert "`completed_questions=0`, `qualified_by_count=false`" in learning_data


def test_pending_deletion_login_has_a_restricted_recovery_session():
    account = (CONTRACTS / "account-auth-api.md").read_text(encoding="utf-8")

    assert "pending-deletion users can log in successfully" in account.lower()
    assert "atomically replaces the least recently used one" in account
    assert "POST /api/me/cancel-deletion" in account
    assert "POST /api/auth/logout" in account
    assert "only `GET /api/me`, `POST /api/me/cancel-deletion`, and `POST /api/auth/logout`" in account
    assert "profile, preference, and learning calls remain blocked" in account


def test_csrf_uses_hash_stored_double_submit_cookie():
    account = (CONTRACTS / "account-auth-api.md").read_text(encoding="utf-8")
    me_section = account.split("### `GET /api/me`", maxsplit=1)[1].split(
        "### `PATCH /api/me/profile`", maxsplit=1
    )[0]

    assert "omedetou_csrf" in account
    assert "Store only its hash in `UserSession`" in account
    assert "cookie/header equality" in account
    assert "javascript reads the csrf cookie" in account.lower()
    assert "echoes its value in `x-csrf-token`" in account.lower()
    assert '"csrf_token"' not in me_section
    assert "does not recover or return the raw csrf value" in me_section.lower()


def test_registration_response_does_not_disclose_account_data():
    account = (CONTRACTS / "account-auth-api.md").read_text(encoding="utf-8")
    registration = account.split("### `POST /api/auth/register`", maxsplit=1)[1].split(
        "### `POST /api/auth/verify-email`", maxsplit=1
    )[0]

    assert "Response `202`, identical for new and already-known normalized email addresses." in registration
    response_json = registration.split("Response `202`", maxsplit=1)[1].split("```json\n", maxsplit=1)[1].split(
        "\n```", maxsplit=1
    )[0]
    response = json.loads(response_json)
    assert response.keys() == {"accepted", "message"}
    assert response["accepted"] is True
    assert response["message"]
    assert "user id, nickname, status, or timestamps" in registration
