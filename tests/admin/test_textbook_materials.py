import copy
import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from learning_auth import authenticate
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card, CardVersion, ComprehensiveRound, JobStatus, ProcessingJob, SourceFile, Textbook, WorkflowStatus
from omedetou_admin.comprehensive import create_round, memorized_unit_ids
from test_textbook_api import pdf_bytes


def test_material_levels_history_ownership_versions_and_removal(runtime_root):
    app = create_app(Settings.from_env(runtime_root))
    with TestClient(app) as owner, TestClient(app) as other:
        authenticate(owner, 'material-owner'); authenticate(other, 'material-other')
        files = [('files', ('first.pdf', pdf_bytes(), 'application/pdf')),
                 ('files', ('second.pdf', pdf_bytes(200), 'application/pdf'))]
        response = owner.post('/api/learning/textbooks', data={'name': '分级学习', 'material_level': 'N1'}, files=files)
        assert response.status_code == 200, response.text
        book = response.json()['item']
        assert book['levels'] == ['N1']
        assert [m['level'] for m in book['materials']] == ['N1', 'N1']
        first, second = book['materials']
        assert first['id'] != second['id'] and first['version'] == 1
        base = f"/api/learning/textbooks/{book['id']}/materials"
        # Busy imports cannot race with a grade edit or removal.
        assert owner.patch(f"{base}/{first['id']}", json={'level': 'N2', 'expected_version': 1}).status_code == 409
        payload = json.loads((Path(__file__).parents[1] / 'cards/fixtures/valid-highlights-v1.2.json').read_text(encoding='utf-8'))['cards'][0]
        ids = []
        with app.state.session_factory.begin() as db:
            target = db.get(Textbook, book['id'])
            jobs = list(db.scalars(select(ProcessingJob).where(ProcessingJob.textbook_id == target.id).order_by(ProcessingJob.id)))
            for index, job in enumerate(jobs):
                job.status = JobStatus.COMPLETED
                value = copy.deepcopy(payload); value['id'] = f'card_{index:012d}'
                value['source']['book_title'] = target.scope_title
                value['source']['level'] = 'N5'  # Material classification overrides extraction guesses.
                value['content']['usages'] = value['content']['usages'][:1]
                card = Card(id=value['id'], original_payload=value, draft_payload=value, published_payload=value,
                            source_file_id=job.source_file_id, workflow_status=WorkflowStatus.PUBLISHED, version_number=1)
                card.versions.append(CardVersion(version_number=1, payload=value, action='publish'))
                db.add(card); db.flush(); ids.append(card.id)
            state = create_round([f'{i}::0' for i in ids], 4)
            state['passed'] = [f'{ids[0]}::0:meaning', f'{ids[0]}::0:connection']
            state['queue'] = [q for q in state['queue'] if q['unit'] != f'{ids[0]}::0']
            db.add(ComprehensiveRound(user_id=target.owner_user_id, book_title=target.scope_title, state=state, version=7))
        # Classification tests use fully ready content, matching the private learning gate.
        from omedetou_admin.connection_repository import ConnectionCandidateRepository
        from omedetou_admin.connection_jobs import ConnectionJobService
        from test_connection_jobs import FakeDify
        from omedetou_admin.audio_assets import sync_published_audio_assets
        from omedetou_admin.models import AudioAssetStatus
        with app.state.session_factory() as db:
            for ident in ids:
                card=db.get(Card,ident)
                candidate=ConnectionCandidateRepository(db).add_usage(card,0)
                service=ConnectionJobService(db,FakeDify());service.enqueue([candidate.id]);service.run_next()
                for asset in sync_published_audio_assets(db,card):
                    asset.status=AudioAssetStatus.PUBLISHED;asset.mp3_relative_path='test/classification.mp3'
            db.commit()
        assert {c['source']['level'] for c in owner.get('/api/learning/cards').json()['cards']} == {'N1'}
        url = f"{base}/{first['id']}"
        assert other.patch(url, json={'level': 'N2', 'expected_version': 1}).status_code == 404
        assert other.request('DELETE', url, json={'expected_version': 1}).status_code == 404
        assert owner.patch(url, json={'level': 'N9', 'expected_version': 1}).status_code == 422
        changed = owner.patch(url, json={'level': None, 'expected_version': 1})
        assert changed.status_code == 200, changed.text
        assert changed.json()['item']['materials'][0]['level'] is None
        assert owner.patch(url, json={'level': 'N2', 'expected_version': 1}).status_code == 409
        assert {c['source']['level'] for c in owner.get('/api/learning/cards').json()['cards']} == {None, 'N1'}
        # Selected grade still includes unassigned grammar; other grades do not leak in.
        session = owner.post('/api/learning/practice/sessions', json={'practice_type':'meaning', 'book_title':book['scope_title'], 'levels':['N2'], 'question_ids':[f'{ids[0]}::0']})
        assert session.status_code == 200, session.text
        assert owner.post('/api/learning/practice/sessions', json={'practice_type':'meaning', 'book_title':book['scope_title'], 'levels':['N2'], 'question_ids':[f'{ids[1]}::0']}).status_code == 422
        changed = owner.patch(url, json={'level':'N2', 'expected_version':2})
        assert changed.json()['item']['levels'] == ['N1', 'N2']
        deleted = owner.request('DELETE', url, json={'expected_version':3})
        assert deleted.status_code == 200, deleted.text
        assert deleted.json()['item']['levels'] == ['N1']
        assert [m['id'] for m in deleted.json()['item']['materials']] == [second['id']]
        assert [c['id'] for c in owner.get('/api/learning/cards').json()['cards']] == [ids[1]]
        assert owner.get('/api/learning/practice/sessions/'+session.json()['id']).json()['items'][0]['status'] == 'removed'
        assert owner.post('/api/learning/practice/sessions/'+session.json()['id']+'/questions/'+ids[0]+'::0/complete', json={'is_correct':True}).status_code == 409
        with app.state.session_factory() as db:
            saved = db.scalar(select(ComprehensiveRound))
            assert saved.state['number'] == 4 and saved.state['units'] == [f'{ids[1]}::0']
            assert f'{ids[0]}::0' in memorized_unit_ids(saved.state)
            assert db.get(Card, ids[0]) is not None  # Keep history, audio and administrative trace.
            assert len(list(db.scalars(select(SourceFile)))) == 2
            assert db.get(Card, ids[0]).version_number == 1
        # Shared source file in another owner's book is independent.
        other_book = other.post('/api/learning/textbooks', data={'name':'其它教材', 'material_level':'N3'}, files=files).json()['item']
        assert [m['level'] for m in other_book['materials']] == ['N3', 'N3']
        restored = owner.post(base, data={'material_level':'N4'}, files={'files':('first.pdf',pdf_bytes(),'application/pdf')})
        assert restored.status_code == 200, restored.text
        assert restored.json()['item']['levels'] == ['N1','N4']
        assert len(restored.json()['item']['materials']) == 2
        assert restored.json()['restored_files'] == 1 and '恢复' in restored.json()['message']


