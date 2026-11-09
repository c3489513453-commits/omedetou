"""Real session credentials for learning API tests (no guard overrides)."""

from datetime import datetime, timedelta, timezone
from omedetou_admin.auth_crypto import new_opaque_token
from omedetou_admin.models import LearningUser, UserSession


def authenticate(client, user_id="learner-a"):
    now = datetime.now(timezone.utc)
    token, token_hash = new_opaque_token()
    csrf, csrf_hash = new_opaque_token()
    with client.app.state.session_factory.begin() as db:
        if db.get(LearningUser, user_id) is None:
            db.add(LearningUser(id=user_id, status="active", email_verified_at=now))
            db.flush()
        row = UserSession(user_id=user_id, session_token_hash=token_hash,
                          csrf_token_hash=csrf_hash, expires_at=now + timedelta(days=1))
        db.add(row)
        db.flush()
        credential = f"{row.id}.{token}"
    client.cookies.set("omedetou_session", credential)
    client.cookies.set("omedetou_csrf", csrf)
    client.headers["X-CSRF-Token"] = csrf
    return user_id
