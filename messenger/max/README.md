# Max Module

**Статус:** MOCK (возможен REAL)

## 1. Принцип действия

Модуль принимает HTTP-запросы с OTP-кодом и отправляет их через REST API мессенджера Max (Максимум) от VK. В REAL-режиме отправляет POST-запрос с токеном авторизации на сервер Max. Если токен не задан — MOCK-режим.

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **HTTP-клиент:** httpx (асинхронный)
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-max

# Посмотреть логи
docker compose logs -f messenger-max

# Остановить
docker compose stop messenger-max

# Перезапустить
docker compose restart messenger-max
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
  "message_id": "max_abc123"
}
```

Выход (MOCK):
```json
{
  "status": "success",
  "message_id": "mock_abc123",
  "warning": "MOCK-режим: задайте MAX_BOT_TOKEN в .env"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-max",
  "name": "Max",
  "mode": "mock"
}
```

## Переменные окружения

- `MAX_API_URL` — URL API сервера Max
- `MAX_BOT_TOKEN` — токен бота
