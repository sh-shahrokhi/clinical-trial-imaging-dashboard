from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import DicomSeries, QCFlag, Site, Subject, Visit
from app.qc.rules import ALL_RULES
from app.schemas import SiteSummaryOut

router = APIRouter(tags=["reporting"])


@router.get(
    "/site-summary",
    response_model=list[SiteSummaryOut],
    summary="Operational rollup per site",
    description=(
        "Enrolled subjects, submitted series, QC pass rate, and missing-baseline "
        "count per site. Pass rate = 1 - flags / (series * rules), bounded [0, 100]."
    ),
)
def site_summary(study: str | None = Query(None), db: Session = Depends(get_db)):
    sites = db.query(Site).all()
    summaries = []
    for site in sites:
        subj_q = db.query(Subject).filter(Subject.site_id == site.id)
        if study:
            from app.models import Study

            subj_q = subj_q.join(Study).filter(Study.code == study)
        subjects = subj_q.all()
        subject_ids = [s.id for s in subjects]
        enrolled = len(subject_ids)

        series_count = 0
        if subject_ids:
            series_count = (
                db.query(func.count(DicomSeries.id))
                .join(Visit, DicomSeries.visit_id == Visit.id)
                .filter(Visit.subject_id.in_(subject_ids))
                .scalar()
                or 0
            )

        flag_count = 0
        if subject_ids:
            # QC flags may attach at subject, visit, or series level (see qc/rules.py).
            # Count all flags reachable through any of those FKs for this site's subjects.
            visit_ids = [
                v_id for (v_id,) in db.query(Visit.id).filter(Visit.subject_id.in_(subject_ids))
            ]
            series_ids = []
            if visit_ids:
                series_ids = [
                    s_id
                    for (s_id,) in db.query(DicomSeries.id).filter(
                        DicomSeries.visit_id.in_(visit_ids)
                    )
                ]
            conditions = [QCFlag.subject_id.in_(subject_ids)]
            if visit_ids:
                conditions.append(QCFlag.visit_id.in_(visit_ids))
            if series_ids:
                conditions.append(QCFlag.series_id.in_(series_ids))
            flag_count = (
                db.query(func.count(QCFlag.id)).filter(or_(*conditions)).scalar() or 0
            )

        missing_baseline = 0
        if subject_ids:
            baseline_visits = (
                db.query(Visit)
                .filter(
                    Visit.subject_id.in_(subject_ids),
                    Visit.required.is_(True),
                    Visit.visit_name == "baseline",
                )
                .all()
            )
            for v in baseline_visits:
                cnt = db.query(DicomSeries).filter(DicomSeries.visit_id == v.id).count()
                if cnt == 0:
                    missing_baseline += 1

        # One "check" = one rule applied to one series. Denominator must reflect this
        # or pass rate can dip below 0 when a series has multiple flags.
        total_checks = max(series_count * len(ALL_RULES), 1)
        pass_rate = round(max(0.0, 1.0 - (flag_count / total_checks)) * 100, 1)

        summaries.append(
            SiteSummaryOut(
                site_code=site.code,
                site_name=site.name,
                enrolled_subjects=enrolled,
                submitted_series=series_count,
                qc_pass_rate=pass_rate,
                missing_baseline_count=missing_baseline,
            )
        )
    return summaries
