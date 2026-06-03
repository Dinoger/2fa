# Пачка Module

**Статус:** MOCK (навсегда)

## 1. Принцип действия

Модуль принимает HTTP-запросы с OTP-кодом, но всегда работает в MOCK-режиме, так как у Пачки нет публичного Bot API для разработчиков. Все запросы логируются.

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-pachka

# Посмотреть логи
docker compose logs -f messenger-pachka

# Остановить
docker compose stop messenger-pachka

# Перезапустить
docker compose restart messenger-pachka
```

## 4. Интерфейс взаимодействия

### POST `/send`

Вход:
```json
{
  "user_id": "username",
  "message": "Ваш код подтверждения: 123456",
  "request_id": "abc123"
}
```

Выход (MOCK):
```json
{
  "status": "success",
  "message_id": "mock_abc123",
  "warning": "MOCK-режим: нет публичного Bot API"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-pachka",
  "name": "Пачка",
  "mode": "mock"
}
```

## Переменные окружения

Не требуются. Модуль всегда MOCK.
