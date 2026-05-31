"""
Application Layer — MenuService.

Сервис работы с меню кондитерской.
Тонкий слой бизнес-логики: делегирует CRUD в репозиторий,
но может содержать валидацию, бизнес-правила, кеширование и т.д.
"""

from __future__ import annotations

from uuid import UUID

from src.domain.entities.models import MenuItem
from src.domain.interfaces.repositories import IMenuRepository, PaginatedResult


class MenuService:
    """Бизнес-логика управления позициями меню."""

    def __init__(self, menu_repo: IMenuRepository) -> None:
        self._repo = menu_repo

    async def get_menu(
        self,
        offset: int = 0,
        limit: int = 20,
        category_id: UUID | None = None,
    ) -> PaginatedResult[MenuItem]:
        """Получить список позиций меню с пагинацией и фильтрацией по категории."""
        return await self._repo.get_all(offset=offset, limit=limit, category_id=category_id)

    async def get_item(self, item_id: UUID) -> MenuItem | None:
        """Получить одну позицию по ID."""
        return await self._repo.get_by_id(item_id)

    async def create_item(self, item: MenuItem) -> MenuItem:
        """Создать новую позицию меню (только для админа)."""
        return await self._repo.create(item)

    async def update_item(self, item: MenuItem) -> MenuItem:
        """Обновить существующую позицию меню."""
        return await self._repo.update(item)

    async def delete_item(self, item_id: UUID) -> bool:
        """Удалить позицию. Возвращает True если удалена, False если не найдена."""
        return await self._repo.delete(item_id)
