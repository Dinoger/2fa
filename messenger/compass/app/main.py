"""Модуль отправки OTP-кодов через Compass."""

import os
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel
import httpx

from common.json_formatter import setup_logging


COMPASS_API_URL = os.getenv("COMPASS_API_URL", "")
COMPASS_BOT_TOKEN = os.getenv("COMPASS_BOT_TOKEN", "")
IS_MOCK = not bool(COMPASS_API_URL)

logger = setup_logging("messenger-compass")


class SendRequest(BaseModel):
    user_id: str
    message: str
    request_id: str = "—"


@asynccontextmanager
async def lifespan(app: FastAPI):
    mode = "MOCK" if IS_MOCK else "REAL"
    logger.info(f"Compass Module запущен в режиме {mode}")
    yield
    logger.info("Compass Module остановлен")


app = FastAPI(
    title="Compass Messenger Module",
    description="Отправляет OTP-сообщения через Compass API",
    version="1.0.0",
    lifespan=lifespan
)


@app.post("/send")
async def send_message(body: SendRequest):
    user_id = body.user_id
    message = body.message
    req_id = body.request_id

    if not user_id or not message:
        return {
            "status": "error",
            "error": "invalid_payload",
            "message": "Не хватает обязательных полей: user_id, message"
        }

    message_id = str(uuid.uuid4())[:8]

    if IS_MOCK:
        logger.info(f"[{req_id}] MOCK: отправлено пользователю Compass {user_id}: {message[:30]}...",
                    extra={"messenger": "compass", "request_id": body.request_id})
        return {
            "status": "success",
            "message_id": f"mock_{message_id}",
            "warning": "MOCK-режим: задайте COMPASS_API_URL в .env"
        }

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.post(
                f"{COMPASS_API_URL}/v1/messages/send",
                headers={
                    "Authorization": f"Bearer {COMPASS_BOT_TOKEN}",
                    "Content-Type": "application/json"
                },
                json={
                    "to": user_id,
                    "text": message
                }
            )
            result = resp.json()

            if resp.status_code == 200:
                logger.info(f"[{req_id}] Сообщение отправлено пользователю Compass {user_id}",
                            extra={"messenger": "compass", "request_id": body.request_id})
                return {
                    "status": "success",
                    "message_id": result.get("message_id", message_id)
                }
            else:
                error_msg = result.get("error", "Неизвестная ошибка")
                logger.error(f"[{req_id}] Ошибка Compass API: {error_msg}",
                             extra={"messenger": "compass", "request_id": body.request_id})
                return {
                    "status": "error",
                    "error": "compass_api_error",
                    "message": error_msg
                }

        except httpx.TimeoutException:
            return {
                "status": "error",
                "error": "timeout",
                "message": "Compass API не отвечает"
            }
        except httpx.ConnectError:
            return {
                "status": "error",
                "error": "connection_error",
                "message": "Не удалось подключиться к Compass API"
            }
        except httpx.RequestError as e:
            return {
                "status": "error",
                "error": "connection_error",
                "message": str(e)
            }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "messenger-compass",
        "name": "Compass",
        "mode": "mock" if IS_MOCK else "real"
    }


@app.get("/api/compass/check-connection")
async def compass_check_connection():
    if IS_MOCK:
        return {"status": "mock", "reachable": False}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{COMPASS_API_URL}/health",
                headers={"Authorization": f"Bearer {COMPASS_BOT_TOKEN}"}
            )
            return {"status": "ok", "reachable": resp.status_code < 500}
    except Exception:
        return {"status": "error", "reachable": False}


@app.post("/api/compass/resolve-user")
async def compass_resolve_user(payload: dict):
    if IS_MOCK:
        return {"status": "mock", "user_id": None, "hint": "Задайте COMPASS_API_URL для реального резолва"}
    username = payload.get("username", "").strip().lstrip("@")
    if not username:
        return {"status": "error", "error": "empty_username", "message": "Username не указан"}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{COMPASS_API_URL}/v1/users/resolve",
                params={"username": username},
                headers={"Authorization": f"Bearer {COMPASS_BOT_TOKEN}"}
            )
            if resp.status_code == 200:
                data = resp.json()
                return {"status": "ok", "user_id": data.get("id") or data.get("userId")}
            return {"status": "error", "error": "not_found", "message": f"Пользователь {username} не найден"}
    except Exception as e:
        return {"status": "error", "error": "connection_error", "message": str(e)}
