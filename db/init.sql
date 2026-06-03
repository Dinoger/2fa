-- ==============================================================
-- Схема базы данных для системы двухфакторной аутентификации (2FA)
-- Инициализируется при первом запуске PostgreSQL через docker-entrypoint-initdb.d
-- ==============================================================

-- Расширение для криптографических функций (не обязательно, но полезно)
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Пользователи системы
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,          -- Логин, уникальный
    password_hash VARCHAR(255) NOT NULL,            -- bcrypt-хеш пароля
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Привязка пользователей к мессенджерам
-- Один пользователь может привязать несколько мессенджеров (telegram, vkteams, express, compass)
CREATE TABLE IF NOT EXISTS user_messengers (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    messenger_type VARCHAR(50) NOT NULL,            -- Тип: telegram, vkteams, express, compass, email, max, dialog, sberjazz, r7command, squadus, trueconf, roschat, yandex, pachka
    messenger_user_id VARCHAR(255) NOT NULL,        -- Идентификатор пользователя в этом мессенджере
    is_active BOOLEAN DEFAULT TRUE,                 -- Активна ли привязка
    is_primary BOOLEAN DEFAULT FALSE,               -- Основной мессенджер (для авто-выбора)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(user_id, messenger_type)                 -- Нельзя привязать один тип дважды
);

-- OTP-коды: хранятся в виде хеша (PBKDF2) + соль
-- Сам код в БД НЕ хранится, передаётся только единожды через мессенджер
CREATE TABLE IF NOT EXISTS otp_codes (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    code_hash VARCHAR(255) NOT NULL,                -- PBKDF2-хеш кода
    salt VARCHAR(255) NOT NULL,                     -- Соль для хеширования
    ttl TIMESTAMP WITH TIME ZONE NOT NULL,          -- До какого момента код действителен
    attempts_left INTEGER NOT NULL DEFAULT 3,       -- Сколько попыток ввода осталось
    is_used BOOLEAN NOT NULL DEFAULT FALSE,         -- Флаг использования (защита от повторного ввода)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Сессии пользователей (для веб-интерфейса)
CREATE TABLE IF NOT EXISTS sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id VARCHAR(255) UNIQUE NOT NULL,        -- UUID сессии
    is_active BOOLEAN DEFAULT TRUE,                 -- Активна ли сессия
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL    -- Срок истечения сессии
);

-- Ограничение частоты запросов (rate limiting)
-- Не более N запросов на генерацию кода в минуту
CREATE TABLE IF NOT EXISTS rate_limits (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    endpoint VARCHAR(100) NOT NULL,                 -- Какой эндпоинт лимитируем
    request_count INTEGER NOT NULL DEFAULT 1,       -- Сколько запросов сделано
    window_start TIMESTAMP WITH TIME ZONE NOT NULL, -- Начало минутного окна
    UNIQUE(user_id, endpoint, window_start)         -- Одна запись на пользователя/окно/эндпоинт
);

-- Журнал аудита: логи всех значимых событий (вход, генерация, проверка, ошибки)
CREATE TABLE IF NOT EXISTS auth_logs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,  -- NULL если пользователь удалён
    event_type VARCHAR(100) NOT NULL,           -- Тип события: login, otp_sent, otp_verified и т.д.
    details JSONB DEFAULT '{}',                 -- Дополнительные данные в JSON
    ip_address VARCHAR(45),                     -- IP-адрес пользователя
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- TOTP (Google Authenticator): секретный ключ для каждого пользователя
CREATE TABLE IF NOT EXISTS user_totp (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    secret VARCHAR(64) NOT NULL,              -- base32-секрет для TOTP
    is_active BOOLEAN NOT NULL DEFAULT FALSE,  -- Подтверждён ли (после первой верификации)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Индексы для ускорения частых запросов
CREATE INDEX idx_otp_codes_user ON otp_codes(user_id, is_used, ttl);          -- Поиск активных кодов
CREATE INDEX idx_auth_logs_user ON auth_logs(user_id);                        -- Логи по пользователю
CREATE INDEX idx_auth_logs_event ON auth_logs(event_type);                    -- Логи по типу события
CREATE INDEX idx_sessions_id ON sessions(session_id);                         -- Поиск сессии по UUID
CREATE INDEX idx_rate_limits_user ON rate_limits(user_id, endpoint, window_start);  -- Rate limiting
