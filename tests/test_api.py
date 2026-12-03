def test_health_endpoint(test_client):
    res = test_client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["kb_chunks"] == 40


def test_explain_endpoint_returns_strict_json(test_client):
    res = test_client.post(
        "/explain",
        json={"denial_code": "CARC 197", "reason_text": "Missing prior authorization"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["category"] == "Missing Authorization"
    assert "root_cause" in body
    assert "recommended_action" in body
    assert body["sources"] == ["01_missing_prior_authorization.md"]


def test_explain_endpoint_rejects_empty_input(test_client):
    res = test_client.post("/explain", json={"denial_code": "", "reason_text": "test"})
    assert res.status_code == 422


def test_denial_rates_endpoint(test_client):
    res = test_client.get("/analytics/denial-rates?payer=Aetna")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert all(row["payer"] == "Aetna" for row in data)


def test_anomalies_endpoint(test_client):
    res = test_client.get("/anomalies")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["payer"] == "Cigna"


def test_frontend_index_served(test_client):
    res = test_client.get("/")
    assert res.status_code == 200
    assert "RCM Denial Insight Assistant" in res.text
