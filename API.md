# API Reference

## Веб-приложение (`web-app`, порт 8080)

### Регистрация

```http
POST /api/register
Content-Type: application/json

{"username": "ivan", "password": "secret123"}
```

Ответ:
```json
{"status": "success", "user_id": 1}
```

### Вход

```http
POST /api/login
Content-Type: application/json

{"username": "ivan", "password": "secret123"}
```

Ответ:
```json
{"status": "success", "session_id": "uuid", "messengers": [...]}
```

### Привязка мессенджера

```http
POST /api/attach-messenger
Content-Type: application/json

{
  "session_id": "uuid",
  "messenger_type": "telegram",
  "messenger_user_id": "123456789"
}
```

### Отправка OTP

```http
POST /api/send-otp
Content-Type: application/json

{
  "session_id": "uuid",
  "messenger_id": "telegram"
}
```

### Проверка OTP

```http
POST /api/verify-otp
Content-Type: application/json

{
  "session_id": "uuid",
  "otp_code": "123456",
  "messenger_type": "telegram"
}
```

### Статус системы

```http
GET /api/system-status
```

Ответ:
```json
{
  "База данных": {"status": "healthy"},
  "Telegram": {"status": "healthy", "mode": "real", "bot_username": "..."},
  "VK Teams": {"status": "healthy", "mode": "real"},
  "Dialog": {"status": "healthy", "mode": "mock"},
  ...
}
```

### Режимы мессенджеров

```http
GET /api/messenger-mode
```

Ответ:
```json
{
  "telegram": {"mode": "real"},
  "vkteams": {"mode": "real"},
  "dialog": {"mode": "mock"},
  ...
}
```

---

## OTP-сервис (`otp-service`, порт 8002)

### Генерация OTP

```http
POST /api/otp/generate
Content-Type: application/json

{
  "user_id": 1,
  "messenger_type": "telegram",
  "messenger_user_id": "123456",
  "request_id": "abc123",
  "client_ip": "172.x.x.x"
}
```

### Проверка OTP

```http
POST /api/otp/verify
Content-Type: application/json

{
  "user_id": 1,
  "otp_code": "123456",
  "messenger_type": "telegram",
  "request_id": "abc123"
}
```

---

## Диспетчер (`messenger-dispatcher`, порт 8003)

### Отправка сообщения

```http
POST /send
Content-Type: application/json

{
  "messenger_type": "telegram",
  "user_id": "123456",
  "message": "Ваш код: 123456",
  "request_id": "abc123"
}
```

Диспетчер автоматически делает 3 попытки отправки с возрастающей задержкой (1с, 2с) при недоступности модуля.

---

## Модули мессенджеров (порты 8010–8028)

### Отправка

```http
POST /send
Content-Type: application/json

{
  "user_id": "получатель",
  "message": "текст сообщения",
  "request_id": "идентификатор запроса"
}
```

Успешный ответ (REAL):
```json
{"status": "success", "message_id": "abc12345"}
```

Успешный ответ (MOCK):
```json
{"status": "success", "message_id": "mock_abc12345", "warning": "MOCK-режим: задайте TOKEN в .env"}
```

Ошибка:
```json
{"status": "error", "error": "timeout", "message": "Таймаут при отправке"}
```

### Health check (все модули)

```http
GET /health
```

Ответ:
```json
{
  "status": "healthy",
  "service": "messenger-telegram",
  "name": "Telegram",
  "mode": "real"
}
```

### Bot info (Telegram, VK Teams, Яндекс, Max, Squadus)

```http
GET /api/{module}/bot-info
```

### Check connection (Telegram, VK Teams, Яндекс, Max, Squadus, eXpress, Compass)

```http
GET /api/{module}/check-connection
```

---

## TOTP (Google Authenticator)

### Настройка

```http
GET /api/totp/setup?session_id=uuid
```

Ответ:
```json
{
  "status": "success",
  "qr_code": "base64_encoded_png"
}
```

QR-код нужно отсканировать в приложении Google Authenticator.

### Подтверждение

```http
POST /api/totp/verify
Content-Type: application/json

{
  "session_id": "uuid",
  "code": "123456"
}
```

### Статус

```http
GET /api/totp/status?session_id=uuid
```

### Отключение

```http
POST /api/totp/disable
Content-Type: application/json

{"session_id": "uuid"}
```

### Проверка при логине

```http
POST /api/totp/login-verify
Content-Type: application/json

{"user_id": 1, "code": "123456"}
```
