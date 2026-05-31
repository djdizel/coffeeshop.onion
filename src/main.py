"""
FastAPI Application — точка входа.

Создаёт экземпляр FastAPI, подключает роутеры.
Запуск: uvicorn src.main:app --reload
Swagger UI: http://localhost:8000/docs
"""

from fastapi import FastAPI

from src.presentation.routers.auth_router import router as auth_router
from src.presentation.routers.menu_router import router as menu_router
from src.presentation.routers.order_router import router as order_router

app = FastAPI(
    title="Кафе-кондитерская API",
    description="REST API для кафе-кондитерской — Onion Architecture",
    version="1.0.0",
)

# ─── Подключение роутеров с версионным префиксом ──────────────────────────────

app.include_router(auth_router, prefix="/api/v1")
app.include_router(menu_router, prefix="/api/v1")
app.include_router(order_router, prefix="/api/v1")


@app.get("/health", tags=["Health"])
async def health_check():
    """Проверка работоспособности сервиса."""
    return {"status": "ok"}
