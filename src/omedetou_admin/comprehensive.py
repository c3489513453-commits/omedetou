"""Server-owned sequence and queue-tail retries for textbook learning."""
import copy

def create_round(units, number=1):
    return {"number": number, "units": units, "queue": [{"unit": u, "kind": "meaning", "due": 0, "after": 0} for u in units],
            "passed": [], "clock": 0, "card": None, "introduced": []}

def current_task(state, now):
    if state["card"]:
        return {"unit": state["card"], "kind": "card"}
    # Legacy saved due/after fields no longer gate resumed practice.
    task = next(iter(state["queue"]), None)
    if task and task["kind"] == "meaning" and task["unit"] not in state.get("introduced", []):
        return {"unit": task["unit"], "kind": "card"}
    return task

def advance_round(state, task, correct, now):
    state = copy.deepcopy(state)
    if current_task(state, now) != task:
        raise ValueError("当前项目已改变，请重新加载")
    unit, kind = task["unit"], task["kind"]
    if kind == "card":
        introduced = state.setdefault("introduced", [])
        if unit not in introduced: introduced.append(unit)
        # Existing sessions may still be on the old post-meaning card stage.
        if not state["card"]: return state
        state["card"] = None
        if f"{unit}:connection" not in state["passed"] and not any(t["unit"] == unit and t["kind"] == "connection" for t in state["queue"]):
            state["queue"].insert(0, {"unit": unit, "kind": "connection", "due": 0, "after": 0})
        return state
    state["queue"].remove(task)
    state["clock"] += 1
    if correct:
        key = f"{unit}:{kind}"
        if key not in state["passed"]: state["passed"].append(key)
    else:
        state["queue"].append({**task, "due": 0, "after": 0})
    if kind == "meaning" and f"{unit}:connection" not in state["passed"] and not any(t["unit"] == unit and t["kind"] == "connection" for t in state["queue"]):
        state["queue"].insert(0, {"unit": unit, "kind": "connection", "due": 0, "after": 0})
    return state

def completed_units(state):
    return sum(all(f"{u}:{kind}" in state["passed"] for kind in ("meaning", "connection")) for u in state["units"])


def memorized_unit_ids(state):
    passed = set(state.get("passed", []))
    completed = {unit for unit in state.get("units", [])
                 if all(f"{unit}:{kind}" in passed for kind in ("meaning", "connection"))}
    return set(state.get("learned_units", [])) | completed

def round_finished(state):
    return completed_units(state) == len(state["units"]) and not state["queue"] and state["card"] is None
