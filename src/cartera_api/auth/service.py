from datetime import datetime, timedelta, timezone

import psycopg
from psycopg_pool import ConnectionPool

from cartera_api.auth.rate_limit import LoginRateLimiter
from cartera_api.auth.repository import (
    UserRecord,
    create_session,
    create_user_with_portfolio,
    get_user_by_email,
)
from cartera_api.auth.schemas import TokenResponse
from cartera_api.auth.security import (
    dummy_password_hash,
    hash_password,
    make_bearer_token,
    verify_password,
)
from cartera_api.errors import ApiError


def register_user(pool: ConnectionPool, email: str, password: str) -> UserRecord:
    try:
        return create_user_with_portfolio(
            pool,
            email=email.strip().lower(),
            password_hash=hash_password(password),
        )
    except psycopg.errors.UniqueViolation as exc:
        if exc.diag.constraint_name != "users_email_key":
            raise
        raise ApiError(
            status_code=409,
            code="email_already_registered",
            message="No se pudo completar el registro.",
        ) from exc


def login_user(
    pool: ConnectionPool,
    rate_limiter: LoginRateLimiter,
    email: str,
    password: str,
    client_ip: str,
) -> TokenResponse:
    retry_after = rate_limiter.begin_attempt(client_ip)
    if retry_after is not None:
        raise ApiError(
            status_code=429,
            code="rate_limited",
            message="Demasiados intentos.",
            headers={"Retry-After": str(retry_after)},
        )

    user = get_user_by_email(pool, email.strip().lower())
    stored_hash = user.password_hash if user else dummy_password_hash
    password_is_valid = verify_password(password, stored_hash)
    if user is None or not password_is_valid:
        raise ApiError(
            status_code=401,
            code="invalid_credentials",
            message="Credenciales inválidas.",
        )

    rate_limiter.reset(client_ip)
    token, token_digest = make_bearer_token()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
    create_session(pool, user_id=user.id, token_digest=token_digest, expires_at=expires_at)
    return TokenResponse(access_token=token, expires_at=expires_at)
