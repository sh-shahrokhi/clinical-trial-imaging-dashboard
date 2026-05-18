from datetime import date

from app.models import DicomSeries, QCFlag, Subject, Visit


def _add_series(db, visit_id, series_uid, modality="MR", deid_status="pass"):
    s = DicomSeries(
        visit_id=visit_id,
        series_uid=series_uid,
        study_uid="study-uid-1",
        patient_id="SUB001",
        study_date=date(2024, 1, 15),
        modality=modality,
        series_description="T1",
        num_instances=1,
        file_path=f"/tmp/{series_uid}.dcm",
        deid_status=deid_status,
    )
    db.add(s)
    db.flush()
    return s


def test_site_summary_counts_series_only_flags(client, seeded_db):
    """Regression: R001/R003/R007 flags only have series_id; must still count toward pass rate."""
    visit = seeded_db.query(Visit).first()
    series_a = _add_series(seeded_db, visit.id, "uid-A")
    series_b = _add_series(seeded_db, visit.id, "uid-B")

    seeded_db.add_all(
        [
            QCFlag(
                series_id=series_a.id,
                rule_code="R001",
                severity="error",
                message="Missing study date",
            ),
            QCFlag(
                series_id=series_b.id,
                rule_code="R007",
                severity="error",
                message="De-id failed",
            ),
        ]
    )
    seeded_db.commit()

    resp = client.get("/site-summary")
    assert resp.status_code == 200
    site = next(s for s in resp.json() if s["site_code"] == "SITE001")

    # 2 series x 7 rules = 14 checks; 2 series-level flags -> 12/14 pass -> ~85.7%.
    # Pre-fix the count missed series-level flags entirely (would report 100%).
    assert site["submitted_series"] == 2
    assert 80.0 < site["qc_pass_rate"] < 90.0, (
        f"Expected ~85.7% pass rate, got {site['qc_pass_rate']}%"
    )


def test_site_summary_counts_subject_and_visit_level_flags(client, seeded_db):
    subj = seeded_db.query(Subject).first()
    visit = seeded_db.query(Visit).first()
    _add_series(seeded_db, visit.id, "uid-C")

    seeded_db.add_all(
        [
            QCFlag(
                subject_id=subj.id,
                rule_code="R004",
                severity="error",
                message="dup subject",
            ),
            QCFlag(
                visit_id=visit.id,
                subject_id=subj.id,
                rule_code="R005",
                severity="error",
                message="visit outside window",
            ),
        ]
    )
    seeded_db.commit()

    resp = client.get("/site-summary")
    site = next(s for s in resp.json() if s["site_code"] == "SITE001")
    assert site["qc_pass_rate"] < 100.0
