"""
Тесты для /api/v1/auth эндпоинтов.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from httpx import AsyncClient

from src.domain.entities.models import User, UserRole


class TestRegister:
    async def test_register_success(self, client: AsyncClient, mock_auth_service: AsyncMock):
        """Успешная регистрация нового пользователя."""
        user_id = uuid4()
        mock_auth_service.register.return_value = User(
            id=user_id,
            email="new@example.com",
            hashed_password="hashed",
            full_name="New User",
            role=UserRole.CUSTOMER,
            is_active=True,
            created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        )

        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "new@example.com",
                "password": "secret123",
                "full_name": "New User",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "new@example.com"
        assert data["full_name"] == "New User"
        assert data["role"] == "customer"
        assert data["is_active"] is True
        mock_auth_service.register.assert_called_once_with(
            email="new@example.com", password="secret123", full_name="New User"
        )

    async def test_register_duplicate_email(self, client: AsyncClient, mock_auth_service: AsyncMock):
        """Регистрация с уже занятым email — 409."""
        mock_auth_service.register.side_effect = ValueError("User with this email already exists")

        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "taken@example.com",
                "password": "secret123",
                "full_name": "Duplicate",
            },
        )

        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    async def test_register_invalid_email(self, client: AsyncClient):
        """Невалидный email — 422."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "not-an-email",
                "password": "secret123",
                "full_name": "Bad Email",
            },
        )

        assert response.status_code == 422

    async def test_register_short_password(self, client: AsyncClient):
        """Слишком короткий пароль — 422."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example.com",
                "password": "12345",
                "full_name": "Short Pass",
            },
        )

        assert response.status_code == 422


class TestLogin:
    async def test_login_success(self, client: AsyncClient, mock_auth_service: AsyncMock):
        """Успешный логин — возвращает JWT."""
        mock_auth_service.authenticate.return_value = "fake.jwt.token"

        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "secret123"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["access_token"] == "fake.jwt.token"
        assert data["token_type"] == "bearer"

    async def test_login_invalid_credentials(self, client: AsyncClient, mock_auth_service: AsyncMock):
        """Неверные credentials — 401."""
        mock_auth_service.authenticate.side_effect = ValueError("Invalid email or password")

        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "wrong"},
        )

        assert response.status_code == 401
        assert "Invalid" in response.json()["detail"]


class TestMe:
    async def test_get_me(self, client: AsyncClient, customer_user: User):
        """GET /me возвращает текущего пользователя."""
        response = await client.get("/api/v1/auth/me")

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == customer_user.email
        assert data["full_name"] == customer_user.full_name
        assert data["role"] == "customer"
