from __future__ import annotations
from ..review_policy import advisory_issue, effective_card_status

import math
from typing import Literal
from pydantic import BaseModel, Field

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import select

from ..card_service import CardService, CardSplitConflict, PublishBlocked, VersionConflict
from ..models import Card, CardVersion, WorkflowStatus
from ..schemas import DraftUpdate, SplitDraftUpdate
from ..deletion_service import DeletionService


router = APIRouter(prefix="/api/cards", tags=["cards"])


class ReviewCompleteRequest(BaseModel):
    connection_choice: str = "only"


def _summary(card: Card) -> dict:
    source = card.draft_payload.get("source", {})
    from sqlalchemy.orm import object_session
    from ..grammar_release import release_state
    db=object_session(card)
    release=release_state(db,card) if db else None
    status=effective_card_status(card).value
    if release and release['managed'] and release['status']=='unpublished':status=WorkflowStatus.ARCHIVED.value
    elif release and release['managed'] and status==WorkflowStatus.PUBLISHED.value and release['status']!='published':
        status=WorkflowStatus.EDITED_PENDING_CONFIRMATION.value if release['live_version'] is not None and release['status']!='unpublished' else WorkflowStatus.ARCHIVED.value
    return {
        "id": card.id,
        "grammar": card.draft_payload.get("content", {}).get("grammar"),
        "workflow_status": status,
        "release":release,
        "document_type": source.get("document_type"),
        "source_display": source.get("display"),
        "level": source.get("level"),
        "version_number": card.version_number,
        "issues": [{"type": issue.issue_type, "message": issue.message, "blocking": issue.blocking and not advisory_issue(issue)} for issue in card.issues if not issue.resolved],
    }


def _matches_query(card: Card, needle: str) -> bool:
    content = card.draft_payload.get("content", {})
    values = [content.get("grammar"), content.get("reading")]
    for usage in content.get("usages", []):
        example = usage.get("example") or {}
        values.extend([
            usage.get("meaning"), usage.get("connection"),
            example.get("ja"), example.get("reading"), example.get("zh"),
        ])
    return needle in " ".join(str(value) for value in values if value).casefold()


