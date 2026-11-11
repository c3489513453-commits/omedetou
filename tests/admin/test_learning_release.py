"""Learners see one complete release while an internal revision is prepared."""
import copy
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from omedetou_admin.api import learning
from omedetou_admin.api.comprehensive import manifest
from omedetou_admin.comprehensive import create_round
from omedetou_admin.models import (
    AudioAssetStatus, Base, Card, ComprehensiveRound, GrammarRelease, ImportBatch,
    JobStatus, LearningUser, ProcessingJob, SourceFile, TextbookMaterial, WorkflowStatus, utc_now,
)
from omedetou_admin.textbooks import learning_card_available, textbook_item
from test_grammar_workflow import scoped_ready


@pytest.fixture
def release_environment(monkeypatch):
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(session_factory=factory)))
    monkeypatch.setattr(learning, 'request_user_id', lambda _: 'release-owner')
    with factory() as db:
        book, card, candidate, assets = scoped_ready(db)
        for asset in assets:
            asset.sha256 = str(asset.id).zfill(64)
        db.commit()
        snapshot = {
            'card': copy.deepcopy(card.published_payload),
            'card_version': card.version_number,
            'connections': [copy.deepcopy(candidate.exercise.publications[-1].payload)],
            'audio': {asset.slot_key: asset.id for asset in assets},
            'released_at': utc_now().isoformat(),
        }
        yield db, request, book, card, candidate, assets, snapshot
    engine.dispose()


def test_managed_internal_publication_is_hidden_until_a_complete_release(release_environment):
    db, request, book, card, _, _, _ = release_environment
    db.add(GrammarRelease(card_id=card.id, prepared_version=card.version_number))
    db.commit()

    assert learning.learning_cards(request)['cards'] == []
    assert learning.learning_connection_exercises(request)['exercises'] == []
    assert not learning_card_available(db, card, 'release-owner')
    catalog = textbook_item(db, book, 'release-owner')
    assert catalog['total'] == 0 and catalog['card_count'] == 0
    assert catalog['connection_count'] == 0 and catalog['audio_count'] == 0


def test_catalogue_increases_only_after_an_added_grammar_is_released_without_rewriting_the_round(release_environment):
    db,request,book,card,_,_,snapshot=release_environment
    db.add(GrammarRelease(card_id=card.id,live_snapshot=snapshot,prepared_version=card.version_number))
    state=create_round([card.id+'::0'],4)
    record=ComprehensiveRound(user_id='release-owner',book_title=book.scope_title,state=copy.deepcopy(state),version=8)
    db.add(record)
    payload=copy.deepcopy(card.published_payload);payload['id']='card_cccccccccccc';payload['content']['grammar']='追加语法'
    added=Card(id=payload['id'],original_payload=payload,draft_payload=payload,published_payload=payload,workflow_status=WorkflowStatus.PUBLISHED,version_number=1)
    db.add(added);db.flush()
    release=GrammarRelease(card_id=added.id,prepared_version=1);db.add(release);db.commit()
    before=textbook_item(db,book,'release-owner')
    assert before['grammar_total']==1 and before['card_count']==1
    appended=copy.deepcopy(snapshot);appended['card']=payload;appended['card_version']=1
    release.live_snapshot=appended;db.commit()
    after=textbook_item(db,book,'release-owner')
    assert after['grammar_total']==2 and after['card_count']==2 and after['grammar_remaining']==2
    assert after['round']==4 and db.get(ComprehensiveRound,record.id).state==state
    assert db.get(ComprehensiveRound,record.id).version==8


def test_pending_practice_answers_cannot_bypass_overall_unpublish(release_environment):
    from omedetou_admin.api.practice import require_released_question
    from omedetou_admin.practice_service import PracticeProgressError
    db,request,book,card,candidate,assets,snapshot=release_environment
    record=GrammarRelease(card_id=card.id,live_snapshot=snapshot,suspended=False);db.add(record);db.commit()
    practice=SimpleNamespace(practice_type='meaning')
    require_released_question(db,practice,card.id+'::0','release-owner')
    record.suspended=True;db.commit()
    with pytest.raises(PracticeProgressError,match='下架'):
        require_released_question(db,practice,card.id+'::0','release-owner')


