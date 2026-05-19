"""SQLAlchemy ORM models — the relational schema is the source of truth.

Tables (trial domain model):
  sites          investigator sites enrolling subjects
  studies        protocols (modalities allowed, visit window in days)
  subjects       enrolled patients (uq per study)
  visits         expected/actual visit dates per subject (e.g. baseline, wk12)
  dicom_series   one row per ingested SeriesInstanceUID; linked to a visit
  qc_flags       output of the QC rule engine; flag may attach at series,
                 visit, or subject level (or multiple)
  users          placeholder for future auth (not currently enforced)
  audit_events   append-only trail of state-changing actions
"""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Site(Base):
    __tablename__ = "sites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    country: Mapped[str] = mapped_column(String(64), nullable=False)

    subjects: Mapped[list["Subject"]] = relationship(back_populates="site")


class Study(Base):
    __tablename__ = "studies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    allowed_modalities: Mapped[str] = mapped_column(String(64), nullable=False)
    visit_window_days: Mapped[int] = mapped_column(Integer, default=14)

    subjects: Mapped[list["Subject"]] = relationship(back_populates="study")


class Subject(Base):
    __tablename__ = "subjects"
    __table_args__ = (UniqueConstraint("study_id", "subject_code", name="uq_study_subject"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    study_id: Mapped[int] = mapped_column(ForeignKey("studies.id"), nullable=False)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id"), nullable=False)
    subject_code: Mapped[str] = mapped_column(String(64), nullable=False)
    enrolled_at: Mapped[date] = mapped_column(Date, nullable=False)

    study: Mapped["Study"] = relationship(back_populates="subjects")
    site: Mapped["Site"] = relationship(back_populates="subjects")
    visits: Mapped[list["Visit"]] = relationship(back_populates="subject")
    qc_flags: Mapped[list["QCFlag"]] = relationship(back_populates="subject")


class Visit(Base):
    __tablename__ = "visits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"), nullable=False)
    visit_name: Mapped[str] = mapped_column(String(64), nullable=False)
    expected_date: Mapped[date] = mapped_column(Date, nullable=False)
    actual_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    required: Mapped[bool] = mapped_column(Boolean, default=False)

    subject: Mapped["Subject"] = relationship(back_populates="visits")
    dicom_series: Mapped[list["DicomSeries"]] = relationship(back_populates="visit")
    qc_flags: Mapped[list["QCFlag"]] = relationship(back_populates="visit")


class DicomSeries(Base):
    __tablename__ = "dicom_series"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    visit_id: Mapped[int | None] = mapped_column(ForeignKey("visits.id"), nullable=True)
    series_uid: Mapped[str] = mapped_column(String(128), nullable=False)
    study_uid: Mapped[str] = mapped_column(String(128), nullable=False)
    patient_id: Mapped[str] = mapped_column(String(64), nullable=False)
    study_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    modality: Mapped[str] = mapped_column(String(16), nullable=False)
    series_description: Mapped[str | None] = mapped_column(String(256), nullable=True)
    num_instances: Mapped[int] = mapped_column(Integer, default=1)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    deid_status: Mapped[str] = mapped_column(String(32), default="pending")
    ingested_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    visit: Mapped["Visit | None"] = relationship(back_populates="dicom_series")
    qc_flags: Mapped[list["QCFlag"]] = relationship(back_populates="series")


class QCFlag(Base):
    __tablename__ = "qc_flags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    series_id: Mapped[int | None] = mapped_column(ForeignKey("dicom_series.id"), nullable=True)
    subject_id: Mapped[int | None] = mapped_column(ForeignKey("subjects.id"), nullable=True)
    visit_id: Mapped[int | None] = mapped_column(ForeignKey("visits.id"), nullable=True)
    rule_code: Mapped[str] = mapped_column(String(32), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    series: Mapped["DicomSeries | None"] = relationship(back_populates="qc_flags")
    subject: Mapped["Subject | None"] = relationship(back_populates="qc_flags")
    visit: Mapped["Visit | None"] = relationship(back_populates="qc_flags")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actor: Mapped[str] = mapped_column(String(64), nullable=False, default="system")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
