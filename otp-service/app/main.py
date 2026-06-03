# OTP-сервис — ядро двухфакторной аутентификации

import logging
import traceback
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from common.json_formatter import setup_logging

from routers.otp import router as otp_router

logger = setup_logging("otp-service")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("OTP Service запущен")
    yield
    logger.info("OTP Service остановлен")


app = FastAPI(
    title="2FA OTP Service",
    description="Генерация и проверка OTP-кодов с PBKDF2-хешированием",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(otp_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Необработанное исключение: {exc}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={"status": "error", "error": "internal_error", "message": "Внутренняя ошибка сервера"}
    )


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "otp-service"}
