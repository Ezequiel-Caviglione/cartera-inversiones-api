from fastapi.testclient import TestClient

from cartera_api.main import create_app


def test_lifespan_opens_postgres_pool(test_settings):
    app = create_app(test_settings)
    with TestClient(app):
        with app.state.pool.connection() as conn:
            assert conn.execute("SELECT 1").fetchone() == (1,)
