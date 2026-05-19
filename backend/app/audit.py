"""
Append-only audit trail.

Every state-changing action writes a row to ``audit_events``. The trail is
queryable via ``GET /audit-events`` and exists to satisfy clinical-trial
traceability requirements (FDA 21 CFR Part 11, GCP).

Standard event types (see README "Audit trail" section for full list):

    upload.received    multipart upload hit the API (before validation)
    ingest.started     ingest_folder began for a (subject, visit)
    ingest.completed   ingest_folder finished; payload has counts
    qc.run             run_all_rules finished; payload has flag totals by rule
"""

import json
from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditEvent


def log_event(
    session: Session,
    event_type: str,
    message: str,
    *,
    entity_type: str | None = None,
    entity_id: int | None = None,
    actor: str = "system",
    payload: dict[str, Any] | None = None,
    commit: bool = True,
) -> AuditEvent:
    """Write one row to ``audit_events`` and (optionally) commit.

    Pass ``commit=False`` when the caller will commit the surrounding
    transaction itself (e.g. ``ingest.started`` is logged before the rest of
    the ingest transaction is flushed).
    """
    event = AuditEvent(
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        actor=actor,
        message=message,
        payload=json.dumps(payload) if payload is not None else None,
    )
    session.add(event)
    if commit:
        session.commit()
    else:
        session.flush()
    return event
