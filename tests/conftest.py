import os
from urllib.parse import urlsplit

import pytest

from cartera_api.config import Settings


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    database_url = os.environ.get("TEST_DATABASE_URL", "")
    parsed = urlsplit(database_url)
    if parsed.hostname not in {"localhost", "127.0.0.1", "::1"} or parsed.path.removeprefix("/") != "cartera_test":
        pytest.exit("Set TEST_DATABASE_URL to local PostgreSQL database cartera_test")
    return Settings(database_url=database_url)
