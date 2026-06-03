# Яндекс Мессенджер Module

**Статус:** MOCK (возможен REAL)

## 1. Принцип действия

Модуль принимает HTTP-запросы с OTP-кодом и отправляет их через Bot API Яндекс Мессенджера. В REAL-режиме использует REST API Яндекс 360 для бизнеса. Если токен не задан — работает в MOCK-режиме (код логируется).

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **HTTP-клиент:** httpx (асинхронный)
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-yandex

# Посмотреть логи
docker compose logs -f messenger-yandex

# Остановить
docker compose stop messenger-yandex

# Перезапустить
docker compose restart messenger-yandex
```

## 4. Интерфейс взаимодействия

### POST `/send`

Вход:
```json
{
  "user_id": "user@yandex.ru",
  "message": "Ваш код подтверждения: 123456",
  "request_id": "abc123"
}
```

Выход (успех):
```json
{
  "status": "success",
  "message_id": "yandex_abc123"
}
```

Выход (MOCK):
```json
{
  "status": "success",
  "message_id": "mock_abc123",
  "warning": "MOCK-режим: задайте YANDEX_BOT_TOKEN в .env"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-yandex",
  "name": "Яндекс Мессенджер",
  "mode": "mock"
}
```

## Переменные окружения

- `YANDEX_API_URL` — URL Bot API Яндекс Мессенджера
- `YANDEX_BOT_TOKEN` — токен бота (Яндекс 360 для бизнеса)
