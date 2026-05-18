from app.audit import log_event
from app.models import AuditEvent
from app.qc.rules import run_all_rules


def test_log_event_creates_row(db_session):
    log_event(db_session, "test.event", "hello world", actor="tester", payload={"k": 1})
    rows = db_session.query(AuditEvent).all()
    assert len(rows) == 1
    assert rows[0].event_type == "test.event"
    assert rows[0].actor == "tester"
    assert '"k": 1' in (rows[0].payload or "")


def test_qc_run_emits_audit_event(db_session, seeded_db):
    run_all_rules(seeded_db, clear_existing=True)
    events = seeded_db.query(AuditEvent).filter_by(event_type="qc.run").all()
    assert len(events) >= 1
    assert "QC rules executed" in events[0].message


def test_audit_events_endpoint(client, seeded_db):
    run_all_rules(seeded_db, clear_existing=True)
    resp = client.get("/audit-events")
    assert resp.status_code == 200
    data = resp.json()
    assert any(e["event_type"] == "qc.run" for e in data)
