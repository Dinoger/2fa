# Telegram Module

**Статус:** REAL

## 1. Принцип действия

Модуль принимает HTTP-запросы с OTP-кодом и отправляет их через Telegram Bot API (api.telegram.org). При запуске верифицирует токен через метод getMe и определяет username бота. Если токен не задан — работает в MOCK-режиме (код логируется, не отправляется).

Пользователь должен предварительно написать боту команду /start, чтобы бот мог отправлять ему сообщения.

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **HTTP-клиент:** httpx (асинхронный)
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-telegram

# Посмотреть логи
docker compose logs -f messenger-telegram

# Остановить
docker compose stop messenger-telegram

# Перезапустить
docker compose restart messenger-telegram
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
  "message_id": "42"
}
```

Выход (MOCK):
```json
{
  "status": "success",
  "message_id": "mock_abc123",
  "warning": "MOCK-режим: задайте TELEGRAM_BOT_TOKEN в .env"
}
```

Выход (ошибка):
```json
{
  "status": "error",
  "error": "telegram_api_error",
  "message": "бот не найден"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-telegram",
  "name": "Telegram",
  "mode": "real"
}
```

### GET `/api/telegram/bot-info`

Возвращает информацию о боте: статус, username, инструкцию для пользователя.

### GET `/api/telegram/check-connection`

Проверяет доступность Telegram Bot API.

## Переменные окружения

- `TELEGRAM_BOT_TOKEN` — токен бота (обязательно для REAL-режима)
