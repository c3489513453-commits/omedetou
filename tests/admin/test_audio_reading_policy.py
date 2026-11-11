import copy
import pytest
from sqlalchemy import select
from omedetou_admin.audio_assets import DEFAULT_AUDIO_PRESET,sync_published_audio_assets,sync_existing_published_audio_assets,delete_audio_asset
from omedetou_admin.audio_jobs import AudioJobService
from omedetou_admin.models import AudioAsset,AudioAssetStatus
from tests.admin.test_audio_assets import add_published_card,published_payload
from tests.admin.test_audio_jobs import FakeEngine,copy_transcoder
from omedetou_admin.audio_storage import AudioStorage


def test_example_reading_change_does_not_change_japanese_audio_slot(db_session):
    card=add_published_card(db_session)
    first=sync_published_audio_assets(db_session,card);db_session.commit()
    assert first[1].source_text=='雨が降ろうが、出かけます。'
    assert first[1].adapted_text=='雨が降ろうが、出かけます。'
    payload=copy.deepcopy(card.published_payload)
    payload['content']['usages'][0]['example']['reading']='あめがふろうが、でかけますよ。'
    card.published_payload=payload
    second=sync_published_audio_assets(db_session,card);db_session.commit()
    assert second[0].id==first[0].id and second[2].id==first[2].id
    assert second[1].id==first[1].id
    assert second[1].source_text==first[1].source_text


def test_title_tts_removes_legacy_metadata_without_rewriting_card(db_session, tmp_path):
    value = published_payload()
    value['content']['grammar'] = '名词+になくてはならないものである（惯用句）'
    value['content']['reading'] = 'めい词+になくてはならないものである（惯用く）'
    card = add_published_card(db_session, value)
    asset = sync_published_audio_assets(db_session, card)[0]
    db_session.commit()
    class Capturing(FakeEngine):
        def synthesize(self, text, *args):
            self.text = text
            return super().synthesize(text, *args)
    engine = Capturing()
    service = AudioJobService(db_session, engine, AudioStorage(tmp_path/'audio', copy_transcoder))
    job = service.create_job([asset.id], scope='asset'); service.run(job.id)
    assert engine.text == 'になくてはならないものである'
    assert card.published_payload['content']['reading'] == value['content']['reading']


def test_example_japanese_change_only_replaces_its_audio_slot(db_session):
    card=add_published_card(db_session)
    first=sync_published_audio_assets(db_session,card);db_session.commit()
    payload=copy.deepcopy(card.published_payload)
    payload['content']['usages'][0]['example']['ja']='雨が降ろうが、明日は出かけます。'
    card.published_payload=payload
    second=sync_published_audio_assets(db_session,card)
    assert second[0].id==first[0].id and second[2].id==first[2].id
    assert second[1].id!=first[1].id
    assert second[1].adapted_text==payload['content']['usages'][0]['example']['ja']


def test_startup_preserves_existing_slots_and_old_synthesis_policy(db_session):
    card=add_published_card(db_session)
    first=sync_published_audio_assets(db_session,card)
    first[1].adapted_text=first[1].source_text
    first[1].input_fingerprint='f'*64
    db_session.commit()
    count=sync_existing_published_audio_assets(db_session)
    assert count==3
    assert len(list(db_session.scalars(select(AudioAsset))))==3
    assert db_session.get(AudioAsset,first[1].id).adapted_text==first[1].source_text


def test_generation_rejects_unreviewed_draft_instead_of_old_production(db_session,tmp_path):
    card=add_published_card(db_session)
    asset=sync_published_audio_assets(db_session,card)[0]
    draft=copy.deepcopy(card.draft_payload);draft['content']['reading']='まだみかくにん'
    card.draft_payload=draft;db_session.commit()
    with pytest.raises(ValueError,match='审核'):
        AudioJobService(db_session,FakeEngine(),AudioStorage(tmp_path/'audio',copy_transcoder)).create_job([asset.id],scope='asset')


def test_engine_receives_original_japanese_example(db_session,tmp_path):
    card=add_published_card(db_session)
    asset=sync_published_audio_assets(db_session,card)[1];db_session.commit()
    class Capturing(FakeEngine):
        def synthesize(self,text,*args):
            self.text=text
            return super().synthesize(text,*args)
    engine=Capturing();service=AudioJobService(db_session,engine,AudioStorage(tmp_path/'audio',copy_transcoder))
    job=service.create_job([asset.id],scope='asset');service.run(job.id)
    assert engine.text==card.published_payload['content']['usages'][0]['example']['ja']