def test_removed_editing_exercise_still_respects_its_live_release_gate(release_environment):
    from omedetou_admin.api.practice import require_released_question
    from omedetou_admin.practice_service import PracticeProgressError
    db,request,book,card,candidate,assets,snapshot=release_environment
    record=GrammarRelease(card_id=card.id,live_snapshot=snapshot,suspended=False);db.add(record);db.commit()
    ident=candidate.exercise.id;db.delete(candidate.exercise);db.commit()
    practice=SimpleNamespace(practice_type='connection')
    require_released_question(db,practice,ident,'release-owner')
    record.suspended=True;db.commit()
    with pytest.raises(PracticeProgressError,match='下架'):
        require_released_question(db,practice,ident,'release-owner')


def test_preparing_revision_keeps_live_card_connection_audio_and_round(release_environment):
    db, request, book, card, candidate, assets, snapshot = release_environment
    snapshot['card']['source']['level'] = 'N4'
    db.add(GrammarRelease(card_id=card.id, live_snapshot=snapshot, prepared_version=card.version_number + 1))
    state = create_round([card.id + '::0'], 4)
    db.add(ComprehensiveRound(user_id='release-owner', book_title=book.scope_title, state=state, version=8))
    internal = copy.deepcopy(card.published_payload)
    internal['content']['usages'][0]['meaning'] = ''
    internal['content']['usages'].append(copy.deepcopy(internal['content']['usages'][0]))
    internal['source']['level'] = 'N1'
    card.draft_payload = internal
    card.published_payload = internal
    card.workflow_status = WorkflowStatus.HAS_ISSUES
    candidate.exercise.status = 'stale'
    candidate.exercise.current_publication_id = None
    for publication in candidate.exercise.publications:
        publication.withdrawn_at = utc_now()
    for asset in assets:
        asset.status = AudioAssetStatus.ARCHIVED
    db.commit()

    cards = learning.learning_cards(request)['cards']
    assert len(cards) == 1
    assert len(cards[0]['content']['usages']) == 1
    assert cards[0]['content']['usages'][0]['meaning'] == snapshot['card']['content']['usages'][0]['meaning']
    assert cards[0]['content']['usages'][0]['example']['audio']['url'] == f'/api/audio/public/{assets[1].id}'
    assert cards[0]['source']['level'] == 'N4'
    assert cards[0]['audio']['title']['url'] == f'/api/audio/public/{assets[0].id}'
    assert learning.learning_connection_exercises(request)['exercises'] == snapshot['connections']
    assert manifest(request, book.scope_title)[0] == [card.id + '::0']
    catalog = textbook_item(db, book, 'release-owner')
    assert (catalog['total'], catalog['card_count'], catalog['connection_count']) == (1, 1, 1)
    assert catalog['status'] == 'ready' and catalog['levels'] == ['N4']
    assert catalog['audio_count'] == len(assets)
    assert db.query(ComprehensiveRound).one().state == state
    assert db.query(ComprehensiveRound).one().version == 8


def test_live_private_snapshot_keeps_ownership_and_explicit_withdrawal_guards(release_environment, monkeypatch):
    db, request, book, card, _, _, snapshot = release_environment
    db.add(LearningUser(id='release-owner', status='active'))
    book.owner_user_id = 'release-owner'
    book.scope_title = 'private:released-owner'
    for payload in (snapshot['card'], card.draft_payload, card.published_payload):
        payload['source']['book_title'] = book.scope_title
    source = SourceFile(filename='private.pdf', stored_path='unused', sha256='a' * 64, media_type='application/pdf', size_bytes=1)
    db.add(source)
    db.flush()
    card.source_file_id = source.id
    material = TextbookMaterial(id='released-material', textbook_id=book.id, source_file_id=source.id, filename='private.pdf', level_managed=False)
    batch = ImportBatch(filename='private.pdf', kind='processing', source_file_id=source.id)
    db.add_all([material, batch])
    db.flush()
    card.import_batch_id = batch.id
    release = GrammarRelease(card_id=card.id, live_snapshot=snapshot, prepared_version=card.version_number)
    db.add(release)
    db.commit()

    assert learning_card_available(db, card, 'release-owner')
    assert not learning_card_available(db, card, 'another-owner')
    monkeypatch.setattr(learning, 'request_user_id', lambda _: 'another-owner')
    assert learning.learning_cards(request)['cards'] == []
    assert learning.learning_connection_exercises(request)['exercises'] == []
    monkeypatch.setattr(learning, 'request_user_id', lambda _: 'release-owner')
    material.level_managed = True
    material.level = 'N2'
    db.commit()
    assert learning.learning_cards(request)['cards'][0]['source']['level'] == 'N2'
    for target, attribute, withdrawn in (
        (release, 'suspended', True),
        (material, 'removed_at', utc_now()),
        (batch, 'deleted_at', utc_now()),
        (card, 'workflow_status', WorkflowStatus.ARCHIVED),
    ):
        original = getattr(target, attribute)
        setattr(target, attribute, withdrawn)
        db.commit()
        assert learning.learning_cards(request)['cards'] == [], attribute
        assert learning.learning_connection_exercises(request)['exercises'] == [], attribute
        setattr(target, attribute, original)
        db.commit()


