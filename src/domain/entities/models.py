"""
Domain Layer — Entities (Сущности предметной области).

Чистые dataclasses без зависимостей от фреймворков, ORM или БД.
Это ядро Onion Architecture — все остальные слои зависят от Domain,
но Domain не знает ни о ком.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4


# ─── Value Objects / Enums ────────────────────────────────────────────────────


class UserRole(str, Enum):
    """Роли пользователей в системе."""
    CUSTOMER = "customer"
    ADMIN = "admin"


class OrderStatus(str, Enum):
    """Жизненный цикл заказа."""
    PENDING = "pending"        # Создан, ожидает подтверждения
    CONFIRMED = "confirmed"    # Подтверждён кондитерской
    PREPARING = "preparing"    # Готовится
    READY = "ready"            # Готов к выдаче
    COMPLETED = "completed"    # Выдан клиенту
    CANCELLED = "cancelled"    # Отменён


# ─── Entities ─────────────────────────────────────────────────────────────────


@dataclass
class User:
    """Пользователь системы (клиент или администратор)."""
    id: UUID = field(default_factory=uuid4)
    email: str = ""
    hashed_password: str = ""
    full_name: str = ""
    role: UserRole = UserRole.CUSTOMER
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Category:
    """Категория меню (например: торты, пирожные, напитки)."""
    id: UUID = field(default_factory=uuid4)
    name: str = ""
    slug: str = ""  # URL-friendly идентификатор


@dataclass
class MenuItem:
    """Позиция в меню кондитерской."""
    id: UUID = field(default_factory=uuid4)
    title: str = ""
    description: str = ""
    price: Decimal = Decimal("0.00")
    category_id: UUID | None = None
    is_available: bool = True  # Доступна ли позиция для заказа
    image_url: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class OrderItem:
    """Одна строка заказа (позиция меню + количество)."""
    id: UUID = field(default_factory=uuid4)
    order_id: UUID | None = None
    menu_item_id: UUID | None = None
    quantity: int = 1
    unit_price: Decimal = Decimal("0.00")  # Цена на момент заказа (фиксируется)

    @property
    def total_price(self) -> Decimal:
        """Стоимость строки = цена * количество."""
        return self.unit_price * self.quantity


@dataclass
class Order:
    """Заказ клиента, содержит список позиций."""
    id: UUID = field(default_factory=uuid4)
    user_id: UUID | None = None
    status: OrderStatus = OrderStatus.PENDING
    items: list[OrderItem] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def total(self) -> Decimal:
        """Общая сумма заказа — сумма всех строк."""
        return sum((item.total_price for item in self.items), Decimal("0.00"))
