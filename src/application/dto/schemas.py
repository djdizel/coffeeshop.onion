"""
Application Layer — Pydantic DTO (Data Transfer Objects).

Схемы запросов и ответов для Presentation Layer.
Валидация входных данных через Pydantic V2.
Не содержат бизнес-логики — только структура и ограничения.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

T = TypeVar("T")


# ─── Generic Paged Response ───────────────────────────────────────────────────


class PagedResponse(BaseModel, Generic[T]):
    """
    Универсальный ответ с пагинацией.
    Используется как PagedResponse[MenuItemResponse], PagedResponse[OrderResponse] и т.д.
    """
    items: list[T]       # Элементы текущей страницы
    total: int           # Общее количество записей
    offset: int          # Текущее смещение
    limit: int           # Размер страницы
    has_next: bool       # Есть ли следующая страница


# ─── Auth ─────────────────────────────────────────────────────────────────────


class RegisterRequest(BaseModel):
    """Запрос на регистрацию нового пользователя."""
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)


class LoginRequest(BaseModel):
    """Запрос на аутентификацию (получение JWT)."""
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Ответ с JWT-токеном."""
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """Публичное представление пользователя (без пароля)."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


# ─── Category ─────────────────────────────────────────────────────────────────


class CategoryResponse(BaseModel):
    """Ответ с данными категории."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str


class CategoryCreateRequest(BaseModel):
    """Запрос на создание категории."""
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(min_length=1, max_length=100)


# ─── Menu Item ────────────────────────────────────────────────────────────────


class MenuItemResponse(BaseModel):
    """Ответ с данными позиции меню."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str
    price: Decimal
    category_id: UUID | None
    is_available: bool
    image_url: str
    created_at: datetime


class MenuItemCreateRequest(BaseModel):
    """Запрос на создание позиции меню (только админ)."""
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    price: Decimal = Field(gt=0)  # Цена должна быть > 0
    category_id: UUID | None = None
    is_available: bool = True
    image_url: str = ""


class MenuItemUpdateRequest(BaseModel):
    """
    Запрос на частичное обновление позиции (PATCH).
    Все поля опциональны — обновляются только переданные.
    """
    title: str | None = None
    description: str | None = None
    price: Decimal | None = Field(default=None, gt=0)
    category_id: UUID | None = None
    is_available: bool | None = None
    image_url: str | None = None


# ─── Order ────────────────────────────────────────────────────────────────────


class OrderItemRequest(BaseModel):
    """Одна строка в запросе на создание заказа."""
    menu_item_id: UUID
    quantity: int = Field(ge=1)  # Минимум 1 штука


class OrderCreateRequest(BaseModel):
    """Запрос на создание заказа."""
    items: list[OrderItemRequest] = Field(min_length=1)  # Минимум 1 позиция


class OrderItemResponse(BaseModel):
    """Строка заказа в ответе."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    menu_item_id: UUID
    quantity: int
    unit_price: Decimal      # Цена за единицу (зафиксирована при заказе)
    total_price: Decimal     # quantity * unit_price


class OrderResponse(BaseModel):
    """Полный ответ с данными заказа."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    status: str
    items: list[OrderItemResponse]
    total: Decimal           # Общая сумма заказа
    created_at: datetime
    updated_at: datetime


class OrderStatusUpdateRequest(BaseModel):
    """Запрос на смену статуса заказа (только админ)."""
    status: str = Field(pattern="^(pending|confirmed|preparing|ready|completed|cancelled)$")
