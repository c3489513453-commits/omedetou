import copy
from fastapi.testclient import TestClient
from sqlalchemy import select,func
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import Card,GrammarRelease,AudioJob,ConnectionGenerationJob
from omedetou_admin.grammar_release import ensure_release
from test_grammar_workflow import scoped_ready


def test_card_review_does_not_queue_components_or_replace_live_snapshot(runtime_root):
    app=create_app(Settings.from_env(runtime_root))
    with TestClient(app) as client:
        with app.state.session_factory() as db:
            book,card,candidate,assets=scoped_ready(db)
            release=ensure_release(db,card,auto_release=True);db.commit()
            ident=card.id;version=card.version_number;old_snapshot=copy.deepcopy(release.live_snapshot)
            before={model.__tablename__:db.scalar(select(func.count()).select_from(model)) for model in (AudioJob,ConnectionGenerationJob)}
            draft=copy.deepcopy(card.draft_payload);draft['content']['usages'][0]['notes']='只修正卡片说明'
        assert client.put('/api/cards/'+ident+'/draft',json={'payload':draft,'expected_version':version}).status_code==200
        stale=client.post('/api/cards/'+ident+'/review-only',json={'expected_version':version})
        assert stale.status_code==409
        result=client.post('/api/cards/'+ident+'/review-only',json={'expected_version':version+1})
        assert result.status_code==200,result.text
        with app.state.session_factory() as db:
            card=db.get(Card,ident);release=db.get(GrammarRelease,ident)
            assert card.published_payload['content']['usages'][0]['notes']=='只修正卡片说明'
            assert release.live_snapshot==old_snapshot and not release.auto_release
            assert before=={model.__tablename__:db.scalar(select(func.count()).select_from(model)) for model in (AudioJob,ConnectionGenerationJob)}
