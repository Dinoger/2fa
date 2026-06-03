import logging
import time
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
import httpx

from database import get_session
from models import OTpCode, AuthLog, RateLimit
from schemas import (
    GenerateOTPRequest, GenerateOTPResponse,
    VerifyOTPRequest, VerifyOTPResponse,
    ErrorResponse
)
from otp_generator import generate_otp, verify_otp, get_otp_expiry
from config import MAX_ATTEMPTS, OTP_TTL_SECONDS, DISPATCHER_URL, RATE_LIMIT_WINDOW, RATE_LIMIT_MAX, DISPATCHER_TIMEOUT

logger = logging.getLogger("otp-service")
router = APIRouter(prefix="/api/otp", tags=["OTP"])

# In-memory IP rate limiting: {ip: [timestamps]}
_ip_rate_limits: dict[str, list[float]] = {}
IP_RATE_LIMIT_MAX = 10
IP_RATE_LIMIT_WINDOW = 60


def _check_ip_rate_limit(ip_address: str) -> bool:
    if not ip_address:
        return True
    now = time.time()
    timestamps = _ip_rate_limits.get(ip_address, [])
    timestamps = [t for t in timestamps if now - t < IP_RATE_LIMIT_WINDOW]
    if len(timestamps) >= IP_RATE_LIMIT_MAX:
        return False
    timestamps.append(now)
    _ip_rate_limits[ip_address] = timestamps
    return True


async def check_rate_limit(db: AsyncSession, user_id: int) -> bool:
    now = datetime.now(timezone.utc)
    window_start = now.replace(second=0, microsecond=0)

    result = await db.execute(
        select(RateLimit).where(
            RateLimit.user_id == user_id,
            RateLimit.endpoint == "otp_generate",
            RateLimit.window_start == window_start
        )
    )
    record = result.scalar_one_or_none()

    if record:
        if record.request_count >= RATE_LIMIT_MAX:
            return False
        record.request_count += 1
    else:
        await db.execute(
            delete(RateLimit).where(
                RateLimit.user_id == user_id,
                RateLimit.endpoint == "otp_generate",
                RateLimit.window_start < window_start
            )
        )
        db.add(RateLimit(
            user_id=user_id,
            endpoint="otp_generate",
            request_count=1,
            window_start=window_start
        ))

    await db.flush()
    return True


async def _log_event(db: AsyncSession, user_id: int, event_type: str, details: dict):
    db.add(AuthLog(
        user_id=user_id,
        event_type=event_type,
        details=details
    ))
    await db.flush()


@router.post("/generate", response_model=GenerateOTPResponse | ErrorResponse)
async def generate_otp_endpoint(
    body: GenerateOTPRequest,
    db: AsyncSession = Depends(get_session)
):
    req_id = body.request_id or "—"

    if not await check_rate_limit(db, body.user_id):
        logger.warning(f"[{req_id}] Превышен лимит запросов для user {body.user_id}")
        await _log_event(db, body.user_id, "rate_limit_exceeded", {"messenger_type": body.messenger_type})
        return ErrorResponse(error="rate_limit", message="Превышен лимит запросов. Попробуйте через минуту.")

    if not _check_ip_rate_limit(body.client_ip):
        logger.warning(f"[{req_id}] Превышен IP-лимит: {body.client_ip}")
        return ErrorResponse(error="rate_limit", message="Превышен лимит запросов с этого IP. Попробуйте через минуту.")

    plain_code, salt, hashed = generate_otp()
    expiry = get_otp_expiry()

    await db.execute(
        update(OTpCode).where(
            OTpCode.user_id == body.user_id,
            OTpCode.is_used == False,
            OTpCode.ttl > datetime.now(timezone.utc)
        ).values(is_used=True)
    )

    otp_record = OTpCode(
        user_id=body.user_id,
        code_hash=hashed,
        salt=salt,
        ttl=expiry,
        attempts_left=MAX_ATTEMPTS,
        is_used=False
    )
    db.add(otp_record)
    await db.flush()

    message = f"Ваш код подтверждения: {plain_code}\nДействителен {OTP_TTL_SECONDS // 60} минут."

    async with httpx.AsyncClient(timeout=DISPATCHER_TIMEOUT) as client:
        try:
            resp = await client.post(
                DISPATCHER_URL,
                json={
                    "messenger_type": body.messenger_type,
                    "user_id": body.messenger_user_id,
                    "message": message,
                    "request_id": req_id
                }
            )
            dispatch_result = resp.json()
            logger.info(f"[{req_id}] OTP отправлен через {body.messenger_type}", extra={
                "event": "otp_sent",
                "request_id": req_id,
                "user_id": body.user_id,
                "messenger": body.messenger_type,
                "dispatch_status": dispatch_result.get("status")
            })
            if dispatch_result.get("status") != "success":
                error_msg = dispatch_result.get("message", "Неизвестная ошибка мессенджера")
                await _log_event(db, body.user_id, "otp_send_failed", {
                    "messenger_type": body.messenger_type,
                    "error": dispatch_result.get("error", "unknown"),
                    "message": error_msg
                })
                return ErrorResponse(
                    error=dispatch_result.get("error", "messenger_error"),
                    message=f"Ошибка мессенджера: {error_msg}"
                )
        except httpx.RequestError as e:
            logger.error(f"[{req_id}] Ошибка запроса к диспетчеру: {e}")
            await _log_event(db, body.user_id, "otp_send_failed", {
                "messenger_type": body.messenger_type,
                "error": str(e)
            })
            return ErrorResponse(error="dispatch_error", message=f"Ошибка отправки: {str(e)}")

    await _log_event(db, body.user_id, "otp_sent", {
        "messenger_type": body.messenger_type,
        "dispatch_status": dispatch_result.get("status")
    })

    return GenerateOTPResponse(
        status="success",
        message="Код подтверждения отправлен"
    )


