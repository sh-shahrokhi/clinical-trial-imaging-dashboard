# Clinical Trial Imaging Operations Dashboard

[![CI](https://github.com/sh-shahrokhi/clinical-trial-imaging-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/sh-shahrokhi/clinical-trial-imaging-dashboard/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11-blue.svg)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Full-stack app for managing trial imaging submissions from sites: DICOM intake (drag-and-drop or CLI), automated QC, audit trail, operational reporting, and a REST API.

## Screenshots

| Operations dashboard | DICOM upload UI |
|----------------------|-----------------|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Upload](docs/screenshots/upload.png) |

## Architecture

```mermaid
flowchart LR
    CLI[ingest CLI] -->|pydicom| DB[(SQLite<br/>SQLAlchemy)]
    UI[Streamlit dashboard] -->|HTTP| API[FastAPI]
    API <-->|ORM| DB
    API -->|writes| Audit[audit_events]
    QC[QC rule engine] --> DB
    QC --> Audit
    Tests[pytest] --> API
    CI[GitHub Actions] --> Tests
```

## Features

- **DICOM intake**: folder scan via CLI, server-path `POST /upload`, or multipart browser upload `POST /upload-files` (with Streamlit drag-drop UI)
- **Metadata extraction**: PatientID, Study/Series UID, StudyDate, Modality, SeriesDescription
- **De-identification check**: flags PHI tags (PatientName, DOB, Institution, etc.)
- **Automated QC rules** (R001–R007): missing dates, wrong modality, missing description, duplicate subject IDs, visit window, missing baseline, de-id failures
- **Relational DB**: sites, studies, subjects, visits, dicom_series, qc_flags, users, audit_events
- **Audit trail**: every ingest, upload, and QC run writes an immutable event with actor, message, and JSON payload (see `GET /audit-events`)
- **Dashboard**: tabbed UI — operational dashboard (enrollment, submissions, QC rates, missing scans, deviations, recent activity, CSV export) plus a **drag-drop upload tab** that posts DICOMs to the API
- **API**: FastAPI with `/upload`, `/upload-files`, `/subjects`, `/qc-flags`, `/site-summary`, `/audit-events`

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh` or `pip install uv`)

## Quick start (local)

```bash
uv sync

uv run python scripts/seed.py

# Ingest sample DICOMs (from repo root)
cd backend
uv run python -m app.ingest --path ../sample_data/dicoms --study STUDY01 --site SITE001 --subject SUB001 --visit baseline

uv run uvicorn app.main:app --reload --port 8000
```

In another terminal:

```bash
cd dashboard
# set API_BASE_URL=http://localhost:8000   # Windows
export API_BASE_URL=http://localhost:8000  # macOS/Linux
uv run --project .. streamlit run streamlit_app.py
```

- API docs: http://localhost:8000/docs
- Dashboard: http://localhost:8501

## Docker

```bash
docker compose up --build
```

Runs API on port 8000 and dashboard on 8501. Database persisted in Docker volume `imaging_data`.

After containers start, ingest sample data:

```bash
curl -X POST http://localhost:8000/upload -H "Content-Type: application/json" -d "{\"path\":\"/app/sample_data/dicoms\",\"study_code\":\"STUDY01\",\"site_code\":\"SITE001\",\"subject_code\":\"SUB001\",\"visit_name\":\"baseline\"}"
```

## API examples

```bash
curl http://localhost:8000/healthz
curl http://localhost:8000/subjects
curl http://localhost:8000/qc-flags
curl "http://localhost:8000/qc-flags?rule_code=R002"
curl http://localhost:8000/site-summary
curl http://localhost:8000/audit-events
curl "http://localhost:8000/audit-events?event_type=ingest.completed"
```

The `/upload` endpoint accepts an optional `X-Actor` header that is recorded
in the audit trail; without it the event is attributed to `api`.

### POST /upload (server-side path)

```json
{
  "path": "sample_data/dicoms",
  "study_code": "STUDY01",
  "site_code": "SITE001",
  "subject_code": "SUB001",
  "visit_name": "baseline"
}
```

### POST /upload-files (multipart browser upload)

```bash
curl -X POST http://localhost:8000/upload-files \
  -H "X-Actor: cli_user" \
  -F "study_code=STUDY01" \
  -F "site_code=SITE001" \
  -F "subject_code=SUB001" \
  -F "visit_name=baseline" \
  -F "files=@sample_data/dicoms/clean_baseline.dcm" \
  -F "files=@sample_data/dicoms/duplicate_subject.dcm"
```

Uploaded files are stored under `uploads/<study>/<site>/<subject>/<visit>_<timestamp>/`
and then ingested. The dashboard's **Upload DICOMs** tab drives this endpoint.

## QC rule catalogue

| Code | Rule | Severity |
|------|------|----------|
| R001 | Missing study date | error |
| R002 | Unexpected modality | error |
| R003 | Missing series description | warning |
| R004 | Duplicate subject ID across sites | error |
| R005 | Visit outside allowed window | error |
| R006 | Required baseline not submitted | error |
| R007 | De-identification check failed | error |

## Audit trail

Every state-changing action writes to the `audit_events` table:

| Event | Source | Payload |
|-------|--------|---------|
| `upload.received` | `POST /upload-files` (UI / multipart) | study, site, subject, visit, filenames |
| `ingest.started` | ingest CLI / `POST /upload` / `POST /upload-files` | study, site, subject |
| `ingest.completed` | ingest CLI / `POST /upload` / `POST /upload-files` | series_ingested, instances_processed, qc_flags_created, deid_failures |
| `qc.run` | `run_all_rules` | total flags, flags grouped by rule code |

The trail satisfies the JD’s “audit trails and traceability” requirement
and is queryable via `GET /audit-events`.

## Extending the codebase

### Adding a QC rule

1. Add `rule_rXXX_<name>(session) -> list[QCFlag]` in [backend/app/qc/rules.py](backend/app/qc/rules.py).
2. Append the function to `ALL_RULES` (order doesn't matter).
3. Add a row to the QC catalogue table above.
4. Add a test in `backend/tests/test_qc_rules.py` covering both the positive case
   (rule flags violating data) and a negative case (clean data → no flag).

Rules are stateless re-derivations — they don't check for pre-existing flags.
`run_all_rules` wipes the table on each run; QC history lives in `audit_events`.

### Adding an audit event type

Call `log_event(session, "<dotted.name>", "<human message>", actor=..., payload={...})`
from wherever the state change happens, then document the new event in the
**Audit trail** table above. The `GET /audit-events` endpoint will pick it up
automatically.

## Tests

```bash
uv sync
uv run pytest -q
uv run ruff check backend dashboard scripts
```

## Project layout

```
backend/app/       FastAPI, models, QC, DICOM, ingest
backend/tests/     pytest suite
dashboard/         Streamlit UI
scripts/           seed.py
sample_data/dicoms bundled sample DICOMs (see sample_data/dicoms/README.md)
pyproject.toml     dependencies (managed with uv)
uv.lock            lockfile
```

## License

[MIT](LICENSE) — sample / portfolio use.
