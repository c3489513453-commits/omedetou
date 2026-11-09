from fastapi import APIRouter, Request
from sqlalchemy import func, select

from ..models import Card, WorkflowStatus


router = APIRouter(tags=["dashboard"])


@router.get("/api/dashboard")
def dashboard(request: Request):
    with request.app.state.session_factory() as session:
        rows = session.execute(select(Card.workflow_status, func.count()).group_by(Card.workflow_status)).all()
        counts = {status.value: 0 for status in WorkflowStatus}
        counts.update({status.value: count for status, count in rows})
        return {"statuses": counts, "total": sum(counts.values())}
