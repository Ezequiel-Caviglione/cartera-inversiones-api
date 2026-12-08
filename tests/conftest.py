import os
from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient

from cartera_api.config import Settings
from cartera_api.main import create_app


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    database_url = os.environ.get("TEST_DATABASE_URL", "")
    parsed = urlsplit(database_url)
    if parsed.hostname not in {"localhost", "127.0.0.1", "::1"} or parsed.path.removeprefix("/") != "cartera_test":
        pytest.exit("Set TEST_DATABASE_URL to local PostgreSQL database cartera_test")
    return Settings(database_url=database_url)


@pytest.fixture
def client(test_settings):
    app = create_app(test_settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def clean_auth_tables(client):
    with client.app.state.pool.connection() as conn:
        conn.execute("TRUNCATE sessions, portfolios, users CASCADE")
