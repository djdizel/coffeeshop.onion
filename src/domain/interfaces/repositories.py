"""
Domain Layer — Repository Interfaces (Порты).

Абстрактные интерфейсы (ABC), определяющие контракт доступа к данным.
Application Layer зависит от этих интерфейсов.
Infrastructure Layer их реализует (Dependency Inversion Principle).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.entities.models import Category, MenuItem, Order, User


# ─── Generic pagination result ────────────────────────────────────────────────


class PaginatedResult[T]:
    """
    Обёртка для пагинированных результатов.
    Используется на уровне Domain/Application — не зависит от Pydantic.
    """

    def __init__(self, items: list[T], total: int, offset: int, limit: int) -> None:
        self.items = items    # Элементы текущей страницы
        self.total = total    # Общее количество записей
        self.offset = offset  # Смещение от начала
        self.limit = limit    # Размер страницы


# ─── Interfaces ───────────────────────────────────────────────────────────────


class IUserRepository(ABC):
    """Контракт доступа к пользователям."""

    @abstractmethod
    async def get_by_id(self, user_id: UUID) -> User | None: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    async def create(self, user: User) -> User: ...


class IMenuRepository(ABC):
    """Контракт доступа к позициям меню."""

    @abstractmethod
    async def get_all(
        self, offset: int = 0, limit: int = 20, category_id: UUID | None = None
    ) -> PaginatedResult[MenuItem]: ...

    @abstractmethod
    async def get_by_id(self, item_id: UUID) -> MenuItem | None: ...

    @abstractmethod
    async def create(self, item: MenuItem) -> MenuItem: ...

    @abstractmethod
    async def update(self, item: MenuItem) -> MenuItem: ...

    @abstractmethod
    async def delete(self, item_id: UUID) -> bool: ...


class ICategoryRepository(ABC):
    """Контракт доступа к категориям."""

    @abstractmethod
    async def get_all(self) -> list[Category]: ...

    @abstractmethod
    async def get_by_id(self, category_id: UUID) -> Category | None: ...

    @abstractmethod
    async def create(self, category: Category) -> Category: ...


class IOrderRepository(ABC):
    """Контракт доступа к заказам."""

    @abstractmethod
    async def get_by_id(self, order_id: UUID) -> Order | None: ...

    @abstractmethod
    async def get_by_user(
        self, user_id: UUID, offset: int = 0, limit: int = 20
    ) -> PaginatedResult[Order]: ...

    @abstractmethod
    async def create(self, order: Order) -> Order: ...

    @abstractmethod
    async def update_status(self, order_id: UUID, status: str) -> Order | None: ...
