import time
import copy
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from ..auth_context import AuthContext, require_active_verified_user
from ..models import ComprehensiveRound, Textbook, UserTextbookPlan, UserWrongAnswer, utc_now
from ..comprehensive import create_round, current_task, advance_round, completed_units, round_finished, memorized_unit_ids, unit_completed
from ..comprehensive_batches import unit_grammar_keys, grouped_units, prepare_batch, record_daily_completions, progress_fields
from .learning import learning_cards, learning_connection_exercises, SHANGHAI

router = APIRouter(prefix="/api/learning/comprehensive", tags=["learning-comprehensive"])

class Start(BaseModel):
    model_config = ConfigDict(extra="forbid")
    book_title: str = Field(min_length=1, max_length=512)
    restart: bool = False
    new_batch: StrictBool = False

class Answer(Start):
    version: int
    unit: str
    kind: str
    correct: StrictBool = False
    group_meanings: StrictBool = False

def manifest(request, title):
    cards = learning_cards(request)["cards"]
    units = [f'{c["id"]}::{i}' for c in cards if (c["source"].get("book_title") or c["source"].get("display")) == title for i, usage in enumerate(c["content"]["usages"]) if usage.get("meaning")]
    connections = {f'{e["source"]["card_id"]}::{e["source"].get("usage_index", 0)}': e["exercise_id"] for e in learning_connection_exercises(request)["exercises"]}
    for c in cards:
        selected=c.get('source',{}).get('learning_modes')
        if selected is not None and 'connection' not in selected:
            for i in range(len(c['content']['usages'])):connections[f'{c["id"]}::{i}']=None
    return units, {u: connections[u] for u in units if u in connections}


def selected_requirements(request,title):
    from ..learning_modes import requirements
    return {f'{c["id"]}::{i}':requirements(c) for c in learning_cards(request)['cards']
        if (c['source'].get('book_title') or c['source'].get('display'))==title and 'learning_modes' in c['source']
        for i in range(len(c['content']['usages']))}


def apply_requirements(state,rules,connections):
    if not rules:return state
    # Keep old passed/learned/date history; only rebuild pending work for configured units.
    state['requirements']={**state.get('requirements',{}),**rules}
    for unit,stages in rules.items():
        if unit not in state['units']:continue
        state['queue']=[task for task in state['queue'] if task['unit']!=unit]
        if unit in state.get('introduced',[]) and 'card' in stages and f'{unit}:card' not in state['passed']:state['passed'].append(f'{unit}:card')
        remaining=[stage for stage in stages if f'{unit}:{stage}' not in state['passed']]
        if remaining and unit in connections:state['queue'].append({'unit':unit,'kind':remaining[0],'due':0,'after':0})
    return state

def payload(record, connections):
    state = record.state
    task = current_task(state, time.time())
    missing = [u for u in state["units"] if u not in connections]
    return {"version": record.version, "book_title": record.book_title, "round": state["number"],
        "total": len(state["units"]), "completed": completed_units(state), "task": task,
        "connections": connections, "missing": len(missing),
        "finished": round_finished(state), "round_finished": round_finished(state),
        **progress_fields(state, state.get('daily_goal', min(50, len(grouped_units(state)))), datetime.now(SHANGHAI).date().isoformat()),
        "retry_at": min((t["due"] for t in state["queue"]), default=None) if task is None else None}

