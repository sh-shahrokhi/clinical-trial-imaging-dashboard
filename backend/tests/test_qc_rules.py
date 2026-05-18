from datetime import date

from app.models import DicomSeries, Visit
from app.qc.rules import (
    rule_r002_unexpected_modality,
    rule_r005_visit_outside_window,
    rule_r006_baseline_not_submitted,
    run_all_rules,
)


def test_unexpected_modality_creates_flag(db_session, seeded_db):
    visit = db_session.query(Visit).first()
    db_session.add(
        DicomSeries(
            visit_id=visit.id,
            series_uid="1.2.3.4",
            study_uid="1.2.3.5",
            patient_id="SUB001",
            study_date=date(2024, 1, 15),
            modality="US",
            series_description="test",
            num_instances=1,
            file_path="/tmp/x.dcm",
            deid_status="pass",
        )
    )
    db_session.commit()
    flags = rule_r002_unexpected_modality(db_session)
    assert any(f.rule_code == "R002" for f in flags)


def test_baseline_not_submitted_creates_flag(db_session, seeded_db):
    flags = rule_r006_baseline_not_submitted(db_session)
    assert any(f.rule_code == "R006" for f in flags)


def test_visit_outside_window_creates_flag(db_session, seeded_db):
    visit = db_session.query(Visit).first()
    visit.actual_date = date(2024, 6, 1)
    db_session.commit()
    flags = rule_r005_visit_outside_window(db_session)
    assert any(f.rule_code == "R005" for f in flags)


def test_run_all_rules_persists(db_session, seeded_db):
    count = run_all_rules(db_session, clear_existing=True)
    assert count >= 1
