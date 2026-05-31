"""
Application Layer — AuthService.

Сервис аутентификации и авторизации.
Отвечает за: регистрацию, логин (выдача JWT), валидацию токена.
Зависит только от Domain (IUserRepository, User) и config.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from passlib.context import CryptContext

from src.core.config import settings
from src.domain.entities.models import User, UserRole
from src.domain.interfaces.repositories import IUserRepository


class AuthService:
    """Бизнес-логика аутентификации."""

    # Контекст хеширования паролей (bcrypt)
    _pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

    def __init__(self, user_repo: IUserRepository) -> None:
        self._repo = user_repo

    # ─── Public API ───────────────────────────────────────────────────────

    async def register(self, email: str, password: str, full_name: str) -> User:
        """
        Регистрация нового пользователя.
        Raises ValueError если email уже занят.
        """
        existing = await self._repo.get_by_email(email)
        if existing:
            raise ValueError("User with this email already exists")

        user = User(
            email=email,
            hashed_password=self._hash_password(password),
            full_name=full_name,
            role=UserRole.CUSTOMER,
        )
        return await self._repo.create(user)

    async def authenticate(self, email: str, password: str) -> str:
        """
        Аутентификация по email/password.
        Возвращает JWT-токен при успехе.
        Raises ValueError при неверных credentials или деактивированном аккаунте.
        """
        user = await self._repo.get_by_email(email)
        if not user or not self._verify_password(password, user.hashed_password):
            raise ValueError("Invalid email or password")
        if not user.is_active:
            raise ValueError("User account is deactivated")
        return self._create_token(user)

    async def get_current_user(self, token: str) -> User:
        """
        Декодирует JWT и возвращает пользователя.
        Используется как dependency в FastAPI для защищённых эндпоинтов.
        """
        try:
            payload = jwt.decode(
                token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
            )
            user_id = UUID(payload["sub"])
        except (jwt.PyJWTError, KeyError, ValueError) as exc:
            raise ValueError("Invalid or expired token") from exc

        user = await self._repo.get_by_id(user_id)
        if not user:
            raise ValueError("User not found")
        return user

    # ─── Private helpers ──────────────────────────────────────────────────

    def _hash_password(self, password: str) -> str:
        """Хеширует пароль через bcrypt."""
        return self._pwd_ctx.hash(password)

    def _verify_password(self, plain: str, hashed: str) -> bool:
        """Проверяет plain-text пароль против bcrypt-хеша."""
        return self._pwd_ctx.verify(plain, hashed)

    def _create_token(self, user: User) -> str:
        """Генерирует JWT с payload: sub (user_id), email, role, exp."""
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
        payload = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.value,
            "exp": expire,
        }
        return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
