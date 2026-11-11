"""Current-account operations using the canonical learning identity."""

from dataclasses import dataclass
from datetime import datetime, timedelta
import json
import logging
import unicodedata
from urllib.parse import parse_qs, urlsplit

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.exc import SQLAlchemyError

from .auth_crypto import hash_password, hash_token, verify_password
from .auth_service import AuthError, AuthService, aware, user_payload, validate_password
from .comprehensive import memorized_unit_ids
from .models import ComprehensiveRound, GrammarFavorite
from .models import (AccountToken, LearningDaySummary, LearningUser, PracticeSession,
                     PracticeSessionItem, PuzzleReward, SecurityAuditEvent, UserPreference,
                     UserPuzzleProgress, UserSession, UserWrongAnswer)


PREFERENCE_DEFAULTS = {
    "sound_enabled": True, "volume": 70, "show_reading": True,
    "autoplay_title_audio": False, "autoplay_example_audio": False, "theme": "system",
}
DELETION_DELAY = timedelta(days=14)
ADMIN_AUDIT_EVENTS = {
    "login_session_replaced", "mail_delivery_failed", "password_reset", "email_changed",
    "password_changed", "learning_data_cleared", "account_deletion_requested",
    "account_deletion_cancelled", "admin_user_disabled", "admin_user_restored",
}
logger = logging.getLogger(__name__)


DeletionCursor = tuple[datetime, str]


@dataclass(frozen=True)
class DeletionBatchResult:
    finalized_count: int
    cursor: DeletionCursor | None


