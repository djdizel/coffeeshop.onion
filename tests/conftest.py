"""
Тестовые фикстуры — conftest.py.

Подменяет зависимости FastAPI (БД, сервисы) на моки,
чтобы тесты работали без реальной PostgreSQL.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from src.application.services.auth_service import AuthService
from src.application.services.menu_service import MenuService
from src.application.services.order_service import OrderService
from src.domain.entities.models import (
    MenuItem,
    Order,
    OrderItem,
    OrderStatus,
    User,
    UserRole,
)
from src.domain.interfaces.repositories import PaginatedResult
from src.infrastructure.database.session import get_session
from src.main import app
from src.presentation.dependencies.deps import (
    get_auth_service,
    get_current_user,
    get_menu_service,
    get_order_service,
)


# ─── Фикстуры пользователей ──────────────────────────────────────────────────


@pytest.fixture
def customer_user() -> User:
    """Обычный пользователь (customer)."""
    return User(
        id=uuid4(),
        email="customer@example.com",
        hashed_password="hashed",
        full_name="Test Customer",
        role=UserRole.CUSTOMER,
        is_active=True,
        created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
    )


@pytest.fixture
def admin_user() -> User:
    """Администратор."""
    return User(
        id=uuid4(),
        email="admin@example.com",
        hashed_password="hashed",
        full_name="Test Admin",
        role=UserRole.ADMIN,
        is_active=True,
        created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
    )


# ─── Фикстуры сервисов (моки) ────────────────────────────────────────────────


@pytest.fixture
def mock_auth_service() -> AsyncMock:
    return AsyncMock(spec=AuthService)


@pytest.fixture
def mock_menu_service() -> AsyncMock:
    return AsyncMock(spec=MenuService)


@pytest.fixture
def mock_order_service() -> AsyncMock:
    return AsyncMock(spec=OrderService)


# ─── Фикстура HTTP-клиента ───────────────────────────────────────────────────


@pytest.fixture
def client(
    customer_user: User,
    mock_auth_service: AsyncMock,
    mock_menu_service: AsyncMock,
    mock_order_service: AsyncMock,
) -> AsyncClient:
    """
    AsyncClient с подменёнными зависимостями.
    По умолчанию get_current_user возвращает customer_user.
    """

    async def _override_session():
        yield None

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_auth_service] = lambda: mock_auth_service
    app.dependency_overrides[get_menu_service] = lambda: mock_menu_service
    app.dependency_overrides[get_order_service] = lambda: mock_order_service
    app.dependency_overrides[get_current_user] = lambda: customer_user

    transport = ASGITransport(app=app)
    c = AsyncClient(transport=transport, base_url="http://test")
    yield c  # type: ignore[misc]

    app.dependency_overrides.clear()


@pytest.fixture
def admin_client(
    admin_user: User,
    mock_auth_service: AsyncMock,
    mock_menu_service: AsyncMock,
    mock_order_service: AsyncMock,
) -> AsyncClient:
    """
    AsyncClient с правами администратора.
    """

    async def _override_session():
        yield None

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_auth_service] = lambda: mock_auth_service
    app.dependency_overrides[get_menu_service] = lambda: mock_menu_service
    app.dependency_overrides[get_order_service] = lambda: mock_order_service
    app.dependency_overrides[get_current_user] = lambda: admin_user

    transport = ASGITransport(app=app)
    c = AsyncClient(transport=transport, base_url="http://test")
    yield c  # type: ignore[misc]

    app.dependency_overrides.clear()


# ─── Фикстуры данных ─────────────────────────────────────────────────────────


@pytest.fixture
def sample_menu_item() -> MenuItem:
    """Пример позиции меню."""
    return MenuItem(
        id=uuid4(),
        title="Наполеон",
        description="Классический торт Наполеон",
        price=Decimal("450.00"),
        category_id=uuid4(),
        is_available=True,
        image_url="https://example.com/napoleon.jpg",
        created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
    )


@pytest.fixture
def sample_order(customer_user: User, sample_menu_item: MenuItem) -> Order:
    """Пример заказа."""
    order_item = OrderItem(
        id=uuid4(),
        order_id=None,
        menu_item_id=sample_menu_item.id,
        quantity=2,
        unit_price=sample_menu_item.price,
    )
    order = Order(
        id=uuid4(),
        user_id=customer_user.id,
        status=OrderStatus.PENDING,
        items=[order_item],
        created_at=datetime(2024, 1, 15, tzinfo=timezone.utc),
        updated_at=datetime(2024, 1, 15, tzinfo=timezone.utc),
    )
    order_item.order_id = order.id
    return order
