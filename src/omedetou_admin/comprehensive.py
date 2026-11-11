"""Server-owned sequence with in-place correction for textbook learning."""
import copy

def create_round(units, number=1):
    return {"number": number, "units": units, "queue": [{"unit": u, "kind": "meaning", "due": 0, "after": 0} for u in units],
            "passed": [], "clock": 0, "card": None, "introduced": []}

def current_task(state, now):
    batch = state.get('daily_batch')
    identities = state.get('grammar_keys', {})
    allowed = set(batch['groups']) if batch else None
    def in_batch(unit):
        return allowed is None or identities.get(unit, unit) in allowed
    if state["card"] and in_batch(state['card']):
        return {"unit": state["card"], "kind": "card"}
    # Legacy saved due/after fields no longer gate resumed practice.
    task = next((task for task in state['queue'] if in_batch(task['unit'])), None)
    if task and task['unit'] in state.get('requirements', {}):
        return task
    if task and (task["kind"] == "meaning" or task["kind"] == "connection" and state.get("grouped_meanings")) and task["unit"] not in state.get("introduced", []):
        return {"unit": task["unit"], "kind": "card"}
    return task

def advance_round(state, task, correct, now):
    state = copy.deepcopy(state)
    if current_task(state, now) != task:
        raise ValueError("当前项目已改变，请重新加载")
    unit, kind = task["unit"], task["kind"]
    if unit in state.get('requirements', {}):
        if kind != 'card' and not correct:return state
        state['queue'].remove(task)
        key=f'{unit}:{kind}'
        if key not in state['passed']:state['passed'].append(key)
        if kind=='card' and unit not in state.setdefault('introduced',[]):state['introduced'].append(unit)
        remaining=[stage for stage in state['requirements'][unit] if f'{unit}:{stage}' not in state['passed']]
        if remaining:state['queue'].insert(0,{'unit':unit,'kind':remaining[0],'due':0,'after':0})
        state['clock']+=1
        return state
    if kind == "card":
        introduced = state.setdefault("introduced", [])
        if unit not in introduced: introduced.append(unit)
        # Existing sessions may still be on the old post-meaning card stage.
        if not state["card"]: return state
        state["card"] = None
        if f"{unit}:connection" not in state["passed"] and not any(t["unit"] == unit and t["kind"] == "connection" for t in state["queue"]):
            state["queue"].insert(0, {"unit": unit, "kind": "connection", "due": 0, "after": 0})
        return state
    # A failed attempt must not introduce another grammar or advance stages.
    if not correct:
        return state
    state["queue"].remove(task)
    state["clock"] += 1
    if correct:
        key = f"{unit}:{kind}"
        if key not in state["passed"]: state["passed"].append(key)
    if kind == "meaning" and f"{unit}:connection" not in state["passed"] and not any(t["unit"] == unit and t["kind"] == "connection" for t in state["queue"]):
        state["queue"].insert(0, {"unit": unit, "kind": "connection", "due": 0, "after": 0})
    return state

def completed_units(state):
    return sum(unit_completed(state,u) for u in state['units'])


def unit_completed(state, unit):
    return all(f'{unit}:{kind}' in state.get('passed',[]) for kind in state.get('requirements',{}).get(unit,('meaning','connection')))


def memorized_unit_ids(state):
    passed = set(state.get("passed", []))
    completed = {unit for unit in state.get("units", [])
                 if unit_completed(state,unit)}
    return set(state.get("learned_units", [])) | completed

def round_finished(state):
    return completed_units(state) == len(state["units"]) and not state["queue"] and state["card"] is None
