from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from omedetou_admin.api.learning import router
from omedetou_admin.models import Base, LearningDaySummary, LearningUser, PracticeSession, PracticeSessionItem, Puzzle, PuzzlePiece, PuzzleReward, PuzzleVersion
from omedetou_admin.puzzle_storage import PuzzleStorage
from learning_auth import authenticate
from omedetou_admin.auth_service import AuthService
from omedetou_admin.config import Settings


def client(tmp_path: Path) -> TestClient:
    engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool); Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine,expire_on_commit=False); storage=PuzzleStorage(tmp_path/'puzzles')
    app=FastAPI(); app.state.session_factory=factory; app.state.puzzle_storage=storage; app.include_router(router)
    app.state.settings = Settings.from_env(tmp_path)
    app.state.auth_service = AuthService(factory, app.state.settings)
    api = TestClient(app)
    authenticate(api)
    with factory.begin() as db:
        puzzle=Puzzle(name='October',year_month='2026-10'); version=PuzzleVersion(version_number=1,status='published',source_path='source',master_path='versions/1/master.webp',thumbnail_path='versions/1/thumb.webp',manifest_path='versions/1/manifest.json',crop={},published_at=datetime(2026,10,1,tzinfo=timezone.utc)); puzzle.versions.append(version)
        for i in range(25): version.pieces.append(PuzzlePiece(piece_id=f'r{i//5+1}c{i%5+1}',row=i//5,column=i%5,image_path=f'versions/1/p{i}.webp',edges={'top':'flat','right':'tab','bottom':'blank','left':'flat'}))
        db.add(puzzle); db.flush();
        for relative in [version.master_path,version.thumbnail_path,*[piece.image_path for piece in version.pieces]]:
            path=storage.resolve(relative); path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(b'asset')
        db.add(LearningDaySummary(user_id='learner-a',local_date=date(2026,10,7),completed_questions=30,qualified_by_count=True,qualified_by_reward=False,last_learning_at=datetime(2026,10,7,tzinfo=timezone.utc)))
        db.add(LearningDaySummary(user_id='learner-a',local_date=date(2026,10,8),completed_questions=1,qualified_by_count=False,qualified_by_reward=True,last_learning_at=datetime(2026,10,8,tzinfo=timezone.utc)))
        db.add(LearningDaySummary(user_id='learner-a',local_date=date(2026,9,30),completed_questions=30,qualified_by_count=True,qualified_by_reward=False,last_learning_at=datetime(2026,9,30,tzinfo=timezone.utc)))
        meaning=PracticeSession(id='meaning-session',user_id='learner-a',practice_type='meaning',level='N3',status='completed',content_fingerprint='meaning',started_at=datetime(2026,10,5,tzinfo=timezone.utc),last_activity_at=datetime(2026,10,5,16,30,tzinfo=timezone.utc),completed_at=datetime(2026,10,5,16,30,tzinfo=timezone.utc))
        meaning.items.extend([
            PracticeSessionItem(question_id='m1',position=0,status='completed',completed_at=datetime(2026,10,5,16,5,tzinfo=timezone.utc)),
            PracticeSessionItem(question_id='m2',position=1,status='completed',completed_at=datetime(2026,10,5,16,10,tzinfo=timezone.utc)),
        ])
        connection=PracticeSession(id='connection-session',user_id='learner-a',practice_type='connection',level='N3',status='completed',content_fingerprint='connection',started_at=datetime(2026,10,5,tzinfo=timezone.utc),last_activity_at=datetime(2026,10,5,17,tzinfo=timezone.utc),completed_at=datetime(2026,10,5,17,tzinfo=timezone.utc))
        connection.items.append(PracticeSessionItem(question_id='c1',position=0,status='completed',completed_at=datetime(2026,10,5,16,20,tzinfo=timezone.utc)))
        db.add_all([meaning,connection])
        db.add(PuzzleReward(user_id='learner-a',local_date=date(2026,10,8),year_month='2026-10',puzzle_version_id=version.id,piece_id='r1c1',practice_session_id='session-1',awarded_at=datetime(2026,10,8,tzinfo=timezone.utc)))
    return api


def test_learning_puzzle_response_has_acquired_pieces_and_calendar_marks(tmp_path: Path) -> None:
    response=client(tmp_path).get('/api/learning/puzzles/2026-10')
    assert response.status_code==200
    data=response.json(); assert data['status']=='available'; assert data['acquired_count']==1
    assert data['pieces'][0]['acquired'] is True; assert data['pieces'][0]['image_url'].endswith('?v=source'); assert 'source_path' not in str(data)
    assert data['thumbnail_url'].endswith('?v=source')
    assert {item['day']:item['mark'] for item in data['calendar'] if item['mark']}=={7:'thin',8:'solid'}


def test_puzzle_payload_counts_only_requested_month_learning_days(tmp_path: Path) -> None:
    data=client(tmp_path).get('/api/learning/puzzles/2026-10').json()
    assert data['learning_days_total']==2


def test_puzzle_payload_aggregates_daily_practice_counts_in_shanghai(tmp_path: Path) -> None:
    data=client(tmp_path).get('/api/learning/puzzles/2026-10').json()
    october_six=next(item for item in data['calendar'] if item['date']=='2026-10-06')
    assert october_six['meaning_completed']==2
    assert october_six['connection_completed']==1
    assert october_six['piece_id'] is None


def test_puzzle_payload_maps_reward_date_to_piece(tmp_path: Path) -> None:
    data=client(tmp_path).get('/api/learning/puzzles/2026-10').json()
    october_eight=next(item for item in data['calendar'] if item['date']=='2026-10-08')
    assert october_eight['piece_id']=='r1c1'
    assert data['pieces'][0]['acquired_date']=='2026-10-08'


def test_learning_puzzle_rejects_future_and_lists_available_months(tmp_path: Path) -> None:
    api=client(tmp_path)
    assert api.get('/api/learning/puzzles/2099-01').status_code==404
    assert api.get('/api/learning/puzzles/2026-09').json()['status']=='unavailable'
    assert api.get('/api/learning/puzzles/months').json()['items'][0]['year_month']=='2026-10'


def test_puzzle_progress_does_not_leak_between_users(tmp_path):
    first = client(tmp_path)
    second = TestClient(first.app)
    authenticate(second, "learner-b")
    assert first.get('/api/learning/puzzles/2026-10').json()['acquired_count'] == 1
    data = second.get('/api/learning/puzzles/2026-10?user_id=learner-a').json()
    assert data['acquired_count'] == data['learning_days_total'] == data['reward_days_total'] == 0
    assert data['calendar'] == [] and not any(piece['acquired'] for piece in data['pieces'])
    assert second.get('/api/learning/puzzles/months').json()['items'][0]['acquired_count'] == 0


def test_daily_counts_use_authenticated_owner_even_when_other_user_has_same_day(tmp_path):
    first = client(tmp_path)
    second = TestClient(first.app)
    authenticate(second, "learner-b")
    with first.app.state.session_factory.begin() as db:
        practice = PracticeSession(
            id='other-meaning', user_id='learner-b', practice_type='meaning',
            level='N3', status='completed', content_fingerprint='other',
            started_at=datetime(2026, 10, 5, tzinfo=timezone.utc),
            last_activity_at=datetime(2026, 10, 5, 16, 30, tzinfo=timezone.utc),
        )
        practice.items.append(PracticeSessionItem(
            question_id='other-m1', position=0, status='completed',
            completed_at=datetime(2026, 10, 5, 16, 30, tzinfo=timezone.utc),
        ))
        db.add(practice)
    first_day = next(day for day in first.get('/api/learning/puzzles/2026-10').json()['calendar'] if day['date'] == '2026-10-06')
    second_data = second.get('/api/learning/puzzles/2026-10?user_id=learner-a').json()
    assert (first_day['meaning_completed'], first_day['connection_completed']) == (2, 1)
    assert second_data['calendar'] == [{
        'date': '2026-10-06', 'day': 6, 'mark': None,
        'meaning_completed': 1, 'connection_completed': 0, 'grammar_completed': 0, 'piece_id': None,
    }]
    assert all(piece['acquired_date'] is None for piece in second_data['pieces'])


def test_puzzle_history_requires_an_active_authenticated_account(tmp_path):
    from omedetou_admin.app import create_app

    app = create_app(Settings.from_env(tmp_path))
    routes = ['/api/learning/puzzles/current', '/api/learning/puzzles/months', '/api/learning/puzzles/2026-10']
    with TestClient(app) as api:
        for route in routes:
            assert api.get(route).status_code == 401
        authenticate(api)
        with app.state.session_factory.begin() as db:
            db.get(LearningUser, 'learner-a').status = 'pending_deletion'
        for route in routes:
            assert api.get(route).status_code == 403
