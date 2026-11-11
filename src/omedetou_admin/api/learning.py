import copy
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy import select
from ..comprehensive import memorized_unit_ids
from ..models import ComprehensiveRound

from jsonschema import ValidationError

from omedetou_cards.schema import validate_document
from omedetou_cards.highlights import validate_highlights

from omedetou_exercises.fingerprints import fingerprint_source
from omedetou_exercises.schema import validate_exercise

from ..models import AudioAsset, AudioAssetStatus, Card, ConnectionExercise, LearningDaySummary, PracticeSession, PracticeSessionItem, Puzzle, PuzzleReward, PuzzleVersion, WorkflowStatus
from ..practice_service import SHANGHAI
from ..auth_context import AuthContext, require_active_verified_user
from ..puzzle_storage import PuzzleStorageError
from ..textbooks import visible_card, request_user_id, learning_card_available, learning_card_payload


router = APIRouter(tags=["learning"], dependencies=[Depends(require_active_verified_user)])


def _current_month() -> str:
    return datetime.now().astimezone(SHANGHAI).strftime("%Y-%m")


def _daily_practice_counts(session, user_id: str, year_month: str) -> dict:
    counts = {}
    rows = session.execute(
        select(PracticeSession.practice_type, PracticeSessionItem.completed_at)
        .join(PracticeSessionItem, PracticeSessionItem.session_id == PracticeSession.id)
        .where(
            PracticeSession.user_id == user_id,
            PracticeSession.practice_type.in_(("meaning", "connection")),
            PracticeSessionItem.status == "completed",
            PracticeSessionItem.completed_at.is_not(None),
        )
    )
    for practice_type, completed_at in rows:
        timestamp = completed_at if completed_at.tzinfo else completed_at.replace(tzinfo=timezone.utc)
        local_date = timestamp.astimezone(SHANGHAI).date()
        if local_date.strftime("%Y-%m") != year_month:
            continue
        entry = counts.setdefault(local_date, {"meaning": 0, "connection": 0})
        entry[practice_type] += 1
    return counts


def _comprehensive_counts(session, user_id, year_month):
    by_date = {}
    complete = True
    for book_title, state in session.execute(select(ComprehensiveRound.book_title, ComprehensiveRound.state).where(ComprehensiveRound.user_id == user_id)):
        dated = set()
        for day, units in state.get("study_dates", {}).items():
            dated.update(units)
            if day.startswith(f"{year_month}-"):
                by_date.setdefault(int(day[-2:]), set())
        # A grammar with several usages counts once, on the day its final usage
        # completed. Keep dated history even when a unit leaves the current deck.
        groups = {}
        identities = state.get("grammar_keys", {})
        for unit in set(state.get("units", [])) | dated:
            groups.setdefault(identities.get(unit, unit), []).append(unit)
        for key, units in groups.items():
            required = set(units)
            completed = set()
            for day, finished in sorted(state.get("study_dates", {}).items()):
                completed.update(required.intersection(finished))
                if required <= completed:
                    if day.startswith(f"{year_month}-"):
                        by_date[int(day[-2:])].add((book_title, key))
                    # A later round may complete the same grammar again on a
                    # different day; monthly totals still deduplicate it.
                    completed.clear()
        unknown_through = state.get("study_dates_unknown_through")
        if unknown_through:
            if year_month <= unknown_through[:7]: complete = False
        elif memorized_unit_ids(state) - dated:
            complete = False
    month_units = set().union(*by_date.values()) if by_date else set()
    return {day: len(units) for day, units in by_date.items()}, len(month_units), complete


