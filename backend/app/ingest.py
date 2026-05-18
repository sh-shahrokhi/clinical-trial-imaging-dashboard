import argparse
from collections import defaultdict
from datetime import date
from pathlib import Path

from sqlalchemy.orm import Session

from app.audit import log_event
from app.db import SessionLocal, init_db
from app.dicom.deid import check_deidentification
from app.dicom.extractor import extract_from_dataset, read_dicom_file
from app.models import DicomSeries, Site, Study, Subject, Visit
from app.qc.rules import run_all_rules


def _find_entities(
    session: Session, study_code: str, site_code: str, subject_code: str, visit_name: str
):
    study = session.query(Study).filter_by(code=study_code).one_or_none()
    if not study:
        raise ValueError(f"Study not found: {study_code}")
    site = session.query(Site).filter_by(code=site_code).one_or_none()
    if not site:
        raise ValueError(f"Site not found: {site_code}")
    subject = (
        session.query(Subject)
        .filter_by(study_id=study.id, site_id=site.id, subject_code=subject_code)
        .one_or_none()
    )
    if not subject:
        raise ValueError(f"Subject not found: {subject_code} at {site_code}")
    visit = (
        session.query(Visit).filter_by(subject_id=subject.id, visit_name=visit_name).one_or_none()
    )
    if not visit:
        raise ValueError(f"Visit not found: {visit_name}")
    return study, site, subject, visit


def ingest_folder(
    session: Session,
    folder_path: str,
    study_code: str,
    site_code: str,
    subject_code: str,
    visit_name: str,
    actor: str = "system",
) -> dict:
    path = Path(folder_path)
    if not path.exists():
        raise ValueError(f"Path does not exist: {folder_path}")

    _, _, subject, visit = _find_entities(session, study_code, site_code, subject_code, visit_name)

    log_event(
        session,
        event_type="ingest.started",
        message=f"Ingest started for {subject_code}/{visit_name} from {folder_path}",
        entity_type="visit",
        entity_id=visit.id,
        actor=actor,
        payload={"study": study_code, "site": site_code, "subject": subject_code},
        commit=False,
    )

    dicom_files = sorted({p for p in path.rglob("*.dcm")})
    if not dicom_files:
        raise ValueError(f"No DICOM files found in {folder_path}")

    series_groups: dict[str, list] = defaultdict(list)
    deid_failures = 0

    for fpath in dicom_files:
        ds = read_dicom_file(fpath)
        meta = extract_from_dataset(ds, str(fpath))
        deid = check_deidentification(ds)
        if deid.status == "fail":
            deid_failures += 1
        series_groups[meta.series_uid].append((meta, deid))

    series_ingested = 0
    for series_uid, items in series_groups.items():
        meta, deid = items[0]
        existing = session.query(DicomSeries).filter_by(series_uid=series_uid).first()
        if existing:
            continue
        row = DicomSeries(
            visit_id=visit.id,
            series_uid=meta.series_uid,
            study_uid=meta.study_uid,
            patient_id=meta.patient_id,
            study_date=meta.study_date,
            modality=meta.modality,
            series_description=meta.series_description,
            num_instances=len(items),
            file_path=meta.file_path,
            deid_status=deid.status,
        )
        session.add(row)
        series_ingested += 1

    if visit.actual_date is None and series_ingested > 0:
        study_dates = [
            meta.study_date
            for items in series_groups.values()
            for meta, _ in items
            if meta.study_date
        ]
        visit.actual_date = study_dates[0] if study_dates else date.today()

    session.commit()
    qc_count = run_all_rules(session)

    result = {
        "series_ingested": series_ingested,
        "instances_processed": len(dicom_files),
        "qc_flags_created": qc_count,
        "deid_failures": deid_failures,
    }
    log_event(
        session,
        event_type="ingest.completed",
        message=(
            f"Ingested {series_ingested} series ({len(dicom_files)} files) for "
            f"{subject_code}/{visit_name}; {qc_count} QC flags, {deid_failures} de-id failures"
        ),
        entity_type="visit",
        entity_id=visit.id,
        actor=actor,
        payload=result,
    )
    return result


def main():
    parser = argparse.ArgumentParser(description="Ingest DICOM folder into imaging DB")
    parser.add_argument("--path", required=True)
    parser.add_argument("--study", required=True)
    parser.add_argument("--site", required=True)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--visit", required=True)
    args = parser.parse_args()

    init_db()
    db = SessionLocal()
    try:
        result = ingest_folder(db, args.path, args.study, args.site, args.subject, args.visit)
        print(
            f"Ingested {result['series_ingested']} series from {result['instances_processed']} files."
        )
        print(f"QC flags: {result['qc_flags_created']}, de-id failures: {result['deid_failures']}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
