"""
Тесты для /api/v1/menu эндпоинтов.
"""

from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from httpx import AsyncClient

from src.domain.entities.models import MenuItem, User
from src.domain.interfaces.repositories import PaginatedResult


class TestGetMenu:
    async def test_get_menu_empty(self, client: AsyncClient, mock_menu_service: AsyncMock):
        """Пустое меню — пустой список."""
        mock_menu_service.get_menu.return_value = PaginatedResult(
            items=[], total=0, offset=0, limit=20
        )

        response = await client.get("/api/v1/menu")

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["has_next"] is False

    async def test_get_menu_with_items(
        self, client: AsyncClient, mock_menu_service: AsyncMock, sample_menu_item: MenuItem
    ):
        """Меню с позициями."""
        mock_menu_service.get_menu.return_value = PaginatedResult(
            items=[sample_menu_item], total=1, offset=0, limit=20
        )

        response = await client.get("/api/v1/menu")

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["title"] == "Наполеон"
        assert data["total"] == 1

    async def test_get_menu_pagination(self, client: AsyncClient, mock_menu_service: AsyncMock):
        """Пагинация — has_next=True когда есть ещё элементы."""
        items = [
            MenuItem(
                id=uuid4(),
                title=f"Item {i}",
                price=Decimal("100.00"),
                created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
            )
            for i in range(2)
        ]
        mock_menu_service.get_menu.return_value = PaginatedResult(
            items=items, total=5, offset=0, limit=2
        )

        response = await client.get("/api/v1/menu?offset=0&limit=2")

        assert response.status_code == 200
        data = response.json()
        assert data["has_next"] is True
        assert len(data["items"]) == 2

    async def test_get_menu_filter_by_category(
        self, client: AsyncClient, mock_menu_service: AsyncMock
    ):
        """Фильтрация по category_id."""
        cat_id = uuid4()
        mock_menu_service.get_menu.return_value = PaginatedResult(
            items=[], total=0, offset=0, limit=20
        )

        response = await client.get(f"/api/v1/menu?category_id={cat_id}")

        assert response.status_code == 200
        mock_menu_service.get_menu.assert_called_once_with(
            offset=0, limit=20, category_id=cat_id
        )


class TestGetMenuItem:
    async def test_get_item_found(
        self, client: AsyncClient, mock_menu_service: AsyncMock, sample_menu_item: MenuItem
    ):
        """Получение существующей позиции."""
        mock_menu_service.get_item.return_value = sample_menu_item

        response = await client.get(f"/api/v1/menu/{sample_menu_item.id}")

        assert response.status_code == 200
        assert response.json()["title"] == "Наполеон"

    async def test_get_item_not_found(self, client: AsyncClient, mock_menu_service: AsyncMock):
        """Позиция не найдена — 404."""
        mock_menu_service.get_item.return_value = None
        item_id = uuid4()

        response = await client.get(f"/api/v1/menu/{item_id}")

        assert response.status_code == 404


class TestCreateMenuItem:
    async def test_create_item_as_admin(
        self, admin_client: AsyncClient, mock_menu_service: AsyncMock
    ):
        """Админ может создать позицию."""
        created_item = MenuItem(
            id=uuid4(),
            title="Эклер",
            description="Французский эклер",
            price=Decimal("250.00"),
            is_available=True,
            image_url="",
            created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        )
        mock_menu_service.create_item.return_value = created_item

        response = await admin_client.post(
            "/api/v1/menu",
            json={
                "title": "Эклер",
                "description": "Французский эклер",
                "price": "250.00",
            },
        )

        assert response.status_code == 201
        assert response.json()["title"] == "Эклер"

    async def test_create_item_as_customer_forbidden(
        self, client: AsyncClient, mock_menu_service: AsyncMock
    ):
        """Обычный пользователь не может создать позицию — 403."""
        response = await client.post(
            "/api/v1/menu",
            json={
                "title": "Эклер",
                "description": "Французский эклер",
                "price": "250.00",
            },
        )

        assert response.status_code == 403

    async def test_create_item_invalid_price(self, admin_client: AsyncClient):
        """Цена <= 0 — 422."""
        response = await admin_client.post(
            "/api/v1/menu",
            json={
                "title": "Бесплатный торт",
                "price": "0",
            },
        )

        assert response.status_code == 422


class TestUpdateMenuItem:
    async def test_update_item_as_admin(
        self, admin_client: AsyncClient, mock_menu_service: AsyncMock, sample_menu_item: MenuItem
    ):
        """Админ может обновить позицию."""
        mock_menu_service.get_item.return_value = sample_menu_item
        updated = MenuItem(
            id=sample_menu_item.id,
            title="Наполеон Обновлённый",
            description=sample_menu_item.description,
            price=Decimal("500.00"),
            category_id=sample_menu_item.category_id,
            is_available=True,
            image_url=sample_menu_item.image_url,
            created_at=sample_menu_item.created_at,
        )
        mock_menu_service.update_item.return_value = updated

        response = await admin_client.patch(
            f"/api/v1/menu/{sample_menu_item.id}",
            json={"title": "Наполеон Обновлённый", "price": "500.00"},
        )

        assert response.status_code == 200
        assert response.json()["title"] == "Наполеон Обновлённый"

    async def test_update_item_not_found(
        self, admin_client: AsyncClient, mock_menu_service: AsyncMock
    ):
        """Обновление несуществующей позиции — 404."""
        mock_menu_service.get_item.return_value = None
        item_id = uuid4()

        response = await admin_client.patch(
            f"/api/v1/menu/{item_id}",
            json={"title": "Новое название"},
        )

        assert response.status_code == 404

    async def test_update_item_as_customer_forbidden(
        self, client: AsyncClient, mock_menu_service: AsyncMock, sample_menu_item: MenuItem
    ):
        """Обычный пользователь не может обновить — 403."""
        response = await client.patch(
            f"/api/v1/menu/{sample_menu_item.id}",
            json={"title": "Hack"},
        )

        assert response.status_code == 403


class TestDeleteMenuItem:
    async def test_delete_item_as_admin(
        self, admin_client: AsyncClient, mock_menu_service: AsyncMock, sample_menu_item: MenuItem
    ):
        """Админ может удалить позицию."""
        mock_menu_service.delete_item.return_value = True

        response = await admin_client.delete(f"/api/v1/menu/{sample_menu_item.id}")

        assert response.status_code == 204

    async def test_delete_item_not_found(
        self, admin_client: AsyncClient, mock_menu_service: AsyncMock
    ):
        """Удаление несуществующей позиции — 404."""
        mock_menu_service.delete_item.return_value = False
        item_id = uuid4()

        response = await admin_client.delete(f"/api/v1/menu/{item_id}")

        assert response.status_code == 404

    async def test_delete_item_as_customer_forbidden(
        self, client: AsyncClient, mock_menu_service: AsyncMock, sample_menu_item: MenuItem
    ):
        """Обычный пользователь не может удалить — 403."""
        response = await client.delete(f"/api/v1/menu/{sample_menu_item.id}")

        assert response.status_code == 403
