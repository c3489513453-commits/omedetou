from types import SimpleNamespace
from sqlalchemy.orm import sessionmaker
from omedetou_admin.grammar_workflow import run_grammar_action
from omedetou_admin.grammar_release import ensure_release
from omedetou_admin.connection_service import ConnectionExerciseService
from omedetou_admin.models import GrammarRelease
from omedetou_admin.textbooks import visible_card
from test_grammar_workflow import scoped_ready
from test_connection_jobs import FakeDify


def test_full_run_auto_validates_existing_connections_and_releases_public_grammar(db_session):
    book,card,candidate,assets=scoped_ready(db_session)
    exercise=candidate.exercise
    ConnectionExerciseService(db_session).save_draft(exercise.id,exercise.versions[-1].payload,exercise.current_version_number)
    book.listed=False;db_session.commit()
    queued=[]
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db_session.get_bind()),secret_store=SimpleNamespace(get_connection_dify_key=lambda:'key'),connection_dify_client=FakeDify(),connection_job_runner=SimpleNamespace(enqueue=queued.append),audio_storage=None))
    result=run_grammar_action(app,book.id,card.id,'prepare',card.version_number)
    db_session.expire_all()
    assert result['item']['release']['status']=='published'
    assert result['item']['completed_stages']==3
    assert candidate.exercise.id==exercise.id and candidate.exercise.status=='published'
    assert queued==[]
    assert db_session.get(GrammarRelease,card.id).auto_release
    assert not visible_card(db_session,card,'learner'),'automatic grammar release must not shelve a book'


def test_full_run_keeps_warehouse_suspension(db_session):
    book,card,candidate,assets=scoped_ready(db_session)
    record=ensure_release(db_session,card);record.suspended=True;db_session.commit()
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db_session.get_bind()),secret_store=SimpleNamespace(get_connection_dify_key=lambda:None),audio_storage=None))
    result=run_grammar_action(app,book.id,card.id,'prepare',card.version_number)
    assert result['item']['release']['status']=='unpublished'


def test_blocking_connection_issue_does_not_auto_publish(db_session):
    from omedetou_admin.models import ConnectionReviewIssue
    book,card,candidate,assets=scoped_ready(db_session)
    exercise=candidate.exercise
    ConnectionExerciseService(db_session).save_draft(exercise.id,exercise.versions[-1].payload,exercise.current_version_number)
    db_session.add(ConnectionReviewIssue(exercise_id=exercise.id,code='invalid',message='答案范围错误',blocking=True));db_session.commit()
    queued=[]
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db_session.get_bind()),secret_store=SimpleNamespace(get_connection_dify_key=lambda:'key'),connection_dify_client=FakeDify(),connection_job_runner=SimpleNamespace(enqueue=queued.append),audio_storage=None))
    import pytest
    with pytest.raises(ValueError,match='未通过校验'):
        run_grammar_action(app,book.id,card.id,'prepare',card.version_number)
    db_session.expire_all()
    assert candidate.exercise.status=='needs_review'
    assert queued==[]


def test_automatic_full_run_does_not_clear_unfixed_card_warning(db_session):
    from omedetou_admin.models import ReviewIssue
    import pytest
    book,card,candidate,assets=scoped_ready(db_session)
    db_session.add(ReviewIssue(card_id=card.id,issue_type='model_warning',message='reading:ambiguous_reading: 语法标题：读音需确认',blocking=True));db_session.commit()
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db_session.get_bind())))
    with pytest.raises(ValueError,match='待修正'):
        run_grammar_action(app,book.id,card.id,'prepare',card.version_number)
