"""Модуль отправки OTP-кодов через TrueConf."""

import os
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel
import httpx

from common.json_formatter import setup_logging

TRUECONF_API_URL = os.getenv("TRUECONF_API_URL", "")
TRUECONF_BOT_TOKEN = os.getenv("TRUECONF_BOT_TOKEN", "")
IS_MOCK = not bool(TRUECONF_API_URL)

logger = setup_logging("messenger-trueconf")


class SendRequest(BaseModel):
    user_id: str
    message: str
    request_id: str = "—"


@asynccontextmanager
async def lifespan(app: FastAPI):
    mode = "MOCK" if IS_MOCK else "REAL"
    logger.info(f"TrueConf Module started in {mode} mode")
    yield
    logger.info(f"TrueConf Module stopped")


app = FastAPI(
    title="TrueConf Messenger Module",
    description="Sends OTP messages via TrueConf",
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
                    extra={"messenger": "trueconf", "request_id": body.request_id})
        return {"status": "success", "message_id": f"mock_{message_id}", "warning": "MOCK-режим: задайте переменные окружения в .env"}

    async with httpx.AsyncClient(timeout=20.0) as client:
        try:
            resp = await client.post(
                f"{TRUECONF_API_URL}/api/v1/messages",
                headers={"Authorization": f"Bearer {TRUECONF_BOT_TOKEN}"},
                json={"to": body.user_id, "text": body.message}
            )
            result = resp.json()
            logger.info(f"[{body.request_id}] Sent to {body.user_id}",
                        extra={"messenger": "trueconf", "request_id": body.request_id})
            return {"status": "success", "message_id": message_id}
        except httpx.TimeoutException:
            return {"status": "error", "error": "timeout", "message": "Таймаут при отправке в TrueConf"}
        except httpx.ConnectError:
            return {"status": "error", "error": "connection_error", "message": "Нет соединения с TrueConf"}
        except httpx.RequestError as e:
            return {"status": "error", "error": "request_error", "message": str(e)}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "messenger-trueconf", "name": "TrueConf", "mode": "mock" if IS_MOCK else "real"}
