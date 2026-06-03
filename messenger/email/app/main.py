"""Модуль отправки OTP-кодов через Email (SMTP)."""

import os
import asyncio
import logging
import re
import smtplib
import uuid
from email.mime.text import MIMEText
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel

from common.json_formatter import setup_logging

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", "noreply@2fa.local")
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "")
SMTP_SUBJECT = os.getenv("SMTP_SUBJECT", "Код подтверждения 2FA")
IS_MOCK = not bool(SMTP_HOST)

logger = setup_logging("messenger-email")

_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class SendRequest(BaseModel):
    user_id: str
    message: str
    request_id: str = "—"


@asynccontextmanager
async def lifespan(app: FastAPI):
    mode = "MOCK" if IS_MOCK else "REAL"
    if not IS_MOCK:
        from_addr = f"{SMTP_FROM_NAME} <{SMTP_FROM}>" if SMTP_FROM_NAME else SMTP_FROM
        logger.info(f"SMTP configured: {SMTP_HOST}:{SMTP_PORT} from={from_addr}")
    else:
        logger.info("SMTP not configured — MOCK mode (emails printed to logs)")
    logger.info(f"Email Module started in {mode} mode")
    yield
    logger.info("Email Module stopped")


def _build_html_body(code: str) -> str:
    spaced = " ".join(code)
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="margin:0;padding:0;font-family:Arial,Helvetica,sans-serif;background:#f5f5f5">
<table style="width:100%;max-width:480px;margin:40px auto;background:#fff;border-radius:8px">
<tr><td style="padding:32px 24px;text-align:center">
<h2 style="margin:0 0 8px;font-size:20px;color:#333">Двухфакторная аутентификация</h2>
<p style="margin:0 0 24px;font-size:14px;color:#777">Используйте код ниже для входа в систему</p>
<p style="margin:0;padding:16px 40px;background:#667eea;border-radius:6px;font-size:36px;font-weight:bold;font-family:Courier New,monospace;color:#fff">{spaced}</p>
<p style="margin:24px 0 0;font-size:12px;color:#999">Код действителен 5 минут. Никому не сообщайте этот код.</p>
</td></tr></table>
</body>
</html>"""


def _send_email(to_addr: str, subject: str, code: str) -> dict:
    from_addr = f"{SMTP_FROM_NAME} <{SMTP_FROM}>" if SMTP_FROM_NAME else SMTP_FROM
    msg = MIMEText(_build_html_body(code), "html", "utf-8")
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg["Subject"] = subject

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.starttls()
            if SMTP_USERNAME:
                server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.sendmail(SMTP_FROM, [to_addr], msg.as_string())
        return {"status": "success"}
    except smtplib.SMTPAuthenticationError:
        return {"status": "error", "error": "auth_failed", "message": "SMTP authentication failed"}
    except smtplib.SMTPRecipientsRefused:
        return {"status": "error", "error": "recipient_refused", "message": "Recipient address rejected"}
    except smtplib.SMTPException as e:
        return {"status": "error", "error": "smtp_error", "message": str(e)}
    except Exception as e:
        return {"status": "error", "error": "connection_error", "message": str(e)}


app = FastAPI(
    title="Email Messenger Module",
    description="Sends OTP messages via SMTP",
    version="1.0.0",
    lifespan=lifespan
)


@app.post("/send")
async def send_message(body: SendRequest):
    to_email = body.user_id.strip()
    message = body.message
    req_id = body.request_id

    if not to_email or not message:
        return {
            "status": "error",
            "error": "invalid_payload",
            "message": "Missing required fields: user_id (email), message"
        }

    if not _EMAIL_RE.match(to_email):
        return {
            "status": "error",
            "error": "invalid_email",
            "message": f"Invalid email address: {to_email}"
        }

    message_id = str(uuid.uuid4())[:8]

    if IS_MOCK:
        logger.info(f"[{req_id}] MOCK: email to {to_email}: {message[:60]}...",
                    extra={"messenger": "email", "request_id": req_id})
        return {
            "status": "success",
            "message_id": f"mock_{message_id}",
            "warning": "MOCK-режим: задайте SMTP_HOST в .env"
        }

    result = await asyncio.to_thread(_send_email, to_email, SMTP_SUBJECT, message)

    if result.get("status") == "success":
        logger.info(f"[{req_id}] Email sent to {to_email}",
                    extra={"messenger": "email", "request_id": req_id})
        return {"status": "success", "message_id": message_id}
    else:
        logger.error(f"[{req_id}] Email error for {to_email}: {result.get('message')}",
                     extra={"messenger": "email", "request_id": req_id})
        return result


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "messenger-email",
        "name": "Email",
        "mode": "mock" if IS_MOCK else "real"
    }