def _puzzle_payload(request: Request, year_month: str, user_id: str) -> dict:
    with request.app.state.session_factory() as session:
        version = session.scalar(select(PuzzleVersion).join(Puzzle).where(Puzzle.year_month == year_month, PuzzleVersion.status == "published").order_by(PuzzleVersion.version_number.desc()))
        summaries = list(session.scalars(select(LearningDaySummary).where(LearningDaySummary.user_id == user_id).order_by(LearningDaySummary.local_date)))
        rewards = list(session.scalars(select(PuzzleReward).where(PuzzleReward.user_id == user_id).order_by(PuzzleReward.local_date)))
        qualified = [item for item in summaries if item.qualified_by_count or item.qualified_by_reward]
        month_summaries = {item.local_date.day: item for item in qualified if item.local_date.strftime("%Y-%m") == year_month}
        month_rewards = {item.local_date.day: item for item in rewards if item.year_month == year_month}
        daily_counts = _daily_practice_counts(session, user_id, year_month)
        counts_by_day = {local_date.day: values for local_date, values in daily_counts.items()}
        grammar_by_day, month_grammar, grammar_complete = _comprehensive_counts(session, user_id, year_month)
        calendar = [
            {
                "date": f"{year_month}-{day:02d}",
                "day": day,
                "mark": "solid" if day in month_rewards else "thin" if day in month_summaries else None,
                "meaning_completed": counts_by_day.get(day, {}).get("meaning", 0),
                "connection_completed": counts_by_day.get(day, {}).get("connection", 0),
                "grammar_completed": grammar_by_day.get(day, 0 if grammar_complete else None),
                "piece_id": month_rewards[day].piece_id if day in month_rewards else None,
            }
            for day in sorted(set(month_summaries) | set(month_rewards) | set(counts_by_day) | set(grammar_by_day))
        ]
        month_reward_items = [item for item in rewards if item.year_month == year_month]
        base = {"year_month": year_month, "calendar": calendar, "learning_days_total": len(month_summaries), "reward_days_total": len(month_reward_items),
                "month_grammar_completed": month_grammar if grammar_complete or grammar_by_day else None, "grammar_statistics_complete": grammar_complete}
        if version is None or len(version.pieces) != 25:
            return {**base, "status": "unavailable", "message": "本月拼图尚未开放", "pieces": [], "acquired_count": 0}
        reward_by_piece = {item.piece_id: item for item in month_reward_items}
        acquired = set(reward_by_piece)
        storage = request.app.state.puzzle_storage
        return {
            **base,
            "status": "available",
            "name": version.puzzle.name,
            "display_mode": "jigsaw" if year_month == _current_month() else "history_grid",
            "master_url": storage.versioned_public_path(version.master_path, version.source_path),
            "thumbnail_url": storage.versioned_public_path(version.thumbnail_path, version.source_path),
            "acquired_count": len(acquired),
            "total_count": 25,
            "pieces": [{"piece_id": piece.piece_id, "row": piece.row, "column": piece.column, "edges": piece.edges, "image_url": storage.versioned_public_path(piece.image_path, version.source_path), "acquired": piece.piece_id in acquired, "acquired_date": reward_by_piece[piece.piece_id].local_date.isoformat() if piece.piece_id in reward_by_piece else None} for piece in version.pieces],
        }


@router.get("/api/learning/puzzles/current")
def current_puzzle(request: Request, context: AuthContext = Depends(require_active_verified_user)):
    return _puzzle_payload(request, _current_month(), context.user.id)


@router.get("/api/learning/puzzles/months")
def puzzle_months(request: Request, context: AuthContext = Depends(require_active_verified_user)):
    with request.app.state.session_factory() as session:
        puzzles = list(session.scalars(select(Puzzle).join(PuzzleVersion).where(PuzzleVersion.status == "published").order_by(Puzzle.year_month.desc())))
        rewards = list(session.scalars(select(PuzzleReward).where(PuzzleReward.user_id == context.user.id)))
        counts: dict[str, int] = {}
        for reward in rewards:
            counts[reward.year_month] = counts.get(reward.year_month, 0) + 1
        return {"items": [{"year_month": puzzle.year_month, "name": puzzle.name, "acquired_count": counts.get(puzzle.year_month, 0), "completed": counts.get(puzzle.year_month, 0) >= 25} for puzzle in puzzles]}


@router.get("/api/learning/puzzle-assets/{relative_path:path}")
def puzzle_asset(relative_path: str, request: Request):
    try:
        path = request.app.state.puzzle_storage.resolve(relative_path)
        request.app.state.puzzle_storage.public_path(relative_path)
    except PuzzleStorageError as exc:
        raise HTTPException(status_code=404, detail="拼图资源不存在") from exc
    return FileResponse(path, headers={"Cache-Control": "private, no-store"})


