"""Модуль отправки OTP-кодов через VK Teams."""

import os
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel
import httpx

from common.json_formatter import setup_logging


VKTEAMS_BOT_TOKEN = os.getenv("VKTEAMS_BOT_TOKEN", "")
VKTEAMS_API_URL = os.getenv("VKTEAMS_API_URL", "https://api.icq.net/bot/v1")
IS_MOCK = not bool(VKTEAMS_BOT_TOKEN)

logger = setup_logging("messenger-vkteams")

BOT_NICK = ""


class SendRequest(BaseModel):
    user_id: str
    message: str
    request_id: str = "—"


@asynccontextmanager
async def lifespan(app: FastAPI):
    global BOT_NICK
    mode = "MOCK" if IS_MOCK else "REAL"
    if not IS_MOCK:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{VKTEAMS_API_URL}/self/get",
                    params={"token": VKTEAMS_BOT_TOKEN}
                )
                data = resp.json()
                if data.get("ok"):
                    BOT_NICK = data.get("nick", "")
        except Exception:
            pass
    logger.info(f"VK Teams Module запущен в режиме {mode}", extra={"messenger": "vkteams"})
    yield
    logger.info("VK Teams Module остановлен", extra={"messenger": "vkteams"})


app = FastAPI(
    title="VK Teams Messenger Module",
    description="Отправляет OTP-сообщения через VK Teams Bot API",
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
        logger.info(f"[{req_id}] MOCK: отправлено пользователю VK Teams {user_id}: {message[:30]}...",
                    extra={"messenger": "vkteams", "request_id": req_id})
        return {
            "status": "success",
            "message_id": f"mock_{message_id}",
            "warning": "MOCK-режим: задайте VKTEAMS_BOT_TOKEN в .env"
        }

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(
                f"{VKTEAMS_API_URL}/messages/sendText",
                params={
                    "token": VKTEAMS_BOT_TOKEN,
                    "chatId": user_id,
                    "text": message
                }
            )
            result = resp.json()

            if result.get("ok"):
                logger.info(f"[{req_id}] Сообщение отправлено пользователю VK Teams {user_id}",
                            extra={"messenger": "vkteams", "request_id": req_id})
                return {
                    "status": "success",
                    "message_id": result.get("msgId", message_id)
                }
            else:
                error_msg = result.get("description", "Неизвестная ошибка")
                logger.error(f"[{req_id}] Ошибка VK Teams API: {error_msg}",
                             extra={"messenger": "vkteams", "request_id": req_id})
                return {
                    "status": "error",
                    "error": "vkteams_api_error",
                    "message": error_msg
                }

        except httpx.TimeoutException:
            return {
                "status": "error",
                "error": "timeout",
                "message": "VK Teams API не отвечает"
            }
        except httpx.ConnectError:
            return {
                "status": "error",
                "error": "connection_error",
                "message": "Не удалось подключиться к VK Teams API"
            }
        except httpx.RequestError as e:
            return {
                "status": "error",
                "error": "request_error",
                "message": str(e)
            }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "messenger-vkteams",
        "name": "VK Teams",
        "mode": "mock" if IS_MOCK else "real",
    }


@app.get("/api/vkteams/check-connection")
async def vkteams_check_connection():
    if IS_MOCK:
        return {"status": "mock", "reachable": False}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{VKTEAMS_API_URL}/self/get",
                params={"token": VKTEAMS_BOT_TOKEN}
            )
            return {"status": "ok", "reachable": resp.status_code < 500}
    except Exception:
        return {"status": "error", "reachable": False}


@app.get("/api/vkteams/bot-info")
async def vkteams_bot_info():
    if IS_MOCK:
        return {
            "status": "mock",
            "message": "VKTEAMS_BOT_TOKEN не задан",
            "instruction": "Создайте бота через @metabot в VK Teams и укажите токен в VKTEAMS_BOT_TOKEN"
        }
    return {
        "status": "ok",
        "bot_username": BOT_NICK,
        "bot_link": "",
        "instruction": f"Напишите боту @{BOT_NICK} любое сообщение, затем введите свой userId"
    }


@app.post("/api/vkteams/resolve-user")
async def vkteams_resolve_user(payload: dict):
    if IS_MOCK:
        return {"status": "mock", "user_id": None, "hint": "Задайте VKTEAMS_BOT_TOKEN для реального резолва"}
    username = payload.get("username", "").strip().lstrip("@")
    if not username:
        return {"status": "error", "error": "empty_username", "message": "Username не указан"}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{VKTEAMS_API_URL}/users/resolve",
                params={"token": VKTEAMS_BOT_TOKEN, "username": username}
            )
            if resp.status_code == 200:
                data = resp.json()
                return {"status": "ok", "user_id": data.get("userId") or data.get("id")}
            return {"status": "error", "error": "not_found", "message": f"Пользователь {username} не найден"}
    except Exception as e:
        return {"status": "error", "error": "connection_error", "message": str(e)}
