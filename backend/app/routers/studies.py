from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import DicomSeries, Study, Visit
from app.schemas import StudyOut, VisitSubmissionOut

router = APIRouter(tags=["studies"])


@router.get("/studies", response_model=list[StudyOut])
def list_studies(db: Session = Depends(get_db)):
    return db.query(Study).all()


@router.get("/visit-submissions", response_model=list[VisitSubmissionOut])
def visit_submissions(db: Session = Depends(get_db)):
    rows = (
        db.query(Visit.visit_name, func.count(DicomSeries.id))
        .outerjoin(DicomSeries, DicomSeries.visit_id == Visit.id)
        .group_by(Visit.visit_name)
        .all()
    )
    return [VisitSubmissionOut(visit_name=r[0], submission_count=r[1] or 0) for r in rows]
