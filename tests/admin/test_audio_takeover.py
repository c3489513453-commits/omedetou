import hashlib
from sqlalchemy import select
from fastapi.testclient import TestClient
from omedetou_admin.app import create_app
from omedetou_admin.config import Settings
from omedetou_admin.models import AudioAsset,AudioAssetStatus,Card,GrammarRelease
from tests.admin.test_audio_api import prepared_asset
from learning_auth import authenticate
import pytest


@pytest.mark.parametrize('scope',['asset','private-auto'])
def test_only_explicit_admin_generation_disables_auto_release(db_session,tmp_path,scope):
    from omedetou_admin.audio_jobs import AudioJobService
    from omedetou_admin.audio_assets import sync_published_audio_assets
    from omedetou_admin.audio_storage import AudioStorage
    from omedetou_admin.grammar_release import ensure_release
    from tests.admin.test_audio_assets import add_published_card
    from tests.admin.test_audio_jobs import FakeEngine,copy_transcoder
    card=add_published_card(db_session)
    assets=sync_published_audio_assets(db_session,card)
    record=ensure_release(db_session,card,auto_release=True);db_session.commit()
    AudioJobService(db_session,FakeEngine(),AudioStorage(tmp_path/'audio',copy_transcoder)).create_job([assets[0].id],scope=scope)
    db_session.refresh(record)
    assert record.auto_release is (scope=='private-auto')


def test_explicit_reuse_of_automatic_audio_job_persists_manual_takeover(db_session,tmp_path):
    from sqlalchemy.orm import sessionmaker
    from omedetou_admin.audio_jobs import AudioJobService
    from omedetou_admin.audio_assets import sync_published_audio_assets
    from omedetou_admin.audio_storage import AudioStorage
    from omedetou_admin.grammar_release import ensure_release
    from tests.admin.test_audio_assets import add_published_card
    from tests.admin.test_audio_jobs import FakeEngine,copy_transcoder
    card=add_published_card(db_session)
    asset=sync_published_audio_assets(db_session,card)[0]
    ensure_release(db_session,card,auto_release=True);db_session.commit()
    service=AudioJobService(db_session,FakeEngine(),AudioStorage(tmp_path/'audio',copy_transcoder))
    first=service.create_job([asset.id],scope='private-auto')
    reused=service.create_job([asset.id],scope='asset')
    assert reused.id==first.id and reused._audio_reused
    with sessionmaker(bind=db_session.get_bind())() as db:
        assert db.get(GrammarRelease,card.id).auto_release is False


def test_explicit_generation_freezes_existing_unmanaged_audio(db_session,tmp_path):
    from omedetou_admin.audio_jobs import AudioJobService
    from omedetou_admin.audio_assets import sync_published_audio_assets
    from omedetou_admin.audio_storage import AudioStorage
    from tests.admin.test_audio_assets import add_published_card
    from tests.admin.test_audio_jobs import FakeEngine,copy_transcoder
    card=add_published_card(db_session)
    assets=sync_published_audio_assets(db_session,card)
    assets[0].status=AudioAssetStatus.PUBLISHED;assets[0].mp3_relative_path='public/old.mp3';db_session.commit()
    assert db_session.get(GrammarRelease,card.id) is None
    AudioJobService(db_session,FakeEngine(),AudioStorage(tmp_path/'audio',copy_transcoder)).create_job([assets[1].id],scope='asset')
    record=db_session.get(GrammarRelease,card.id)
    assert record and record.live_snapshot['audio']['title']==assets[0].id


def test_audio_read_only_views_do_not_take_over_release(runtime_root):
    app=create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        asset_id,_=prepared_asset(app,status=AudioAssetStatus.PUBLISHED)
        assert client.get('/api/audio/assets').status_code==200
        assert client.get(f'/api/audio/assets/{asset_id}').status_code==200
        with app.state.session_factory() as db:
            assert db.get(GrammarRelease,'card_audio_test') is None


def test_partial_audio_publish_freezes_legacy_live_before_replacement(runtime_root):
    app=create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        old_id,_=prepared_asset(app,status=AudioAssetStatus.PUBLISHED)
        with app.state.session_factory() as db:
            old=db.get(AudioAsset,old_id);old.mp3_relative_path='public/old.mp3'
            path=app.state.audio_storage.resolve_public(old.mp3_relative_path);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'old')
            replacement=AudioAsset(card_id=old.card_id,usage_index=old.usage_index,slot_key=old.slot_key,kind=old.kind,source_text=old.source_text,adapted_text=old.adapted_text,
                input_fingerprint=hashlib.sha256(b'replacement').hexdigest(),engine=old.engine,engine_version=old.engine_version,model_uuid=old.model_uuid,voice_name=old.voice_name,
                style_id=old.style_id,preset_version=old.preset_version,speed=old.speed,pitch=old.pitch,status=AudioAssetStatus.APPROVED,mp3_relative_path='public/new.mp3')
            db.add(replacement);db.commit();new_id=replacement.id;version=replacement.version_number
            app.state.audio_storage.resolve_public(replacement.mp3_relative_path).write_bytes(b'new')
        assert client.post(f'/api/audio/assets/{new_id}/publish',json={'expected_version':version}).status_code==200
        assert client.get(f'/api/audio/public/{old_id}').content==b'old'
        assert client.get(f'/api/audio/public/{new_id}').status_code==404
        with app.state.session_factory() as db:
            record=db.get(GrammarRelease,'card_audio_test')
            assert record and record.live_snapshot['audio']['title']==old_id
            assert db.get(AudioAsset,old_id).mp3_relative_path=='public/old.mp3'


def test_audio_unpublish_then_override_preserves_legacy_live_asset(runtime_root):
    app=create_app(Settings.from_env(project_root=runtime_root))
    with TestClient(app) as client:
        authenticate(client)
        asset_id,_=prepared_asset(app,status=AudioAssetStatus.PUBLISHED)
        with app.state.session_factory() as db:
            for asset in db.scalars(select(AudioAsset)):
                asset.status=AudioAssetStatus.PUBLISHED;asset.mp3_relative_path=f'public/{asset.id}.mp3'
                path=app.state.audio_storage.resolve_public(asset.mp3_relative_path);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'old')
            db.commit()
        result=client.post('/api/audio/cards/card_audio_test/unpublish')
        assert result.status_code==200
        item=next(asset for asset in result.json()['items'] if asset['id']==asset_id)
        override=client.put(f'/api/audio/assets/{asset_id}/override',json={'expected_version':item['version_number'],'text':'よみなおし'})
        assert override.status_code==200 and override.json()['id']!=asset_id
        assert client.get(f'/api/audio/public/{asset_id}').content==b'old'
