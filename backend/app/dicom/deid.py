"""De-identification check for incoming DICOM files.

Detection only — this module **does not strip PHI**. Any series whose
``DeidReport.status == "fail"`` is recorded with ``deid_status="fail"`` on
``DicomSeries`` and then flagged by QC rule R007. A real de-identification
pipeline (tag scrubbing, pixel-data burned-in-text detection) would be the
next step before going to production.
"""

from dataclasses import dataclass

from pydicom.dataset import Dataset

PHI_TAGS = [
    ("PatientName", "0010", "0010"),
    ("PatientBirthDate", "0010", "0030"),
    ("InstitutionName", "0008", "0080"),
    ("InstitutionAddress", "0008", "0081"),
    ("ReferringPhysicianName", "0008", "0090"),
]


@dataclass
class DeidReport:
    status: str
    findings: list[str]


def check_deidentification(ds: Dataset) -> DeidReport:
    """Return ``status="pass"`` if no PHI_TAGS are present with a non-empty value."""
    findings: list[str] = []
    for name, group, element in PHI_TAGS:
        if hasattr(ds, name):
            val = getattr(ds, name)
            if val is not None and str(val).strip() != "":
                findings.append(f"{name} ({group},{element}) present")
    if findings:
        return DeidReport(status="fail", findings=findings)
    return DeidReport(status="pass", findings=[])
