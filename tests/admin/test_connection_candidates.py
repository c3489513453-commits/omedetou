import copy
import json
from pathlib import Path
import pytest
from sqlalchemy.orm import Session

from omedetou_admin.connection_repository import ConnectionCandidateRepository, sync_existing_published_connection_candidates
from omedetou_admin.models import Card, CardVersion, WorkflowStatus
from tests.admin.test_connection_jobs import published_candidate, FakeDify
from omedetou_admin.connection_jobs import ConnectionJobService


def republish(session, card, mutation=None):
    payload = copy.deepcopy(card.published_payload)
    if mutation:
        mutation(payload)
    card.version_number += 1
    card.published_payload = payload
    card.draft_payload = copy.deepcopy(payload)
    card.versions.append(CardVersion(version_number=card.version_number, payload=copy.deepcopy(payload), action="publish"))
    result = ConnectionCandidateRepository(session).sync_published_card(card)
    session.commit()
    return result


@pytest.mark.parametrize("field", ["meaning", "zh", "reading"])
def test_semantic_only_republication_invalidates_exercise_without_changing_usage_identity(db_session, field):
    item = published_candidate(db_session)
    service = ConnectionJobService(db_session, FakeDify())
    old_job = service.get(service.enqueue([item.id]).job_ids[0])
    assert service.run_next().status == "persisted"
    identity = (item.id, item.source_usage_key, item.exercise.id)
    old_input = old_job.input_fingerprint
    card = db_session.get(Card, item.card_id)
    def change(payload):
        usage = payload["content"]["usages"][0]
        target = usage if field == "meaning" else usage["example"]
        target[field] = target[field] + "（修订）"
    republish(db_session, card, change)
    assert (item.id, item.source_usage_key, item.exercise.id) == identity
    assert item.status == "eligible"
    assert item.exercise.status == "stale"
    new_job = service.get(service.enqueue([item.id]).job_ids[0])
    assert new_job.id != old_job.id
    assert new_job.input_fingerprint != old_input
    assert service.run_next().status == "persisted"
    assert item.exercise.id == identity[2]
    assert len(item.exercise.versions) == 2


def test_legacy_startup_does_not_backfill_context_or_invalidate_existing_work(db_session):
    item = published_candidate(db_session)
    service = ConnectionJobService(db_session, FakeDify())
    job = service.get(service.enqueue([item.id]).job_ids[0])
    item.source_fingerprints = {k: v for k, v in item.source_fingerprints.items() if k != "context_fingerprint"}
    item.status = "queued"
    db_session.commit()
    before = copy.deepcopy(item.source_fingerprints)
    sync_existing_published_connection_candidates(db_session)
    assert item.source_fingerprints == before
    assert "context_fingerprint" not in item.source_fingerprints
    assert item.status == "queued"
    assert job.status == "queued"


def test_republication_without_semantic_change_reuses_existing_exercise_and_job(db_session):
    item = published_candidate(db_session)
    service = ConnectionJobService(db_session, FakeDify())
    job_id = service.enqueue([item.id]).job_ids[0]
    assert service.run_next().status == "persisted"
    before = copy.deepcopy(item.source_fingerprints)
    republish(db_session, db_session.get(Card, item.card_id))
    assert item.exercise.status == "needs_review"
    assert item.status == "needs_review"
    assert item.source_fingerprints == before
    assert service.enqueue([item.id]).job_ids == (job_id,)


def test_legacy_context_comparison_reads_old_publication_across_sessions(db_session):
    item = published_candidate(db_session)
    service = ConnectionJobService(db_session, FakeDify())
    service.enqueue([item.id]); service.run_next()
    item.source_fingerprints = {k: v for k, v in item.source_fingerprints.items() if k != "context_fingerprint"}
    db_session.commit()
    with Session(db_session.bind) as other:
        card = other.get(Card, item.card_id)
        republish(other, card, lambda p: p["content"]["usages"][0].update(meaning="修订后的中文含义"))
    db_session.expire_all()
    assert item.exercise.status == "stale"
    assert item.status == "eligible"


def test_semantic_change_only_invalidates_matching_usage_and_reuses_audio(db_session):
    from omedetou_admin.audio_assets import sync_published_audio_assets
    from omedetou_admin.models import AudioAssetStatus
    item = published_candidate(db_session)
    card = db_session.get(Card, item.card_id)
    initial = copy.deepcopy(card.published_payload)
    initial["content"]["usages"][1] = copy.deepcopy(initial["content"]["usages"][0])
    initial["content"]["usages"][1]["connection"] = "动词た形＋甲斐があって"
    card.published_payload = initial
    card.versions[0].payload = copy.deepcopy(initial)
    other = ConnectionCandidateRepository(db_session).add_usage(card, 1)
    item.status = other.status = "needs_review"
    assets = sync_published_audio_assets(db_session, card)
    for asset in assets:
        asset.status = AudioAssetStatus.PUBLISHED
        asset.mp3_relative_path = "manual/unchanged.mp3"
    db_session.commit()
    audio_before = [(a.id, a.input_fingerprint, a.status, a.mp3_relative_path) for a in assets]
    other_fingerprints = copy.deepcopy(other.source_fingerprints)
    republish(db_session, card, lambda p: p["content"]["usages"][0].update(meaning="修订中文解释"))
    assert item.status == "eligible"
    assert other.status == "needs_review"
    assert other.source_fingerprints == other_fingerprints
    assert [(a.id, a.input_fingerprint, a.status, a.mp3_relative_path) for a in sync_published_audio_assets(db_session, card)] == audio_before


