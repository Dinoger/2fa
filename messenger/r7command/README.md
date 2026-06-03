# Р7-Команда Module

**Статус:** MOCK (возможен REAL)

## 1. Принцип действия

Модуль принимает HTTP-запросы с OTP-кодом и отправляет их через Mattermost-совместимый REST API платформы Р7-Команда. Если не заданы URL и токен — MOCK-режим.

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **HTTP-клиент:** httpx (асинхронный)
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-r7command

# Посмотреть логи
docker compose logs -f messenger-r7command

# Остановить
docker compose stop messenger-r7command

# Перезапустить
docker compose restart messenger-r7command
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
  "message_id": "r7_abc123"
}
```

Выход (MOCK):
```json
{
  "status": "success",
  "message_id": "mock_abc123",
  "warning": "MOCK-режим: задайте R7_BOT_TOKEN в .env"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-r7command",
  "name": "Р7-Команда",
  "mode": "mock"
}
```

## Переменные окружения

- `R7_API_URL` — URL API сервера Р7-Команда
- `R7_BOT_TOKEN` — токен бота
