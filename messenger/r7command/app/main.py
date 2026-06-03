"""Модуль отправки OTP-кодов через Р7-Команда."""

import os
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel
import httpx

from common.json_formatter import setup_logging

R7_API_URL = os.getenv("R7_API_URL", "")
R7_BOT_TOKEN = os.getenv("R7_BOT_TOKEN", "")
IS_MOCK = not bool(R7_API_URL)

logger = setup_logging("messenger-r7command")


class SendRequest(BaseModel):
    user_id: str
    message: str
    request_id: str = "—"


@asynccontextmanager
async def lifespan(app: FastAPI):
    mode = "MOCK" if IS_MOCK else "REAL"
    logger.info(f"Р7-Команда Module started in {mode} mode")
    yield
    logger.info(f"Р7-Команда Module stopped")


app = FastAPI(
    title="Р7-Команда Messenger Module",
    description="Sends OTP messages via Р7-Команда",
    version="1.0.0",
    lifespan=lifespan,
)


@app.post("/send")
async def send_message(body: SendRequest):
    if not body.user_id or not body.message:
        return {"status": "error", "error": "invalid_payload", "message": "Missing required fields"}

    message_id = str(uuid.uuid4())[:8]

    if IS_MOCK:
        logger.info(f"[{body.request_id}] MOCK: to {body.user_id}: {body.message[:30]}...",
                    extra={"messenger": "r7command", "request_id": body.request_id})
        return {"status": "success", "message_id": f"mock_{message_id}", "warning": "MOCK-режим: задайте переменные окружения в .env"}

    async with httpx.AsyncClient(timeout=20.0) as client:
        try:
            resp = await client.post(
                f"{R7_API_URL}/api/v1/chat/postMessage",
                headers={"Authorization": f"Bearer {R7_BOT_TOKEN}"},
                json={"chatId": body.user_id, "text": body.message}
            )
            result = resp.json()
            logger.info(f"[{body.request_id}] Sent to {body.user_id}",
                        extra={"messenger": "r7command", "request_id": body.request_id})
            return {"status": "success", "message_id": message_id}
        except httpx.TimeoutException:
            return {"status": "error", "error": "timeout", "message": "Таймаут при отправке в Р7-Команда"}
        except httpx.ConnectError:
            return {"status": "error", "error": "connection_error", "message": "Нет соединения с Р7-Команда"}
        except httpx.RequestError as e:
            return {"status": "error", "error": "request_error", "message": str(e)}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "messenger-r7command", "name": "Р7-Команда", "mode": "mock" if IS_MOCK else "real"}