def test_blank_example_reading_falls_back_to_original_japanese(db_session):
    value=published_payload();value['content']['usages'][0]['example']['reading']=' '
    card=add_published_card(db_session,value)
    asset=sync_published_audio_assets(db_session,card)[1]
    assert asset.adapted_text==asset.source_text


def test_current_source_check_accepts_admin_voice_and_reading_override(db_session,tmp_path):
    card=add_published_card(db_session)
    asset=sync_published_audio_assets(db_session,card)[1]
    asset.synthesis_text_override='かくにんずみのよみ'
    asset.style_id=606865152
    db_session.commit()
    class Capturing(FakeEngine):
        def synthesize(self,text,style,*args):
            self.input=(text,style)
            return super().synthesize(text,style,*args)
    engine=Capturing();service=AudioJobService(db_session,engine,AudioStorage(tmp_path/'audio',copy_transcoder))
    job=service.create_job([asset.id],scope='asset');service.run(job.id)
    assert engine.input==('かくにんずみのよみ',606865152)
    db_session.refresh(asset)
    assert asset.status==AudioAssetStatus.GENERATED


def test_live_release_assets_and_files_survive_deletion_and_purge(db_session,tmp_path,monkeypatch):
    import omedetou_admin.audio_assets as module
    card=add_published_card(db_session)
    asset=sync_published_audio_assets(db_session,card)[0]
    asset.status=AudioAssetStatus.ARCHIVED;asset.mp3_relative_path='public/live.mp3';db_session.commit()
    storage=AudioStorage(tmp_path/'audio',copy_transcoder)
    path=tmp_path/'audio'/'public'/'live.mp3';path.parent.mkdir(parents=True);path.write_bytes(b'live')
    monkeypatch.setattr(module,'audio_is_live',lambda db,asset_id:asset_id==asset.id)
    assert delete_audio_asset(db_session,storage,asset) is False
    assert module.purge_obsolete_audio_assets(db_session,storage)==0
    assert db_session.get(AudioAsset,asset.id) and path.read_bytes()==b'live'


@pytest.mark.parametrize('slot',[0,1])
def test_changed_audio_source_during_synthesis_does_not_publish_stale_output(db_session,tmp_path,slot):
    from sqlalchemy.orm import sessionmaker
    from omedetou_admin.models import Card,AudioJob,AudioJobStatus,AudioJobItem,AudioJobItemStatus
    factory=sessionmaker(bind=db_session.get_bind())
    card=add_published_card(db_session)
    asset=sync_published_audio_assets(db_session,card)[slot];db_session.commit()
    class ChangingEngine(FakeEngine):
        def synthesize(self,text,*args):
            with factory() as db:
                changed=db.get(Card,card.id);payload=copy.deepcopy(changed.published_payload)
                if slot==0:payload['content']['reading']='しんしいよみ'
                else:payload['content']['usages'][0]['example']['ja']='雨が降ろうが、明日は出かけます。'
                changed.published_payload=payload;changed.draft_payload=copy.deepcopy(payload);changed.version_number+=1
                sync_published_audio_assets(db,changed);db.commit()
            return super().synthesize(text,*args)
    service=AudioJobService(db_session,ChangingEngine(),AudioStorage(tmp_path/'audio',copy_transcoder))
    job=service.create_job([asset.id],scope='asset');service.run(job.id)
    db_session.expire_all()
    assert db_session.get(AudioJob,job.id).status==AudioJobStatus.FAILED
    saved=db_session.get(AudioAsset,asset.id)
    assert saved.status==AudioAssetStatus.STALE and saved.mp3_relative_path is None
    item=db_session.scalar(select(AudioJobItem).where(AudioJobItem.job_id==job.id))
    assert item.status==AudioJobItemStatus.FAILED and '来源' in item.error_summary
    assert not list((tmp_path/'audio').rglob('*.mp3'))


@pytest.mark.parametrize('value',[None,'',' ',False])
def test_card_review_and_audio_accept_optional_example_reading(db_session,value):
    from omedetou_admin.card_service import CardService
    from omedetou_admin.grammar_workflow import _validation_errors
    from test_grammar_workflow import scoped_ready
    book,card,candidate,assets=scoped_ready(db_session)
    payload=copy.deepcopy(card.draft_payload)
    for usage in payload['content']['usages']:
        if usage['example'].get('ja'):
            if value is False:usage['example'].pop('reading',None)
            else:usage['example']['reading']=value
    service=CardService(db_session)
    service.save_draft(card.id,payload,card.version_number)
    assert not _validation_errors(card)
    service.publish(card.id)
    examples=[asset for asset in sync_published_audio_assets(db_session,card) if asset.kind=='example']
    assert examples
    for asset in examples:
        assert asset.adapted_text==payload['content']['usages'][asset.usage_index]['example']['ja']
