import json
from pathlib import Path
import pytest
from sqlalchemy.orm import Session

from omedetou_admin.connection_jobs import ConnectionJobService, reconcile_connection_generation_jobs
from omedetou_admin.connection_repository import ConnectionCandidateRepository
from omedetou_admin.models import Card, CardVersion, ConnectionRawCandidate, WorkflowStatus


FIXTURE = Path(__file__).parents[1] / "cards" / "fixtures" / "valid-highlights-v1.2.json"


class FakeDify:
    def __init__(self): self.calls = 0; self.last_payload = None
    def run(self, payload, user_id):
        self.calls += 1; self.last_payload = payload
        return json.dumps({
            "schema_version":"1.0", "suitability":"suitable", "target_highlight_group":0,
            "answer_surface":"努力した", "options":["努力した","努力する","努力して","努力し"],
            "analysis":{"dictionary_form":"努力する","part_of_speech":"verb","connection_form":"past_plain"},
            "question_reading":"どりょくしたかいがあって、ごうかくできた。",
            "question_translation_zh":"努力得到了回报，最终合格了。",
            "grammar_meaning_zh":"表示付出得到了回报。",
            "explanation":"动词た形接续。", "needs_review":False, "issues":[],
        }, ensure_ascii=False)


def published_candidate(db_session):
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))["cards"][0]
    card = Card(id=payload["id"], workflow_status=WorkflowStatus.PUBLISHED, original_payload=payload, draft_payload=payload, published_payload=payload, version_number=2)
    card.versions.append(CardVersion(version_number=2, payload=payload, action="publish"))
    db_session.add(card); db_session.flush()
    return ConnectionCandidateRepository(db_session).add_usage(card, 0)


def test_enqueue_is_idempotent_and_run_persists_exercise(db_session):
    item = published_candidate(db_session); dify = FakeDify(); service = ConnectionJobService(db_session, dify)
    first = service.enqueue([item.id]); second = service.enqueue([item.id])
    assert first.job_ids == second.job_ids
    result = service.run_next()
    assert result.status == "persisted"
    assert dify.calls == 1
    assert item.exercise.versions[0].payload["question"]["answer_surface"] == "努力した"
    assert dify.last_payload["example_reading"] == "どりょくしたかいがあって、ごうかくできた。"
    assert dify.last_payload["example_zh"] == "努力有了回报，成功考上了。"
    assert dify.last_payload["grammar_meaning_zh"] == "表示努力得到了回报。"
    assert item.exercise.versions[0].payload["question"]["grammar_highlights"] == [
        {"kind":"grammar", "group":0, "start":4, "end":10, "surface":"甲斐があって"}
    ]


def test_saved_raw_candidate_resumes_without_second_dify_call(db_session):
    item = published_candidate(db_session); dify = FakeDify(); service = ConnectionJobService(db_session, dify)
    job_id = service.enqueue([item.id]).job_ids[0]
    job = service.get(job_id)
    job.last_safe_stage = "dify_candidate_saved"
    job.raw_candidates.append(ConnectionRawCandidate(raw_output=FakeDify().run({}, "x"), parsed_payload=None, schema_version="1.0", workflow_version=job.workflow_version))
    db_session.commit()
    assert service.run_next().status == "persisted"
    assert dify.calls == 0


def test_retry_revalidates_saved_raw_candidate_without_second_dify_call(db_session):
    item = published_candidate(db_session)
    dify = FakeDify()
    service = ConnectionJobService(db_session, dify)
    job = service.get(service.enqueue([item.id]).job_ids[0])
    job.status = "generation_failed"
    job.candidate.status = "generation_failed"
    job.raw_candidates.append(ConnectionRawCandidate(
        raw_output=FakeDify().run({}, "x"), parsed_payload=None,
        schema_version="1.0", workflow_version=job.workflow_version,
    ))
    db_session.commit()

    service.retry(job.id)

    assert service.run_next().status == "persisted"
    assert dify.calls == 0
    assert len(job.raw_candidates) == 1


def test_retry_discards_unparsed_raw_candidate_and_requests_fresh_generation(db_session):
    item = published_candidate(db_session); dify = FakeDify(); service = ConnectionJobService(db_session, dify)
    job_id = service.enqueue([item.id]).job_ids[0]
    job = service.get(job_id)
    job.status = "generation_failed"
    job.candidate.status = "generation_failed"
    job.raw_candidates.append(ConnectionRawCandidate(
        raw_output="not json", parsed_payload=None, schema_version="1.0",
        workflow_version=job.workflow_version,
    ))
    db_session.commit()

    service.retry(job_id)
    result = service.run_next()

    assert result.status == "persisted"
    assert dify.calls == 1
    assert len(service.get(job_id).raw_candidates) == 1


