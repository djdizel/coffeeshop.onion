"""
Presentation Layer — Dependency Injection.

Фабрики репозиториев и сервисов для FastAPI Depends().
Здесь собирается граф зависимостей:
  Session → Repository → Service → Router

Также содержит auth-dependency (get_current_user) для защищённых эндпоинтов.
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.services.auth_service import AuthService
from src.application.services.menu_service import MenuService
from src.application.services.order_service import OrderService
from src.domain.entities.models import User
from src.infrastructure.database.session import get_session
from src.infrastructure.repositories.menu_repository import MenuRepository
from src.infrastructure.repositories.order_repository import OrderRepository
from src.infrastructure.repositories.user_repository import UserRepository

# Схема авторизации — Bearer token в заголовке Authorization
_bearer_scheme = HTTPBearer()


# ─── Repository factories ────────────────────────────────────────────────────
# Каждый запрос получает свою сессию → свой экземпляр репозитория


def get_user_repo(session: AsyncSession = Depends(get_session)) -> UserRepository:
    """Фабрика UserRepository — инжектит сессию БД."""
    return UserRepository(session)


def get_menu_repo(session: AsyncSession = Depends(get_session)) -> MenuRepository:
    """Фабрика MenuRepository."""
    return MenuRepository(session)


def get_order_repo(session: AsyncSession = Depends(get_session)) -> OrderRepository:
    """Фабрика OrderRepository."""
    return OrderRepository(session)


# ─── Service factories ───────────────────────────────────────────────────────
# Сервисы получают репозитории через Depends (Composition Root)


def get_auth_service(user_repo: UserRepository = Depends(get_user_repo)) -> AuthService:
    """Фабрика AuthService — инжектит UserRepository."""
    return AuthService(user_repo)


def get_menu_service(menu_repo: MenuRepository = Depends(get_menu_repo)) -> MenuService:
    """Фабрика MenuService — инжектит MenuRepository."""
    return MenuService(menu_repo)


def get_order_service(
    order_repo: OrderRepository = Depends(get_order_repo),
    menu_repo: MenuRepository = Depends(get_menu_repo),
) -> OrderService:
    """Фабрика OrderService — инжектит OrderRepository + MenuRepository."""
    return OrderService(order_repo, menu_repo)


# ─── Auth dependency ─────────────────────────────────────────────────────────


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    auth_service: AuthService = Depends(get_auth_service),
) -> User:
    """
    Извлекает и валидирует JWT из заголовка Authorization: Bearer <token>.
    Возвращает доменную сущность User.
    Используется в роутерах: current_user: User = Depends(get_current_user)
    """
    try:
        return await auth_service.get_current_user(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
