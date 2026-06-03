# TrueConf Module

**Статус:** MOCK (возможен REAL)

## 1. Принцип действия

Модуль принимает HTTP-запросы с OTP-кодом и отправляет их через REST API платформы TrueConf. В REAL-режиме использует Bot API для отправки сообщений пользователям. Если не заданы URL и токен — MOCK-режим.

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **HTTP-клиент:** httpx (асинхронный)
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-trueconf

# Посмотреть логи
docker compose logs -f messenger-trueconf

# Остановить
docker compose stop messenger-trueconf

# Перезапустить
docker compose restart messenger-trueconf
```

## 4. Интерфейс взаимодействия

### POST `/send`

Вход:
```json
{
  "user_id": "user@trueconf-server.com",
  "message": "Ваш код подтверждения: 123456",
  "request_id": "abc123"
}
```

Выход (успех):
```json
{
  "status": "success",
  "message_id": "tc_abc123"
}
```

Выход (MOCK):
```json
{
  "status": "success",
  "message_id": "mock_abc123",
  "warning": "MOCK-режим: задайте TRUECONF_BOT_TOKEN в .env"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-trueconf",
  "name": "TrueConf",
  "mode": "mock"
}
```

## Переменные окружения

- `TRUECONF_API_URL` — URL API сервера TrueConf
- `TRUECONF_BOT_TOKEN` — токен бота
