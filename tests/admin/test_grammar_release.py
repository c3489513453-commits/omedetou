import copy
import pytest
from omedetou_admin.models import Card,GrammarRelease,AudioAssetStatus
from test_grammar_workflow import scoped_ready


def test_release_preserves_the_old_learning_snapshot_while_production_changes(db_session):
    from omedetou_admin.grammar_release import ensure_release,released_payload,released_connections,audio_is_live
    book,card,candidate,assets=scoped_ready(db_session)
    record=ensure_release(db_session,card);db_session.commit()
    original=copy.deepcopy(card.published_payload);connection=copy.deepcopy(candidate.exercise.publications[-1].payload)
    newer=copy.deepcopy(original);newer['content']['usages'][0]['meaning']='新的含义'
    card.published_payload=newer;card.draft_payload=newer;candidate.exercise.status='stale';candidate.exercise.current_publication_id=None;db_session.commit()
    assert released_payload(db_session,card)==original
    assert released_connections(db_session,card)==[connection]
    assert all(audio_is_live(db_session,asset.id) for asset in assets)


def test_new_managed_grammar_is_hidden_until_complete_release(db_session):
    from omedetou_admin.grammar_release import ensure_release,released_payload,release_ready
    book,card,candidate,assets=scoped_ready(db_session)
    record=ensure_release(db_session,card,preserve_live=False);record.prepared_version=card.version_number;db_session.commit()
    assert released_payload(db_session,card) is None
    assert release_ready(db_session,card)[0]
    from omedetou_admin.textbooks import textbook_item
    summary=textbook_item(db_session,book,admin=True)['management_summary']
    assert summary['released_cards']==0 and summary['pending_release_cards']==1
    assets[0].status=AudioAssetStatus.PENDING;db_session.commit()
    assert not release_ready(db_session,card)[0]


def test_publish_grammar_rejects_incomplete_assets_and_preserves_manifest(db_session,tmp_path):
    from omedetou_admin.grammar_release import ensure_release,publish_release,released_payload
    book,card,candidate,assets=scoped_ready(db_session)
    record=ensure_release(db_session,card,preserve_live=False);record.prepared_version=card.version_number
    assets[0].status=AudioAssetStatus.PENDING;db_session.commit()
    with pytest.raises(ValueError,match='音频'):publish_release(db_session,card)
    assert released_payload(db_session,card) is None


def test_publish_grammar_atomically_exposes_the_complete_snapshot_and_is_idempotent(db_session):
    from omedetou_admin.grammar_release import ensure_release,publish_release,released_payload,released_connections,release_state
    book,card,candidate,assets=scoped_ready(db_session)
    record=ensure_release(db_session,card,preserve_live=False);record.prepared_version=card.version_number;db_session.commit()
    publish_release(db_session,card);db_session.commit();revision=record.revision
    assert released_payload(db_session,card)==card.published_payload
    assert len(released_connections(db_session,card))==1
    assert release_state(db_session,card)['status']=='published'
    from omedetou_admin.textbooks import textbook_item
    summary=textbook_item(db_session,book,admin=True)['management_summary']
    assert summary['released_cards']==1 and summary['pending_release_cards']==0
    publish_release(db_session,card);db_session.commit()
    assert record.revision==revision


def test_prepare_queues_public_audio_before_overall_release(db_session,tmp_path):
    from types import SimpleNamespace
    from sqlalchemy.orm import sessionmaker
    from omedetou_admin.grammar_workflow import run_grammar_action
    from omedetou_admin.grammar_release import released_payload
    from omedetou_admin.audio_storage import AudioStorage
    from test_audio_jobs import FakeEngine,copy_transcoder
    from test_connection_jobs import FakeDify
    book,card,candidate,assets=scoped_ready(db_session)
    card.published_payload=None;card.workflow_status=__import__('omedetou_admin.models',fromlist=['WorkflowStatus']).WorkflowStatus.PENDING_REVIEW
    for asset in assets:asset.status=AudioAssetStatus.PENDING;asset.wav_relative_path=None;asset.mp3_relative_path=None
    db_session.commit();queued=[]
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db_session.get_bind()),secret_store=SimpleNamespace(get_connection_dify_key=lambda:'key'),connection_dify_client=FakeDify(),connection_job_runner=SimpleNamespace(enqueue=lambda i:None),tts_engine=FakeEngine(),audio_storage=AudioStorage(tmp_path/'audio',copy_transcoder),audio_job_runner=SimpleNamespace(enqueue=queued.append)))
    result=run_grammar_action(app,book.id,card.id,'prepare',card.version_number)
    assert queued and result['item']['release']['managed']
    db_session.expire_all();assert released_payload(db_session,db_session.get(Card,card.id)) is None


def test_overall_unpublish_preserves_snapshot_and_does_not_archive_card(db_session):
    from types import SimpleNamespace
    from sqlalchemy.orm import sessionmaker
    from omedetou_admin.grammar_workflow import run_grammar_action
    from omedetou_admin.grammar_release import ensure_release,released_payload
    book,card,candidate,assets=scoped_ready(db_session);record=ensure_release(db_session,card);record.prepared_version=card.version_number;db_session.commit()
    app=SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db_session.get_bind()),secret_store=SimpleNamespace(get_connection_dify_key=lambda:None)))
    result=run_grammar_action(app,book.id,card.id,'unpublish_grammar',card.version_number)
    assert result['item']['release']['status']=='unpublished'
    db_session.expire_all();assert released_payload(db_session,card) is None
    assert db_session.get(GrammarRelease,card.id).live_snapshot and card.published_payload


def test_component_edit_without_card_version_change_can_be_released(db_session):
    from omedetou_admin.grammar_release import ensure_release,publish_release,released_connections,release_state
    from omedetou_admin.connection_service import ConnectionExerciseService
    book,card,candidate,assets=scoped_ready(db_session)
    record=ensure_release(db_session,card);db_session.commit();version=card.version_number
    old=released_connections(db_session,card)[0]['explanation']
    exercise=candidate.exercise;draft=copy.deepcopy(exercise.versions[-1].payload);draft['explanation']='人工修正接续说明'
    ConnectionExerciseService(db_session).save_draft(exercise.id,draft,exercise.current_version_number)
    assert card.version_number==version and released_connections(db_session,card)[0]['explanation']==old
    assert release_state(db_session,card)['can_publish']
    publish_release(db_session,card);db_session.commit()
    assert released_connections(db_session,card)[0]['explanation']=='人工修正接续说明'
    assert release_state(db_session,card)['status']=='published'
