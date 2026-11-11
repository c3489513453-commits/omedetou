"""Grammar-level daily limits layered over the original per-usage round state."""
import json
from .comprehensive import unit_completed
from .grammar_groups import grammar_key


def unit_grammar_keys(cards):
    return {f"{card['id']}::{index}": json.dumps(grammar_key(card), ensure_ascii=False)
            for card in cards for index, usage in enumerate(card['content']['usages']) if usage.get('meaning')}


def grouped_units(state):
    groups = {}
    identities = state.get('grammar_keys', {})
    for unit in state['units']:
        groups.setdefault(identities.get(unit, unit), []).append(unit)
    return groups


def completed_grammars(state):
    return {key for key, units in grouped_units(state).items() if all(unit_completed(state, unit) for unit in units)}


def batch_finished(state):
    batch = state.get('daily_batch')
    return bool(batch and batch.get('groups')) and set(batch['groups']) <= completed_grammars(state)


def daily_progress(state, day):
    saved = state.get('daily_progress', {})
    if saved.get('date') == day:
        return saved
    completed = completed_grammars(state)
    dated = set(state.get('study_dates', {}).get(day, []))
    today = {key for key, units in grouped_units(state).items() if key in completed and dated.intersection(units)}
    return {'date': day, 'baseline': sorted(completed - today), 'completed': sorted(today)}


def prepare_batch(state, goal, day, *, new_batch=False):
    state['daily_progress'] = daily_progress(state, day)
    state['daily_goal'] = goal
    batch = state.get('daily_batch')
    # Resuming never starts extra work; a deliberate new entry is required.
    if batch and batch.get('date') == day:
        if batch.get('goal') == goal and (not batch_finished(state) or not new_batch):
            return
    completed = completed_grammars(state)
    identities = state.get('grammar_keys', {})
    pending = list(dict.fromkeys(identities.get(task['unit'], task['unit']) for task in
        ([{'unit': state['card']}] if state.get('card') else []) + state['queue']
        if identities.get(task['unit'], task['unit']) not in completed))
    today_count = len(state['daily_progress']['completed'])
    daily_goal = effective_daily_goal(state, goal, day)
    size = max(1, daily_goal - today_count) if today_count < daily_goal else goal
    state['daily_batch'] = {'date': day, 'groups': pending[:size], 'goal': goal}


def record_daily_completions(previous, state, day):
    progress = daily_progress(previous, day)
    state['daily_progress'] = {**progress, 'completed': sorted(set(progress['completed']) |
        (completed_grammars(state) - completed_grammars(previous)))}


def effective_daily_goal(state, goal, day):
    progress = daily_progress(state, day)
    # The dated baseline keeps the final short day's target stable as items pass.
    capacity = len(set(grouped_units(state)) - set(progress['baseline']))
    return min(goal, max(capacity, len(progress['completed'])))


def progress_fields(state, goal, day):
    completed = completed_grammars(state)
    groups = grouped_units(state)
    today_count = len(daily_progress(state, day)['completed'])
    daily_goal = effective_daily_goal(state, goal, day)
    batch = state.get('daily_batch', {})
    batch_groups = set(batch.get('groups', []))
    return {'grammar_total': len(groups), 'grammar_completed': len(completed),
        'grammar_remaining': len(groups) - len(completed),
        'batch_total': len(batch_groups), 'batch_completed': len(batch_groups & completed),
        'batch_finished': batch_finished(state),
        'daily_plan_goal': goal, 'daily_goal': daily_goal, 'daily_target': daily_goal, 'daily_completed': today_count,
        'daily_goal_reached': bool(daily_goal) and today_count >= daily_goal}
