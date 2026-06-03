# Генерация и проверка OTP-кодов с криптостойким PBKDF2-хешированием

import secrets
import hashlib
import logging
from datetime import datetime, timedelta, timezone
from config import OTP_LENGTH, OTP_TTL_SECONDS, PBKDF2_ITERATIONS, MAX_ATTEMPTS

logger = logging.getLogger("otp-service")


def generate_otp() -> tuple[str, str, str]:
    """
    Генерация криптостойкого 6-значного OTP-кода.

    Возвращает:
        tuple: (код_текстом, соль, хеш_кода)
    """
    # secrets.randbelow — криптостойкий ГСЧ, не Python random
    code = f"{secrets.randbelow(10 ** OTP_LENGTH):0{OTP_LENGTH}d}"
    # Соль: 64 hex-символа (32 байта)
    salt = secrets.token_hex(32)

    # PBKDF2-HMAC-SHA256 — стандартный алгоритм хеширования паролей
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        code.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS
    ).hex()

    # В лог пишется только префикс соли — сам код НИКОГДА не логируем
    logger.info(f"OTP сгенерирован (хеш залогирован)", extra={
        "event": "otp_generated",
        "salt_prefix": salt[:8]
    })

    return code, salt, hashed


def verify_otp(plain_code: str, salt: str, stored_hash: str) -> bool:
    """
    Проверка OTP-кода: хешируем введённый код с той же солью и сравниваем.

    Параметры:
        plain_code: 6 цифр, которые ввёл пользователь
        salt: Соль, сохранённая при генерации
        stored_hash: Хеш, сохранённый в БД

    Возвращает:
        bool: True — код верный, False — неверный
    """
    computed_hash = hashlib.pbkdf2_hmac(
        "sha256",
        plain_code.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS
    ).hex()
    return computed_hash == stored_hash


def get_otp_expiry() -> datetime:
    """Возвращает момент UTC, когда код станет недействительным."""
    return datetime.now(timezone.utc) + timedelta(seconds=OTP_TTL_SECONDS)
