from fastapi.testclient import TestClient
from sqlalchemy import select
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import LearningUser,Textbook,SourceFile,TextbookMaterial,ProcessingJob,ComprehensiveRound,ImportBatch,utc_now
from omedetou_admin.comprehensive import create_round


def test_options_and_admin_append_target_private_book_without_creating_another(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with app.state.session_factory.begin() as db:
        db.add(ImportBatch(filename='removed.json',kind='json',deleted_at=utc_now()))
        db.add(LearningUser(id='owner',status='active',email='owner@example.test'));db.flush()
        db.add_all([Textbook(id='public',title='同名教材',scope_title='同名教材'),Textbook(id='private',title='同名教材',scope_title='private:p',owner_user_id='owner')]);db.flush()
        source=SourceFile(filename='shared.pdf',stored_path='shared.pdf',sha256='b'*64,media_type='application/pdf',size_bytes=3);db.add(source);db.flush();source_id=source.id
        state=create_round(['kept::0'],4);db.add(ComprehensiveRound(user_id='owner',book_title='private:p',state=state,version=8))
    with TestClient(app) as client:
        response=client.get('/api/textbook-options');assert response.status_code==200,response.text
        options=response.json()['items'];assert len(options)==2
        assert next(b for b in options if b['id']=='private')['owner_email']=='owner@example.test'
        payload={'source_file_id':source_id,'document_title':'补充的第一课','textbook_id':'private','document_type':'ordinary_pdf'}
        created=client.post('/api/processing-jobs',json=payload);assert created.status_code==200,created.text
        assert created.json()['job']['book_title']=='private:p'
        assert client.post('/api/processing-jobs',json=payload).json()['reused']
        with app.state.session_factory() as db:
            assert len(list(db.scalars(select(Textbook))))==2
            materials=list(db.scalars(select(TextbookMaterial)));assert len(materials)==1
            assert materials[0].textbook_id=='private' and materials[0].level is None
            assert db.scalar(select(ComprehensiveRound)).state==state and db.scalar(select(ComprehensiveRound)).version==8
            assert len(list(db.scalars(select(ProcessingJob))))==1


def test_new_public_name_conflict_guides_to_existing_book(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        first=client.post('/api/textbooks',json={'title':'已有的公共书'})
        assert first.status_code==200,first.text
        duplicate=client.post('/api/textbooks',json={'title':'已有的公共书'})
        assert duplicate.status_code==409,duplicate.text
