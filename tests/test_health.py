"""
Тесты для /health эндпоинта.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app


@pytest.fixture
def raw_client() -> AsyncClient:
    """Клиент без подмены зависимостей — для health check."""
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")


class TestHealth:
    async def test_health_check(self, raw_client: AsyncClient):
        response = await raw_client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
