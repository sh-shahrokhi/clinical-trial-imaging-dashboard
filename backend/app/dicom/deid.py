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
    findings: list[str] = []
    for name, group, element in PHI_TAGS:
        if hasattr(ds, name):
            val = getattr(ds, name)
            if val is not None and str(val).strip() != "":
                findings.append(f"{name} ({group},{element}) present")
    if findings:
        return DeidReport(status="fail", findings=findings)
    return DeidReport(status="pass", findings=[])
