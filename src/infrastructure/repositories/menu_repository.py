"""
Infrastructure Layer — MenuRepository.

Реализация IMenuRepository. Работает с SQLAlchemy ORM-моделями,
но возвращает Domain-сущности (ручной маппинг _to_domain / _to_model).
"""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities.models import MenuItem
from src.domain.interfaces.repositories import IMenuRepository, PaginatedResult
from src.infrastructure.database.models import MenuItemModel


class MenuRepository(IMenuRepository):
    """Реализация доступа к позициям меню через SQLAlchemy."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ─── Mapping (ORM ↔ Domain) ───────────────────────────────────────────

    @staticmethod
    def _to_domain(model: MenuItemModel) -> MenuItem:
        """Преобразует ORM-модель в доменную сущность."""
        return MenuItem(
            id=model.id,
            title=model.title,
            description=model.description,
            price=Decimal(str(model.price)),
            category_id=model.category_id,
            is_available=model.is_available,
            image_url=model.image_url,
            created_at=model.created_at,
        )

    @staticmethod
    def _to_model(entity: MenuItem) -> MenuItemModel:
        """Преобразует доменную сущность в ORM-модель для записи в БД."""
        return MenuItemModel(
            id=entity.id,
            title=entity.title,
            description=entity.description,
            price=float(entity.price),
            category_id=entity.category_id,
            is_available=entity.is_available,
            image_url=entity.image_url,
        )

    # ─── Interface implementation ─────────────────────────────────────────

    async def get_all(
        self, offset: int = 0, limit: int = 20, category_id: UUID | None = None
    ) -> PaginatedResult[MenuItem]:
        """Получить позиции с пагинацией. Опционально фильтр по category_id."""
        query = select(MenuItemModel)
        count_query = select(func.count()).select_from(MenuItemModel)

        # Фильтрация по категории (если передана)
        if category_id:
            query = query.where(MenuItemModel.category_id == category_id)
            count_query = count_query.where(MenuItemModel.category_id == category_id)

        # Подсчёт общего количества (для пагинации)
        total_result = await self._session.execute(count_query)
        total = total_result.scalar_one()

        # Выборка с offset/limit, сортировка по дате (новые первыми)
        query = query.offset(offset).limit(limit).order_by(MenuItemModel.created_at.desc())
        result = await self._session.execute(query)
        models = result.scalars().all()

        items = [self._to_domain(m) for m in models]
        return PaginatedResult(items=items, total=total, offset=offset, limit=limit)

    async def get_by_id(self, item_id: UUID) -> MenuItem | None:
        """Получить одну позицию по ID. Возвращает None если не найдена."""
        result = await self._session.execute(
            select(MenuItemModel).where(MenuItemModel.id == item_id)
        )
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def create(self, item: MenuItem) -> MenuItem:
        """Создать новую позицию в БД."""
        model = self._to_model(item)
        self._session.add(model)
        await self._session.commit()
        await self._session.refresh(model)
        return self._to_domain(model)

    async def update(self, item: MenuItem) -> MenuItem:
        """Обновить существующую позицию. Raises ValueError если не найдена."""
        result = await self._session.execute(
            select(MenuItemModel).where(MenuItemModel.id == item.id)
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"MenuItem {item.id} not found")

        # Обновляем поля ORM-модели из доменной сущности
        model.title = item.title
        model.description = item.description
        model.price = float(item.price)
        model.category_id = item.category_id
        model.is_available = item.is_available
        model.image_url = item.image_url

        await self._session.commit()
        await self._session.refresh(model)
        return self._to_domain(model)

    async def delete(self, item_id: UUID) -> bool:
        """Удалить позицию. Возвращает True если удалена, False если не найдена."""
        result = await self._session.execute(
            select(MenuItemModel).where(MenuItemModel.id == item_id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False
        await self._session.delete(model)
        await self._session.commit()
        return True
