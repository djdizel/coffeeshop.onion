"""
Presentation Layer — Order Router.

Эндпоинты для работы с заказами.
Все маршруты требуют авторизации (Bearer token).
Смена статуса — только для админа.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.application.dto.schemas import (
    OrderCreateRequest,
    OrderItemResponse,
    OrderResponse,
    OrderStatusUpdateRequest,
    PagedResponse,
)
from src.application.services.order_service import OrderService
from src.domain.entities.models import Order, OrderStatus, User, UserRole
from src.presentation.dependencies.deps import get_current_user, get_order_service

router = APIRouter(prefix="/orders", tags=["Orders"])


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _to_response(order: Order) -> OrderResponse:
    """Маппинг Domain Order → DTO OrderResponse."""
    return OrderResponse(
        id=order.id,
        user_id=order.user_id,
        status=order.status.value,
        items=[
            OrderItemResponse(
                id=item.id,
                menu_item_id=item.menu_item_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                total_price=item.total_price,
            )
            for item in order.items
        ],
        total=order.total,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


# ─── Endpoints ────────────────────────────────────────────────────────────────


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    body: OrderCreateRequest,
    current_user: User = Depends(get_current_user),
    order_service: OrderService = Depends(get_order_service),
):
    """
    Создать заказ. Цена фиксируется на момент создания.
    Возвращает 400 если позиция не найдена или недоступна.
    """
    try:
        order = await order_service.create_order(
            user_id=current_user.id,
            items=[{"menu_item_id": i.menu_item_id, "quantity": i.quantity} for i in body.items],
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return _to_response(order)


@router.get("", response_model=PagedResponse[OrderResponse])
async def get_my_orders(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    order_service: OrderService = Depends(get_order_service),
):
    """Получить свои заказы с пагинацией (новые первыми)."""
    result = await order_service.get_user_orders(
        user_id=current_user.id, offset=offset, limit=limit
    )
    return PagedResponse(
        items=[_to_response(o) for o in result.items],
        total=result.total,
        offset=result.offset,
        limit=result.limit,
        has_next=(result.offset + result.limit) < result.total,
    )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    current_user: User = Depends(get_current_user),
    order_service: OrderService = Depends(get_order_service),
):
    """Получить заказ по ID. Пользователь видит только свои, админ — все."""
    order = await order_service.get_order(order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    # Проверка доступа: свой заказ или админ
    if order.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return _to_response(order)


@router.patch("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: UUID,
    body: OrderStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    order_service: OrderService = Depends(get_order_service),
):
    """Обновить статус заказа. Только для админа."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")

    order = await order_service.update_status(order_id, OrderStatus(body.status))
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return _to_response(order)