def test_unmanaged_legacy_learning_remains_available(release_environment):
    _, request, _, card, _, _, _ = release_environment
    assert [payload['id'] for payload in learning.learning_cards(request)['cards']] == [card.id]
    assert len(learning.learning_connection_exercises(request)['exercises']) == 1


def test_live_and_legacy_cards_share_a_catalog_without_duplicate_exercises(release_environment):
    db, request, book, card, _, _, snapshot = release_environment
    snapshot['card']['source']['level'] = 'N4'
    db.add(GrammarRelease(card_id=card.id, live_snapshot=snapshot, prepared_version=card.version_number))
    legacy = copy.deepcopy(card.published_payload)
    legacy['id'] = 'card_123456abcdef'
    legacy['source']['level'] = 'N2'
    db.add(Card(id=legacy['id'], workflow_status=WorkflowStatus.PUBLISHED,
        original_payload=legacy, draft_payload=legacy, published_payload=legacy))
    db.commit()

    assert {payload['id'] for payload in learning.learning_cards(request)['cards']} == {card.id, legacy['id']}
    assert len(learning.learning_connection_exercises(request)['exercises']) == 1
    catalog = textbook_item(db, book, 'release-owner')
    assert (catalog['total'], catalog['card_count'], catalog['connection_count']) == (2, 2, 1)
    assert catalog['levels'] == ['N2', 'N4']


@pytest.mark.parametrize('job_status,expected_status', [(JobStatus.GENERATING, 'processing'), (JobStatus.FAILED, 'failed')])
def test_initial_private_book_exposes_released_grammar_without_hiding_other_material_status(release_environment, job_status, expected_status):
    from omedetou_admin.grammar_release import ensure_release
    db, _, book, card, _, _, _ = release_environment
    db.add(LearningUser(id='release-owner', status='active'))
    book.owner_user_id = 'release-owner'
    book.scope_title = 'private:initial-release'
    for field in ('original_payload', 'draft_payload', 'published_payload'):
        payload = copy.deepcopy(getattr(card, field))
        payload['source']['book_title'] = book.scope_title
        setattr(card, field, payload)
    card.versions[-1].payload = copy.deepcopy(card.published_payload)
    ensure_release(db, card)
    source = SourceFile(filename='second.pdf', stored_path='unused', sha256='b' * 64, media_type='application/pdf', size_bytes=1)
    db.add(source)
    db.flush()
    pending = copy.deepcopy(card.published_payload)
    pending['id'] = 'card_abcdef123456'
    new = Card(id=pending['id'], workflow_status=WorkflowStatus.PUBLISHED,
        original_payload=pending, draft_payload=pending, published_payload=pending, source_file_id=source.id)
    db.add(new)
    db.flush()
    db.add(GrammarRelease(card_id=new.id, prepared_version=new.version_number))
    db.add(ProcessingJob(source_file_id=source.id, textbook_id=book.id, book_title=book.scope_title,
        document_title='second.pdf', document_type='ordinary_pdf', status=job_status, task_key='second-initial-material'))
    db.commit()

    catalog = textbook_item(db, book, 'release-owner', configured=True, connection_configured=True)
    assert catalog['total'] == 1
    # Each released grammar remains usable while another material is pending.
    assert catalog['status'] == 'ready'
    assert catalog['ingestion_status'] == expected_status
    assert catalog['pending_total'] == 1

    # Once there is a revision to an existing live grammar, its complete old
    # release remains selectable while the internal revision is repaired.
    card.version_number += 1
    db.commit()
    assert textbook_item(db, book, 'release-owner', configured=True, connection_configured=True)['status'] == 'ready'
