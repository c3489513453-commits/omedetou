"""Published grammar identity and grouped meaning completion; cards/connections stay per usage."""
import re
import unicodedata
from .learning_modes import enabled


def grammar_key(card):
    source=card.get('source') or {}
    title=re.sub(r'\s+','',unicodedata.normalize('NFKC',card.get('content',{}).get('grammar') or ''))
    title=re.sub(r'^[~〜～]+','',title)
    return ((source.get('book_title') or source.get('display') or '').strip(),title or card['id'])


def meaning_groups(cards):
    grouped={}
    for card in cards:
        if not enabled(card,'meaning'):continue
        values=grouped.setdefault(grammar_key(card),[])
        for index,usage in enumerate(card['content']['usages']):
            if usage.get('meaning'):values.append(f"{card['id']}::{index}")
    return {unit:values for values in grouped.values() for unit in values}


def apply_group_meaning(state,unit,groups):
    members=set(groups.get(unit,[unit]))&set(state['units'])
    for member in members:
        if f'{member}:meaning' not in state['passed']:state['passed'].append(f'{member}:meaning')
    pending=[]
    for task in state['queue']:
        if task['unit'] in members and task['kind']=='meaning':
            member=task['unit'];rules=state.get('requirements',{}).get(member)
            remaining=[kind for kind in rules if f'{member}:{kind}' not in state['passed']] if rules is not None else ([] if f'{member}:connection' in state['passed'] else ['connection'])
            if not remaining:continue
            task={**task,'kind':remaining[0]}
        pending.append(task)
    state['queue']=pending
    state['grouped_meanings']=True
