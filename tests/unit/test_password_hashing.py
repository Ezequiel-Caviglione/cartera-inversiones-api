from cartera_api.auth.security import hash_password, verify_password


def test_hash_is_argon2id_and_does_not_store_plaintext():
    password = "Fake-Portfolio-Password-123!"
    password_hash = hash_password(password)

    assert password_hash != password
    assert "$argon2id$" in password_hash
    assert verify_password(password, password_hash)
    assert not verify_password("Different-Password-123!", password_hash)
