# Squadus Module

**Статус:** MOCK (возможен REAL)

## 1. Принцип действия

Модуль принимает HTTP-запросы с OTP-кодом и отправляет их через Matrix-совместимый REST API платформы Squadus. Если не заданы URL и токен — MOCK-режим.

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **HTTP-клиент:** httpx (асинхронный)
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-squadus

# Посмотреть логи
docker compose logs -f messenger-squadus

# Остановить
docker compose stop messenger-squadus

# Перезапустить
docker compose restart messenger-squadus
```

## 4. Интерфейс взаимодействия

### POST `/send`

Вход:
```json
{
  "user_id": "@username:server.com",
  "message": "Ваш код подтверждения: 123456",
  "request_id": "abc123"
}
```

Выход (успех):
```json
{
  "status": "success",
  "message_id": "sqd_abc123"
}
```

Выход (MOCK):
```json
{
  "status": "success",
  "message_id": "mock_abc123",
  "warning": "MOCK-режим: задайте SQUADUS_BOT_TOKEN в .env"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-squadus",
  "name": "Squadus",
  "mode": "mock"
}
```

## Переменные окружения

- `SQUADUS_API_URL` — URL API сервера Squadus
- `SQUADUS_BOT_TOKEN` — токен бота
