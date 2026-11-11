import copy
import json
from pathlib import Path
from omedetou_cards.finalize import finalize_document
from omedetou_cards.schema import validate_document


def test_optional_exam_sources_survive_final_document_without_inferred_count():
    fixture=Path(__file__).parent/'fixtures'/'valid-highlights-v1.2.json'
    document=json.loads(fixture.read_text(encoding='utf-8'))
    card=copy.deepcopy(document['cards'][0]);card.pop('id')
    card['source']['exam_frequency']={'sources':['N5-2017.7真题']}
    for usage in card['content']['usages']:
        usage['example']['grammar_matches']=[]
    candidate={'chunk_id':'chunk_0001','cards':[card]}
    result,stats=finalize_document(document['document'],[candidate],document['generated_at'])
    validate_document(result)
    assert result['cards'][0]['source']['exam_frequency']=={'sources':['N5-2017.7真题']}
