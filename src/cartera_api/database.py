from fastapi import Request
from psycopg_pool import ConnectionPool


def get_pool(request: Request) -> ConnectionPool:
    return request.app.state.pool


def open_pool(database_url: str) -> ConnectionPool:
    pool = ConnectionPool(
        conninfo=database_url,
        min_size=1,
        max_size=5,
        open=False,
    )
    try:
        pool.open(wait=True, timeout=5)
    except Exception:
        pool.close()
        raise
    return pool
