from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from psycopg_pool import ConnectionPool

from cartera_api.config import Settings
from cartera_api.database import open_pool


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app_settings = settings or Settings.from_env()
        pool: ConnectionPool = open_pool(app_settings.database_url)
        app.state.pool = pool
        try:
            yield
        finally:
            pool.close()

    return FastAPI(lifespan=lifespan)


app = create_app()