def test_startup_reconciliation_fails_jobs_whose_source_is_no_longer_published(db_session):
    item = published_candidate(db_session)
    service = ConnectionJobService(db_session, FakeDify())
    job = service.get(service.enqueue([item.id]).job_ids[0])
    card = db_session.get(Card, item.card_id)
    card.workflow_status = WorkflowStatus.ARCHIVED
    db_session.commit()

    result = reconcile_connection_generation_jobs(db_session)

    assert result == {"failed": 1, "requeued": 0}
    assert job.status == "generation_failed"
    assert job.error_summary == "来源知识卡片已不是当前发布状态"
    assert item.status == "stale"


def test_startup_reconciliation_fails_queued_jobs_when_dify_is_not_configured(db_session):
    item = published_candidate(db_session)
    service = ConnectionJobService(db_session, FakeDify())
    job = service.get(service.enqueue([item.id]).job_ids[0])

    result = reconcile_connection_generation_jobs(db_session, dify_configured=False)

    assert result == {"failed": 1, "requeued": 0}
    assert job.status == "generation_failed"
    assert job.error_summary == "接续练习 Dify 尚未配置，请配置密钥后重试"
    assert item.status == "generation_failed"


@pytest.mark.parametrize("dify_fails", [False, True])
def test_old_inflight_result_or_failure_cannot_overwrite_republished_source(db_session, dify_fails):
    from tests.admin.test_connection_candidates import republish
    item = published_candidate(db_session)
    class ChangingDify(FakeDify):
        def run(self, payload, user_id):
            with Session(db_session.bind) as other:
                card = other.get(Card, item.card_id)
                republish(other, card, lambda p: p["content"]["usages"][0].update(meaning="新发布的中文含义"))
                fresh = other.get(type(item), item.id)
                ConnectionJobService(other, FakeDify()).enqueue([fresh.id])
            if dify_fails:
                raise RuntimeError("old request failed")
            return super().run(payload, user_id)
    service = ConnectionJobService(db_session, ChangingDify())
    old_id = service.enqueue([item.id]).job_ids[0]
    result = service.run_next()
    db_session.expire_all()
    assert result.status == "generation_failed"
    assert service.get(old_id).status == "generation_failed"
    assert item.status == "queued"
    assert item.exercise is None
    assert not service.get(old_id).raw_candidates
    fresh_service = ConnectionJobService(db_session, FakeDify())
    assert fresh_service.run_next().status == "persisted"


def test_changed_source_cancels_cached_queued_job_and_blocks_its_retry(db_session):
    from tests.admin.test_connection_candidates import republish
    item = published_candidate(db_session)
    dify = FakeDify(); service = ConnectionJobService(db_session, dify)
    old = service.get(service.enqueue([item.id]).job_ids[0])
    old.raw_candidates.append(ConnectionRawCandidate(raw_output=FakeDify().run({}, "x"), parsed_payload=None, schema_version="1.0", workflow_version=old.workflow_version))
    db_session.commit()
    republish(db_session, db_session.get(Card, item.card_id), lambda p: p["content"]["usages"][0]["example"].update(zh="新翻译"))
    assert old.status == "generation_failed"
    assert item.status == "eligible"
    with pytest.raises(ValueError):
        service.retry(old.id)
    assert dify.calls == 0


def test_cached_result_is_rechecked_before_persisting_exercise(db_session, monkeypatch):
    import omedetou_admin.connection_jobs as module
    from tests.admin.test_connection_candidates import republish
    item = published_candidate(db_session)
    dify = FakeDify(); service = ConnectionJobService(db_session, dify)
    job = service.get(service.enqueue([item.id]).job_ids[0])
    job.raw_candidates.append(ConnectionRawCandidate(raw_output=FakeDify().run({}, "x"), parsed_payload=None, schema_version="1.0", workflow_version=job.workflow_version))
    db_session.commit()
    original = module.parse_candidate
    def source_changed_while_parsing(raw):
        with Session(db_session.bind) as other:
            card = other.get(Card, item.card_id)
            republish(other, card, lambda p: p["content"]["usages"][0].update(meaning="新的发布含义"))
        return original(raw)
    monkeypatch.setattr(module, "parse_candidate", source_changed_while_parsing)
    assert service.run_next().status == "generation_failed"
    db_session.expire_all()
    assert item.exercise is None
    assert item.status == "eligible"
    assert dify.calls == 0
