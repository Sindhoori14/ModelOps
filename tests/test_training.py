"""End-to-end real Scikit-learn classification and regression training tests."""

import io

from fastapi.testclient import TestClient

CLF_CSV = (
    "f1,f2,cat,target\n"
    "1.0,2.0,a,0\n1.2,2.1,a,0\n0.9,1.8,a,0\n1.1,2.2,a,0\n1.3,1.9,a,0\n"
    "5.0,6.0,b,1\n5.2,6.1,b,1\n4.9,5.8,b,1\n5.1,6.2,b,1\n5.3,5.9,b,1\n"
    "1.4,2.0,a,0\n5.4,6.0,b,1\n"
).encode("utf-8")

REG_CSV = (
    "x1,x2,y\n"
    "1,2,5\n2,3,8\n3,4,11\n4,5,14\n5,6,17\n"
    "6,7,20\n7,8,23\n8,9,26\n9,10,29\n10,11,32\n"
).encode("utf-8")


def _auth(client: TestClient, email: str) -> dict[str, str]:
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "ML Eng", "password": "StrongPass123!", "organization_name": "ML Org"},
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_real_classification_and_regression_training(client: TestClient) -> None:
    headers = _auth(client, "trainer@modelops.dev")

    clf_ds = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        data={"name": "Binary Clf"},
        files={"file": ("clf.csv", io.BytesIO(CLF_CSV), "text/csv")},
    ).json()

    # Invalid algorithm/task combo rejected
    bad = client.post(
        "/api/v1/experiments/train",
        headers=headers,
        json={
            "name": "Bad Combo",
            "dataset_id": clf_ds["id"],
            "task_type": "classification",
            "algorithm": "linear_regression",
            "target_column": "target",
            "feature_columns": ["f1", "f2"],
        },
    )
    assert bad.status_code == 400

    # Real classification run
    exp_c = client.post(
        "/api/v1/experiments/train",
        headers=headers,
        json={
            "name": "RF Classifier",
            "dataset_id": clf_ds["id"],
            "task_type": "classification",
            "algorithm": "random_forest",
            "target_column": "target",
            "feature_columns": ["f1", "f2", "cat"],
            "hyperparameters": {"n_estimators": 20},
            "cv_folds": 3,
        },
    )
    assert exp_c.status_code == 201, exp_c.text
    c = exp_c.json()
    assert c["status"] == "completed"
    assert c["metrics"]["accuracy"] >= 0.8
    assert "confusion_matrix" in c["evaluation"]
    assert len(c["artifacts"]) == 1

    # Real regression run
    reg_ds = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        data={"name": "Linear Reg"},
        files={"file": ("reg.csv", io.BytesIO(REG_CSV), "text/csv")},
    ).json()
    exp_r = client.post(
        "/api/v1/experiments/train",
        headers=headers,
        json={
            "name": "Linear Baseline",
            "dataset_id": reg_ds["id"],
            "task_type": "regression",
            "algorithm": "linear_regression",
            "target_column": "y",
            "feature_columns": ["x1", "x2"],
        },
    )
    assert exp_r.status_code == 201, exp_r.text
    r = exp_r.json()
    assert r["metrics"]["r2"] > 0.99
    assert "actual_vs_predicted" in r["evaluation"]

    # Compare endpoint
    cmp = client.get(f"/api/v1/experiments/compare?ids={c['id']},{r['id']}", headers=headers)
    assert cmp.status_code == 200
    assert len(cmp.json()["experiments"]) == 2
