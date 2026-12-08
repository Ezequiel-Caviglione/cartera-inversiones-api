from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from psycopg_pool import ConnectionPool

from cartera_api.auth.rate_limit import LoginRateLimiter
from cartera_api.auth.routes import profile_router, router as auth_router
from cartera_api.config import Settings
from cartera_api.database import open_pool
from cartera_api.errors import ApiError, api_error_handler, validation_error_handler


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

    app = FastAPI(lifespan=lifespan)
    app.state.login_rate_limiter = LoginRateLimiter()
    app.include_router(auth_router)
    app.include_router(profile_router)
    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    return app


app = create_app()
