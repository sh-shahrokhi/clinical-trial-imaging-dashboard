from app.qc.rules import run_all_rules


def test_qc_flags_endpoint_returns_seeded_flags(client, seeded_db):
    run_all_rules(seeded_db, clear_existing=True)
    resp = client.get("/qc-flags")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert "rule_code" in data[0]


def test_healthz(client):
    assert client.get("/healthz").json() == {"status": "ok"}
