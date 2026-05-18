import os

import pandas as pd
import requests

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")


def _get(path: str, params: dict | None = None):
    r = requests.get(f"{API_BASE}{path}", params=params or {}, timeout=30)
    r.raise_for_status()
    return r.json()


def get_studies():
    return _get("/studies")


def get_subjects(study: str | None = None, site: str | None = None):
    params = {}
    if study:
        params["study"] = study
    if site:
        params["site"] = site
    return _get("/subjects", params)


def get_qc_flags(**kwargs):
    return _get("/qc-flags", kwargs)


def get_site_summary(study: str | None = None):
    params = {"study": study} if study else {}
    return _get("/site-summary", params)


def get_visit_submissions():
    return _get("/visit-submissions")


def get_audit_events(limit: int = 20, event_type: str | None = None):
    params: dict = {"limit": limit}
    if event_type:
        params["event_type"] = event_type
    return _get("/audit-events", params)


def upload_files(
    files: list,
    study_code: str,
    site_code: str,
    subject_code: str,
    visit_name: str,
    actor: str = "ui",
) -> dict:
    multipart = [("files", (f.name, f.getvalue(), "application/dicom")) for f in files]
    data = {
        "study_code": study_code,
        "site_code": site_code,
        "subject_code": subject_code,
        "visit_name": visit_name,
    }
    r = requests.post(
        f"{API_BASE}/upload-files",
        data=data,
        files=multipart,
        headers={"X-Actor": actor},
        timeout=120,
    )
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail", r.text)
        except Exception:
            detail = r.text
        raise RuntimeError(detail)
    return r.json()


def qc_flags_to_csv(flags: list) -> str:
    return pd.DataFrame(flags).to_csv(index=False)
