# Email Module

**Статус:** REAL

## 1. Принцип действия

Модуль принимает HTTP-запросы с OTP-кодом и отправляет их через SMTP-сервер. Формирует HTML-письмо с кодом подтверждения. Если SMTP-сервер не задан — работает в MOCK-режиме (код выводится в логи контейнера).

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **SMTP:** smtplib (стандартная библиотека)
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-email

# Посмотреть логи
docker compose logs -f messenger-email

# Остановить
docker compose stop messenger-email

# Перезапустить
docker compose restart messenger-email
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
  "message_id": "smtp_abc123"
}
```

Выход (MOCK):
```json
{
  "status": "success",
  "message_id": "mock_abc123",
  "warning": "MOCK-режим: задайте SMTP_HOST в .env"
}
```

Выход (ошибка):
```json
{
  "status": "error",
  "error": "smtp_error",
  "message": "Не удалось подключиться к SMTP-серверу"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-email",
  "name": "Email",
  "mode": "real"
}
```

## Переменные окружения

- `SMTP_HOST` — SMTP-сервер (пусто = MOCK)
- `SMTP_PORT` — порт (587)
- `SMTP_USERNAME` — логин
- `SMTP_PASSWORD` — пароль приложения
- `SMTP_FROM` — адрес отправителя
- `SMTP_FROM_NAME` — имя отправителя
- `SMTP_SUBJECT` — тема письма
