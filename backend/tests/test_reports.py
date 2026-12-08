from test_transactions import context

HEADER = "occurred_on,kind,category,amount,description\n"

def test_import_export_and_isolation(context):
    client, identity = context
    csv = HEADER + "2026-12-01,expense,Food,125.50,Lunch\n"
    response = client.post("/api/reports/transactions/import", json={"csv_text": csv})
    assert response.status_code == 200, response.text
    assert response.json()["imported"] == 1
    response = client.get("/api/reports/transactions/export")
    assert response.status_code == 200
    assert "125.50" in response.text
    summary = client.get("/api/reports/summary/export?start_date=2026-12-01&end_date=2026-12-31")
    assert summary.status_code == 200
    assert "125.50" in summary.text
    identity["id"] = 2
    assert "125.50" not in client.get("/api/reports/transactions/export").text

def test_atomic_import(context):
    client, _ = context
    csv = HEADER + "2026-12-01,expense,Food,10.00,Valid\n2026-12-02,expense,Missing,20.00,Invalid\n"
    assert client.post("/api/reports/transactions/import", json={"csv_text": csv}).status_code == 422
    assert client.get("/api/transactions").json() == []

def test_formula_escape(context):
    client, _ = context
    csv = HEADER + "2026-12-01,expense,Food,10.00,=1+1\n"
    assert client.post("/api/reports/transactions/import", json={"csv_text": csv}).status_code == 200
    assert "'=1+1" in client.get("/api/reports/transactions/export").text