@router.get("/api/learning/puzzles/{year_month}")
def puzzle_by_month(year_month: str, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    if len(year_month) != 7 or year_month > _current_month():
        raise HTTPException(status_code=404, detail="月份不可用")
    return _puzzle_payload(request, year_month, context.user.id)


@router.get("/api/learning/cards")
def learning_cards(request: Request):
    user_id = request_user_id(request)
    with request.app.state.session_factory() as session:
        cards = session.scalars(select(Card).where(Card.workflow_status != WorkflowStatus.ARCHIVED).order_by(Card.id)).all()
        from ..grammar_release import released_audio_assets
        document = {"title": "已发布语法卡", "type": "ordinary_pdf"}
        payloads = []
        for item in cards:
            if not learning_card_available(session, item, user_id):
                continue
            payload = learning_card_payload(session, item)
            candidate = {
                "schema_version": "1.2",
                "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                "document": document,
                "cards": [payload],
            }
            try:
                validate_document(candidate)
                for usage in payload.get("content", {}).get("usages", []):
                    example = usage.get("example") or {}
                    japanese = example.get("ja")
                    issues = validate_highlights(
                        japanese,
                        example.get("highlights"),
                        require_match=isinstance(japanese, str) and bool(japanese.strip()),
                    )
                    if issues:
                        raise ValidationError(issues[0].message)
            except ValidationError:
                continue
            audio_by_slot = released_audio_assets(session, item)
            title = audio_by_slot.get("title")
            if title and title.mp3_relative_path and title.sha256:
                payload["audio"] = {"title": {"url": f"/api/audio/public/{title.id}", "sha256": title.sha256, "mime_type": "audio/mpeg"}}
            for index, usage in enumerate(payload.get("content", {}).get("usages", [])):
                example = audio_by_slot.get(f"example:{index}")
                if example and example.mp3_relative_path and example.sha256:
                    usage["example"]["audio"] = {"url": f"/api/audio/public/{example.id}", "sha256": example.sha256, "mime_type": "audio/mpeg"}
            payloads.append(payload)
        return {"schema_version": "1.2", "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"), "document": document, "cards": payloads}


@router.get("/api/learning/connection-exercises")
def learning_connection_exercises(request: Request):
    user_id = request_user_id(request)
    payloads = []
    with request.app.state.session_factory() as session:
        from ..grammar_release import released_connections
        managed_ids = set()
        emitted_ids = set()
        for card in session.scalars(select(Card).where(Card.workflow_status != WorkflowStatus.ARCHIVED).order_by(Card.id)):
            snapshots = released_connections(session, card)
            if snapshots is None:
                continue
            managed_ids.add(card.id)
            if not learning_card_available(session, card, user_id):
                continue
            for payload in snapshots:
                try:
                    validate_exercise(payload)
                except ValidationError:
                    continue
                ident = payload['exercise_id']
                if ident not in emitted_ids:
                    payloads.append(payload)
                    emitted_ids.add(ident)
        exercises = session.scalars(
            select(ConnectionExercise)
            .where(ConnectionExercise.status.not_in(("archived", "stale")))
            .order_by(ConnectionExercise.id)
        ).all()
        for exercise in exercises:
            publication = next(
                (
                    item
                    for item in exercise.publications
                    if item.id == exercise.current_publication_id and item.withdrawn_at is None
                ),
                None,
            )
            card = session.get(Card, exercise.candidate.card_id)
            if exercise.candidate.card_id in managed_ids or publication is None or not learning_card_available(session, card, user_id):
                continue
            if card.versions and card.versions[-1].action == "archive":
                continue
            try:
                current = fingerprint_source(card.draft_payload, exercise.candidate.usage_index).as_dict()
            except (KeyError, IndexError, TypeError):
                continue
            published = publication.source_fingerprints
            if any(published.get(key) != value for key, value in current.items()):
                continue
            try:
                validate_exercise(publication.payload)
            except ValidationError:
                continue
            if publication.payload['exercise_id'] not in emitted_ids:
                payloads.append(publication.payload)
                emitted_ids.add(publication.payload['exercise_id'])
    return {
        "schema_version": "1.0",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "exercises": payloads,
    }
