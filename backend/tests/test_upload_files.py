from io import BytesIO
from pathlib import Path

from pydicom.data import get_testdata_file


def _dcm_bytes() -> bytes:
    return Path(get_testdata_file("MR_small.dcm")).read_bytes()


def test_upload_files_endpoint_ingests_and_creates_audit(client):
    payload = _dcm_bytes()
    files = [("files", ("scan.dcm", BytesIO(payload), "application/dicom"))]
    data = {
        "study_code": "STUDY01",
        "site_code": "SITE001",
        "subject_code": "SUB001",
        "visit_name": "baseline",
    }

    resp = client.post(
        "/upload-files",
        data=data,
        files=files,
        headers={"X-Actor": "test_user"},
    )

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["instances_processed"] == 1
    assert body["series_ingested"] >= 1

    events = client.get("/audit-events").json()
    assert any(e["event_type"] == "upload.received" for e in events)
    assert any(e["event_type"] == "ingest.completed" for e in events)
    assert any(e["actor"] == "test_user" for e in events)


def test_upload_files_endpoint_rejects_unknown_subject(client):
    files = [("files", ("scan.dcm", BytesIO(_dcm_bytes()), "application/dicom"))]
    resp = client.post(
        "/upload-files",
        data={
            "study_code": "STUDY01",
            "site_code": "SITE001",
            "subject_code": "DOES_NOT_EXIST",
            "visit_name": "baseline",
        },
        files=files,
    )
    assert resp.status_code == 400
    assert "Subject" in resp.json()["detail"]

    events = client.get("/audit-events").json()
    assert any(e["event_type"] == "upload.received" for e in events)
