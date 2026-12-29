"""Dataset upload, validation, versioning, search, preview, stats, and tenant isolation tests."""

import io

from fastapi.testclient import TestClient

SAMPLE_CSV = (
    "age,income,city,churn\n"
    "25,42000,NYC,0\n"
    "35,,LA,1\n"
    "45,88000,NYC,0\n"
    "25,42000,NYC,0\n"
    "31,51000,SF,1\n"
).encode("utf-8")


def _auth_header(client: TestClient, email: str, org: str = "Data Org") -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Data User", "password": "StrongPass123!", "organization_name": org},
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_dataset_lifecycle(client: TestClient) -> None:
    headers = _auth_header(client, "ds1@modelops.dev")

    # Reject non-CSV
    bad = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        data={"name": "Bad"},
        files={"file": ("malware.py", b"print('hi')", "text/plain")},
    )
    assert bad.status_code == 400

    # Valid CSV upload
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        data={"name": "Churn Demo", "description": "Customer churn dataset"},
        files={"file": ("churn.csv", io.BytesIO(SAMPLE_CSV), "text/csv")},
    )
    assert up.status_code == 201, up.text
    ds = up.json()
    ds_id = ds["id"]
    assert ds["latest_version"]["row_count"] == 5
    assert ds["latest_version"]["duplicate_count"] == 1
    assert ds["latest_version"]["missing_cell_count"] == 1

    # Preview
    prev = client.get(f"/api/v1/datasets/{ds_id}/preview?limit=3", headers=headers)
    assert prev.status_code == 200
    assert len(prev.json()["rows"]) == 3

    # Statistics & missing values
    stats = client.get(f"/api/v1/datasets/{ds_id}/statistics", headers=headers)
    assert stats.status_code == 200
    assert "age" in stats.json()["summary"]["numeric_columns"]

    missing = client.get(f"/api/v1/datasets/{ds_id}/missing-values", headers=headers)
    assert missing.status_code == 200
    assert missing.json()["total_missing_cells"] == 1

    # Upload version 2
    v2 = client.post(
        f"/api/v1/datasets/{ds_id}/versions",
        headers=headers,
        files={"file": ("churn_v2.csv", io.BytesIO(SAMPLE_CSV), "text/csv")},
    )
    assert v2.status_code == 201
    assert v2.json()["version_number"] == 2

    # Search
    found = client.get("/api/v1/datasets?q=Churn", headers=headers)
    assert found.status_code == 200
    assert len(found.json()) == 1

    # Tenant isolation
    other = _auth_header(client, "ds2@modelops.dev", org="Other Org")
    denied = client.get(f"/api/v1/datasets/{ds_id}", headers=other)
    assert denied.status_code == 404
