"""
Infrastructure Layer — UserRepository.

Реализация IUserRepository. Ручной маппинг между UserModel (ORM) и User (Domain).
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities.models import User, UserRole
from src.domain.interfaces.repositories import IUserRepository
from src.infrastructure.database.models import UserModel


class UserRepository(IUserRepository):
    """Реализация доступа к пользователям через SQLAlchemy."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ─── Mapping (ORM ↔ Domain) ───────────────────────────────────────────

    @staticmethod
    def _to_domain(model: UserModel) -> User:
        """ORM → Domain entity."""
        return User(
            id=model.id,
            email=model.email,
            hashed_password=model.hashed_password,
            full_name=model.full_name,
            role=UserRole(model.role),
            is_active=model.is_active,
            created_at=model.created_at,
        )

    @staticmethod
    def _to_model(entity: User) -> UserModel:
        """Domain entity → ORM model (для INSERT)."""
        return UserModel(
            id=entity.id,
            email=entity.email,
            hashed_password=entity.hashed_password,
            full_name=entity.full_name,
            role=entity.role.value,
            is_active=entity.is_active,
        )

    # ─── Interface implementation ─────────────────────────────────────────

    async def get_by_id(self, user_id: UUID) -> User | None:
        """Найти пользователя по UUID."""
        result = await self._session.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def get_by_email(self, email: str) -> User | None:
        """Найти пользователя по email (для логина и проверки уникальности)."""
        result = await self._session.execute(
            select(UserModel).where(UserModel.email == email)
        )
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def create(self, user: User) -> User:
        """Создать нового пользователя в БД."""
        model = self._to_model(user)
        self._session.add(model)
        await self._session.commit()
        await self._session.refresh(model)
        return self._to_domain(model)