@router.post("/start")
def start(body: Start, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    units, connections = manifest(request, body.book_title)
    rules=selected_requirements(request,body.book_title)
    if not units: raise HTTPException(404, "教材暂无已发布语法")
    with request.app.state.session_factory.begin() as db:
        book = db.scalar(select(Textbook).where(Textbook.scope_title == body.book_title))
        plan = db.get(UserTextbookPlan, (context.user.id, book.id)) if book else None
        identities = unit_grammar_keys(learning_cards(request)['cards'])
        day = datetime.now(SHANGHAI).date().isoformat()
        def configure(state, reopen=False):
            state['grammar_keys'] = {**state.get('grammar_keys', {}), **{u: identities[u] for u in state['units'] if u in identities}}
            goal = plan.daily_goal if plan else min(50, len(grouped_units(state)))
            prepare_batch(state, goal, day, new_batch=body.new_batch or reopen)
        record = db.scalar(select(ComprehensiveRound).where(ComprehensiveRound.user_id == context.user.id, ComprehensiveRound.book_title == body.book_title))
        if record is None:
            state = create_round(units)
            state["queue"] = [t for t in state["queue"] if t["unit"] in connections]
            apply_requirements(state,rules,connections)
            configure(state)
            record = ComprehensiveRound(user_id=context.user.id, book_title=body.book_title, state=state, version=1)
            try:
                with db.begin_nested():
                    db.add(record); db.flush()
            except IntegrityError:
                record = db.scalar(select(ComprehensiveRound).where(ComprehensiveRound.user_id == context.user.id, ComprehensiveRound.book_title == body.book_title))
                if record is None: raise
        else:
            frozen = False
            if not body.restart and round_finished(record.state) and not any(record.state.get('requirements',{}).get(u)!=r for u,r in rules.items()):
                from ..textbooks import has_appended_materials
                new_ready_units = (set(units) - set(record.state['units'])) & set(connections)
                if not (book and book.owner_user_id == context.user.id and has_appended_materials(db, book) and new_ready_units):
                    frozen = True
            if body.restart and not round_finished(record.state):
                raise HTTPException(409, "本轮教材尚未全部完成")
            state = create_round(units, record.state["number"] + 1) if body.restart else copy.deepcopy(record.state)
            if body.restart: state["learned_units"] = sorted(memorized_unit_ids(record.state))
            if body.restart: state["study_dates"] = copy.deepcopy(record.state.get("study_dates", {}))
            if body.restart and record.state.get('daily_progress'):
                state['daily_progress'] = copy.deepcopy(record.state['daily_progress'])
                if not state['daily_progress'].get('completed'):
                    state['daily_progress']['baseline'] = []
            if body.restart and record.state.get("study_dates_unknown_through"):
                state["study_dates_unknown_through"] = record.state["study_dates_unknown_through"]
            if body.restart: state["queue"] = [t for t in state["queue"] if t["unit"] in connections]
            # Add newly published units and newly supplied connection questions.
            state["units"] = list(dict.fromkeys(state["units"] + ([] if frozen else units)))
            state["queue"] = [t for t in state["queue"] if t["unit"] in connections]
            if state["card"] not in connections: state["card"] = None
            for unit in units:
                if frozen: break
                if unit in connections and not any(t["unit"] == unit for t in state["queue"]) and state["card"] != unit and f"{unit}:connection" not in state["passed"]:
                    state["queue"].append({"unit": unit, "kind": "connection" if f"{unit}:meaning" in state["passed"] else "meaning", "due": 0, "after": 0})
            apply_requirements(state,rules,connections)
            configure(state, reopen=round_finished(record.state) and not round_finished(state))
            if state != record.state:
                changed = db.execute(update(ComprehensiveRound).where(ComprehensiveRound.id == record.id, ComprehensiveRound.version == record.version).values(state=state, version=record.version + 1)).rowcount
                if not changed: raise HTTPException(409, "学习进度已改变，请重新加载")
                db.refresh(record)
        return payload(record, connections)

@router.post("/answer")
def answer(body: Answer, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    _, connections = manifest(request, body.book_title)
    current_rules=selected_requirements(request,body.book_title)
    with request.app.state.session_factory.begin() as db:
        record = db.scalar(select(ComprehensiveRound).where(ComprehensiveRound.user_id == context.user.id, ComprehensiveRound.book_title == body.book_title))
        if record is None: raise HTTPException(404, "未找到当前教材学习轮次")
        task = current_task(record.state, time.time())
        if record.version != body.version or task is None or (task["unit"], task["kind"]) != (body.unit, body.kind):
            raise HTTPException(409, "学习进度已改变，请重新加载")
        if body.unit not in connections: raise HTTPException(409, "此语法接续题已下架，请返回首页重新进入")
        if body.unit in current_rules and body.kind not in current_rules[body.unit]:
            raise HTTPException(409,'此学习环节已关闭，请重新进入综合学习')
        now = time.time()
        state = advance_round(record.state, task, body.correct, now)
        if body.kind=='meaning' and body.correct and body.group_meanings:
            from ..grammar_groups import meaning_groups,apply_group_meaning
            groups=meaning_groups(learning_cards(request)['cards'])
            # The manifest also controls disabled/unavailable work; never complete unrelated units.
            groups={unit:[member for member in members if member in connections] for unit,members in groups.items()}
            apply_group_meaning(state,body.unit,groups)
        day = datetime.fromtimestamp(now, SHANGHAI).date().isoformat()
        dated_units = {unit for units in record.state.get("study_dates", {}).values() for unit in units}
        if memorized_unit_ids(record.state) - dated_units:
            state.setdefault("study_dates_unknown_through", day)
        for unit in state['units']:
            if unit_completed(state,unit) and not unit_completed(record.state,unit):
                units = state.setdefault("study_dates", {}).setdefault(day, [])
                if unit not in units: units.append(unit)
        record_daily_completions(record.state, state, day)
        wrong_unit = None
        if body.kind != 'card' and not body.correct:
            key = state.get('grammar_keys', {}).get(body.unit, body.unit)
            if key not in state.setdefault('wrong_grammars', []):
                state['wrong_grammars'].append(key)
                wrong_unit = min(grouped_units(state)[key])
        changed = db.execute(update(ComprehensiveRound).where(ComprehensiveRound.id == record.id, ComprehensiveRound.version == body.version).values(state=state, version=body.version + 1)).rowcount
        if not changed: raise HTTPException(409, "学习进度已改变，请重新加载")
        if wrong_unit is not None:
            card_id, separator, index = wrong_unit.rpartition('::')
            card_id, index = (card_id, int(index)) if separator else (wrong_unit, 0)
            wrong = db.scalar(select(UserWrongAnswer).where(UserWrongAnswer.user_id == context.user.id,
                UserWrongAnswer.card_id == card_id, UserWrongAnswer.usage_index == index))
            if wrong is None:
                db.add(UserWrongAnswer(user_id=context.user.id, practice_type='meaning', card_id=card_id, usage_index=index,
                    first_attempt_correct=False, wrong_count=1))
            else:
                wrong.wrong_count += 1
                wrong.updated_at = utc_now()
                wrong.resolved_at = None
        db.refresh(record)
        return payload(record, connections)
