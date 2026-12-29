"""Experiment tracking, evaluation metrics, confusion matrix, and feature importance tests."""

import io

from fastapi.testclient import TestClient

SAMPLE = (
    "a,b,target\n"
    "1,10,0\n2,11,0\n1.5,9.5,0\n2.2,10.5,0\n1.8,9.8,0\n"
    "8,20,1\n9,21,1\n8.5,19.5,1\n9.2,20.5,1\n8.8,19.8,1\n"
).encode("utf-8")


def test_experiment_tracking_and_evaluation(client: TestClient) -> None:
    auth = client.post(
        "/api/v1/auth/register",
        json={"email": "eval@modelops.dev", "full_name": "Eval User", "password": "StrongPass123!", "organization_name": "Eval Org"},
    )
    headers = {"Authorization": f"Bearer {auth.json()['access_token']}"}
    ds = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        data={"name": "Eval DS"},
        files={"file": ("eval.csv", io.BytesIO(SAMPLE), "text/csv")},
    ).json()

    exp = client.post(
        "/api/v1/experiments/train",
        headers=headers,
        json={
            "name": "DT Eval",
            "dataset_id": ds["id"],
            "task_type": "classification",
            "algorithm": "decision_tree",
            "target_column": "target",
            "feature_columns": ["a", "b"],
        },
    ).json()

    fetched = client.get(f"/api/v1/experiments/{exp['id']}", headers=headers)
    assert fetched.status_code == 200
    body = fetched.json()
    assert "accuracy" in body["metrics"]
    assert "f1_score" in body["metrics"]
    assert "confusion_matrix" in body["evaluation"]
    assert "feature_importance" in body["evaluation"]

    # Archive works
    arch = client.post(f"/api/v1/experiments/{exp['id']}/archive", headers=headers)
    assert arch.status_code == 200
    assert arch.json()["is_archived"] is True