@router.post("/verify", response_model=VerifyOTPResponse | ErrorResponse)
async def verify_otp_endpoint(
    body: VerifyOTPRequest,
    db: AsyncSession = Depends(get_session)
):
    req_id = body.request_id or "—"

    await db.execute(
        delete(OTpCode).where(
            OTpCode.user_id == body.user_id,
            OTpCode.ttl < datetime.now(timezone.utc)
        )
    )

    result = await db.execute(
        select(OTpCode).where(
            OTpCode.user_id == body.user_id,
            OTpCode.is_used == False,
            OTpCode.ttl > datetime.now(timezone.utc)
        ).order_by(OTpCode.created_at.desc()).limit(1)
    )
    otp_record = result.scalar_one_or_none()

    if not otp_record:
        logger.warning(f"[{req_id}] Код не найден или истёк для user {body.user_id}")
        await _log_event(db, body.user_id, "otp_verify_failed", {
            "reason": "not_found_or_expired",
            "messenger_type": body.messenger_type
        })
        return ErrorResponse(error="otp_not_found", message="Код не найден или истёк. Запросите новый код.")

    if otp_record.attempts_left <= 0:
        otp_record.is_used = True
        await db.flush()
        logger.warning(f"[{req_id}] Исчерпаны попытки для user {body.user_id}")
        await _log_event(db, body.user_id, "otp_verify_failed", {
            "reason": "attempts_exhausted",
            "messenger_type": body.messenger_type
        })
        return ErrorResponse(error="attempts_exhausted", message="Исчерпаны попытки ввода. Запросите новый код.")

    if verify_otp(body.otp_code, otp_record.salt, otp_record.code_hash):
        otp_record.is_used = True
        otp_record.attempts_left = 0
        await db.flush()
        logger.info(f"[{req_id}] Код успешно проверен для user {body.user_id}")
        await _log_event(db, body.user_id, "otp_verified", {
            "messenger_type": body.messenger_type
        })
        return VerifyOTPResponse(status="success", message="Код верный")
    else:
        otp_record.attempts_left -= 1
        await db.flush()
        remaining = otp_record.attempts_left
        logger.warning(f"[{req_id}] Неверный код для user {body.user_id}, осталось {remaining} попыток")
        await _log_event(db, body.user_id, "otp_verify_failed", {
            "reason": "wrong_code",
            "remaining_attempts": remaining,
            "messenger_type": body.messenger_type
        })
        if remaining == 0:
            otp_record.is_used = True
            await db.flush()
            return ErrorResponse(error="attempts_exhausted", message="Исчерпаны попытки ввода. Запросите новый код.")
        return ErrorResponse(
            error="invalid_otp",
            message=f"Неверный код. Осталось попыток: {remaining}"
        )
