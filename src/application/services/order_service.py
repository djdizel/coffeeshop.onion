"""
Application Layer — OrderService.

Сервис управления заказами.
Содержит бизнес-логику: проверка доступности позиций,
фиксация цены на момент заказа, управление статусами.
"""

from __future__ import annotations

from uuid import UUID

from src.domain.entities.models import Order, OrderItem, OrderStatus
from src.domain.interfaces.repositories import (
    IMenuRepository,
    IOrderRepository,
    PaginatedResult,
)


class OrderService:
    """Бизнес-логика заказов."""

    def __init__(
        self, order_repo: IOrderRepository, menu_repo: IMenuRepository
    ) -> None:
        self._order_repo = order_repo
        self._menu_repo = menu_repo

    async def create_order(
        self, user_id: UUID, items: list[dict]
    ) -> Order:
        """
        Создать заказ.

        Args:
            user_id: ID текущего пользователя.
            items: [{"menu_item_id": UUID, "quantity": int}, ...]

        Raises:
            ValueError: если позиция не найдена или недоступна.

        Бизнес-правила:
            - Цена фиксируется на момент создания заказа (unit_price).
            - Недоступные позиции нельзя заказать.
        """
        order_items: list[OrderItem] = []
        for entry in items:
            menu_item = await self._menu_repo.get_by_id(entry["menu_item_id"])
            if not menu_item:
                raise ValueError(f"Menu item {entry['menu_item_id']} not found")
            if not menu_item.is_available:
                raise ValueError(f"Menu item '{menu_item.title}' is not available")
            order_items.append(
                OrderItem(
                    menu_item_id=menu_item.id,
                    quantity=entry["quantity"],
                    unit_price=menu_item.price,  # Фиксируем текущую цену
                )
            )

        order = Order(user_id=user_id, items=order_items)
        return await self._order_repo.create(order)

    async def get_order(self, order_id: UUID) -> Order | None:
        """Получить заказ по ID."""
        return await self._order_repo.get_by_id(order_id)

    async def get_user_orders(
        self, user_id: UUID, offset: int = 0, limit: int = 20
    ) -> PaginatedResult[Order]:
        """Получить заказы пользователя с пагинацией."""
        return await self._order_repo.get_by_user(user_id, offset=offset, limit=limit)

    async def update_status(self, order_id: UUID, status: OrderStatus) -> Order | None:
        """Обновить статус заказа (только для админа)."""
        return await self._order_repo.update_status(order_id, status.value)
