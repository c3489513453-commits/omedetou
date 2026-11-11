import copy
from fastapi.testclient import TestClient
from sqlalchemy import select
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Textbook, ComprehensiveRound, UserTextbookPlan
from omedetou_admin.textbooks import visible_card
from learning_auth import authenticate
from test_grammar_workflow import scoped_ready


def test_new_public_books_start_unlisted_and_private_books_cannot_be_shelved(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        authenticate(client,'shelf-owner')
        created=client.post('/api/textbooks',json={'title':'准备中的教材'}).json()['item']
        assert created['listed'] is False
        assert created['id'] not in [b['id'] for b in client.get('/api/learning/textbooks').json()['items']]
        assert client.post('/api/learning/textbooks/selection',json={'textbook_id':created['id']}).status_code==404
        for value in (True,False):
            response=client.put('/api/textbooks/'+created['id']+'/listing',json={'listed':value})
            assert response.status_code==200,response.text
            assert response.json()['item']['listed'] is value
        from omedetou_admin.models import LearningUser
        with app.state.session_factory.begin() as db:
            owner=db.scalar(select(LearningUser))
            db.add(Textbook(id='private-shelf',title='个人书',scope_title='private:shelf',owner_user_id=owner.id))
        assert client.put('/api/textbooks/private-shelf/listing',json={'listed':False}).status_code==409
        assert client.put('/api/textbooks/'+created['id']+'/listing',json={'listed':'false'}).status_code==422


def test_unlisting_hides_learning_content_but_preserves_progress_and_admin_access(db_session):
    book,card,candidate,assets=scoped_ready(db_session)
    original=copy.deepcopy(card.published_payload)
    assert visible_card(db_session,card,'learner')
    book.listed=False;db_session.commit()
    assert not visible_card(db_session,card,'learner')
    assert card.published_payload==original
    book.listed=True;db_session.commit()
    assert visible_card(db_session,card,'learner')


def test_public_listing_switch_gates_cards_connections_audio_and_resumes_same_round(runtime_root):
    from omedetou_admin.models import LearningUser, UserTextbookSelection
    from omedetou_admin.comprehensive import create_round
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        authenticate(client,'shelf-learner')
        with app.state.session_factory() as db:
            book,card,candidate,assets=scoped_ready(db)
            user=db.scalar(select(LearningUser))
            book_id=book.id;card_id=card.id;scope=book.scope_title;user_id=user.id
            original=copy.deepcopy(card.published_payload)
            state=create_round([card_id+'::0'],3)
            db.add(ComprehensiveRound(user_id=user_id,book_title=scope,state=state,version=8))
            db.add(UserTextbookPlan(user_id=user_id,textbook_id=book_id,daily_goal=35))
            db.add(UserTextbookSelection(user_id=user_id,textbook_id=book_id))
            asset=assets[0];asset_id=asset.id
            media=app.state.settings.audio_root/asset.mp3_relative_path
            media.parent.mkdir(parents=True,exist_ok=True);media.write_bytes(b'test-audio')
            db.commit()
        assert client.get('/api/learning/cards').json()['cards']
        assert client.get('/api/learning/connection-exercises').json()['exercises']
        assert client.get(f'/api/audio/public/{asset_id}').status_code==200
        for listed in (False,True):
            response=client.put(f'/api/textbooks/{book_id}/listing',json={'listed':listed})
            assert response.status_code==200,response.text
            assert response.json()['item']['management_summary']['released_cards']==1
            catalogue=client.get('/api/learning/textbooks').json()
            assert bool(catalogue['items']) is listed
            assert bool(client.get('/api/learning/cards').json()['cards']) is listed
            assert bool(client.get('/api/learning/connection-exercises').json()['exercises']) is listed
            assert client.get(f'/api/audio/public/{asset_id}').status_code==(200 if listed else 404)
            assert client.get('/api/cards/'+card_id).status_code==200
            if not listed:
                assert client.post('/api/learning/comprehensive/start',json={'book_title':scope}).status_code==404
            with app.state.session_factory() as db:
                record=db.scalar(select(ComprehensiveRound))
                assert record.state==state and record.version==8
                assert db.get(UserTextbookPlan,(user_id,book_id)).daily_goal==35
                assert db.get(Textbook,book_id).scope_title==scope
        assert catalogue['selected_id']==book_id


def test_listing_migration_preserves_existing_books(runtime_root):
    from alembic import command
    from sqlalchemy import text
    from omedetou_admin.db import create_engine_for,migrate_database
    from test_account_migration import run_revision
    engine=create_engine_for(Settings.from_env(runtime_root))
    run_revision(engine,command.upgrade,'0018_grammar_releases')
    with engine.begin() as db:
        db.execute(text("INSERT INTO textbooks (id,title,scope_title,description,color,levels,created_at) VALUES ('old','旧教材','旧教材','','#687e87','[]','2026-11-09')"))
    migrate_database(engine)
    with engine.connect() as db:
        assert db.execute(text("SELECT listed FROM textbooks WHERE id='old'")).scalar_one()==1
    engine.dispose()
