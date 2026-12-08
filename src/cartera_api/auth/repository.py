from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from psycopg_pool import ConnectionPool


@dataclass(frozen=True)
class UserRecord:
    id: UUID
    email: str
    role: str
    password_hash: str


@dataclass(frozen=True)
class AuthenticatedUser:
    id: UUID
    email: str
    role: str
    session_id: UUID
    token_digest: bytes


def create_user_with_portfolio(
    pool: ConnectionPool,
    email: str,
    password_hash: str,
) -> UserRecord:
    with pool.connection() as conn:
        row = conn.execute(
            """
            INSERT INTO users (email, password_hash)
            VALUES (%s, %s)
            RETURNING id, email, role, password_hash
            """,
            (email, password_hash),
        ).fetchone()
        conn.execute(
            "INSERT INTO portfolios (user_id) VALUES (%s)",
            (row[0],),
        )

    return UserRecord(id=row[0], email=row[1], role=row[2], password_hash=row[3])


def get_user_by_email(pool: ConnectionPool, email: str) -> UserRecord | None:
    with pool.connection() as conn:
        row = conn.execute(
            """
            SELECT id, email, role, password_hash
            FROM users
            WHERE email = %s
            """,
            (email,),
        ).fetchone()
    if row is None:
        return None
    return UserRecord(id=row[0], email=row[1], role=row[2], password_hash=row[3])


def create_session(
    pool: ConnectionPool,
    user_id: UUID,
    token_digest: bytes,
    expires_at: datetime,
) -> None:
    with pool.connection() as conn:
        conn.execute(
            """
            INSERT INTO sessions (user_id, token_digest, expires_at)
            VALUES (%s, %s, %s)
            """,
            (user_id, token_digest, expires_at),
        )


def get_active_session_user(
    pool: ConnectionPool,
    token_digest: bytes,
    now: datetime,
) -> AuthenticatedUser | None:
    with pool.connection() as conn:
        row = conn.execute(
            """
            SELECT users.id, users.email, users.role, sessions.id, sessions.token_digest
            FROM sessions
            JOIN users ON users.id = sessions.user_id
            WHERE sessions.token_digest = %s
              AND sessions.revoked_at IS NULL
              AND sessions.expires_at > %s
            """,
            (token_digest, now),
        ).fetchone()
    if row is None:
        return None
    return AuthenticatedUser(
        id=row[0],
        email=row[1],
        role=row[2],
        session_id=row[3],
        token_digest=row[4],
    )


def revoke_session(
    pool: ConnectionPool,
    token_digest: bytes,
    now: datetime,
) -> None:
    with pool.connection() as conn:
        conn.execute(
            """
            UPDATE sessions
            SET revoked_at = %s
            WHERE token_digest = %s AND revoked_at IS NULL
            """,
            (now, token_digest),
        )
