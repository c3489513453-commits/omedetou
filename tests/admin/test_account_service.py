from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import select, text

from omedetou_admin.auth_service import AuthError, AuthService
from omedetou_admin.config import Settings
from omedetou_admin.db import session_factory
from omedetou_admin.models import (LearningDaySummary, LearningUser, PracticeSession,
    PracticeSessionItem, Puzzle, PuzzleReward, PuzzleVersion, SecurityAuditEvent,
    UserPreference, UserPuzzleProgress, UserWrongAnswer)
from test_auth_service import PASSWORD, mail_tokens


def test_summary_counts_only_completed_comprehensive_grammar_and_isolates_users(account):
    from omedetou_admin.models import ComprehensiveRound
    service, user, _ = account
    with service.auth._transaction() as db:
        db.add(ComprehensiveRound(user_id=user.id, book_title='Book', state={
            'units': ['a::0', 'b::0', 'c::0'],
            'passed': ['a::0:meaning', 'a::0:connection', 'b::0:meaning'],
            'learned_units': ['a::0', 'old::0'],
        }))
    assert service.summary(user.id)['memorized_grammar_count'] == 2


def test_generated_account_links_load_app_and_modules_at_preview_root(account):
    import json
    import subprocess
    from pathlib import Path
    service, user, _ = account
    assert service.auth.settings.public_origin == 'http://127.0.0.1:4173'
    service.auth.forgot_password(user.email, '127.0.0.1')
    service.auth.request_email_change(user.id, 'new@example.com', PASSWORD, '127.0.0.1')
    links = [json.loads(file.read_text(encoding='utf-8'))['text'].split('確認リンク: ')[-1]
             for file in service.auth.settings.mail_outbox_root.glob('*.json')]
    assert len(links) == 3
    assert {link.split('/#/')[1].split('?')[0] for link in links} == {'verify-email', 'reset-password', 'confirm-email-change'}
    script = r"""
      import { createDevServer } from './frontend/dev-server.mjs';
      import assert from 'node:assert/strict';
      const server = createDevServer({projectRoot: process.cwd()});
      await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
      try {
        for (const link of JSON.parse(process.argv[1])) {
          const url = new URL(link); url.port = server.address().port;
          const response = await fetch(url); assert.equal(response.status, 200);
          const html = await response.text(); assert.match(html, /id="app"/);
          for (const match of html.matchAll(/(?:src|href)="(\.\/[^\"]+)"/g)) {
            const asset = await fetch(new URL(match[1], url)); assert.equal(asset.status, 200);
          }
        }
      } finally { server.closeAllConnections(); await new Promise(resolve => server.close(resolve)); }
    """
    subprocess.run(['node', '--input-type=module', '-e', script, json.dumps(links)],
                   cwd=Path(__file__).resolve().parents[2], check=True, capture_output=True, text=True)


def register_active(service, email="Taro@example.com"):
    before = set(mail_tokens(service, "verify_email"))
    service.register(email, PASSWORD, " 太郎 ", "127.0.0.1")
    token, = set(mail_tokens(service, "verify_email")) - before
    return service.verify_email(token)


@pytest.mark.parametrize('rotation', ['password', 'reset', 'email'])
def test_authority_rotation_revokes_outstanding_recovery_and_email_change(account, rotation):
    service, user, _ = account
    auth = service.auth
    auth.forgot_password(user.email, '127.0.0.1')
    recovery = mail_tokens(auth, 'reset_password')[-1]
    auth.request_email_change(user.id, 'new@example.com', PASSWORD, '127.0.0.1')
    change = mail_tokens(auth, 'change_email')[-1]
    if rotation == 'password':
        service.change_password(user.id, PASSWORD, 'new-password-123')
    elif rotation == 'reset':
        auth.reset_password(recovery, 'new-password-123', '127.0.0.1')
    else:
        assert auth.confirm_email_change(user.id, change).email == 'new@example.com'
    with pytest.raises(AuthError, match='invalid_or_expired_token'):
        auth.reset_password(recovery, 'attacker-password', '127.0.0.1')
    with pytest.raises(AuthError, match='invalid_or_expired_token'):
        auth.confirm_email_change(user.id, change)


@pytest.fixture
def account(db_session, runtime_root):
    from omedetou_admin.account_service import AccountService

    now = [datetime(2026, 10, 9, 10, tzinfo=timezone.utc)]
    auth = AuthService(session_factory(db_session.bind), Settings.from_env(runtime_root), clock=lambda: now[0])
    user = register_active(auth)
    return AccountService(auth), user, now


@pytest.mark.parametrize('action', ['disable', 'password'])
def test_security_actions_revoke_all_three_devices(account, action):
    service, user, _ = account
    sessions = [service.auth.login(user.email, PASSWORD, f'device-{i}') for i in range(3)]
    if action == 'disable':
        service.admin_disable_user(user.id)
    else:
        service.change_password(user.id, PASSWORD, 'another secure password')
    for login in sessions:
        with pytest.raises(AuthError, match='unauthenticated'):
            service.auth.authenticate(login.session_token)


