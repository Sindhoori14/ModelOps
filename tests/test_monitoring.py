"""Monitoring, latency, PSI/KS data drift, alerts, analytics, and CSV export tests."""

import io

from fastapi.testclient import TestClient

CSV = (
    "x1,x2,label\n"
    "1,1,0\n1.2,0.8,0\n0.9,1.1,0\n1.1,0.9,0\n1.3,1.2,0\n"
    "5,5,1\n5.2,4.8,1\n4.9,5.1,1\n5.1,4.9,1\n5.3,5.2,1\n"
).encode("utf-8")


def test_monitoring_drift_alerts_and_export(client: TestClient) -> None:
    auth = client.post(
        "/api/v1/auth/register",
        json={"email": "mon@modelops.dev", "full_name": "Mon User", "password": "StrongPass123!", "organization_name": "Mon Org"},
    )
    headers = {"Authorization": f"Bearer {auth.json()['access_token']}"}
    ds = client.post("/api/v1/datasets/upload", headers=headers, data={"name": "Mon DS"}, files={"file": ("mon.csv", io.BytesIO(CSV), "text/csv")}).json()
    exp = client.post(
        "/api/v1/experiments/train",
        headers=headers,
        json={"name": "Mon Exp", "dataset_id": ds["id"], "task_type": "classification", "algorithm": "logistic_regression", "target_column": "label", "feature_columns": ["x1", "x2"]},
    ).json()
    m = client.post("/api/v1/models", headers=headers, json={"name": "MonModel", "task_type": "classification"}).json()
    v = client.post(f"/api/v1/models/{m['id']}/versions", headers=headers, json={"experiment_id": exp["id"]}).json()
    dep = client.post("/api/v1/deployments", headers=headers, json={"name": "Mon API", "registered_model_id": m["id"], "model_version_id": v["id"]}).json()

    # Send strongly shifted inputs to trigger data drift alert
    for val in [100.0, 120.0, 150.0, 200.0, 250.0]:
        p = client.post(f"/api/v1/deployments/{dep['id']}/predict", headers=headers, json={"features": {"x1": val, "x2": val}})
        assert p.status_code == 200

    metrics = client.get(f"/api/v1/monitoring/deployments/{dep['id']}/metrics", headers=headers)
    assert metrics.status_code == 200
    assert metrics.json()["prediction_count"] == 5

    drift = client.post(f"/api/v1/monitoring/deployments/{dep['id']}/drift-check?psi_threshold=0.1", headers=headers)
    assert drift.status_code == 200
    assert len(drift.json()["alerts_created"]) >= 1

    alerts = client.get("/api/v1/monitoring/alerts", headers=headers).json()
    assert len(alerts) >= 1
    res = client.post(f"/api/v1/monitoring/alerts/{alerts[0]['id']}/resolve", headers=headers)
    assert res.status_code == 200
    assert res.json()["is_resolved"] is True

    analytics = client.get("/api/v1/monitoring/dashboard/analytics", headers=headers)
    assert analytics.status_code == 200
    assert analytics.json()["counts"]["total_predictions"] == 5

    export = client.get("/api/v1/monitoring/reports/experiments.csv", headers=headers)
    assert export.status_code == 200
    assert "Mon Exp" in export.text
