from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.audit import log_event
from app.config import PROJECT_ROOT
from app.db import get_db
from app.ingest import ingest_folder
from app.schemas import UploadRequest, UploadResponse

router = APIRouter(tags=["upload"])

UPLOAD_DIR = PROJECT_ROOT / "uploads"


@router.post(
    "/upload",
    response_model=UploadResponse,
    summary="Ingest from a server-side folder",
    description=(
        "Server-path ingest. Use when the DICOM files are already accessible to "
        "the API process (CI, batch jobs, mounted volume). For browser uploads "
        "use POST /upload-files instead. Set X-Actor for audit attribution."
    ),
)
def upload(
    req: UploadRequest,
    db: Session = Depends(get_db),
    x_actor: str = Header(default="api"),
):
    try:
        result = ingest_folder(
            db,
            req.path,
            req.study_code,
            req.site_code,
            req.subject_code,
            req.visit_name,
            actor=x_actor,
        )
        return UploadResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post(
    "/upload-files",
    response_model=UploadResponse,
    summary="Multipart upload of DICOM files",
    description=(
        "Browser/multipart ingest. Files are saved under "
        "uploads/<study>/<site>/<subject>/<visit>_<UTC-stamp>/ and then "
        "passed through the same ingest pipeline as POST /upload. "
        "Always writes an upload.received audit event, even when validation "
        "fails afterwards, so failed attempts are traceable."
    ),
)
def upload_files(
    files: list[UploadFile] = File(...),
    study_code: str = Form(...),
    site_code: str = Form(...),
    subject_code: str = Form(...),
    visit_name: str = Form(...),
    db: Session = Depends(get_db),
    x_actor: str = Header(default="ui"),
):
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    filenames = [Path(f.filename or "file").name for f in files]
    log_event(
        db,
        "upload.received",
        f"{len(files)} file(s) received for {subject_code}/{visit_name}",
        actor=x_actor,
        payload={
            "study": study_code,
            "site": site_code,
            "subject": subject_code,
            "visit": visit_name,
            "filenames": filenames,
        },
    )

    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%S")
    target = UPLOAD_DIR / study_code / site_code / subject_code / f"{visit_name}_{stamp}"
    target.mkdir(parents=True, exist_ok=True)

    saved = 0
    for f in files:
        name = Path(f.filename or "file").name
        if not name.lower().endswith(".dcm"):
            name = name + ".dcm"
        dest = target / name
        with dest.open("wb") as out:
            while chunk := f.file.read(1024 * 1024):
                out.write(chunk)
        saved += 1

    if saved == 0:
        raise HTTPException(status_code=400, detail="No usable files in upload")

    try:
        result = ingest_folder(
            db,
            str(target),
            study_code,
            site_code,
            subject_code,
            visit_name,
            actor=x_actor,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    return UploadResponse(**result)
