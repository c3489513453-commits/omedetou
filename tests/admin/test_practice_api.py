from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from omedetou_admin.api.practice import router
from omedetou_admin.models import Base, LearningDaySummary, LearningUser, PracticeSession, UserWrongAnswer
from omedetou_admin.auth_service import AuthError, AuthService
from omedetou_admin.config import Settings
from learning_auth import authenticate


def client() -> TestClient:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    app = FastAPI()
    app.state.session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    app.state.settings = Settings.from_env()
    app.state.auth_service = AuthService(app.state.session_factory, app.state.settings)
    @app.exception_handler(AuthError)
    async def auth_error(_request, exc):
        return JSONResponse({"detail": exc.detail, "code": exc.code}, status_code=exc.status_code)
    app.include_router(router)
    api = TestClient(app)
    authenticate(api)
    return api

def test_scoped_sessions_validate_textbook_categories_and_separate_legacy_progress(monkeypatch):
    from omedetou_admin.api import learning
    cards=[{'id':id,'source':{'book_title':book,'level':level},'content':{'usages':[{}]}}
           for id,book,level in [('a','A','N1'),('b','A','N2'),('c','A',None),('x','B','N2')]]
    monkeypatch.setattr(learning,'learning_cards',lambda request:{'cards':cards})
    monkeypatch.setattr(learning,'learning_connection_exercises',lambda request:{'exercises':[
        {'exercise_id':'e-a','source':{'card_id':'a'}},{'exercise_id':'e-b','source':{'card_id':'b'}}]})
    api=client(); base='/api/learning/practice/sessions'
    all_scope={'practice_type':'meaning','book_title':'A','levels':[],'question_ids':['a::0','b::0','c::0']}
    full=api.post(base,json=all_scope); assert full.status_code==200
    n2=api.post(base,json={**all_scope,'levels':['N2'],'question_ids':['b::0']})
    assert n2.status_code==200 and n2.json()['id']!=full.json()['id']
    legacy=api.post(base,json={'practice_type':'meaning','level':'N2','question_ids':['b::0']})
    assert legacy.json()['id'] not in (full.json()['id'],n2.json()['id'])
    assert api.post(base,json={**all_scope,'levels':['N1'],'question_ids':['b::0']}).status_code==422
    assert api.post(base,json={**all_scope,'question_ids':['x::0']}).status_code==422
    assert api.post(base,json={**all_scope,'levels':['N0']}).status_code==422
    assert api.post(base,json={**all_scope,'practice_type':'connection','question_ids':['e-b']}).status_code==200
    assert api.post(base,json={**all_scope,'practice_type':'connection','levels':['N1'],'question_ids':['e-b']}).status_code==422
    assert api.post(base,json=all_scope).json()['id']==full.json()['id']


def test_first_wrong_checkpoint_survives_resume_is_idempotent_and_never_completes():
    api = client()
    payload = {"practice_type": "meaning", "level": "N3", "question_ids": ["card-a::0"]}
    started = api.post('/api/learning/practice/sessions', json=payload).json()
    base = f"/api/learning/practice/sessions/{started['id']}"
    for _ in range(2):
        result = api.post(base + '/questions/card-a::0/wrong', json={})
        assert result.status_code == 200
        assert result.json()['status'] == 'pending'
    resumed = api.post('/api/learning/practice/sessions', json=payload).json()
    assert resumed['items'][0]['first_wrong_at']
    with api.app.state.session_factory() as db:
        assert db.query(UserWrongAnswer).one().wrong_count == 1
        assert db.query(LearningDaySummary).count() == 0
        assert db.get(PracticeSession, started['id']).status == 'active'
    other = TestClient(api.app); authenticate(other, 'learner-b')
    assert other.post(base + '/questions/card-a::0/wrong', json={}).status_code == 404
    assert api.post(base + '/questions/missing::0/wrong', json={}).status_code == 409
    completed = api.post(base + '/questions/card-a::0/complete', json={'is_correct': True})
    assert completed.status_code == 200
    assert completed.json()['first_attempt_correct'] is False
    assert api.post(base + '/questions/card-a::0/wrong', json={}).status_code == 200
    with api.app.state.session_factory() as db:
        assert db.query(UserWrongAnswer).one().wrong_count == 1
        assert db.query(LearningDaySummary).one().completed_questions == 1
    assert api.post(base + '/complete', json={}).status_code == 200
    next_round = api.post('/api/learning/practice/sessions', json=payload).json()
    assert next_round['id'] != started['id']
    assert next_round['items'][0]['first_wrong_at'] is None


def test_practice_api_starts_resumes_and_completes_a_round() -> None:
    api = client()
    payload = {"practice_type": "meaning", "level": "N3", "question_ids": ["q1", "q2"]}

    started = api.post("/api/learning/practice/sessions", json=payload)
    resumed = api.post("/api/learning/practice/sessions", json=payload)
    session_id = started.json()["id"]
    first = api.post(f"/api/learning/practice/sessions/{session_id}/questions/q1/complete", json={"is_correct": True})
    blocked = api.post(f"/api/learning/practice/sessions/{session_id}/complete", json={})
    api.post(f"/api/learning/practice/sessions/{session_id}/questions/q2/complete", json={"is_correct": True})
    completed = api.post(f"/api/learning/practice/sessions/{session_id}/complete", json={})

    assert started.status_code == 200
    assert resumed.json()["id"] == session_id
    assert first.json()["status"] == "completed"
    assert blocked.status_code == 409
    assert completed.json()["status"] == "completed"
    assert completed.json()["reward"]["status"] == "month_unavailable"


