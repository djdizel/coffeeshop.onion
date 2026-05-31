"""
Infrastructure Layer — OrderRepository.

Реализация IOrderRepository. Создание заказа — транзакционная операция
(order + order_items в одном commit).
"""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities.models import Order, OrderItem, OrderStatus
from src.domain.interfaces.repositories import IOrderRepository, PaginatedResult
from src.infrastructure.database.models import OrderItemModel, OrderModel


class OrderRepository(IOrderRepository):
    """Реализация доступа к заказам через SQLAlchemy."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ─── Mapping (ORM ↔ Domain) ───────────────────────────────────────────

    @staticmethod
    def _item_to_domain(model: OrderItemModel) -> OrderItem:
        """Маппинг строки заказа: ORM → Domain."""
        return OrderItem(
            id=model.id,
            order_id=model.order_id,
            menu_item_id=model.menu_item_id,
            quantity=model.quantity,
            unit_price=Decimal(str(model.unit_price)),
        )

    @classmethod
    def _to_domain(cls, model: OrderModel) -> Order:
        """Маппинг заказа целиком (с items): ORM → Domain."""
        return Order(
            id=model.id,
            user_id=model.user_id,
            status=OrderStatus(model.status),
            items=[cls._item_to_domain(i) for i in model.items],
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    # ─── Interface implementation ─────────────────────────────────────────

    async def get_by_id(self, order_id: UUID) -> Order | None:
        """Получить заказ по ID (с items через selectin)."""
        result = await self._session.execute(
            select(OrderModel).where(OrderModel.id == order_id)
        )
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def get_by_user(
        self, user_id: UUID, offset: int = 0, limit: int = 20
    ) -> PaginatedResult[Order]:
        """Получить заказы пользователя с пагинацией (новые первыми)."""
        # Подсчёт общего количества заказов пользователя
        count_query = (
            select(func.count()).select_from(OrderModel).where(OrderModel.user_id == user_id)
        )
        total_result = await self._session.execute(count_query)
        total = total_result.scalar_one()

        # Выборка с пагинацией
        query = (
            select(OrderModel)
            .where(OrderModel.user_id == user_id)
            .offset(offset)
            .limit(limit)
            .order_by(OrderModel.created_at.desc())
        )
        result = await self._session.execute(query)
        models = result.scalars().all()

        items = [self._to_domain(m) for m in models]
        return PaginatedResult(items=items, total=total, offset=offset, limit=limit)

    async def create(self, order: Order) -> Order:
        """
        Создать заказ с позициями в одной транзакции.
        flush() сохраняет order (получаем ID), затем добавляем items.
        """
        order_model = OrderModel(
            id=order.id,
            user_id=order.user_id,
            status=order.status.value,
        )
        self._session.add(order_model)
        await self._session.flush()  # Получаем ID заказа до commit

        # Добавляем строки заказа
        for item in order.items:
            item_model = OrderItemModel(
                id=item.id,
                order_id=order_model.id,
                menu_item_id=item.menu_item_id,
                quantity=item.quantity,
                unit_price=float(item.unit_price),
            )
            self._session.add(item_model)

        await self._session.commit()
        await self._session.refresh(order_model)
        return self._to_domain(order_model)

    async def update_status(self, order_id: UUID, status: str) -> Order | None:
        """Обновить статус заказа. Возвращает None если заказ не найден."""
        result = await self._session.execute(
            select(OrderModel).where(OrderModel.id == order_id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return None
        model.status = status
        await self._session.commit()
        await self._session.refresh(model)
        return self._to_domain(model)
