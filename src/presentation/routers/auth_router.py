"""
Presentation Layer — Auth Router.

Эндпоинты: регистрация, логин (получение JWT), получение текущего пользователя.
Публичные маршруты: /register, /login.
Защищённые маршруты: /me (требует Bearer token).
"""

from fastapi import APIRouter, Depends, HTTPException, status

from src.application.dto.schemas import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from src.application.services.auth_service import AuthService
from src.domain.entities.models import User
from src.presentation.dependencies.deps import get_auth_service, get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Регистрация нового пользователя. Возвращает 409 если email занят."""
    try:
        user = await auth_service.register(
            email=body.email, password=body.password, full_name=body.full_name
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.value,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Аутентификация. Возвращает JWT access_token при успехе."""
    try:
        token = await auth_service.authenticate(email=body.email, password=body.password)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from exc

    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Получить данные текущего авторизованного пользователя."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role.value,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
    )