def test_practice_api_rejects_unknown_type_and_missing_session() -> None:
    api = client()

    invalid = api.post(
        "/api/learning/practice/sessions",
        json={"practice_type": "audio", "level": "N3", "question_ids": ["q1"]},
    )
    missing = api.get("/api/learning/practice/sessions/missing")

    assert invalid.status_code == 422
    assert missing.status_code == 404


def test_practice_sessions_and_completions_are_owned_by_authenticated_user():
    first = client()
    second = TestClient(first.app)
    authenticate(second, "learner-b")
    payload = {"practice_type": "meaning", "level": "N3", "question_ids": ["card-a::0"]}
    a = first.post("/api/learning/practice/sessions", json=payload).json()["id"]
    b = second.post("/api/learning/practice/sessions", json=payload).json()["id"]
    assert a != b
    for api, other in [(first, b), (second, a)]:
        assert api.get(f"/api/learning/practice/sessions/{other}").status_code == 404
        assert api.post(f"/api/learning/practice/sessions/{other}/questions/card-a::0/complete", json={"is_correct": False}).status_code == 404
        assert api.post(f"/api/learning/practice/sessions/{other}/complete", json={}).status_code == 404
    with first.app.state.session_factory() as db:
        assert db.get(PracticeSession, a).user_id == "learner-a"
        assert db.query(UserWrongAnswer).count() == db.query(LearningDaySummary).count() == 0


@pytest.mark.parametrize("practice_type,question_id,identity", [
    ("meaning", "card-a::2", ("card-a", 2, None)),
    ("connection", "exercise-a", (None, None, "exercise-a")),
])
def test_wrong_completions_use_stable_identity_and_do_not_resolve_on_later_correct(practice_type, question_id, identity):
    api = client()
    for correct, expected_count in [(False, 1), (False, 2), (True, 2)]:
        started = api.post("/api/learning/practice/sessions", json={"practice_type": practice_type, "level": "N3", "question_ids": [question_id]}).json()
        path = f"/api/learning/practice/sessions/{started['id']}"
        assert api.post(path + "/questions/not-in-session/complete", json={"is_correct": False}).status_code == 409
        for _ in range(2):
            assert api.post(path + f"/questions/{question_id}/complete", json={"is_correct": correct}).status_code == 200
        assert api.post(path + "/complete", json={}).status_code == 200
        with api.app.state.session_factory() as db:
            wrong = db.query(UserWrongAnswer).one()
            assert (wrong.card_id, wrong.usage_index, wrong.exercise_id) == identity
            assert wrong.user_id == "learner-a" and wrong.wrong_count == expected_count
            assert wrong.first_attempt_correct is False and wrong.resolved_at is None
    second = TestClient(api.app)
    authenticate(second, "learner-b")
    started = second.post("/api/learning/practice/sessions", json={"practice_type": practice_type, "level": "N3", "question_ids": [question_id]}).json()
    assert second.post(f"/api/learning/practice/sessions/{started['id']}/questions/{question_id}/complete", json={"is_correct": False}).status_code == 200
    with api.app.state.session_factory() as db:
        assert {wrong.user_id: wrong.wrong_count for wrong in db.query(UserWrongAnswer)} == {"learner-a": 2, "learner-b": 1}
        assert {day.user_id: day.completed_questions for day in db.query(LearningDaySummary)} == {"learner-a": 3, "learner-b": 1}


def test_learning_writes_require_csrf_and_reject_client_identity_and_missing_result():
    api = client()
    payload = {"practice_type": "meaning", "level": "N3", "question_ids": ["card-a::0"]}
    started = api.post("/api/learning/practice/sessions", json=payload).json()["id"]
    assert api.post("/api/learning/practice/sessions", json={**payload, "user_id": "learner-b"}).status_code == 422
    path = f"/api/learning/practice/sessions/{started}/questions/card-a::0/complete"
    for body in [{}, {"is_correct": "false"}, {"is_correct": False, "user_id": "learner-b"}]:
        assert api.post(path, json=body).status_code == 422
    api.headers.pop("X-CSRF-Token")
    response = api.post(path, json={"is_correct": False})
    assert response.status_code == 403 and response.json()["code"] == "csrf_failed"


@pytest.mark.parametrize("state,code", [(None, "unauthenticated"), ("pending_verification", "email_not_verified"), ("disabled", "account_disabled"), ("pending_deletion", "account_pending_deletion")])
def test_practice_routes_enforce_account_state(state, code):
    api = client()
    if state is None:
        api.cookies.clear()
    else:
        with api.app.state.session_factory.begin() as db:
            db.get(LearningUser, "learner-a").status = state
    for method, path, body in [("GET", "/sessions/missing", None), ("POST", "/sessions", {"practice_type": "meaning", "level": "N3", "question_ids": ["a::0"]}), ("POST", "/sessions/missing/questions/a::0/complete", {"is_correct": False}), ("POST", "/sessions/missing/complete", {})]:
        response = api.request(method, "/api/learning/practice" + path, json=body)
        assert response.status_code == (401 if state is None else 403)
        assert response.json()["code"] == code
