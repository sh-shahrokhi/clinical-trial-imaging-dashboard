from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import QCFlag
from app.schemas import QCFlagOut

router = APIRouter(tags=["qc"])


@router.get(
    "/qc-flags",
    response_model=list[QCFlagOut],
    summary="List QC flags",
    description=(
        "Flags are re-derived on every ingest (the table is fully rewritten by "
        "run_all_rules). Filter by severity, rule_code, or resolved status."
    ),
)
def list_qc_flags(
    severity: str | None = Query(None),
    rule_code: str | None = Query(None),
    resolved: bool | None = Query(None),
    limit: int = Query(500, le=2000),
    db: Session = Depends(get_db),
):
    q = db.query(QCFlag).order_by(QCFlag.created_at.desc())
    if severity:
        q = q.filter(QCFlag.severity == severity)
    if rule_code:
        q = q.filter(QCFlag.rule_code == rule_code)
    if resolved is True:
        q = q.filter(QCFlag.resolved_at.isnot(None))
    elif resolved is False:
        q = q.filter(QCFlag.resolved_at.is_(None))
    return q.limit(limit).all()
