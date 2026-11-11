"""Read-only learning catalogue state, plus explicit per-account bookmarks."""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, StrictBool
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from ..auth_context import AuthContext, require_active_verified_user
from ..comprehensive import memorized_unit_ids
from ..models import Card, ComprehensiveRound, ConnectionCandidate, ConnectionExercise, GrammarFavorite, UserWrongAnswer, utc_now
from ..textbooks import learning_card_available
from .learning import learning_cards, learning_connection_exercises

router = APIRouter(prefix='/api/learning/grammar-library', tags=['learning'], dependencies=[Depends(require_active_verified_user)])


@router.get('')
def library(request: Request, book_title: str, context: AuthContext = Depends(require_active_verified_user)):
    cards = [card for card in learning_cards(request)['cards']
             if (card['source'].get('book_title') or card['source'].get('display') or '').strip() == book_title.strip()]
    ids = {card['id'] for card in cards}
    exercise_cards = {e['exercise_id']: e['source']['card_id'] for e in learning_connection_exercises(request)['exercises'] if e['source']['card_id'] in ids}
    with request.app.state.session_factory() as db:
        # Old exercise identities can remain in mistake history after regeneration.
        for exercise, card_id in db.execute(select(ConnectionExercise, ConnectionCandidate.card_id).join(ConnectionCandidate).where(ConnectionCandidate.card_id.in_(ids))):
            exercise_cards.setdefault(exercise.id, card_id)
        learned = set()
        for state in db.scalars(select(ComprehensiveRound.state).where(ComprehensiveRound.user_id == context.user.id)):
            learned.update(memorized_unit_ids(state))
        favorites = set(db.scalars(select(GrammarFavorite.card_id).where(GrammarFavorite.user_id == context.user.id)))
        wrong = dict.fromkeys(ids, 0)
        for row in db.scalars(select(UserWrongAnswer).where(UserWrongAnswer.user_id == context.user.id)):
            card_id = row.card_id if row.practice_type == 'meaning' else exercise_cards.get(row.exercise_id)
            if card_id in wrong:
                wrong[card_id] += row.wrong_count
    return {'book_title': book_title, 'items': [
        {'card_id': card['id'], 'learned': bool(units := [f"{card['id']}::{i}" for i, usage in enumerate(card['content']['usages']) if usage.get('meaning')]) and all(unit in learned for unit in units),
         'favorite': card['id'] in favorites, 'wrong_count': wrong[card['id']]}
        for card in cards]}


class FavoriteBody(BaseModel):
    model_config = ConfigDict(extra='forbid')
    favorite: StrictBool


@router.put('/{card_id}/favorite')
def favorite(card_id: str, body: FavoriteBody, request: Request, context: AuthContext = Depends(require_active_verified_user)):
    with request.app.state.session_factory.begin() as db:
        card = db.get(Card, card_id)
        if card is None or not learning_card_available(db, card, context.user.id):
            raise HTTPException(404, '此语法暂不可学习')
        if body.favorite:
            db.execute(insert(GrammarFavorite).values(user_id=context.user.id, card_id=card_id, created_at=utc_now()).on_conflict_do_nothing())
        else:
            row = db.get(GrammarFavorite, (context.user.id, card_id))
            if row:
                db.delete(row)
    return {'card_id': card_id, 'favorite': body.favorite}
