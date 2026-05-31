"""
Presentation Layer — Menu Router.

CRUD для позиций меню с пагинацией.
GET /menu — публичный (без авторизации).
POST/PATCH/DELETE — только для админа.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.application.dto.schemas import (
    MenuItemCreateRequest,
    MenuItemResponse,
    MenuItemUpdateRequest,
    PagedResponse,
)
from src.application.services.menu_service import MenuService
from src.domain.entities.models import MenuItem, User, UserRole
from src.presentation.dependencies.deps import get_current_user, get_menu_service

router = APIRouter(prefix="/menu", tags=["Menu"])


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _to_response(item: MenuItem) -> MenuItemResponse:
    """Маппинг Domain → DTO (для ответа клиенту)."""
    return MenuItemResponse(
        id=item.id,
        title=item.title,
        description=item.description,
        price=item.price,
        category_id=item.category_id,
        is_available=item.is_available,
        image_url=item.image_url,
        created_at=item.created_at,
    )


# ─── Endpoints ────────────────────────────────────────────────────────────────


@router.get("", response_model=PagedResponse[MenuItemResponse])
async def get_menu(
    offset: int = Query(0, ge=0, description="Смещение от начала списка"),
    limit: int = Query(20, ge=1, le=100, description="Количество элементов на странице"),
    category_id: UUID | None = None,
    menu_service: MenuService = Depends(get_menu_service),
):
    """Получить меню с пагинацией. Опционально фильтр по category_id."""
    result = await menu_service.get_menu(offset=offset, limit=limit, category_id=category_id)
    return PagedResponse(
        items=[_to_response(i) for i in result.items],
        total=result.total,
        offset=result.offset,
        limit=result.limit,
        has_next=(result.offset + result.limit) < result.total,
    )


@router.get("/{item_id}", response_model=MenuItemResponse)
async def get_menu_item(
    item_id: UUID,
    menu_service: MenuService = Depends(get_menu_service),
):
    """Получить одну позицию меню по ID."""
    item = await menu_service.get_item(item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    return _to_response(item)


@router.post("", response_model=MenuItemResponse, status_code=status.HTTP_201_CREATED)
async def create_menu_item(
    body: MenuItemCreateRequest,
    current_user: User = Depends(get_current_user),
    menu_service: MenuService = Depends(get_menu_service),
):
    """Создать позицию меню. Только для админа."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")

    item = MenuItem(
        title=body.title,
        description=body.description,
        price=body.price,
        category_id=body.category_id,
        is_available=body.is_available,
        image_url=body.image_url,
    )
    created = await menu_service.create_item(item)
    return _to_response(created)


@router.patch("/{item_id}", response_model=MenuItemResponse)
async def update_menu_item(
    item_id: UUID,
    body: MenuItemUpdateRequest,
    current_user: User = Depends(get_current_user),
    menu_service: MenuService = Depends(get_menu_service),
):
    """Частичное обновление позиции (PATCH). Только для админа."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")

    existing = await menu_service.get_item(item_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")

    # Применяем только переданные поля (partial update)
    if body.title is not None:
        existing.title = body.title
    if body.description is not None:
        existing.description = body.description
    if body.price is not None:
        existing.price = body.price
    if body.category_id is not None:
        existing.category_id = body.category_id
    if body.is_available is not None:
        existing.is_available = body.is_available
    if body.image_url is not None:
        existing.image_url = body.image_url

    updated = await menu_service.update_item(existing)
    return _to_response(updated)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_menu_item(
    item_id: UUID,
    current_user: User = Depends(get_current_user),
    menu_service: MenuService = Depends(get_menu_service),
):
    """Удалить позицию меню. Только для админа."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")

    deleted = await menu_service.delete_item(item_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