@router.get("")
def list_cards(
    request: Request,
    document_type: str | None = None,
    workflow_status: str | None = None,
    q: str | None = None,
    level: str | None = None,
    import_batch_id: int | None = None,
    book_title: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    with request.app.state.session_factory() as session:
        cards = list(session.scalars(select(Card).order_by(Card.updated_at.desc(), Card.id.asc())))
        if book_title:
            from ..textbooks import book_scope
            cards = [item for item in cards if book_scope(item.draft_payload) == book_title]
        if document_type:
            cards = [item for item in cards if item.draft_payload.get("source", {}).get("document_type") == document_type]
        if q:
            needle = q.casefold()
            cards = [item for item in cards if _matches_query(item, needle)]
        if level:
            cards = [item for item in cards if (
                not item.draft_payload.get("source", {}).get("level") if level == "none"
                else item.draft_payload.get("source", {}).get("level") == level
            )]
        if import_batch_id is not None:
            cards = [item for item in cards if item.import_batch_id == import_batch_id]
        summaries={item.id:_summary(item) for item in cards}
        status_counts = {"all": len(cards)}
        for status in WorkflowStatus:
            status_counts[status.value] = sum(summaries[item.id]['workflow_status'] == status.value for item in cards)
        if workflow_status:
            cards = [item for item in cards if summaries[item.id]['workflow_status'] == workflow_status]
        total = len(cards)
        start = (page - 1) * page_size
        return {"items": [_summary(item) for item in cards[start:start + page_size]], "queue": [item.id for item in cards], "total": total, "page": page, "page_size": page_size, "pages": max(1, math.ceil(total / page_size)), "status_counts": status_counts}


@router.get("/{card_id}")
def get_card(card_id: str, request: Request):
    with request.app.state.session_factory() as session:
        card = session.get(Card, card_id)
        if card is None:
            raise HTTPException(404, "卡片不存在")
        return {**_summary(card), "draft_payload": card.draft_payload, "published_payload": card.published_payload}


@router.delete("/{card_id}")
def delete_card(card_id: str, request: Request):
    try:
        with request.app.state.session_factory() as session:
            return DeletionService(session, request.app.state.settings.backup_root).delete_card(card_id)
    except KeyError as exc:
        raise HTTPException(404, "卡片不存在") from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc


@router.get("/{card_id}/neighbors")
def card_neighbors(
    card_id: str,
    request: Request,
    document_type: str | None = None,
    workflow_status: str | None = None,
    q: str | None = None,
    level: str | None = None,
    import_batch_id: int | None = None,
    book_title: str | None = None,
):
    with request.app.state.session_factory() as session:
        cards = list(session.scalars(select(Card).order_by(Card.updated_at.desc(), Card.id.asc())))
        if book_title:
            from ..textbooks import book_scope
            cards = [item for item in cards if book_scope(item.draft_payload) == book_title]
        if document_type:
            cards = [item for item in cards if item.draft_payload.get("source", {}).get("document_type") == document_type]
        if workflow_status:
            cards = [item for item in cards if _summary(item)['workflow_status'] == workflow_status]
        if q:
            needle = q.casefold()
            cards = [item for item in cards if _matches_query(item, needle)]
        if level:
            cards = [item for item in cards if (
                not item.draft_payload.get("source", {}).get("level") if level == "none"
                else item.draft_payload.get("source", {}).get("level") == level
            )]
        if import_batch_id is not None:
            cards = [item for item in cards if item.import_batch_id == import_batch_id]
        ids = [item.id for item in cards]
        if card_id not in ids:
            return {"previous": None, "next": None}
        index = ids.index(card_id)
        return {"previous": ids[index - 1] if index > 0 else None, "next": ids[index + 1] if index + 1 < len(ids) else None}


@router.put("/{card_id}/draft")
def save_draft(card_id: str, update: DraftUpdate, request: Request):
    try:
        with request.app.state.session_factory() as session:
            card=session.get(Card,card_id)
            if card and card.published_payload:
                from ..grammar_release import ensure_release
                ensure_release(session,card)
            return CardService(session).save_draft(card_id, update.payload, update.expected_version)
    except VersionConflict as exc:
        raise HTTPException(409, str(exc)) from exc
    except (KeyError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc


@router.put("/{card_id}/split-draft")
def save_split_draft(card_id: str, update: SplitDraftUpdate, request: Request):
    try:
        with request.app.state.session_factory() as session:
            card=session.get(Card,card_id)
            if card and card.published_payload:
                from ..grammar_release import ensure_release
                ensure_release(session,card)
            return CardService(session).save_split_draft(card_id, update)
    except (VersionConflict, CardSplitConflict) as exc:
        raise HTTPException(409, str(exc)) from exc
    except (KeyError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/{card_id}/publish")
def publish(card_id: str, request: Request):
    # Older admin tabs use this URL. Keep it an explicit card-only review.
    return review_complete(card_id,request)


@router.post("/{card_id}/archive")
def archive(card_id: str, request: Request):
    with request.app.state.session_factory() as session:
        return CardService(session).archive(card_id)


@router.post("/{card_id}/review-complete")
def review_complete(card_id: str, request: Request, update: ReviewCompleteRequest | None = None):
    if update and update.connection_choice not in {'only','add','skip'}:
        raise HTTPException(422,'invalid connection exercise choice')
    with request.app.state.session_factory() as db:
        card=db.get(Card,card_id)
        if card is None:raise HTTPException(404,'卡片不存在')
        version=card.version_number
    # Compatibility for earlier review buttons: approval only, never generation.
    return review_only(card_id,CardReviewOnlyRequest(expected_version=version),request)


@router.post("/{card_id}/restore")
def restore(card_id: str, request: Request):
    with request.app.state.session_factory() as session:
        return CardService(session).restore(card_id)


@router.get("/{card_id}/versions")
def versions(card_id: str, request: Request):
    with request.app.state.session_factory() as session:
        rows = session.scalars(select(CardVersion).where(CardVersion.card_id == card_id).order_by(CardVersion.version_number)).all()
        return [{"version_number": item.version_number, "action": item.action, "created_at": item.created_at} for item in rows]


class CardReviewOnlyRequest(BaseModel):
    expected_version: int = Field(ge=1)


@router.post('/{card_id}/review-only')
def review_only(card_id: str, body: CardReviewOnlyRequest, request: Request):
    try:
        with request.app.state.session_factory() as db:
            card=db.get(Card,card_id)
            if card is None:raise HTTPException(404,'卡片不存在')
            if card.version_number!=body.expected_version:raise VersionConflict('卡片版本已变化，请刷新后重试')
            from ..grammar_workflow import _validation_errors
            errors=_validation_errors(card)
            if errors:raise PublishBlocked('知识卡片校验未通过：'+'；'.join(errors[:8]))
            from ..grammar_release import ensure_release
            release=ensure_release(db,card);release.auto_release=False
            service=CardService(db)
            if service.cards.unresolved_blocking_issues(card_id):
                service.save_draft(card_id,card.draft_payload,card.version_number)
            service.publish(card_id)
            release.prepared_version=card.version_number
            db.commit()
        return get_card(card_id,request)
    except (VersionConflict,PublishBlocked) as exc:raise HTTPException(409,str(exc)) from exc


class CardDispositionRequest(CardReviewOnlyRequest):
    action: Literal['warehouse','publish']
    learning_modes: list[Literal['cards','meaning','connection','title_audio','example_audio']] | None = Field(default=None,min_length=1)
    exam_frequency: dict | None = None


@router.post('/{card_id}/disposition')
def set_card_disposition(card_id: str, body: CardDispositionRequest, request: Request):
    from ..grammar_release import ensure_release,publish_release
    from ..grammar_workflow import _validation_errors
    from ..connection_service import ConnectionConflict
    try:
        with request.app.state.session_factory() as db:
            card=db.get(Card,card_id)
            if card is None:raise HTTPException(404,'卡片不存在')
            if card.version_number!=body.expected_version:raise VersionConflict('卡片版本已变化，请刷新后重试')
            release=ensure_release(db,card);release.auto_release=False
            if body.action=='warehouse':
                release.suspended=True;release.revision+=1
                message='已放入仓库，整条语法停止开放，内容和学习记录保留。'
            else:
                if body.learning_modes is not None:
                    if not set(body.learning_modes) & {'cards','meaning','connection'}:
                        raise ValueError('至少开放一种学习类型')
                    import copy
                    updated=copy.deepcopy(card.draft_payload)
                    updated['source']['learning_modes']=list(dict.fromkeys(body.learning_modes))
                    from ..learning_modes import modes,ALL_MODES
                    updated['source']['learning_modes']=[mode for mode in ALL_MODES if mode in modes(updated)]
                    if 'exam_frequency' in body.model_fields_set:
                        updated['source']['exam_frequency']=body.exam_frequency
                    CardService(db).save_draft(card_id,updated,card.version_number,commit=False)
                errors=_validation_errors(card)
                if errors:raise PublishBlocked('知识卡片校验未通过：'+'；'.join(errors[:8]))
                service=CardService(db)
                unchanged=(card.workflow_status==WorkflowStatus.PUBLISHED and card.draft_payload==card.published_payload and not service.cards.unresolved_blocking_issues(card_id))
                if not unchanged:service.publish(card_id,commit=False)
                release.prepared_version=card.version_number
                # Validate all existing parts before any learner snapshot is switched.
                publish_release(db,card,request.app.state.audio_storage)
                message='已按所选学习类型发布，未选择的环节不生成、不作为发布前提。'
            db.commit()
        return {'card':get_card(card_id,request),'message':message}
    except (VersionConflict,PublishBlocked,ValueError,ConnectionConflict) as exc:
        raise HTTPException(409,str(exc)) from exc
