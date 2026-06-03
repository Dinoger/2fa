"""Модуль отправки OTP-кодов через SberJazz. Публичного API нет — только MOCK."""

import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel

from common.json_formatter import setup_logging

logger = setup_logging("messenger-sberjazz")


class SendRequest(BaseModel):
    user_id: str
    message: str
    request_id: str = "—"


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("SberJazz Module started in MOCK-режиме (нет публичного API)")
    yield
    logger.info("SberJazz Module stopped")


app = FastAPI(
    title="SberJazz Messenger Module",
    description="Sends OTP messages via SberJazz (MOCK only — no public API)",
    version="1.0.0",
    lifespan=lifespan,
)


@app.post("/send")
async def send_message(body: SendRequest):
    message_id = str(uuid.uuid4())[:8]
    logger.info(f"[{body.request_id}] MOCK: to {body.user_id}: {body.message[:30]}...",
                extra={"messenger": "sberjazz", "request_id": body.request_id})
    return {
        "status": "success",
        "message_id": f"mock_{message_id}",
        "warning": "MOCK-режим: у SberJazz нет публичного Bot API",
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "messenger-sberjazz", "name": "SberJazz", "mode": "mock"}
