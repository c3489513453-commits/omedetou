import time
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from ..auth_context import AuthContext, require_active_verified_user
from ..models import ComprehensiveRound
from ..comprehensive import create_round, current_task, advance_round, completed_units, round_finished, memorized_unit_ids
from .learning import learning_cards, learning_connection_exercises, SHANGHAI

router = APIRouter(prefix="/api/learning/comprehensive", tags=["learning-comprehensive"])

class Start(BaseModel):
    model_config = ConfigDict(extra="forbid")
    book_title: str = Field(min_length=1, max_length=512)
    restart: bool = False

class Answer(Start):
    version: int
    unit: str
    kind: str
    correct: StrictBool = False

def manifest(request, title):
    cards = learning_cards(request)["cards"]
    units = [f'{c["id"]}::{i}' for c in cards if (c["source"].get("book_title") or c["source"].get("display")) == title for i, usage in enumerate(c["content"]["usages"]) if usage.get("meaning")]
    connections = {f'{e["source"]["card_id"]}::{e["source"].get("usage_index", 0)}': e["exercise_id"] for e in learning_connection_exercises(request)["exercises"]}
    return units, {u: connections[u] for u in units if u in connections}

def payload(record, connections):
    state = record.state
    task = current_task(state, time.time())
    missing = [u for u in state["units"] if u not in connections]
    return {"version": record.version, "book_title": record.book_title, "round": state["number"],
        "total": len(state["units"]), "completed": completed_units(state), "task": task,
        "connections": connections, "missing": len(missing),
        "finished": round_finished(state),
        "retry_at": min((t["due"] for t in state["queue"]), default=None) if task is None else None}

@router.post("/start")
def start(body: Start, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    units, connections = manifest(request, body.book_title)
    if not units: raise HTTPException(404, "教材暂无已发布语法")
    with request.app.state.session_factory.begin() as db:
        record = db.scalar(select(ComprehensiveRound).where(ComprehensiveRound.user_id == context.user.id, ComprehensiveRound.book_title == body.book_title))
        if record is None:
            state = create_round(units)
            state["queue"] = [t for t in state["queue"] if t["unit"] in connections]
            record = ComprehensiveRound(user_id=context.user.id, book_title=body.book_title, state=state, version=1)
            try:
                with db.begin_nested():
                    db.add(record); db.flush()
            except IntegrityError:
                record = db.scalar(select(ComprehensiveRound).where(ComprehensiveRound.user_id == context.user.id, ComprehensiveRound.book_title == body.book_title))
                if record is None: raise
        else:
            import copy
            if not body.restart and round_finished(record.state):
                from ..models import Textbook
                from ..textbooks import has_appended_materials
                book = db.scalar(select(Textbook).where(Textbook.scope_title == body.book_title))
                new_ready_units = (set(units) - set(record.state['units'])) & set(connections)
                if not (book and book.owner_user_id == context.user.id and has_appended_materials(db, book) and new_ready_units):
                    return payload(record, connections)
            if body.restart and not round_finished(record.state):
                raise HTTPException(409, "本轮教材尚未全部完成")
            state = create_round(units, record.state["number"] + 1) if body.restart else copy.deepcopy(record.state)
            if body.restart: state["learned_units"] = sorted(memorized_unit_ids(record.state))
            if body.restart: state["study_dates"] = copy.deepcopy(record.state.get("study_dates", {}))
            if body.restart and record.state.get("study_dates_unknown_through"):
                state["study_dates_unknown_through"] = record.state["study_dates_unknown_through"]
            if body.restart: state["queue"] = [t for t in state["queue"] if t["unit"] in connections]
            # Add newly published units and newly supplied connection questions.
            state["units"] = list(dict.fromkeys(state["units"] + units))
            state["queue"] = [t for t in state["queue"] if t["unit"] in connections]
            if state["card"] not in connections: state["card"] = None
            for unit in units:
                if unit in connections and not any(t["unit"] == unit for t in state["queue"]) and state["card"] != unit and f"{unit}:connection" not in state["passed"]:
                    state["queue"].append({"unit": unit, "kind": "meaning", "due": 0, "after": 0})
            if state != record.state:
                changed = db.execute(update(ComprehensiveRound).where(ComprehensiveRound.id == record.id, ComprehensiveRound.version == record.version).values(state=state, version=record.version + 1)).rowcount
                if not changed: raise HTTPException(409, "学习进度已改变，请重新加载")
                db.refresh(record)
        return payload(record, connections)

@router.post("/answer")
def answer(body: Answer, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    _, connections = manifest(request, body.book_title)
    with request.app.state.session_factory.begin() as db:
        record = db.scalar(select(ComprehensiveRound).where(ComprehensiveRound.user_id == context.user.id, ComprehensiveRound.book_title == body.book_title))
        if record is None: raise HTTPException(404, "未找到当前教材学习轮次")
        task = current_task(record.state, time.time())
        if record.version != body.version or task is None or (task["unit"], task["kind"]) != (body.unit, body.kind):
            raise HTTPException(409, "学习进度已改变，请重新加载")
        if body.unit not in connections: raise HTTPException(409, "此语法接续题已下架，请返回首页重新进入")
        now = time.time()
        state = advance_round(record.state, task, body.correct, now)
        day = datetime.fromtimestamp(now, SHANGHAI).date().isoformat()
        dated_units = {unit for units in record.state.get("study_dates", {}).values() for unit in units}
        if memorized_unit_ids(record.state) - dated_units:
            state.setdefault("study_dates_unknown_through", day)
        passed = set(state["passed"])
        previously_passed = set(record.state["passed"])
        if all(f"{body.unit}:{kind}" in passed for kind in ("meaning", "connection")) and not all(f"{body.unit}:{kind}" in previously_passed for kind in ("meaning", "connection")):
            units = state.setdefault("study_dates", {}).setdefault(day, [])
            if body.unit not in units: units.append(body.unit)
        changed = db.execute(update(ComprehensiveRound).where(ComprehensiveRound.id == record.id, ComprehensiveRound.version == body.version).values(state=state, version=body.version + 1)).rowcount
        if not changed: raise HTTPException(409, "学习进度已改变，请重新加载")
        db.refresh(record)
        return payload(record, connections)
