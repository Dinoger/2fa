# SQLAlchemy-модели для базы данных двухфакторной аутентификации
# Таблицы: пользователи, OTP-коды, привязки мессенджеров, логи, ограничения частоты запросов.

from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from database import Base


# Пользователи системы: логин + дата регистрации
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# OTP-коды: хранятся в виде PBKDF2-хеша + соль, с TTL и счётчиком попыток
class OTpCode(Base):
    __tablename__ = "otp_codes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    code_hash = Column(String(255), nullable=False)       # PBKDF2-хеш кода
    salt = Column(String(255), nullable=False)            # Соль для хеширования
    ttl = Column(DateTime(timezone=True), nullable=False)  # Действителен до
    attempts_left = Column(Integer, default=3)            # Оставшиеся попытки ввода
    is_used = Column(Boolean, default=False)              # Флаг использования (защита от повторного применения)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# Аудит событий: логи каждого значимого действия (вход, отправка кода, ошибка и т.д.)
class AuthLog(Base):
    __tablename__ = "auth_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    event_type = Column(String(100), nullable=False)      # Тип события
    details = Column(JSON, default=dict)                  # Дополнительные данные в JSON
    ip_address = Column(String(45), nullable=True)        # IP-адрес пользователя
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# Ограничение частоты запросов (rate limiting): не более 3 генераций кода в минуту
class RateLimit(Base):
    __tablename__ = "rate_limits"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    endpoint = Column(String(50), nullable=False)         # Какой эндпоинт лимитируем
    request_count = Column(Integer, default=1)            # Сколько запросов сделано в окне
    window_start = Column(DateTime(timezone=True), nullable=False)  # Начало временного окна
