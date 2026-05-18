"""Seed reference data: sites, study, subjects, visits, users."""

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.db import SessionLocal, init_db
from app.models import Site, Study, Subject, User, Visit


def seed():
    init_db()
    db = SessionLocal()
    try:
        if db.query(Study).filter_by(code="STUDY01").first():
            print("Database already seeded.")
            return

        site1 = Site(code="SITE001", name="Metro Imaging Center", country="USA")
        site2 = Site(code="SITE002", name="Pacific Radiology", country="USA")
        db.add_all([site1, site2])
        db.flush()

        study = Study(
            code="STUDY01",
            name="Phase II Oncology Imaging",
            start_date=date(2024, 1, 1),
            end_date=date(2025, 12, 31),
            allowed_modalities="MR,CT",
            visit_window_days=14,
        )
        db.add(study)
        db.flush()

        subjects_data = [
            ("SUB001", site1, date(2024, 1, 10)),
            ("SUB002", site1, date(2024, 1, 15)),
            ("SUB003", site2, date(2024, 2, 1)),
            ("SUB004", site2, date(2024, 2, 10)),
        ]
        for code, site, enrolled in subjects_data:
            subj = Subject(
                study_id=study.id,
                site_id=site.id,
                subject_code=code,
                enrolled_at=enrolled,
            )
            db.add(subj)
            db.flush()
            visits = [
                ("baseline", enrolled, enrolled, True),
                ("wk12", date(2024, 4, 1), None, False),
                ("wk24", date(2024, 7, 1), None, False),
            ]
            for vname, expected, actual, required in visits:
                db.add(
                    Visit(
                        subject_id=subj.id,
                        visit_name=vname,
                        expected_date=expected,
                        actual_date=actual,
                        required=required,
                    )
                )

        db.add(User(username="ops_admin", role="admin"))
        db.add(User(username="qc_reviewer", role="reviewer"))
        db.commit()
        print("Seeded sites, study, subjects, visits, users.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
