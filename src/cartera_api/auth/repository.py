from dataclasses import dataclass
from uuid import UUID

from psycopg_pool import ConnectionPool


@dataclass(frozen=True)
class UserRecord:
    id: UUID
    email: str
    role: str
    password_hash: str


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
