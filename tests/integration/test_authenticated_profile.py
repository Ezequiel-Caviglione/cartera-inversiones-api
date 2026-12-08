import hashlib
from datetime import datetime, timedelta, timezone


def test_logout_revokes_only_presented_session(client, clean_auth_tables):
    missing_token = client.get("/api/v1/me")
    assert missing_token.status_code == 401

    client.post(
        "/api/v1/auth/register",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    )
    token = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    ).json()["access_token"]
    second_token = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    second_headers = {"Authorization": f"Bearer {second_token}"}

    profile = client.get("/api/v1/me", headers=headers)
    logout = client.post("/api/v1/auth/logout", headers=headers)
    after_logout = client.get("/api/v1/me", headers=headers)
    other_session_profile = client.get("/api/v1/me", headers=second_headers)

    assert profile.status_code == 200
    assert set(profile.json()) == {"id", "email", "role"}
    assert logout.status_code == 204
    assert after_logout.status_code == 401
    assert other_session_profile.status_code == 200


def test_expired_session_cannot_access_profile(client, clean_auth_tables):
    client.post(
        "/api/v1/auth/register",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    )
    token = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    ).json()["access_token"]
    token_digest = hashlib.sha256(token.encode("utf-8")).digest()
    with client.app.state.pool.connection() as conn:
        conn.execute(
            "UPDATE sessions SET expires_at = %s WHERE token_digest = %s",
            (datetime.now(timezone.utc) - timedelta(seconds=1), token_digest),
        )

    response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
