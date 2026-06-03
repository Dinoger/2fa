# VK Teams Module

**Статус:** REAL

## 1. Принцип действия

Модуль принимает HTTP-запросы с OTP-кодом и отправляет их через VK Teams Bot API (api.icq.net). Использует GET-запросы с query-параметрами. При запуске верифицирует токен. Если токен не задан — работает в MOCK-режиме.

Пользователь должен первым написать боту в VK Teams, иначе API возвращает Permission denied.

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **HTTP-клиент:** httpx (асинхронный)
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-vkteams

# Посмотреть логи
docker compose logs -f messenger-vkteams

# Остановить
docker compose stop messenger-vkteams

# Перезапустить
docker compose restart messenger-vkteams
```

## 4. Интерфейс взаимодействия

### POST `/send`

Вход:
```json
{
  "user_id": "123456789",
  "message": "Ваш код подтверждения: 123456",
  "request_id": "abc123"
}
```

Выход (успех):
```json
{
  "status": "success",
  "message_id": "msg12345"
}
```

Выход (MOCK):
```json
{
  "status": "success",
  "message_id": "mock_abc123",
  "warning": "MOCK-режим: задайте VKTEAMS_BOT_TOKEN в .env"
}
```

Выход (ошибка):
```json
{
  "status": "error",
  "error": "permission_denied",
  "message": "Пользователь не писал боту"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-vkteams",
  "name": "VK Teams",
  "mode": "real"
}
```

## Переменные окружения

- `VKTEAMS_BOT_TOKEN` — токен бота (обязательно)
- `VKTEAMS_API_URL` — URL API (по умолчанию `https://api.icq.net/bot/v1`)
