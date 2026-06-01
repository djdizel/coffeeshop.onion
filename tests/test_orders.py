"""
Тесты для /api/v1/orders эндпоинтов.
"""

from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from httpx import AsyncClient

from src.domain.entities.models import (
    Order,
    OrderItem,
    OrderStatus,
    User,
    UserRole,
)
from src.domain.interfaces.repositories import PaginatedResult


class TestCreateOrder:
    async def test_create_order_success(
        self,
        client: AsyncClient,
        mock_order_service: AsyncMock,
        customer_user: User,
        sample_order: Order,
    ):
        """Успешное создание заказа."""
        mock_order_service.create_order.return_value = sample_order

        menu_item_id = sample_order.items[0].menu_item_id
        response = await client.post(
            "/api/v1/orders",
            json={"items": [{"menu_item_id": str(menu_item_id), "quantity": 2}]},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "pending"
        assert len(data["items"]) == 1
        assert data["items"][0]["quantity"] == 2

    async def test_create_order_item_not_found(
        self, client: AsyncClient, mock_order_service: AsyncMock
    ):
        """Позиция не найдена — 400."""
        mock_order_service.create_order.side_effect = ValueError("Menu item not found")

        response = await client.post(
            "/api/v1/orders",
            json={"items": [{"menu_item_id": str(uuid4()), "quantity": 1}]},
        )

        assert response.status_code == 400
        assert "not found" in response.json()["detail"]

    async def test_create_order_item_unavailable(
        self, client: AsyncClient, mock_order_service: AsyncMock
    ):
        """Позиция недоступна — 400."""
        mock_order_service.create_order.side_effect = ValueError(
            "Menu item 'Торт' is not available"
        )

        response = await client.post(
            "/api/v1/orders",
            json={"items": [{"menu_item_id": str(uuid4()), "quantity": 1}]},
        )

        assert response.status_code == 400
        assert "not available" in response.json()["detail"]

    async def test_create_order_empty_items(self, client: AsyncClient):
        """Пустой список позиций — 422."""
        response = await client.post(
            "/api/v1/orders",
            json={"items": []},
        )

        assert response.status_code == 422


class TestGetMyOrders:
    async def test_get_orders_empty(self, client: AsyncClient, mock_order_service: AsyncMock):
        """Нет заказов — пустой список."""
        mock_order_service.get_user_orders.return_value = PaginatedResult(
            items=[], total=0, offset=0, limit=20
        )

        response = await client.get("/api/v1/orders")

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    async def test_get_orders_with_data(
        self, client: AsyncClient, mock_order_service: AsyncMock, sample_order: Order
    ):
        """Список заказов с данными."""
        mock_order_service.get_user_orders.return_value = PaginatedResult(
            items=[sample_order], total=1, offset=0, limit=20
        )

        response = await client.get("/api/v1/orders")

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["status"] == "pending"


class TestGetOrder:
    async def test_get_own_order(
        self,
        client: AsyncClient,
        mock_order_service: AsyncMock,
        sample_order: Order,
        customer_user: User,
    ):
        """Пользователь может получить свой заказ."""
        mock_order_service.get_order.return_value = sample_order

        response = await client.get(f"/api/v1/orders/{sample_order.id}")

        assert response.status_code == 200
        assert response.json()["id"] == str(sample_order.id)

    async def test_get_other_user_order_forbidden(
        self, client: AsyncClient, mock_order_service: AsyncMock
    ):
        """Пользователь не может получить чужой заказ — 403."""
        other_order = Order(
            id=uuid4(),
            user_id=uuid4(),  # другой пользователь
            status=OrderStatus.PENDING,
            items=[],
            created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
            updated_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        )
        mock_order_service.get_order.return_value = other_order

        response = await client.get(f"/api/v1/orders/{other_order.id}")

        assert response.status_code == 403

    async def test_get_order_not_found(
        self, client: AsyncClient, mock_order_service: AsyncMock
    ):
        """Заказ не найден — 404."""
        mock_order_service.get_order.return_value = None
        order_id = uuid4()

        response = await client.get(f"/api/v1/orders/{order_id}")

        assert response.status_code == 404

    async def test_admin_can_get_any_order(
        self, admin_client: AsyncClient, mock_order_service: AsyncMock
    ):
        """Админ может получить любой заказ."""
        other_order = Order(
            id=uuid4(),
            user_id=uuid4(),
            status=OrderStatus.CONFIRMED,
            items=[],
            created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
            updated_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        )
        mock_order_service.get_order.return_value = other_order

        response = await admin_client.get(f"/api/v1/orders/{other_order.id}")

        assert response.status_code == 200


class TestUpdateOrderStatus:
    async def test_update_status_as_admin(
        self, admin_client: AsyncClient, mock_order_service: AsyncMock, sample_order: Order
    ):
        """Админ может обновить статус заказа."""
        updated_order = Order(
            id=sample_order.id,
            user_id=sample_order.user_id,
            status=OrderStatus.CONFIRMED,
            items=sample_order.items,
            created_at=sample_order.created_at,
            updated_at=datetime(2024, 1, 16, tzinfo=timezone.utc),
        )
        mock_order_service.update_status.return_value = updated_order

        response = await admin_client.patch(
            f"/api/v1/orders/{sample_order.id}/status",
            json={"status": "confirmed"},
        )

        assert response.status_code == 200
        assert response.json()["status"] == "confirmed"

    async def test_update_status_as_customer_forbidden(
        self, client: AsyncClient, mock_order_service: AsyncMock, sample_order: Order
    ):
        """Обычный пользователь не может менять статус — 403."""
        response = await client.patch(
            f"/api/v1/orders/{sample_order.id}/status",
            json={"status": "confirmed"},
        )

        assert response.status_code == 403

    async def test_update_status_order_not_found(
        self, admin_client: AsyncClient, mock_order_service: AsyncMock
    ):
        """Заказ не найден — 404."""
        mock_order_service.update_status.return_value = None
        order_id = uuid4()

        response = await admin_client.patch(
            f"/api/v1/orders/{order_id}/status",
            json={"status": "preparing"},
        )

        assert response.status_code == 404

    async def test_update_status_invalid_value(self, admin_client: AsyncClient):
        """Невалидный статус — 422."""
        order_id = uuid4()

        response = await admin_client.patch(
            f"/api/v1/orders/{order_id}/status",
            json={"status": "invalid_status"},
        )

        assert response.status_code == 422
