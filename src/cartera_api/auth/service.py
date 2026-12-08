import psycopg
from psycopg_pool import ConnectionPool

from cartera_api.auth.repository import UserRecord, create_user_with_portfolio
from cartera_api.auth.security import hash_password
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
