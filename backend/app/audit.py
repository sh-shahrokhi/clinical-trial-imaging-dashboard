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
