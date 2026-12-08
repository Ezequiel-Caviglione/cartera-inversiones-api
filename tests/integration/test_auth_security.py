def test_auth_responses_and_logs_do_not_expose_password_or_token(
    client,
    clean_auth_tables,
    caplog,
):
    password = "Fake-Portfolio-Password-123!"
    client.post(
        "/api/v1/auth/register",
        json={"email": "ana@example.com", "password": password},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": password},
    )
    token = login.json()["access_token"]
    profile = client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert password not in login.text
    assert password not in profile.text
    assert token not in profile.text
    assert password not in caplog.text
    assert token not in caplog.text
