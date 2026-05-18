from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import init_db
from app.routers import audit, qc_flags, site_summary, studies, subjects, upload


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Clinical Trial Imaging API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router)
app.include_router(subjects.router)
app.include_router(qc_flags.router)
app.include_router(site_summary.router)
app.include_router(studies.router)
app.include_router(audit.router)


@app.get("/")
def root():
    return {
        "name": "Clinical Trial Imaging API",
        "docs": "/docs",
        "health": "/healthz",
        "endpoints": [
            "POST /upload",
            "GET /subjects",
            "GET /qc-flags",
            "GET /site-summary",
            "GET /studies",
            "GET /visit-submissions",
            "GET /audit-events",
        ],
    }


@app.get("/healthz")
def healthz():
    return {"status": "ok"}
