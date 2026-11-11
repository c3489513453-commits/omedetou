from copy import deepcopy

import pytest

from omedetou_admin.source_capabilities import infer_learning_modes


def payload():
    return {'source': {}, 'content': {'grammar': '～例', 'reading': 'れい', 'usages': [
        {'meaning': '含义', 'connection': None, 'example': {'ja': None, 'highlights': []}},
    ]}}


def test_summary_uses_only_extracted_learning_capabilities():
    card = payload()
    card['source']['exam_frequency'] = {'count': 3, 'source_note': '原书统计'}
    before = deepcopy(card)
    assert infer_learning_modes(card) == ['cards', 'meaning', 'title_audio']
    assert card == before


def test_connection_requires_every_usage_to_have_real_eligible_source():
    card = payload()
    usage = card['content']['usages'][0]
    usage.update(connection='名词＋例', example={'ja': 'これは例です。', 'highlights': [
        {'kind': 'grammar', 'start': 3, 'end': 4, 'surface': '例', 'group': 0},
    ]})
    assert infer_learning_modes(card) == ['cards', 'meaning', 'connection', 'title_audio', 'example_audio']
    card['content']['usages'].append(deepcopy(payload()['content']['usages'][0]))
    assert infer_learning_modes(card) == ['cards', 'meaning', 'title_audio', 'example_audio']


@pytest.mark.parametrize('field', ['connection', 'ja', 'highlights'])
def test_incomplete_connection_source_is_not_selected(field):
    card = payload()
    usage = card['content']['usages'][0]
    usage.update(connection='名词＋例', example={'ja': 'これは例です。', 'highlights': [
        {'kind': 'grammar', 'start': 3, 'end': 4, 'surface': '例', 'group': 0},
    ]})
    if field == 'connection':
        usage[field] = None
    else:
        usage['example'][field] = [] if field == 'highlights' else None
    selected = infer_learning_modes(card)
    assert 'connection' not in selected
    assert ('example_audio' in selected) == (field != 'ja')