def test_legacy_unchanged_republication_does_not_rekey_existing_job(db_session):
    item = published_candidate(db_session)
    item.source_fingerprints = {k: v for k, v in item.source_fingerprints.items() if k != "context_fingerprint"}
    service = ConnectionJobService(db_session, FakeDify())
    job_id = service.enqueue([item.id]).job_ids[0]
    assert service.run_next().status == "persisted"
    republish(db_session, db_session.get(Card, item.card_id))
    assert "context_fingerprint" not in item.source_fingerprints
    assert service.enqueue([item.id]).job_ids == (job_id,)


def test_context_reverted_to_earlier_value_still_generates_new_exercise_version(db_session):
    item = published_candidate(db_session)
    service = ConnectionJobService(db_session, FakeDify())
    card = db_session.get(Card, item.card_id)
    original = card.published_payload["content"]["usages"][0]["meaning"]
    job_ids = []
    for meaning in (original, "新的含义", original):
        if job_ids:
            republish(db_session, card, lambda p: p["content"]["usages"][0].update(meaning=meaning))
        job_ids.append(service.enqueue([item.id]).job_ids[0])
        assert service.run_next().status == "persisted"
    assert len(set(job_ids)) == 3
    assert len(item.exercise.versions) == 3


def test_startup_does_not_reinvalidate_historical_stale_candidate_or_publication(db_session):
    from omedetou_admin.connection_service import ConnectionExerciseService
    item = published_candidate(db_session)
    service = ConnectionJobService(db_session, FakeDify())
    service.enqueue([item.id]); service.run_next()
    ConnectionExerciseService(db_session).approve_and_publish(item.exercise.id, item.exercise.current_version_number)
    card = db_session.get(Card, item.card_id)
    republish(db_session, card, lambda p: p["content"]["usages"][0].update(connection="动词た形＋甲斐があって"))
    assert item.status == "stale"
    item.skip_reason = "历史来源记录"
    item.exercise.stale_reason = "已保存的历史失效原因"
    db_session.commit()
    before = (item.updated_at, item.exercise.updated_at, item.exercise.publications[-1].withdrawn_at)
    sync_existing_published_connection_candidates(db_session)
    sync_existing_published_connection_candidates(db_session)
    assert item.skip_reason == "历史来源记录"
    assert item.exercise.stale_reason == "已保存的历史失效原因"
    assert (item.updated_at, item.exercise.updated_at, item.exercise.publications[-1].withdrawn_at) == before


FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-highlights-v1.2.json"


def test_repository_adds_usage_and_supports_skip_restore(db_session):
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))["cards"][0]
    card = Card(id=payload["id"], workflow_status=WorkflowStatus.PUBLISHED, original_payload=payload, draft_payload=payload, published_payload=payload, version_number=2)
    card.versions.append(CardVersion(version_number=2, payload=payload, action="publish"))
    db_session.add(card)
    db_session.flush()
    repo = ConnectionCandidateRepository(db_session)
    created = repo.add_usage(card, 0)
    repo.skip(created.id, "暂不生成")
    assert repo.get(created.id).status == "skipped"
    repo.restore(created.id)
    assert repo.get(created.id).status == "eligible"


def test_startup_backfills_only_currently_published_cards(db_session):
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))["cards"][0]
    published = Card(id=payload["id"], workflow_status=WorkflowStatus.PUBLISHED, original_payload=payload, draft_payload=payload, published_payload=payload, version_number=2)
    published.versions.append(CardVersion(version_number=2, payload=payload, action="publish"))
    archived_payload = {**payload, "id": "card_ffffffffffff"}
    archived = Card(id=archived_payload["id"], workflow_status=WorkflowStatus.ARCHIVED, original_payload=archived_payload, draft_payload=archived_payload, published_payload=archived_payload, version_number=2)
    archived.versions.append(CardVersion(version_number=2, payload=archived_payload, action="publish"))
    db_session.add_all([published, archived])
    db_session.commit()

    created = sync_existing_published_connection_candidates(db_session)

    assert [item.card_id for item in created] == [published.id]
