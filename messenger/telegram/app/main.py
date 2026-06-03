"""Модуль отправки OTP-кодов через Telegram."""

import os
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel
import httpx

from common.json_formatter import setup_logging

# --- Настройки ---
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}" if TELEGRAM_BOT_TOKEN else ""
IS_MOCK = not bool(TELEGRAM_BOT_TOKEN)

BOT_USERNAME = ""
BOT_LINK = ""

logger = setup_logging("messenger-telegram")


class SendRequest(BaseModel):
    user_id: str
    message: str
    request_id: str = "—"


@asynccontextmanager
async def lifespan(app: FastAPI):
    global BOT_USERNAME, BOT_LINK
    mode = "MOCK" if IS_MOCK else "REAL"
    if not IS_MOCK:
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(f"{TELEGRAM_API_URL}/getMe")
                result = resp.json()
                if result.get("ok"):
                    BOT_USERNAME = result["result"]["username"]
                    BOT_LINK = f"https://t.me/{BOT_USERNAME}"
                    logger.info(f"Bot @{BOT_USERNAME} verified",
                                extra={"messenger": "telegram", "request_id": "—"})
                else:
                    logger.error(f"Telegram API error: {result.get('description', 'unknown')}",
                                 extra={"messenger": "telegram", "request_id": "—"})
        except httpx.ConnectError:
            logger.error("Cannot connect to api.telegram.org — проверьте интернет и DNS в Docker",
                         extra={"messenger": "telegram", "request_id": "—"})
        except httpx.TimeoutException:
            logger.error("Timeout connecting to api.telegram.org — проверьте интернет в Docker",
                         extra={"messenger": "telegram", "request_id": "—"})
        except Exception as e:
            logger.error(f"Failed to verify bot token: {type(e).__name__}: {e}",
                         extra={"messenger": "telegram", "request_id": "—"})
    logger.info(f"Telegram Module started in {mode} mode",
                extra={"messenger": "telegram", "request_id": "—"})
    yield
    logger.info("Telegram Module stopped",
                extra={"messenger": "telegram", "request_id": "—"})


app = FastAPI(
    title="Telegram Messenger Module",
    description="Модуль отправки OTP-кодов через Telegram",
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
            "message": "Missing required fields: user_id, message"
        }

    message_id = str(uuid.uuid4())[:8]

    if IS_MOCK:
        logger.info(f"[{req_id}] MOCK: Sent to {user_id}: {message[:30]}...",
                    extra={"messenger": "telegram", "request_id": req_id})
        return {
            "status": "success",
            "message_id": f"mock_{message_id}",
            "warning": "MOCK-режим: задайте TELEGRAM_BOT_TOKEN в .env"
        }

    async with httpx.AsyncClient(timeout=20.0) as client:
        try:
            resp = await client.post(
                f"{TELEGRAM_API_URL}/sendMessage",
                json={
                    "chat_id": user_id,
                    "text": message
                }
            )
            result = resp.json()

            if result.get("ok"):
                real_msg_id = result["result"]["message_id"]
                logger.info(f"[{req_id}] Sent to Telegram user {user_id}, msg_id={real_msg_id}",
                            extra={"messenger": "telegram", "request_id": req_id})
                return {
                    "status": "success",
                    "message_id": str(real_msg_id)
                }
            else:
                error_desc = result.get("description", "Unknown error")
                logger.error(f"[{req_id}] Telegram API error: {error_desc}",
                             extra={"messenger": "telegram", "request_id": req_id})
                return {
                    "status": "error",
                    "error": "telegram_api_error",
                    "message": error_desc
                }

        except httpx.TimeoutException:
            return {
                "status": "error",
                "error": "timeout",
                "message": "Telegram API не отвечает. Проверьте, есть ли интернет у Docker."
            }
        except httpx.ConnectError:
            return {
                "status": "error",
                "error": "connection_error",
                "message": "Нет соединения с api.telegram.org. Проверьте DNS и интернет в Docker."
            }
        except httpx.RequestError as e:
            return {
                "status": "error",
                "error": "connection_error",
                "message": str(e)
            }


@app.get("/api/telegram/bot-info")
async def bot_info():
    if IS_MOCK:
        return {
            "status": "mock",
            "message": "TELEGRAM_BOT_TOKEN не задан",
            "instruction": "Получите токен у @BotFather и укажите в TELEGRAM_BOT_TOKEN"
        }
    if not BOT_USERNAME:
        return {
            "status": "unreachable",
            "message": "Токен задан, но нет соединения с api.telegram.org",
            "instruction": "Проверьте интернет в Docker-контейнере"
        }
    return {
        "status": "ok",
        "bot_username": BOT_USERNAME,
        "bot_link": BOT_LINK,
        "instruction": f"Напишите боту @{BOT_USERNAME} команду /start, затем введите свой chat_id"
    }


@app.post("/api/telegram/resolve-chat-id")
async def resolve_chat_id(payload: dict):
    """
    Определяет chat_id пользователя.
    Если передан числовой ID — возвращает как есть.
    Если передан @username — ищет в getUpdates.
    """
    if IS_MOCK:
        return {"status": "mock", "chat_id": None}

    raw = payload.get("username", "").strip().lstrip("@")
    if not raw:
        return {"status": "error", "error": "missing_username", "message": "Укажите username или chat_id"}

    if raw.isdigit():
        return {
            "status": "found",
            "chat_id": raw,
            "chat_type": "private",
            "hint": f"Chat_ID: {raw}"
        }

    username = raw.lower()

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(f"{TELEGRAM_API_URL}/getUpdates", params={"timeout": 0})
            result = resp.json()
            if not result.get("ok"):
                return {"status": "error", "error": "api_error", "message": result.get("description"), "hint": "Ошибка Telegram API. Проверьте TELEGRAM_BOT_TOKEN в .env"}

            for update in result.get("result", []):
                msg = update.get("message", {})
                chat = msg.get("chat", {})
                msg_username = chat.get("username", "").lower()
                if msg_username == username:
                    return {
                        "status": "found",
                        "chat_id": str(chat["id"]),
                        "chat_type": chat.get("type", "unknown"),
                        "hint": f"Ваш chat_id: {chat['id']}"
                    }
            return {"status": "not_found", "chat_id": None, "hint": f"Бот не получил сообщений от @{username}. Напишите боту /start"}
        except Exception as e:
            return {"status": "error", "error": str(e)}


@app.get("/api/telegram/check-connection")
async def check_connection():
    if IS_MOCK:
        return {"status": "mock", "reachable": False, "message": "Токен не задан"}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{TELEGRAM_API_URL}/getMe")
            result = resp.json()
            if result.get("ok"):
                return {"status": "ok", "reachable": True, "bot": result["result"]["username"]}
            return {"status": "error", "reachable": True, "message": result.get("description")}
    except httpx.ConnectError:
        return {"status": "error", "reachable": False, "message": "Нет соединения с api.telegram.org (DNS/интернет)"}
    except httpx.TimeoutException:
        return {"status": "error", "reachable": False, "message": "Таймаут соединения с api.telegram.org"}
    except Exception as e:
        return {"status": "error", "reachable": False, "message": str(e)}


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "messenger-telegram",
        "name": "Telegram",
        "mode": "mock" if IS_MOCK else "real",
        "bot_username": BOT_USERNAME if not IS_MOCK else None,
    }
