from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class UploadRequest(BaseModel):
    path: str
    study_code: str
    site_code: str
    subject_code: str
    visit_name: str


class UploadResponse(BaseModel):
    series_ingested: int
    instances_processed: int
    qc_flags_created: int
    deid_failures: int


class SubjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_code: str
    study_code: str
    site_code: str
    enrolled_at: date
    visit_count: int
    series_count: int


class QCFlagOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rule_code: str
    severity: str
    message: str
    series_id: int | None
    subject_id: int | None
    visit_id: int | None
    created_at: datetime
    resolved_at: datetime | None


class StudyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str


class SiteSummaryOut(BaseModel):
    site_code: str
    site_name: str
    enrolled_subjects: int
    submitted_series: int
    qc_pass_rate: float
    missing_baseline_count: int


class VisitSubmissionOut(BaseModel):
    visit_name: str
    submission_count: int


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    entity_type: str | None
    entity_id: int | None
    actor: str
    message: str
    payload: str | None
    created_at: datetime
