from datetime import timedelta
from threading import Event
from pathlib import Path

from sqlalchemy import select

from omedetou_admin.account_service import DeletionBatchResult
from omedetou_admin.models import (AccountToken, LearningDaySummary, LearningUser, PracticeSession,
    PuzzleReward, SecurityAuditEvent, UserPreference, UserPuzzleProgress, UserSession, UserWrongAnswer)
from test_account_service import account, register_active, seed_learning
from test_auth_service import PASSWORD


def test_finalizing_reassigned_address_preserves_previous_owners_mail(account):
    from test_auth_service import mail_tokens

    service, _, now = account
    first = register_active(service.auth, "shared@example.com")
    service.auth.request_email_change(first.id, "former-owner@example.com", PASSWORD, "ip")
    service.auth.confirm_email_change(first.id, mail_tokens(service.auth, "change_email")[0])
    outbox = service.auth.mail.outbox_root
    first_mail = {path.name: path.read_text(encoding="utf-8") for path in outbox.glob("*.json")}

    second = register_active(service.auth, "shared@example.com")
    # Keep used verification and superseded/expired reset messages in scope.
    service.auth.forgot_password("shared@example.com", "ip")
    service.auth.forgot_password("shared@example.com", "ip")
    assert len(list(outbox.glob("*.json"))) == len(first_mail) + 3
    service.request_deletion(second.id, PASSWORD, True)
    now[0] += timedelta(days=14)
    service.finalize_due()

    assert {path.name: path.read_text(encoding="utf-8") for path in outbox.glob("*.json")} == first_mail
    with service.auth.session_factory() as db:
        assert db.get(LearningUser, first.id).email == "former-owner@example.com"
        assert db.get(LearningUser, second.id) is None


def test_limit_one_runner_progresses_past_failed_oldest_and_retries_on_wrap(account, monkeypatch):
    from omedetou_admin.account_deletion_runner import AccountDeletionRunner

    service, oldest, now = account
    healthy = register_active(service.auth, "healthy@example.com")
    service.request_deletion(oldest.id, PASSWORD, True)
    now[0] += timedelta(seconds=1)
    service.request_deletion(healthy.id, PASSWORD, True)
    now[0] += timedelta(days=14)
    runner = AccountDeletionRunner(service, batch_size=1, interval_seconds=0.001)
    real_unlink = Path.unlink
    failed_attempts = []

    def locked_mail(path, *args, **kwargs):
        if "Taro@example.com" in path.read_text(encoding="utf-8"):
            failed_attempts.append(path.name)
            raise OSError("mail is locked")
        return real_unlink(path, *args, **kwargs)

    real_finalize = service.finalize_due
    snapshots = []
    completed = Event()

    def observed_pass(**kwargs):
        result = real_finalize(**kwargs)
        with service.auth.session_factory() as db:
            snapshots.append((db.get(LearningUser, oldest.id) is not None,
                              db.get(LearningUser, healthy.id) is not None))
        if len(snapshots) == 3:
            runner.stopping.set()
            completed.set()
        return result

    monkeypatch.setattr(Path, "unlink", locked_mail)
    monkeypatch.setattr(service, "finalize_due", observed_pass)
    runner.start()
    try:
        assert completed.wait(5)
    finally:
        runner.stop()
    assert snapshots == [(True, True), (True, False), (True, False)]
    assert len(failed_attempts) == 2


def test_cursor_orders_equal_deadlines_and_does_not_skip_unattempted_accounts(account):
    service, first, now = account
    second = register_active(service.auth, "second@example.com")
    requested_at = now[0]
    for user in (first, second):
        service.request_deletion(user.id, PASSWORD, True)
    identifiers = sorted([first.id, second.id])
    now[0] += timedelta(days=14)
    result = service.finalize_due(limit=1)
    assert result.finalized_count == 1
    assert result.cursor == (requested_at, identifiers[0])
    paused = service.finalize_due(limit=1, cursor=result.cursor, should_stop=lambda: True)
    assert paused.finalized_count == 0 and paused.cursor == result.cursor
    with service.auth.session_factory() as db:
        assert db.get(LearningUser, identifiers[1]) is not None
    resumed = service.finalize_due(limit=1, cursor=paused.cursor)
    assert resumed.finalized_count == 1 and resumed.cursor == (requested_at, identifiers[1])
    exhausted = service.finalize_due(limit=1, cursor=resumed.cursor)
    assert exhausted.finalized_count == 0 and exhausted.cursor is None


