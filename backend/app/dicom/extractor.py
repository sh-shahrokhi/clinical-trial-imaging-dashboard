"""Pull the trial-relevant DICOM tags out of a dataset.

Tolerates missing tags (returns ``"UNKNOWN"`` / ``None``) and malformed
StudyDate values rather than raising; the QC rules will flag the gaps later
(R001 for missing StudyDate, R002 for unexpected modality, etc.).
"""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pydicom
from pydicom.dataset import Dataset


@dataclass
class SeriesMetadata:
    """Subset of DICOM tags needed for trial-level reconciliation and QC."""

    patient_id: str
    study_uid: str
    series_uid: str
    study_date: date | None
    modality: str
    series_description: str | None
    file_path: str


def _parse_study_date(value) -> date | None:
    if value is None or value == "":
        return None
    s = str(value).strip()
    if len(s) >= 8:
        try:
            return date(int(s[0:4]), int(s[4:6]), int(s[6:8]))
        except ValueError:
            return None
    return None


def extract_from_dataset(ds: Dataset, file_path: str) -> SeriesMetadata:
    patient_id = str(getattr(ds, "PatientID", "") or "UNKNOWN")
    study_uid = str(getattr(ds, "StudyInstanceUID", "") or "UNKNOWN")
    series_uid = str(getattr(ds, "SeriesInstanceUID", "") or "UNKNOWN")
    modality = str(getattr(ds, "Modality", "") or "UN")
    series_description = getattr(ds, "SeriesDescription", None)
    if series_description is not None:
        series_description = str(series_description).strip() or None
    study_date = _parse_study_date(getattr(ds, "StudyDate", None))
    return SeriesMetadata(
        patient_id=patient_id,
        study_uid=study_uid,
        series_uid=series_uid,
        study_date=study_date,
        modality=modality,
        series_description=series_description,
        file_path=file_path,
    )


def read_dicom_file(path: Path) -> Dataset:
    return pydicom.dcmread(str(path), force=True)


def extract_from_file(path: Path) -> SeriesMetadata:
    ds = read_dicom_file(path)
    return extract_from_dataset(ds, str(path))
