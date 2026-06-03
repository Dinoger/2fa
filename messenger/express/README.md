# eXpress Module

**Статус:** MOCK (возможен REAL)

## 1. Принцип действия

Модуль принимает HTTP-запросы с OTP-кодом и отправляет их через REST API платформы eXpress. Аутентификация по Bearer-токену. Если токен не задан — MOCK-режим (код в логах).

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **HTTP-клиент:** httpx (асинхронный)
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-express

# Посмотреть логи
docker compose logs -f messenger-express

# Остановить
docker compose stop messenger-express

# Перезапустить
docker compose restart messenger-express
```

## 4. Интерфейс взаимодействия

### POST `/send`

Вход:
```json
{
  "user_id": "user@example.com",
  "message": "Ваш код подтверждения: 123456",
  "request_id": "abc123"
}
```

Выход (успех):
```json
{
  "status": "success",
  "message_id": "exp_abc123"
}
```

Выход (MOCK):
```json
{
  "status": "success",
  "message_id": "mock_abc123",
  "warning": "MOCK-режим: задайте EXPRESS_BOT_TOKEN в .env"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-express",
  "name": "eXpress",
  "mode": "mock"
}
```

## Переменные окружения

- `EXPRESS_API_URL` — URL API сервера eXpress
- `EXPRESS_BOT_TOKEN` — токен бота
