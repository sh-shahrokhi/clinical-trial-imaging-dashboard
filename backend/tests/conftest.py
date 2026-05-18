from datetime import date

import pytest
from app import models  # noqa: F401
from app.db import Base, get_db
from app.main import app
from app.models import Site, Study, Subject, Visit
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    yield session
    session.close()


@pytest.fixture
def seeded_db(db_session):
    site = Site(code="SITE001", name="Test Site", country="USA")
    db_session.add(site)
    db_session.flush()
    study = Study(
        code="STUDY01",
        name="Test Study",
        start_date=date(2024, 1, 1),
        end_date=date(2025, 12, 31),
        allowed_modalities="MR,CT",
        visit_window_days=14,
    )
    db_session.add(study)
    db_session.flush()
    subj = Subject(
        study_id=study.id,
        site_id=site.id,
        subject_code="SUB001",
        enrolled_at=date(2024, 1, 1),
    )
    db_session.add(subj)
    db_session.flush()
    visit = Visit(
        subject_id=subj.id,
        visit_name="baseline",
        expected_date=date(2024, 1, 1),
        required=True,
    )
    db_session.add(visit)
    db_session.commit()
    return db_session


@pytest.fixture
def client(seeded_db, monkeypatch):
    monkeypatch.setattr("app.db.init_db", lambda: None)

    def override_get_db():
        try:
            yield seeded_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()