"""Authentication, token rotation, password reset, org isolation, and RBAC tests."""

from fastapi.testclient import TestClient


def _register(client: TestClient, email: str, password: str = "StrongPass123!", org: str = "Org A") -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Alice Engineer", "password": password, "organization_name": org},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_register_login_and_me(client: TestClient) -> None:
    data = _register(client, "alice@modelops.dev")
    token = data["access_token"]

    # Duplicate email rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@modelops.dev", "full_name": "Alice Two", "password": "StrongPass123!"},
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad = client.post("/api/v1/auth/login", json={"email": "alice@modelops.dev", "password": "wrong"})
    assert bad.status_code == 401

    # Valid login works
    ok = client.post("/api/v1/auth/login", json={"email": "alice@modelops.dev", "password": "StrongPass123!"})
    assert ok.status_code == 200
    assert ok.json()["access_token"]

    # Protected /users/me
    me = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "alice@modelops.dev"

    # Update profile
    upd = client.patch(
        "/api/v1/users/me",
        json={"full_name": "Alice Updated"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Alice Updated"


def test_refresh_rotation_and_logout(client: TestClient) -> None:
    data = _register(client, "bob@modelops.dev")
    old_refresh = data["refresh_token"]

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert refreshed.status_code == 200
    new_refresh = refreshed.json()["refresh_token"]
    assert new_refresh != old_refresh

    # Reusing rotated token fails
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert reuse.status_code == 401

    # Logout revokes current token
    out = client.post("/api/v1/auth/logout", json={"refresh_token": new_refresh})
    assert out.status_code == 200


def test_password_reset_flow(client: TestClient) -> None:
    _register(client, "carol@modelops.dev")
    req = client.post("/api/v1/auth/password-reset/request", json={"email": "carol@modelops.dev"})
    assert req.status_code == 200
    dev_token = req.json()["dev_reset_token"]

    confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": dev_token, "new_password": "NewStrongPassword9!"},
    )
    assert confirm.status_code == 200

    # Old password fails, new password succeeds
    old_login = client.post("/api/v1/auth/login", json={"email": "carol@modelops.dev", "password": "StrongPass123!"})
    assert old_login.status_code == 401
    new_login = client.post("/api/v1/auth/login", json={"email": "carol@modelops.dev", "password": "NewStrongPassword9!"})
    assert new_login.status_code == 200


def test_org_isolation_and_workspaces(client: TestClient) -> None:
    a = _register(client, "a@org.dev", org="Alpha Org")
    b = _register(client, "b@org.dev", org="Beta Org")

    # User B cannot list members of Org A
    resp = client.get(
        f"/api/v1/organizations/{a['organization_id']}/members",
        headers={"Authorization": f"Bearer {b['access_token']}"},
    )
    assert resp.status_code == 403

    # User A can create and list workspaces
    ws = client.post(
        "/api/v1/workspaces",
        json={"name": "NLP Lab", "description": "NLP experiments"},
        headers={"Authorization": f"Bearer {a['access_token']}"},
    )
    assert ws.status_code == 201
    ws_list_b = client.get("/api/v1/workspaces", headers={"Authorization": f"Bearer {b['access_token']}"})
    assert all(w["name"] != "NLP Lab" for w in ws_list_b.json())
