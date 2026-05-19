from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import AuditEvent
from app.schemas import AuditEventOut

router = APIRouter(tags=["audit"])


@router.get(
    "/audit-events",
    response_model=list[AuditEventOut],
    summary="List audit events (newest first)",
    description=(
        "Append-only trail of state-changing actions: upload.received, "
        "ingest.started, ingest.completed, qc.run. Filter by event_type or actor."
    ),
)
def list_audit_events(
    event_type: str | None = Query(None),
    actor: str | None = Query(None),
    limit: int = Query(100, le=1000),
    db: Session = Depends(get_db),
):
    q = db.query(AuditEvent).order_by(AuditEvent.created_at.desc())
    if event_type:
        q = q.filter(AuditEvent.event_type == event_type)
    if actor:
        q = q.filter(AuditEvent.actor == actor)
    return q.limit(limit).all()
