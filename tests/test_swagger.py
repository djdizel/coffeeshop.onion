"""
Тесты для Swagger/OpenAPI схемы.

Проверяет доступность и корректность OpenAPI-документации,
генерируемой FastAPI автоматически.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app


@pytest.fixture
def raw_client() -> AsyncClient:
    """Клиент без подмены зависимостей — для OpenAPI эндпоинтов."""
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")


class TestOpenAPI:
    async def test_openapi_schema_available(self, raw_client: AsyncClient):
        """GET /openapi.json возвращает валидную OpenAPI-схему."""
        response = await raw_client.get("/openapi.json")

        assert response.status_code == 200
        schema = response.json()
        assert schema["openapi"].startswith("3.")
        assert schema["info"]["title"] == "Кафе-кондитерская API"
        assert schema["info"]["version"] == "1.0.0"

    async def test_openapi_has_all_paths(self, raw_client: AsyncClient):
        """Схема содержит все ожидаемые эндпоинты."""
        response = await raw_client.get("/openapi.json")
        schema = response.json()
        paths = schema["paths"]

        # Health
        assert "/health" in paths

        # Auth
        assert "/api/v1/auth/register" in paths
        assert "/api/v1/auth/login" in paths
        assert "/api/v1/auth/me" in paths

        # Menu
        assert "/api/v1/menu" in paths
        assert "/api/v1/menu/{item_id}" in paths

        # Orders
        assert "/api/v1/orders" in paths
        assert "/api/v1/orders/{order_id}" in paths
        assert "/api/v1/orders/{order_id}/status" in paths

    async def test_openapi_auth_endpoints_methods(self, raw_client: AsyncClient):
        """Auth эндпоинты имеют правильные HTTP-методы."""
        response = await raw_client.get("/openapi.json")
        paths = response.json()["paths"]

        assert "post" in paths["/api/v1/auth/register"]
        assert "post" in paths["/api/v1/auth/login"]
        assert "get" in paths["/api/v1/auth/me"]

    async def test_openapi_menu_endpoints_methods(self, raw_client: AsyncClient):
        """Menu эндпоинты имеют правильные HTTP-методы."""
        response = await raw_client.get("/openapi.json")
        paths = response.json()["paths"]

        # /api/v1/menu — GET (list) + POST (create)
        assert "get" in paths["/api/v1/menu"]
        assert "post" in paths["/api/v1/menu"]

        # /api/v1/menu/{item_id} — GET + PATCH + DELETE
        assert "get" in paths["/api/v1/menu/{item_id}"]
        assert "patch" in paths["/api/v1/menu/{item_id}"]
        assert "delete" in paths["/api/v1/menu/{item_id}"]

    async def test_openapi_order_endpoints_methods(self, raw_client: AsyncClient):
        """Order эндпоинты имеют правильные HTTP-методы."""
        response = await raw_client.get("/openapi.json")
        paths = response.json()["paths"]

        # /api/v1/orders — POST (create) + GET (list)
        assert "post" in paths["/api/v1/orders"]
        assert "get" in paths["/api/v1/orders"]

        # /api/v1/orders/{order_id} — GET
        assert "get" in paths["/api/v1/orders/{order_id}"]

        # /api/v1/orders/{order_id}/status — PATCH
        assert "patch" in paths["/api/v1/orders/{order_id}/status"]

    async def test_swagger_ui_available(self, raw_client: AsyncClient):
        """Swagger UI доступен по /docs."""
        response = await raw_client.get("/docs")

        assert response.status_code == 200
        assert "swagger-ui" in response.text.lower() or "SwaggerUIBundle" in response.text

    async def test_redoc_available(self, raw_client: AsyncClient):
        """ReDoc доступен по /redoc."""
        response = await raw_client.get("/redoc")

        assert response.status_code == 200
        assert "redoc" in response.text.lower()

    async def test_openapi_schemas_defined(self, raw_client: AsyncClient):
        """Схема содержит определения моделей (components/schemas)."""
        response = await raw_client.get("/openapi.json")
        schema = response.json()

        schemas = schema.get("components", {}).get("schemas", {})
        # Проверяем наличие ключевых DTO-моделей
        expected_schemas = [
            "RegisterRequest",
            "LoginRequest",
            "TokenResponse",
            "UserResponse",
            "MenuItemResponse",
            "MenuItemCreateRequest",
            "OrderCreateRequest",
            "OrderResponse",
        ]
        for name in expected_schemas:
            assert name in schemas, f"Schema '{name}' not found in OpenAPI components"