def test_finalization_at_deadline_removes_account_data_and_mail_but_keeps_anonymous_audit(account):
    service, user, now = account
    other = register_active(service.auth, "other@example.com")
    seed_learning(service.auth.session_factory, user.id)
    seed_learning(service.auth.session_factory, other.id, "b")
    service.auth.login(user.email, PASSWORD, "ip")
    service.request_deletion(user.id, PASSWORD, True)
    now[0] += timedelta(days=14) - timedelta(microseconds=1)
    assert service.finalize_due().finalized_count == 0
    now[0] += timedelta(microseconds=1)
    assert service.finalize_due().finalized_count == 1
    assert service.finalize_due().finalized_count == 0
    with service.auth.session_factory() as db:
        assert db.get(LearningUser, user.id) is None
        assert db.get(LearningUser, other.id) is not None
        for model in (AccountToken, LearningDaySummary, PracticeSession, PuzzleReward,
                      UserPreference, UserPuzzleProgress, UserSession, UserWrongAnswer):
            assert db.scalar(select(model).where(model.user_id == user.id)) is None
        events = db.scalars(select(SecurityAuditEvent)).all()
        assert all(event.user_id is None for event in events)
        assert sum(event.event == "account_deletion_finalized" for event in events) == 1
    mail = " ".join(path.read_text(encoding="utf-8") for path in service.auth.mail.outbox_root.glob("*.json"))
    assert "Taro@example.com" not in mail and "other@example.com" in mail
    assert service.summary(other.id)["puzzle_reward_count"] == 1


def test_runner_processes_bounded_batch_and_is_stoppable(account):
    from omedetou_admin.account_deletion_runner import AccountDeletionRunner

    service, user, now = account
    other = register_active(service.auth, "other@example.com")
    for identifier in (user.id, other.id):
        service.request_deletion(identifier, PASSWORD, True)
    now[0] += timedelta(days=14)
    assert service.finalize_due(limit=1).finalized_count == 1
    assert service.finalize_due(limit=1).finalized_count == 1
    completed = Event()

    class Work:
        def finalize_due(self, *, limit, should_stop, cursor):
            assert limit == 100
            assert not should_stop()
            completed.set()
            return DeletionBatchResult(0, None)

    runner = AccountDeletionRunner(Work())
    runner.start()
    try:
        assert completed.wait(2)
        thread = runner.thread
        runner.start()
        assert runner.thread is thread
    finally:
        runner.stop()
    assert not thread.is_alive()


def test_finalization_honors_shutdown_between_accounts(account):
    service, user, now = account
    service.request_deletion(user.id, PASSWORD, True)
    now[0] += timedelta(days=14)
    assert service.finalize_due(should_stop=lambda: True).finalized_count == 0
    with service.auth.session_factory() as db:
        assert db.get(LearningUser, user.id) is not None
    assert service.finalize_due(should_stop=lambda: False).finalized_count == 1


def test_mail_failure_keeps_retryable_account_and_does_not_starve_other_accounts(account, monkeypatch, caplog):
    service, user, now = account
    other = register_active(service.auth, "other@example.com")
    service.request_deletion(user.id, PASSWORD, True)
    now[0] += timedelta(seconds=1)
    service.request_deletion(other.id, PASSWORD, True)
    now[0] += timedelta(days=14)
    real_unlink = Path.unlink

    def locked_mail(path, *args, **kwargs):
        if "Taro@example.com" in path.read_text(encoding="utf-8"):
            raise OSError("private-address Taro@example.com raw-token")
        return real_unlink(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "unlink", locked_mail)
        assert service.finalize_due().finalized_count == 1
    with service.auth.session_factory() as db:
        assert db.get(LearningUser, user.id).status == "pending_deletion"
        assert db.get(LearningUser, other.id) is None
    assert "Taro@example.com" not in caplog.text and "raw-token" not in caplog.text
    assert service.finalize_due().finalized_count == 1


def test_finalization_removes_mail_from_previously_confirmed_address(account):
    from test_auth_service import mail_tokens

    service, user, now = account
    service.auth.request_email_change(user.id, "new@example.com", PASSWORD, "ip")
    service.auth.confirm_email_change(user.id, mail_tokens(service.auth, "change_email")[0])
    service.request_deletion(user.id, PASSWORD, True)
    now[0] += timedelta(days=14)
    assert service.finalize_due().finalized_count == 1
    assert list(service.auth.mail.outbox_root.glob("*.json")) == []


def test_runner_retries_after_failure_and_lifespan_stops_thread(runtime_root, caplog):
    from omedetou_admin.account_deletion_runner import AccountDeletionRunner
    from omedetou_admin.app import create_app
    from omedetou_admin.config import Settings
    from fastapi.testclient import TestClient

    completed = Event()

    class Flaky:
        attempts = 0

        def finalize_due(self, **kwargs):
            self.attempts += 1
            if self.attempts == 1:
                raise OSError("private raw-token")
            completed.set()
            return DeletionBatchResult(0, None)

    app = create_app(Settings.from_env(runtime_root))
    work = Flaky()
    runner = AccountDeletionRunner(work, interval_seconds=0.01)
    app.state.account_deletion_runner = runner
    with TestClient(app):
        assert completed.wait(2)
        assert work.attempts >= 2
    assert not runner.thread.is_alive()
    assert "private" not in caplog.text and "raw-token" not in caplog.text
