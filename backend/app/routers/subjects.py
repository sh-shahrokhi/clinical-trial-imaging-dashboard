from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import DicomSeries, Site, Study, Subject, Visit
from app.schemas import SubjectOut

router = APIRouter(tags=["subjects"])


@router.get("/subjects", response_model=list[SubjectOut])
def list_subjects(
    study: str | None = Query(None),
    site: str | None = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Subject).join(Study).join(Site)
    if study:
        q = q.filter(Study.code == study)
    if site:
        q = q.filter(Site.code == site)
    results = []
    for subj in q.all():
        visit_count = (
            db.query(func.count(Visit.id)).filter(Visit.subject_id == subj.id).scalar() or 0
        )
        series_count = (
            db.query(func.count(DicomSeries.id))
            .join(Visit, DicomSeries.visit_id == Visit.id)
            .filter(Visit.subject_id == subj.id)
            .scalar()
            or 0
        )
        results.append(
            SubjectOut(
                id=subj.id,
                subject_code=subj.subject_code,
                study_code=subj.study.code,
                site_code=subj.site.code,
                enrolled_at=subj.enrolled_at,
                visit_count=visit_count,
                series_count=series_count,
            )
        )
    return results
