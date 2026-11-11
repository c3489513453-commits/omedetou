from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from sqlalchemy import select

from ..practice_service import PracticeProgressError, PracticeService
from ..auth_context import AuthContext, require_active_verified_user
from ..models import PracticeSession
from ..puzzle_rewards import issue_reward_for_completed_session


router = APIRouter(prefix="/api/learning/practice", tags=["learning-practice"])


class StartPracticeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    practice_type: str
    level: str | None = None
    book_title: str | None = Field(default=None,min_length=1,max_length=512)
    levels: list[str] = Field(default_factory=list,max_length=5)
    question_ids: list[str] = Field(min_length=1)


class CompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    completed_at: datetime | None = None


class QuestionCompletionRequest(CompletionRequest):
    is_correct: StrictBool


def owned_practice(db, session_id: str, user_id: str):
    practice = db.get(PracticeSession, session_id)
    if practice is None or practice.user_id != user_id:
        raise HTTPException(status_code=404, detail="practice session not found")
    return practice


def require_released_question(db,practice,question_id,user_id):
    from ..models import Card,ConnectionExercise,GrammarRelease
    from ..textbooks import learning_card_available,learning_card_payload
    from ..grammar_release import released_connections
    if practice.practice_type=='meaning':
        card=db.get(Card,question_id.split('::',1)[0])
        from ..learning_modes import enabled
        if card and not enabled(learning_card_payload(db,card),'meaning'):
            raise PracticeProgressError('此语法未开放含义练习')
    else:
        exercise=db.get(ConnectionExercise,question_id)
        card=db.get(Card,exercise.candidate.card_id) if exercise else None
        if card is None:
            # A live snapshot may retain a question removed from its editing table.
            for release in db.scalars(select(GrammarRelease)):
                if any(item.get('exercise_id')==question_id for item in (release.live_snapshot or {}).get('connections',[])):
                    card=db.get(Card,release.card_id);break
    if card is None or db.get(GrammarRelease,card.id) is None:
        return  # Retain the historical session contract for unmanaged content.
    available=learning_card_available(db,card,user_id)
    if available and practice.practice_type=='connection':
        available=any(item['exercise_id']==question_id for item in released_connections(db,card) or [])
    if available and practice.practice_type=='meaning':
        try:available=0<=int(question_id.split('::',1)[1])<len(learning_card_payload(db,card)['content']['usages'])
        except (IndexError,ValueError,KeyError,TypeError):available=False
    if not available:raise PracticeProgressError('此语法已下架或学习内容已更新，请重新进入练习')


def session_payload(practice) -> dict:
    return {
        "id": practice.id,
        "practice_type": practice.practice_type,
        "level": practice.level,
        "book_title": practice.book_title,
        "levels": practice.selected_levels,
        "status": practice.status,
        "started_at": practice.started_at,
        "last_activity_at": practice.last_activity_at,
        "completed_at": practice.completed_at,
        "items": [
            {
                "question_id": item.question_id,
                "position": item.position,
                "status": item.status,
                "completed_at": item.completed_at,
                "first_wrong_at": item.first_wrong_at,
            }
            for item in practice.items
        ],
    }


@router.post("/sessions")
def start_or_resume_practice(payload: StartPracticeRequest, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    try:
        if payload.book_title is not None:
            from .learning import learning_cards, learning_connection_exercises
            if any(level not in {'N1','N2','N3','N4','N5'} for level in payload.levels):
                raise PracticeProgressError('invalid textbook levels')
            cards = [c for c in learning_cards(request)['cards'] if (c['source'].get('book_title') or c['source'].get('display') or '').strip() == payload.book_title.strip()
                     and (not payload.levels or not c['source'].get('level') or c['source'].get('level') in payload.levels)]
            if payload.practice_type == 'meaning':
                from ..learning_modes import enabled
                allowed = {f'{c["id"]}::{i}' for c in cards if enabled(c,'meaning') for i in range(len(c['content']['usages']))}
            else:
                ids = {c['id'] for c in cards}
                allowed = {e['exercise_id'] for e in learning_connection_exercises(request)['exercises'] if e['source']['card_id'] in ids}
            if not set(payload.question_ids).issubset(allowed):
                raise PracticeProgressError('questions do not belong to the selected textbook and levels')
        elif payload.levels:
            raise PracticeProgressError('textbook is required for selected levels')
        with request.app.state.session_factory.begin() as db:
            from ..models import Card, ConnectionExercise
            from ..textbooks import visible_card
            for question_id in payload.question_ids:
                if payload.practice_type == "meaning":
                    card = db.get(Card, question_id.split("::", 1)[0])
                else:
                    exercise = db.get(ConnectionExercise, question_id)
                    card = db.get(Card, exercise.candidate.card_id) if exercise else None
                if card is not None and not visible_card(db, card, context.user.id):
                    raise PracticeProgressError("questions do not belong to this user")
            practice = PracticeService(db).get_or_create_session(
                context.user.id, payload.practice_type, payload.level, payload.question_ids,
                book_title=payload.book_title, levels=payload.levels if payload.book_title is not None else None,
            )
            return session_payload(practice)
    except PracticeProgressError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/sessions/{session_id}")
def get_practice(session_id: str, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    with request.app.state.session_factory() as db:
        return session_payload(owned_practice(db, session_id, context.user.id))


@router.post("/sessions/{session_id}/questions/{question_id}/complete")
def complete_practice_question(session_id: str, question_id: str, payload: QuestionCompletionRequest, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    try:
        with request.app.state.session_factory.begin() as db:
            practice=owned_practice(db, session_id, context.user.id)
            require_released_question(db,practice,question_id,context.user.id)
            item = PracticeService(db).complete_question(session_id, question_id, payload.completed_at, is_correct=payload.is_correct)
            return {"question_id": item.question_id, "status": item.status, "completed_at": item.completed_at,
                    "first_attempt_correct": item.first_wrong_at is None}
    except PracticeProgressError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/sessions/{session_id}/questions/{question_id}/wrong")
def checkpoint_wrong(session_id: str, question_id: str, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    try:
        with request.app.state.session_factory.begin() as db:
            practice=owned_practice(db, session_id, context.user.id)
            require_released_question(db,practice,question_id,context.user.id)
            item = PracticeService(db).record_wrong(session_id, question_id)
            return {"question_id": item.question_id, "status": item.status, "first_wrong_at": item.first_wrong_at}
    except PracticeProgressError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/sessions/{session_id}/complete")
def complete_practice(session_id: str, payload: CompletionRequest, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    try:
        with request.app.state.session_factory.begin() as db:
            owned_practice(db, session_id, context.user.id)
            practice = PracticeService(db).complete_session(session_id, payload.completed_at)
            reward = issue_reward_for_completed_session(db, practice.id, practice.completed_at)
            response = session_payload(practice)
            response["reward"] = {
                "status": reward.status,
                "piece_id": reward.piece_id,
                "acquired_count": reward.acquired_count,
            }
            return response
    except PracticeProgressError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
