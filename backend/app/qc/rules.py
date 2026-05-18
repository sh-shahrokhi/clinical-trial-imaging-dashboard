from collections import defaultdict

from sqlalchemy.orm import Session

from app.audit import log_event
from app.models import DicomSeries, QCFlag, Study, Subject, Visit


def _flag(
    series_id=None, subject_id=None, visit_id=None, rule_code="", severity="error", message=""
):
    return QCFlag(
        series_id=series_id,
        subject_id=subject_id,
        visit_id=visit_id,
        rule_code=rule_code,
        severity=severity,
        message=message,
    )


def rule_r001_missing_study_date(session: Session) -> list[QCFlag]:
    flags = []
    for s in session.query(DicomSeries).filter(DicomSeries.study_date.is_(None)).all():
        flags.append(
            _flag(
                series_id=s.id,
                rule_code="R001",
                severity="error",
                message=f"Missing study date for series {s.series_uid}",
            )
        )
    return flags


def rule_r002_unexpected_modality(session: Session) -> list[QCFlag]:
    flags = []
    studies = {
        st.id: [m.strip() for m in st.allowed_modalities.split(",")]
        for st in session.query(Study).all()
    }
    for s in session.query(DicomSeries).all():
        if not s.visit_id:
            continue
        visit = session.get(Visit, s.visit_id)
        if not visit:
            continue
        subject = session.get(Subject, visit.subject_id)
        if not subject:
            continue
        allowed = studies.get(subject.study_id, [])
        if s.modality not in allowed:
            flags.append(
                _flag(
                    series_id=s.id,
                    subject_id=subject.id,
                    visit_id=visit.id,
                    rule_code="R002",
                    severity="error",
                    message=f"Modality {s.modality} not in allowed list {allowed}",
                )
            )
    return flags


def rule_r003_missing_series_description(session: Session) -> list[QCFlag]:
    flags = []
    for s in session.query(DicomSeries).all():
        if not s.series_description or not s.series_description.strip():
            flags.append(
                _flag(
                    series_id=s.id,
                    rule_code="R003",
                    severity="warning",
                    message=f"Missing series description for {s.series_uid}",
                )
            )
    return flags


def rule_r004_duplicate_subject_id(session: Session) -> list[QCFlag]:
    flags = []
    subjects = session.query(Subject).all()
    by_code: dict[tuple[int, str], list[Subject]] = defaultdict(list)
    for subj in subjects:
        by_code[(subj.study_id, subj.subject_code)].append(subj)
    for (study_id, code), group in by_code.items():
        sites = {s.site_id for s in group}
        if len(sites) > 1:
            for subj in group:
                flags.append(
                    _flag(
                        subject_id=subj.id,
                        rule_code="R004",
                        severity="error",
                        message=f"Subject {code} enrolled at multiple sites in study {study_id}",
                    )
                )
    return flags


def rule_r005_visit_outside_window(session: Session) -> list[QCFlag]:
    flags = []
    for v in session.query(Visit).filter(Visit.actual_date.isnot(None)).all():
        subject = session.get(Subject, v.subject_id)
        if not subject:
            continue
        study = session.get(Study, subject.study_id)
        if not study or not v.actual_date:
            continue
        delta = abs((v.actual_date - v.expected_date).days)
        if delta > study.visit_window_days:
            flags.append(
                _flag(
                    visit_id=v.id,
                    subject_id=subject.id,
                    rule_code="R005",
                    severity="error",
                    message=f"Visit {v.visit_name} actual date {v.actual_date} outside window ({delta} days)",
                )
            )
    return flags


def rule_r006_baseline_not_submitted(session: Session) -> list[QCFlag]:
    flags = []
    for v in (
        session.query(Visit).filter(Visit.required.is_(True), Visit.visit_name == "baseline").all()
    ):
        series_count = session.query(DicomSeries).filter(DicomSeries.visit_id == v.id).count()
        if series_count == 0:
            flags.append(
                _flag(
                    visit_id=v.id,
                    subject_id=v.subject_id,
                    rule_code="R006",
                    severity="error",
                    message=f"Required baseline scan not submitted for subject visit {v.id}",
                )
            )
    return flags


def rule_r007_deid_failed(session: Session) -> list[QCFlag]:
    flags = []
    for s in session.query(DicomSeries).filter(DicomSeries.deid_status == "fail").all():
        flags.append(
            _flag(
                series_id=s.id,
                rule_code="R007",
                severity="error",
                message=f"De-identification check failed for series {s.series_uid}",
            )
        )
    return flags


ALL_RULES = [
    rule_r001_missing_study_date,
    rule_r002_unexpected_modality,
    rule_r003_missing_series_description,
    rule_r004_duplicate_subject_id,
    rule_r005_visit_outside_window,
    rule_r006_baseline_not_submitted,
    rule_r007_deid_failed,
]


def clear_qc_flags(session: Session):
    session.query(QCFlag).delete()
    session.flush()


def run_all_rules(session: Session, clear_existing: bool = True, actor: str = "system") -> int:
    if clear_existing:
        clear_qc_flags(session)
    all_flags: list[QCFlag] = []
    by_rule: dict[str, int] = defaultdict(int)
    for rule_fn in ALL_RULES:
        rule_flags = rule_fn(session)
        all_flags.extend(rule_flags)
        for f in rule_flags:
            by_rule[f.rule_code] += 1
    for f in all_flags:
        session.add(f)
    session.commit()
    log_event(
        session,
        event_type="qc.run",
        message=f"QC rules executed: {len(all_flags)} flags created",
        actor=actor,
        payload={"total": len(all_flags), "by_rule": dict(by_rule)},
    )
    return len(all_flags)
