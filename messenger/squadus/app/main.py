"""Модуль отправки OTP-кодов через Squadus."""

import os
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel
import httpx

from common.json_formatter import setup_logging

SQUADUS_API_URL = os.getenv("SQUADUS_API_URL", "")
SQUADUS_BOT_TOKEN = os.getenv("SQUADUS_BOT_TOKEN", "")
IS_MOCK = not bool(SQUADUS_API_URL)

logger = setup_logging("messenger-squadus")


class SendRequest(BaseModel):
    user_id: str
    message: str
    request_id: str = "—"


@asynccontextmanager
async def lifespan(app: FastAPI):
    mode = "MOCK" if IS_MOCK else "REAL"
    logger.info(f"Squadus Module started in {mode} mode")
    yield
    logger.info(f"Squadus Module stopped")


app = FastAPI(
    title="Squadus Messenger Module",
    description="Sends OTP messages via Squadus",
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
                    extra={"messenger": "squadus", "request_id": body.request_id})
        return {"status": "success", "message_id": f"mock_{message_id}", "warning": "MOCK-режим: задайте переменные окружения в .env"}

    async with httpx.AsyncClient(timeout=20.0) as client:
        try:
            resp = await client.post(
                f"{SQUADUS_API_URL}/_matrix/client/v3/rooms/{body.user_id}/send/m.room.message",
                headers={"Authorization": f"Bearer {SQUADUS_BOT_TOKEN}"},
                json={"msgtype": "m.text", "body": body.message}
            )
            result = resp.json()
            logger.info(f"[{body.request_id}] Sent to {body.user_id}",
                        extra={"messenger": "squadus", "request_id": body.request_id})
            return {"status": "success", "message_id": message_id}
        except httpx.TimeoutException:
            return {"status": "error", "error": "timeout", "message": "Таймаут при отправке в Squadus"}
        except httpx.ConnectError:
            return {"status": "error", "error": "connection_error", "message": "Нет соединения с Squadus"}
        except httpx.RequestError as e:
            return {"status": "error", "error": "request_error", "message": str(e)}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "messenger-squadus", "name": "Squadus", "mode": "mock" if IS_MOCK else "real"}


@app.get("/api/squadus/bot-info")
async def squadus_bot_info():
    if IS_MOCK:
        return {"status": "mock", "message": "SQUADUS_API_URL не задан"}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{SQUADUS_API_URL}/_matrix/client/v3/account/whoami",
                headers={"Authorization": f"Bearer {SQUADUS_BOT_TOKEN}"}
            )
            if resp.status_code == 200:
                data = resp.json()
                return {"status": "ok", "bot_name": data.get("user_id", "Squadus Bot"), "bot_username": ""}
            return {"status": "error", "message": f"API вернул {resp.status_code}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/api/squadus/check-connection")
async def squadus_check_connection():
    if IS_MOCK:
        return {"status": "mock", "reachable": False}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{SQUADUS_API_URL}/_matrix/client/v3/account/whoami",
                headers={"Authorization": f"Bearer {SQUADUS_BOT_TOKEN}"}
            )
            return {"status": "ok", "reachable": resp.status_code < 500}
    except Exception:
        return {"status": "error", "reachable": False}
