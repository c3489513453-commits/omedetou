import copy
import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card, ComprehensiveRound, GrammarFavorite, UserWrongAnswer, WorkflowStatus, GrammarRelease, Textbook
from learning_auth import authenticate

FIXTURE = Path(__file__).parents[1] / 'cards/fixtures/valid-highlights-v1.2.json'


def seed(app):
    payload = json.loads(FIXTURE.read_text(encoding='utf-8'))['cards'][0]
    payload['source']['book_title'] = '目录测试教材'
    with app.state.session_factory.begin() as db:
        for number, status in [(1, WorkflowStatus.PUBLISHED), (2, WorkflowStatus.PUBLISHED), (3, WorkflowStatus.PENDING_REVIEW)]:
            item = copy.deepcopy(payload); item['id'] = f'card_{number:012d}'
            db.add(Card(id=item['id'], workflow_status=status, original_payload=item, draft_payload=item, published_payload=item if number != 3 else None, version_number=1))
    return 'card_000000000001', 'card_000000000002', 'card_000000000003'


def test_library_is_read_only_and_uses_account_records(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        user = authenticate(client)
        first, second, _ = seed(app)
        with app.state.session_factory.begin() as db:
            count = len(db.get(Card, first).published_payload['content']['usages'])
            db.add(ComprehensiveRound(user_id=user, book_title='目录测试教材', state={'units': [first+'::0'], 'passed': [], 'learned_units': [f'{first}::{i}' for i in range(count)]}, version=7))
            db.add(UserWrongAnswer(user_id=user, practice_type='meaning', card_id=first, usage_index=0, wrong_count=3))
        response = client.get('/api/learning/grammar-library', params={'book_title': '目录测试教材'})
        assert response.status_code == 200, response.text
        items = response.json()['items']
        assert [i['card_id'] for i in items] == [first, second]
        assert items[0] == {'card_id': first, 'learned': True, 'favorite': False, 'wrong_count': 3}
        assert items[1]['learned'] is False
        with app.state.session_factory() as db:
            record = db.scalar(select(ComprehensiveRound))
            assert record.version == 7
            assert len(list(db.scalars(select(ComprehensiveRound)))) == 1
        authenticate(client, 'another-learner')
        items = client.get('/api/learning/grammar-library', params={'book_title': '目录测试教材'}).json()['items']
        assert all(not i['learned'] and i['wrong_count'] == 0 for i in items)


def test_favorite_is_idempotent_persistent_and_checks_visibility(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        assert client.get('/api/learning/grammar-library?book_title=x').status_code == 401
        user = authenticate(client)
        first, _, hidden = seed(app)
        url = f'/api/learning/grammar-library/{first}/favorite'
        for _ in range(2):
            assert client.put(url, json={'favorite': True}).status_code == 200
        with app.state.session_factory() as db:
            assert len(list(db.scalars(select(GrammarFavorite)))) == 1
        assert client.get('/api/learning/grammar-library?book_title=目录测试教材').json()['items'][0]['favorite']
        assert client.put(f'/api/learning/grammar-library/{hidden}/favorite', json={'favorite': True}).status_code == 404
        assert client.put(url, json={'favorite': 'true'}).status_code == 422
        authenticate(client, 'another-learner')
        assert client.put(url, json={'favorite': False}).status_code == 200
        with app.state.session_factory() as db:
            assert db.get(GrammarFavorite, (user, first)) is not None


def test_library_hides_unlisted_and_unreleased_grammar_and_requires_csrf(runtime_root):
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        first, second, _ = seed(app)
        with app.state.session_factory.begin() as db:
            book = Textbook(id='test-library-book', title='目录测试教材', scope_title='目录测试教材', listed=False)
            db.add(book)
        url = '/api/learning/grammar-library?book_title=目录测试教材'
        assert client.get(url).json()['items'] == []
        assert client.put(f'/api/learning/grammar-library/{first}/favorite', json={'favorite': True}).status_code == 404
        with app.state.session_factory.begin() as db:
            db.get(Textbook, 'test-library-book').listed = True
            db.add(GrammarRelease(card_id=second, suspended=True))
        assert [i['card_id'] for i in client.get(url).json()['items']] == [first]
        del client.headers['X-CSRF-Token']
        assert client.put(f'/api/learning/grammar-library/{first}/favorite', json={'favorite': True}).status_code == 403


def test_connection_mistakes_are_added_to_meaning_mistakes(runtime_root):
    from test_grammar_workflow import scoped_ready
    app = create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        user = authenticate(client)
        with app.state.session_factory() as db:
            book, card, candidate, _ = scoped_ready(db)
            db.add(UserWrongAnswer(user_id=user, practice_type='connection', exercise_id=candidate.exercise.id, wrong_count=4))
            db.add(UserWrongAnswer(user_id=user, practice_type='meaning', card_id=card.id, usage_index=0, wrong_count=2))
            db.commit(); scope = book.scope_title
        data = client.get('/api/learning/grammar-library', params={'book_title': scope}).json()
        assert data['items'][0]['wrong_count'] == 6