class AccountService:
    def __init__(self, auth: AuthService):
        self.auth = auth

    def _user(self, db, user_id, *, active=True):
        user = db.scalar(select(LearningUser).where(LearningUser.id == user_id).with_for_update())
        if user is None:
            raise AuthError("unauthenticated", 401)
        if active or user.status != "pending_deletion":
            self.auth._require_active(user)
        return user

    @staticmethod
    def _confirm(confirm):
        if confirm is not True:
            raise AuthError("confirmation_required", 422)

    @staticmethod
    def _password(user, password):
        if not verify_password(user.password_hash or "", password):
            raise AuthError("invalid_password", 403)

    def _audit(self, db, user_id, event):
        db.add(SecurityAuditEvent(user_id=user_id, event=event, result="success", created_at=self.auth.clock()))

    def get_user(self, user_id):
        with self.auth._transaction() as db:
            user = self._user(db, user_id, active=False)
            payload = user_payload(user)
            payload.update(created_at=aware(user.created_at).isoformat(), updated_at=aware(user.updated_at).isoformat(),
                           deletion_requested_at=aware(user.deletion_requested_at).isoformat() if user.deletion_requested_at else None)
            return {"user": payload}

    @staticmethod
    def _admin_payload(user):
        payload = user_payload(user)
        payload.update(created_at=aware(user.created_at).isoformat(),
                       updated_at=aware(user.updated_at).isoformat(),
                       deletion_requested_at=aware(user.deletion_requested_at).isoformat()
                       if user.deletion_requested_at else None)
        return payload

    @staticmethod
    def _admin_user(db, user_id):
        user = db.scalar(select(LearningUser).where(LearningUser.id == user_id).with_for_update())
        if user is None:
            raise AuthError("user_not_found", 404)
        return user

    def admin_list_users(self, *, q=None, status=None, page=1, page_size=50):
        with self.auth.session_factory() as db:
            query = select(LearningUser)
            if status is not None:
                query = query.where(LearningUser.status == status)
            if q and (term := q.strip().casefold()):
                # SQLite lower() is ASCII-only. Search just these public fields
                # with Unicode casefolding and treat SQL wildcards literally.
                candidates = db.execute(query.with_only_columns(
                    LearningUser.id, LearningUser.email, LearningUser.nickname)).all()
                ids = [identifier for identifier, email, nickname in candidates
                       if term in (email or "").casefold() or term in (nickname or "").casefold()]
                query = query.where(LearningUser.id.in_(ids))
            total = db.scalar(select(func.count()).select_from(query.subquery()))
            users = db.scalars(query.order_by(LearningUser.created_at, LearningUser.id)
                               .offset((page - 1) * page_size).limit(page_size))
            return {"items": [self._admin_payload(user) for user in users],
                    "page": page, "page_size": page_size, "total": total}

    def admin_user_detail(self, user_id):
        with self.auth.session_factory() as db:
            user = self._admin_user(db, user_id)
            events = db.scalars(select(SecurityAuditEvent).where(
                SecurityAuditEvent.user_id == user_id,
                SecurityAuditEvent.event.in_(ADMIN_AUDIT_EVENTS),
                SecurityAuditEvent.result.in_({"success", "failure"}),
            ).order_by(SecurityAuditEvent.created_at.desc(), SecurityAuditEvent.id.desc()).limit(20))
            return {"user": self._admin_payload(user), "recent_security_events": [
                {"event": event.event, "result": event.result, "created_at": aware(event.created_at).isoformat()}
                for event in events
            ]}

    def admin_disable_user(self, user_id):
        with self.auth._transaction() as db:
            user = self._admin_user(db, user_id)
            if user.status not in {"active", "pending_verification"}:
                raise AuthError("invalid_state", 409)
            now = self.auth.clock()
            user.status, user.updated_at = "disabled", now
            db.execute(delete(UserSession).where(UserSession.user_id == user_id))
            self._audit(db, user_id, "admin_user_disabled")
            return {"user_id": user_id, "status": user.status, "disabled_at": now.isoformat()}

    def admin_restore_user(self, user_id):
        with self.auth._transaction() as db:
            user = self._admin_user(db, user_id)
            if user.status != "disabled":
                raise AuthError("invalid_state", 409)
            now = self.auth.clock()
            user.status = "active" if user.email_verified_at else "pending_verification"
            user.updated_at = now
            self._audit(db, user_id, "admin_user_restored")
            return {"user_id": user_id, "status": user.status, "restored_at": now.isoformat()}

    def update_profile(self, user_id, fields):
        if not fields or set(fields) - {"nickname", "avatar_key"}:
            raise AuthError("validation_error", 422)
        fields = dict(fields)
        if "nickname" in fields:
            nickname = fields["nickname"]
            if not isinstance(nickname, str):
                raise AuthError("validation_error", 422)
            nickname = nickname.strip()
            if not 1 <= len(nickname) <= 30 or any(unicodedata.category(char).startswith("C") for char in nickname):
                raise AuthError("validation_error", 422, "Invalid nickname")
            fields["nickname"] = nickname
        if "avatar_key" in fields and fields["avatar_key"] not in {f"avatar_0{i}" for i in range(1, 7)}:
            raise AuthError("validation_error", 422)
        with self.auth._transaction() as db:
            user = self._user(db, user_id)
            for key, value in fields.items():
                setattr(user, key, value)
            user.updated_at = self.auth.clock()
            return {"user": {"id": user.id, "nickname": user.nickname, "avatar_key": user.avatar_key,
                             "updated_at": aware(user.updated_at).isoformat()}}

    @staticmethod
    def _preferences(row, fallback_time):
        values = {key: getattr(row, key) for key in PREFERENCE_DEFAULTS} if row else dict(PREFERENCE_DEFAULTS)
        values["updated_at"] = aware(row.updated_at if row else fallback_time).isoformat()
        return {"preferences": values}

    def preferences(self, user_id):
        with self.auth._transaction() as db:
            user = self._user(db, user_id)
            return self._preferences(db.get(UserPreference, user_id), user.created_at)

    def update_preferences(self, user_id, values):
        if (set(values) != set(PREFERENCE_DEFAULTS) or type(values["volume"]) is not int
                or not 0 <= values["volume"] <= 100 or values["theme"] not in {"system", "light"}
                or any(type(values[key]) is not bool for key in PREFERENCE_DEFAULTS if key not in {"volume", "theme"})):
            raise AuthError("validation_error", 422)
        with self.auth._transaction() as db:
            self._user(db, user_id)
            row = db.get(UserPreference, user_id)
            if row is None:
                row = UserPreference(user_id=user_id)
                db.add(row)
            for key, value in values.items():
                setattr(row, key, value)
            row.updated_at = self.auth.clock()
            return self._preferences(row, row.updated_at)

    @staticmethod
    def _summary(db, user_id):
        days = db.scalar(select(func.count()).select_from(LearningDaySummary).where(
            LearningDaySummary.user_id == user_id,
            or_(LearningDaySummary.qualified_by_count.is_(True), LearningDaySummary.qualified_by_reward.is_(True))))
        rewards = db.scalar(select(func.count()).select_from(PuzzleReward).where(PuzzleReward.user_id == user_id))
        memorized = set()
        for state in db.scalars(select(ComprehensiveRound.state).where(ComprehensiveRound.user_id == user_id)):
            memorized.update(memorized_unit_ids(state))
        return {"cumulative_learning_days": days, "puzzle_reward_count": rewards,
                "memorized_grammar_count": len(memorized)}

    def summary(self, user_id):
        with self.auth._transaction() as db:
            self._user(db, user_id)
            return self._summary(db, user_id)

    def change_password(self, user_id, current_password, new_password):
        validate_password(new_password)
        with self.auth._transaction() as db:
            user = self._user(db, user_id)
            self._password(user, current_password)
            user.password_hash = hash_password(new_password)
            self.auth.revoke_authority_tokens(db, user_id)
            user.updated_at = self.auth.clock()
            db.execute(delete(UserSession).where(UserSession.user_id == user_id))
            self._audit(db, user_id, "password_changed")
        return {"message": "パスワードを変更しました。再度ログインしてください。"}

    @staticmethod
    def _delete_practice(db, user_id):
        from .models import ComprehensiveRound
        comprehensive_count = db.execute(delete(ComprehensiveRound).where(ComprehensiveRound.user_id == user_id)).rowcount
        sessions = select(PracticeSession.id).where(PracticeSession.user_id == user_id)
        db.execute(delete(PracticeSessionItem).where(PracticeSessionItem.session_id.in_(sessions)),
                   execution_options={"synchronize_session": False})
        # The migrated FK clears reward source links while preserving rewards.
        return comprehensive_count + db.execute(delete(PracticeSession).where(PracticeSession.user_id == user_id)).rowcount

    def clear_learning_data(self, user_id, password, confirm):
        self._confirm(confirm)
        with self.auth._transaction() as db:
            user = self._user(db, user_id)
            self._password(user, password)
            sessions = self._delete_practice(db, user_id)
            wrong = db.execute(delete(UserWrongAnswer).where(UserWrongAnswer.user_id == user_id)).rowcount
            ordinary = db.execute(delete(LearningDaySummary).where(
                LearningDaySummary.user_id == user_id, LearningDaySummary.qualified_by_reward.is_(False))).rowcount
            retained = db.execute(update(LearningDaySummary).where(LearningDaySummary.user_id == user_id).values(
                completed_questions=0, qualified_by_count=False)).rowcount
            summary = self._summary(db, user_id)
            self._audit(db, user_id, "learning_data_cleared")
            return {"message": "学習データを削除しました。",
                    "deleted": {"practice_sessions": sessions, "wrong_answers": wrong, "ordinary_learning_days": ordinary},
                    "preserved": {"account": True, "preferences": True, "puzzle_rewards": summary["puzzle_reward_count"],
                                  "reward_qualified_days": retained},
                    "cumulative_learning_days": summary["cumulative_learning_days"]}

    def request_deletion(self, user_id, password, confirm):
        self._confirm(confirm)
        with self.auth._transaction() as db:
            user = self._user(db, user_id, active=False)
            self._password(user, password)
            if user.status == "pending_deletion":
                raise AuthError("deletion_already_pending", 409)
            now = self.auth.clock()
            user.status = "pending_deletion"
            user.deletion_requested_at = user.updated_at = now
            self._audit(db, user_id, "account_deletion_requested")
            return {"status": user.status, "deletion_requested_at": now.isoformat(),
                    "deletion_scheduled_at": (now + DELETION_DELAY).isoformat(),
                    "cancel_endpoint": "/api/me/cancel-deletion"}

    def cancel_deletion(self, user_id, confirm):
        self._confirm(confirm)
        with self.auth._transaction() as db:
            user = self._user(db, user_id, active=False)
            if user.status != "pending_deletion" or user.deletion_requested_at is None:
                raise AuthError("no_pending_deletion", 409)
            if aware(user.deletion_requested_at) + DELETION_DELAY <= self.auth.clock():
                raise AuthError("deletion_window_expired", 410)
            user.status, user.deletion_requested_at = "active", None
            user.updated_at = self.auth.clock()
            self._audit(db, user_id, "account_deletion_cancelled")
            return {"status": "active", "deletion_requested_at": None, "message": "アカウントの削除申請を取り消しました。"}

    def _purge_account_mail(self, db, user):
        hashes = set(db.scalars(select(AccountToken.token_hash).where(AccountToken.user_id == user.id)))
        root = self.auth.mail.outbox_root
        for path in root.glob("mail_*.json"):
            # Do not follow a symlink outside the configured private outbox.
            if path.is_symlink():
                continue
            message = json.loads(path.read_text(encoding="utf-8"))
            link = message.get("text", "").split("確認リンク: ", 1)[-1]
            fragment = urlsplit(link).fragment
            token = parse_qs(fragment.partition("?")[2]).get("token", [""])[0]
            # Email addresses may be reassigned; only token ownership identifies
            # this account's mail, including historical used/expired tokens.
            if hash_token(token) in hashes:
                path.unlink(missing_ok=True)

    def finalize_due(self, *, limit=100, should_stop=None,
                     cursor: DeletionCursor | None = None) -> DeletionBatchResult:
        """Attempt at most limit accounts after cursor, wrapping when exhausted."""
        if not 1 <= limit <= 1000:
            raise ValueError("Finalization batch must contain 1 to 1000 accounts")
        cutoff = self.auth.clock() - DELETION_DELAY
        with self.auth.session_factory() as db:
            query = select(LearningUser.deletion_requested_at, LearningUser.id).where(
                LearningUser.status == "pending_deletion", LearningUser.deletion_requested_at <= cutoff
            ).order_by(LearningUser.deletion_requested_at, LearningUser.id)
            after_cursor = query
            if cursor is not None:
                after_cursor = query.where(or_(
                    LearningUser.deletion_requested_at > cursor[0],
                    (LearningUser.deletion_requested_at == cursor[0]) & (LearningUser.id > cursor[1]),
                ))
            candidates = db.execute(after_cursor.limit(limit)).all()
            if not candidates and cursor is not None:
                candidates = db.execute(query.limit(limit)).all()
        if not candidates:
            return DeletionBatchResult(0, None)
        count = 0
        next_cursor = cursor
        for requested_at, user_id in candidates:
            if should_stop is not None and should_stop():
                break
            try:
                count += self._finalize_account(user_id, cutoff)
            except (OSError, SQLAlchemyError, json.JSONDecodeError):
                # Keep ownership for retry and continue the bounded batch. Never
                # include identifiers, mail paths, SQL parameters, or tokens.
                logger.warning("Account deletion failed; retry scheduled")
            # Failed accounts must not occupy every future bounded pass. They
            # are retried after the cursor reaches the end and wraps around.
            next_cursor = (aware(requested_at), user_id)
        return DeletionBatchResult(count, next_cursor)

    def _finalize_account(self, user_id, cutoff):
        with self.auth._transaction() as db:
            user = db.scalar(select(LearningUser).where(LearningUser.id == user_id).with_for_update())
            if (user is None or user.status != "pending_deletion" or user.deletion_requested_at is None
                    or aware(user.deletion_requested_at) > cutoff):
                return 0
            # Remove mail first: I/O failure leaves DB ownership available for retry.
            self._purge_account_mail(db, user)
            db.execute(delete(PuzzleReward).where(PuzzleReward.user_id == user_id))
            db.execute(delete(UserPuzzleProgress).where(UserPuzzleProgress.user_id == user_id))
            self._delete_practice(db, user_id)
            for model in (GrammarFavorite, LearningDaySummary, UserWrongAnswer, UserPreference, AccountToken, UserSession):
                db.execute(delete(model).where(model.user_id == user_id))
            db.execute(update(SecurityAuditEvent).where(SecurityAuditEvent.user_id == user_id).values(user_id=None))
            self._audit(db, None, "account_deletion_finalized")
            db.delete(user)
        return 1
