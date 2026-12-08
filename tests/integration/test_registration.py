def test_register_creates_user_and_portfolio(client, clean_auth_tables):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "Ana@Example.com", "password": "Fake-Portfolio-Password-123!"},
    )

    assert response.status_code == 201
    assert response.json()["role"] == "USER"
    assert response.json()["email"] == "ana@example.com"
    with client.app.state.pool.connection() as conn:
        row = conn.execute(
            """
            SELECT u.role, u.password_hash, p.user_id = u.id
            FROM users AS u
            JOIN portfolios AS p ON p.user_id = u.id
            WHERE u.email = %s
            """,
            ("ana@example.com",),
        ).fetchone()
    assert row is not None
    assert row[0] == "USER"
    assert row[1] != "Fake-Portfolio-Password-123!"
    assert "$argon2id$" in row[1]
    assert row[2] is True


def test_register_conflicting_email_returns_409_without_duplicate_portfolio(
    client,
    clean_auth_tables,
):
    payload = {"password": "Fake-Portfolio-Password-123!"}
    first = client.post(
        "/api/v1/auth/register",
        json={**payload, "email": "ana@example.com"},
    )
    assert first.status_code == 201

    duplicate = client.post(
        "/api/v1/auth/register",
        json={**payload, "email": " ANA@EXAMPLE.COM "},
    )

    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "email_already_registered"
    with client.app.state.pool.connection() as conn:
        assert conn.execute("SELECT count(*) FROM users").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM portfolios").fetchone()[0] == 1


def test_register_rejects_short_password_without_echoing_it(client, clean_auth_tables):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "ana@example.com", "password": "secret1"},
    )

    assert response.status_code == 422
    assert "secret1" not in response.text


def test_register_rejects_invalid_email(client, clean_auth_tables):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "Fake-Portfolio-Password-123!"},
    )

    assert response.status_code == 422


def test_register_rejects_password_longer_than_128_characters(client, clean_auth_tables):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "ana@example.com", "password": "a" * 129},
    )

    assert response.status_code == 422


def test_register_does_not_accept_admin_role_from_request(client, clean_auth_tables):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "ana@example.com",
            "password": "Fake-Portfolio-Password-123!",
            "role": "ADMIN",
        },
    )

    assert response.status_code == 422
    with client.app.state.pool.connection() as conn:
        assert conn.execute("SELECT count(*) FROM users").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM portfolios").fetchone()[0] == 0
