import hashlib
from datetime import datetime, timedelta, timezone


def test_login_returns_bearer_but_stores_only_digest(client, clean_auth_tables):
    client.post(
        "/api/v1/auth/register",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    )

    assert response.status_code == 200
    token = response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"
    with client.app.state.pool.connection() as conn:
        row = conn.execute(
            "SELECT token_digest, expires_at FROM sessions"
        ).fetchone()
    assert row[0] == hashlib.sha256(token.encode("utf-8")).digest()
    assert token.encode() not in row[0]
    now = datetime.now(timezone.utc)
    assert now + timedelta(minutes=29) < row[1] < now + timedelta(minutes=31)


def test_invalid_credentials_have_identical_error(client, clean_auth_tables):
    client.post(
        "/api/v1/auth/register",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    )
    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "Fake-Portfolio-Password-123!"},
    )
    wrong_password = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "Wrong-Fake-Password-123!"},
    )

    assert unknown.status_code == wrong_password.status_code == 401
    assert unknown.json()["error"] == wrong_password.json()["error"]


def test_login_rate_limit_returns_retry_after(client, clean_auth_tables):
    for _ in range(5):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "Fake-Portfolio-Password-123!"},
        )
        assert response.status_code == 401

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "Fake-Portfolio-Password-123!"},
    )
    assert blocked.status_code == 429
    assert 0 < int(blocked.headers["Retry-After"]) <= 900
