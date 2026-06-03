# Compass Module

**Статус:** MOCK (возможен REAL)

## 1. Принцип действия

Модуль принимает HTTP-запросы с OTP-кодом и отправляет их через REST API платформы Compass. Для REAL-режима требуется URL сервера Compass и токен бота. Если не заданы — MOCK-режим.

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **HTTP-клиент:** httpx (асинхронный)
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-compass

# Посмотреть логи
docker compose logs -f messenger-compass

# Остановить
docker compose stop messenger-compass

# Перезапустить
docker compose restart messenger-compass
```

## 4. Интерфейс взаимодействия

### POST `/send`

Вход:
```json
{
  "user_id": "username_or_id",
  "message": "Ваш код подтверждения: 123456",
  "request_id": "abc123"
}
```

Выход (успех):
```json
{
  "status": "success",
  "message_id": "cmp_abc123"
}
```

Выход (MOCK):
```json
{
  "status": "success",
  "message_id": "mock_abc123",
  "warning": "MOCK-режим: задайте COMPASS_BOT_TOKEN в .env"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-compass",
  "name": "Compass",
  "mode": "mock"
}
```

## Переменные окружения

- `COMPASS_API_URL` — URL API сервера Compass
- `COMPASS_BOT_TOKEN` — токен бота
