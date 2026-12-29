"""End-to-end tests: train -> register -> version -> stage -> deploy -> real prediction."""

import io

from fastapi.testclient import TestClient

CSV = (
    "x1,x2,label\n"
    "1,1,0\n1.2,0.8,0\n0.9,1.1,0\n1.1,0.9,0\n1.3,1.2,0\n"
    "5,5,1\n5.2,4.8,1\n4.9,5.1,1\n5.1,4.9,1\n5.3,5.2,1\n"
).encode("utf-8")


def test_registry_deployment_and_prediction_flow(client: TestClient) -> None:
    auth = client.post(
        "/api/v1/auth/register",
        json={"email": "reg@modelops.dev", "full_name": "Reg User", "password": "StrongPass123!", "organization_name": "Reg Org"},
    )
    headers = {"Authorization": f"Bearer {auth.json()['access_token']}"}
    ds = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        data={"name": "Reg DS"},
        files={"file": ("reg.csv", io.BytesIO(CSV), "text/csv")},
    ).json()

    exp = client.post(
        "/api/v1/experiments/train",
        headers=headers,
        json={
            "name": "LogReg Prod",
            "dataset_id": ds["id"],
            "task_type": "classification",
            "algorithm": "logistic_regression",
            "target_column": "label",
            "feature_columns": ["x1", "x2"],
        },
    ).json()

    model = client.post(
        "/api/v1/models",
        headers=headers,
        json={"name": "ChurnClassifier", "task_type": "classification"},
    )
    assert model.status_code == 201
    mid = model.json()["id"]

    v1 = client.post(f"/api/v1/models/{mid}/versions", headers=headers, json={"experiment_id": exp["id"]})
    assert v1.status_code == 201
    vid = v1.json()["id"]

    # Promote to production
    st = client.post(f"/api/v1/models/{mid}/versions/{vid}/stage", headers=headers, json={"stage": "production"})
    assert st.status_code == 200
    assert st.json()["stage"] == "production"

    # Deploy
    dep = client.post(
        "/api/v1/deployments",
        headers=headers,
        json={"name": "Churn API", "registered_model_id": mid, "model_version_id": vid},
    )
    assert dep.status_code == 201
    did = dep.json()["id"]

    # Missing feature rejected with 422
    bad_pred = client.post(f"/api/v1/deployments/{did}/predict", headers=headers, json={"features": {"x1": 5.0}})
    assert bad_pred.status_code == 422

    # Real prediction
    pred = client.post(f"/api/v1/deployments/{did}/predict", headers=headers, json={"features": {"x1": 5.1, "x2": 5.0}})
    assert pred.status_code == 200, pred.text
    assert pred.json()["prediction"] == 1
    assert "probabilities" in pred.json()
