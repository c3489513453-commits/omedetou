import copy,json
from pathlib import Path
from types import SimpleNamespace
import pytest
from sqlalchemy.orm import sessionmaker
from omedetou_admin.models import Card,GrammarRelease,Textbook
from omedetou_admin.grammar_workflow import grammar_item,grammar_issues,run_grammar_action
from omedetou_admin.textbooks import visible_card
from test_grammar_workflow import scoped_ready


def app_for(db,tmp_path):
    return SimpleNamespace(state=SimpleNamespace(session_factory=sessionmaker(bind=db.get_bind()),settings=SimpleNamespace(backup_root=tmp_path/'backups'),secret_store=SimpleNamespace(get_connection_dify_key=lambda:None)))


def test_store_incomplete_grammar_hides_every_component_and_keeps_editable_content(db_session,tmp_path):
    book,card,candidate,assets=scoped_ready(db_session)
    payload=copy.deepcopy(card.draft_payload);payload['content']['usages'][0]['meaning']=''
    card.draft_payload=payload;db_session.commit()
    row=grammar_item(db_session,book,card)
    assert {'store_grammar','delete_grammar'} <= {a['key'] for a in row['actions']}
    result=run_grammar_action(app_for(db_session,tmp_path),book.id,card.id,'store_grammar',card.version_number)
    db_session.expire_all()
    assert result['item']['release']['status']=='unpublished'
    record=db_session.get(GrammarRelease,card.id)
    assert record.suspended and not record.auto_release
    assert not visible_card(db_session,card,'learner')
    assert card.draft_payload==payload
    assert grammar_issues(db_session,book,view='warehouse')['total']==1


def test_delete_grammar_checks_book_and_version_and_backs_up_all_components(db_session,tmp_path):
    book,card,candidate,assets=scoped_ready(db_session)
    app=app_for(db_session,tmp_path)
    run_grammar_action(app,book.id,card.id,'store_grammar',card.version_number)
    other=Textbook(id='other-book',title='other',scope_title='other');db_session.add(other);db_session.commit()
    with pytest.raises(KeyError):run_grammar_action(app,other.id,card.id,'delete_grammar',card.version_number)
    with pytest.raises(ValueError):run_grammar_action(app,book.id,card.id,'delete_grammar',999)
    ident=card.id
    result=run_grammar_action(app,book.id,ident,'delete_grammar',card.version_number)
    db_session.expire_all()
    assert result['deleted_card_id']==ident and result['item'] is None
    assert db_session.get(Card,ident) is None
    backup=json.loads(Path(result['backup_path']).read_text(encoding='utf-8'))
    assert backup['cards'][0]['id']==ident
    assert backup['dependencies']['grammar_releases']
    assert backup['dependencies']['connection_exercises']
    assert backup['dependencies']['audio_assets']


def test_ready_warehouse_grammar_can_be_published_again_without_regeneration(db_session,tmp_path):
    book,card,candidate,assets=scoped_ready(db_session)
    app=app_for(db_session,tmp_path)
    original=copy.deepcopy(card.published_payload)
    run_grammar_action(app,book.id,card.id,'store_grammar',card.version_number)
    result=run_grammar_action(app,book.id,card.id,'publish_grammar',card.version_number)
    db_session.expire_all()
    assert result['item']['release']['status']=='published'
    assert visible_card(db_session,card,'learner')
    assert card.published_payload==original


def test_grammar_filters_match_title_source_and_unready_stage(db_session):
    book,card,candidate,assets=scoped_ready(db_session)
    row=grammar_item(db_session,book,card)
    assert grammar_issues(db_session,book,view='all',q=row['grammar'])['total']==1
    assert grammar_issues(db_session,book,view='all',q='not-a-grammar')['total']==0
    assert grammar_issues(db_session,book,view='all',stage='audio')['total']==0
    asset=assets[0]
    from omedetou_admin.models import AudioAssetStatus
    asset.status=AudioAssetStatus.FAILED;db_session.commit()
    assert grammar_issues(db_session,book,view='all',stage='audio')['total']==1