def seed_learning(factory, user_id, prefix="a"):
    with factory.begin() as db:
        puzzle = db.scalar(select(Puzzle))
        if puzzle is None:
            puzzle = Puzzle(name="October", year_month="2026-10")
            db.add(puzzle)
            db.flush()
            db.add(PuzzleVersion(puzzle_id=puzzle.id, version_number=1))
            db.flush()
        version = db.scalar(select(PuzzleVersion))
        practice = PracticeSession(id=prefix, user_id=user_id, practice_type="meaning", level="N5", content_fingerprint="x")
        db.add(practice)
        db.flush()
        db.add_all([
            PracticeSessionItem(session_id=prefix, question_id="q1", position=0),
            UserWrongAnswer(user_id=user_id, practice_type="meaning", card_id="card", usage_index=0),
            UserPreference(user_id=user_id, volume=42),
            UserPuzzleProgress(user_id=user_id, year_month="2026-10", puzzle_version_id=version.id, acquired_count=1),
            PuzzleReward(user_id=user_id, local_date=date(2026, 10, 9), year_month="2026-10", puzzle_version_id=version.id, piece_id="p1", practice_session_id=prefix),
            LearningDaySummary(user_id=user_id, local_date=date(2026, 10, 9), completed_questions=35, qualified_by_count=True, qualified_by_reward=True),
            LearningDaySummary(user_id=user_id, local_date=date(2026, 10, 8), completed_questions=30, qualified_by_count=True),
            LearningDaySummary(user_id=user_id, local_date=date(2026, 10, 7), completed_questions=2),
        ])


def test_summary_excludes_unqualified_days_and_other_users(account):
    service, user, _ = account
    other = register_active(service.auth, "other@example.com")
    seed_learning(service.auth.session_factory, user.id)
    seed_learning(service.auth.session_factory, other.id, "b")
    assert service.summary(user.id) == {"cumulative_learning_days": 2, "puzzle_reward_count": 1, "memorized_grammar_count": 0}


def test_clear_preserves_rewards_preferences_and_other_user_and_is_repeatable(account):
    service, user, _ = account
    other = register_active(service.auth, "other@example.com")
    seed_learning(service.auth.session_factory, user.id)
    seed_learning(service.auth.session_factory, other.id, "b")
    result = service.clear_learning_data(user.id, PASSWORD, True)
    assert result["deleted"] == {"practice_sessions": 1, "wrong_answers": 1, "ordinary_learning_days": 2}
    assert result["preserved"] == {"account": True, "preferences": True, "puzzle_rewards": 1, "reward_qualified_days": 1}
    assert result["cumulative_learning_days"] == 1
    with service.auth.session_factory() as db:
        assert db.get(PracticeSession, "a") is None
        assert db.scalar(select(PracticeSessionItem).where(PracticeSessionItem.session_id == "a")) is None
        assert db.get(PracticeSession, "b") is not None
        assert db.scalar(select(UserWrongAnswer).where(UserWrongAnswer.user_id == user.id)) is None
        assert db.get(UserPreference, user.id).volume == 42
        reward = db.scalar(select(PuzzleReward).where(PuzzleReward.user_id == user.id))
        assert reward.practice_session_id is None
        day = db.scalar(select(LearningDaySummary).where(LearningDaySummary.user_id == user.id))
        assert day.qualified_by_reward and not day.qualified_by_count and day.completed_questions == 0
        assert db.scalar(select(UserPuzzleProgress).where(UserPuzzleProgress.user_id == user.id)).acquired_count == 1
    assert service.summary(other.id) == {"cumulative_learning_days": 2, "puzzle_reward_count": 1, "memorized_grammar_count": 0}
    assert service.clear_learning_data(user.id, PASSWORD, True)["deleted"] == {"practice_sessions": 0, "wrong_answers": 0, "ordinary_learning_days": 0}


@pytest.mark.parametrize("operation", ["clear_learning_data", "request_deletion"])
def test_destructive_operations_require_password_and_explicit_confirmation(account, operation):
    service, user, _ = account
    for password, confirm, code in [("wrong", True, "invalid_password"), (PASSWORD, False, "confirmation_required")]:
        with pytest.raises(AuthError, match=code):
            getattr(service, operation)(user.id, password, confirm)
    assert service.get_user(user.id)["user"]["status"] == "active"


def test_clear_rolls_back_all_deletes_when_audit_write_fails(account):
    service, user, _ = account
    seed_learning(service.auth.session_factory, user.id)
    with service.auth.session_factory.begin() as db:
        db.execute(text("CREATE TRIGGER fail_clear_audit BEFORE INSERT ON security_audit_events WHEN NEW.event = 'learning_data_cleared' BEGIN SELECT RAISE(ABORT, 'test failure'); END"))
    with pytest.raises(Exception, match="test failure"):
        service.clear_learning_data(user.id, PASSWORD, True)
    with service.auth.session_factory() as db:
        assert db.get(PracticeSession, "a") is not None
        assert db.scalar(select(PuzzleReward)).practice_session_id == "a"
    assert service.summary(user.id)["cumulative_learning_days"] == 2


def test_deletion_cancel_and_exact_deadline(account):
    service, user, now = account
    result = service.request_deletion(user.id, PASSWORD, True)
    assert result["status"] == "pending_deletion"
    assert result["deletion_scheduled_at"] == "2026-10-23T10:00:00+00:00"
    with pytest.raises(AuthError, match="deletion_already_pending"):
        service.request_deletion(user.id, PASSWORD, True)
    with pytest.raises(AuthError, match="account_pending_deletion"):
        service.summary(user.id)
    now[0] += timedelta(days=14) - timedelta(microseconds=1)
    assert service.cancel_deletion(user.id, True)["status"] == "active"
    with pytest.raises(AuthError, match="no_pending_deletion"):
        service.cancel_deletion(user.id, True)
    service.request_deletion(user.id, PASSWORD, True)
    now[0] += timedelta(days=14)
    with pytest.raises(AuthError, match="deletion_window_expired"):
        service.cancel_deletion(user.id, True)