def test_material_upload_rejects_invalid_grade_and_append_aggregates(runtime_root):
    app = create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        authenticate(client, 'grade-upload')
        file = {'files':('a.pdf',pdf_bytes(),'application/pdf')}
        assert client.post('/api/learning/textbooks', data={'name':'测试','material_level':'N1,N2'},files=file).status_code == 422
        book=client.post('/api/learning/textbooks',data={'name':'测试','material_level':''},files=file).json()['item']
        assert book['levels'] == [] and book['materials'][0]['level'] is None
        response=client.post(f"/api/learning/textbooks/{book['id']}/materials",data={'material_level':'N2'},files={'files':('b.pdf',pdf_bytes(300),'application/pdf')})
        assert response.status_code == 200, response.text
        assert response.json()['item']['levels'] == ['N2']
        assert [m['level'] for m in response.json()['item']['materials']] == [None,'N2']


def test_each_pending_file_keeps_its_grade_on_create_and_append(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        authenticate(client,'individual-file-grades')
        files=[('files',('one.pdf',pdf_bytes(100),'application/pdf')),('files',('two.pdf',pdf_bytes(200),'application/pdf'))]
        result=client.post('/api/learning/textbooks',data={'name':'逐份等级','material_levels':'["N1",""]'},files=files)
        assert result.status_code==200,result.text
        book=result.json()['item'];assert [m['level'] for m in book['materials']]==['N1',None]
        url=f"/api/learning/textbooks/{book['id']}/materials"
        more=[('files',('three.pdf',pdf_bytes(300),'application/pdf')),('files',('four.pdf',pdf_bytes(400),'application/pdf'))]
        result=client.post(url,data={'material_levels':'["N2","N3"]'},files=more)
        assert result.status_code==200,result.text
        assert {m['filename']:m['level'] for m in result.json()['item']['materials']}=={'one.pdf':'N1','two.pdf':None,'three.pdf':'N2','four.pdf':'N3'}
        assert result.json()['item']['levels']==['N1','N2','N3']
        for value in ['["N1"]','["N1","N7"]','{}','[null,[]]','invalid']:
            assert client.post(url,data={'material_levels':value},files=more).status_code==422,value
        duplicate=client.post(url,data={'material_levels':'["N1","N2"]'},files=[('files',('same-a.pdf',pdf_bytes(500),'application/pdf')),('files',('same-b.pdf',pdf_bytes(500),'application/pdf'))])
        assert duplicate.status_code==422
        assert len(client.get('/api/learning/textbooks').json()['items'][0]['materials'])==4


def test_active_auxiliary_scope_adds_newly_eligible_and_restores_regraded_items(db_session):
    from omedetou_admin.practice_service import PracticeService
    service = PracticeService(db_session)
    original = service.get_or_create_session('scope-owner', 'meaning', None, ['a::0','b::0'], book_title='private:scope', levels=['N1'])
    service.record_wrong(original.id, 'b::0')
    first_wrong = original.items[1].first_wrong_at
    resumed = service.get_or_create_session('scope-owner', 'meaning', None, ['a::0','c::0'], book_title='private:scope', levels=['N1'])
    assert resumed.id == original.id
    assert [(i.question_id,i.status) for i in resumed.items] == [('a::0','pending'),('b::0','removed'),('c::0','pending')]
    restored = service.get_or_create_session('scope-owner', 'meaning', None, ['a::0','b::0','c::0'], book_title='private:scope', levels=['N1'])
    assert restored.items[1].status == 'pending' and restored.items[1].first_wrong_at == first_wrong
    assert len({i.position for i in restored.items}) == 3


def test_material_migration_backfills_owned_names_without_changing_existing_tables(runtime_root):
    from alembic import command
    from sqlalchemy import inspect, text
    from sqlalchemy.orm import Session
    from omedetou_admin.db import create_engine_for
    from omedetou_admin.models import LearningUser, TextbookMaterial
    from test_account_migration import run_revision
    engine = create_engine_for(Settings.from_env(runtime_root))
    run_revision(engine, command.upgrade, '0016_processing_auto_complete')
    with Session(engine) as db:
        db.add(LearningUser(id='old-owner', status='active')); db.flush()
        db.execute(text("INSERT INTO textbooks (id,title,scope_title,owner_user_id,description,color,levels,created_at) VALUES ('old-book','原教材','private:old','old-owner','','#687e87','[]',CURRENT_TIMESTAMP)")); db.flush()
        source = SourceFile(filename='another-owner-name.pdf',stored_path='keep.pdf',sha256='f'*64,media_type='application/pdf',size_bytes=3)
        db.add(source); db.flush()
        for index in range(2):
            db.add(ProcessingJob(source_file_id=source.id,textbook_id='old-book',book_title='private:old',document_title='我的原材料.pdf',document_type='ordinary_pdf',status=JobStatus.COMPLETED,task_key=str(index)))
        db.add(ComprehensiveRound(user_id='old-owner',book_title='private:old',state=create_round(['old::0'],3),version=9))
        db.commit()
    tables = set(inspect(engine).get_table_names()) - {'alembic_version'}
    columns={table:','.join('"'+column['name']+'"' for column in inspect(engine).get_columns(table)) for table in tables}
    with engine.connect() as connection:
        before = {table: connection.execute(text(f'SELECT {columns[table]} FROM "{table}" ORDER BY rowid')).all() for table in tables}
    run_revision(engine, command.upgrade, 'head')
    with engine.connect() as connection:
        after = {table: connection.execute(text(f'SELECT {columns[table]} FROM "{table}" ORDER BY rowid')).all() for table in tables}
    assert before == after
    with Session(engine) as db:
        material = db.scalar(select(TextbookMaterial))
        assert material.filename == '我的原材料.pdf' and material.level is None and material.level_managed
        assert len(list(db.scalars(select(TextbookMaterial)))) == 1
