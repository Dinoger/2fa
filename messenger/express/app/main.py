"""Модуль отправки OTP-кодов через eXpress."""

import os
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel
import httpx

from common.json_formatter import setup_logging


EXPRESS_API_URL = os.getenv("EXPRESS_API_URL", "")
EXPRESS_BOT_TOKEN = os.getenv("EXPRESS_BOT_TOKEN", "")
IS_MOCK = not bool(EXPRESS_API_URL)

logger = setup_logging("messenger-express")


class SendRequest(BaseModel):
    user_id: str
    message: str
    request_id: str = "—"


@asynccontextmanager
async def lifespan(app: FastAPI):
    mode = "MOCK" if IS_MOCK else "REAL"
    logger.info(f"eXpress Module запущен в режиме {mode}")
    yield
    logger.info("eXpress Module остановлен")


app = FastAPI(
    title="eXpress Messenger Module",
    description="Отправляет OTP-сообщения через eXpress API",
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
        logger.info(f"[{req_id}] MOCK: отправлено пользователю eXpress {user_id}: {message[:30]}...",
                    extra={"messenger": "express", "request_id": body.request_id})
        return {
            "status": "success",
            "message_id": f"mock_{message_id}",
            "warning": "MOCK-режим: задайте EXPRESS_API_URL в .env"
        }

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.post(
                f"{EXPRESS_API_URL}/api/v1/messages",
                headers={
                    "Authorization": f"Bearer {EXPRESS_BOT_TOKEN}",
                    "Content-Type": "application/json"
                },
                json={
                    "recipient": user_id,
                    "text": message
                }
            )
            result = resp.json()

            if resp.status_code == 200:
                logger.info(f"[{req_id}] Сообщение отправлено пользователю eXpress {user_id}",
                            extra={"messenger": "express", "request_id": body.request_id})
                return {
                    "status": "success",
                    "message_id": result.get("id", message_id)
                }
            else:
                error_msg = result.get("error", "Неизвестная ошибка")
                logger.error(f"[{req_id}] Ошибка eXpress API: {error_msg}",
                             extra={"messenger": "express", "request_id": body.request_id})
                return {
                    "status": "error",
                    "error": "express_api_error",
                    "message": error_msg
                }

        except httpx.TimeoutException:
            return {
                "status": "error",
                "error": "timeout",
                "message": "eXpress API не отвечает"
            }
        except httpx.ConnectError:
            return {
                "status": "error",
                "error": "connection_error",
                "message": "Не удалось подключиться к eXpress API"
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
        "service": "messenger-express",
        "name": "eXpress",
        "mode": "mock" if IS_MOCK else "real"
    }


@app.get("/api/express/check-connection")
async def express_check_connection():
    if IS_MOCK:
        return {"status": "mock", "reachable": False}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{EXPRESS_API_URL}/health",
                headers={"Authorization": f"Bearer {EXPRESS_BOT_TOKEN}"}
            )
            return {"status": "ok", "reachable": resp.status_code < 500}
    except Exception:
        return {"status": "error", "reachable": False}


@app.post("/api/express/resolve-user")
async def express_resolve_user(payload: dict):
    if IS_MOCK:
        return {"status": "mock", "user_id": None, "hint": "Задайте EXPRESS_API_URL для реального резолва"}
    username = payload.get("username", "").strip().lstrip("@")
    if not username:
        return {"status": "error", "error": "empty_username", "message": "Username не указан"}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{EXPRESS_API_URL}/api/v1/users/resolve",
                params={"username": username},
                headers={"Authorization": f"Bearer {EXPRESS_BOT_TOKEN}"}
            )
            if resp.status_code == 200:
                data = resp.json()
                return {"status": "ok", "user_id": data.get("id") or data.get("userId")}
            return {"status": "error", "error": "not_found", "message": f"Пользователь {username} не найден"}
    except Exception as e:
        return {"status": "error", "error": "connection_error", "message": str(e)}
