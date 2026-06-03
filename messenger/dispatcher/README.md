# Messenger Dispatcher

**Статус:** Всегда работает (инфраструктура)

## 1. Принцип действия

Диспетчер сообщений — центральный маршрутизатор OTP-кодов. Принимает POST-запросы от OTP-сервиса, определяет целевой модуль мессенджера по полю `messenger_type` и перенаправляет запрос в соответствующий модуль. При недоступности модуля делает до 3 попыток отправки с экспоненциальной задержкой (1с, 2с).

## 2. Инструментальные средства

- **Язык:** Python 3.12
- **Веб-фреймворк:** FastAPI
- **HTTP-клиент:** httpx (асинхронный)
- **Логирование:** JSON-форматирование (common.json_formatter)
- **Контейнеризация:** Docker (python:3.12-slim)

## 3. Запуск и останов

```bash
# Собрать и запустить
docker compose up -d --build messenger-dispatcher

# Посмотреть логи
docker compose logs -f messenger-dispatcher

# Остановить
docker compose stop messenger-dispatcher

# Перезапустить
docker compose restart messenger-dispatcher
```

## 4. Интерфейс взаимодействия

### POST `/send`

Вход:
```json
{
  "messenger_type": "telegram",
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

Выход (модуль недоступен):
```json
{
  "status": "error",
  "error": "unreachable",
  "message": "Модуль telegram не отвечает после 3 попыток."
}
```

Выход (неподдерживаемый мессенджер):
```json
{
  "status": "error",
  "error": "unsupported_messenger",
  "message": "Мессенджер 'unknown' не поддерживается"
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "service": "messenger-dispatcher"
}
```

## Поддерживаемые мессенджеры

telegram, vkteams, express, compass, email, max, dialog, sberjazz, r7command, squadus, trueconf, roschat, yandex, pachka

## Переменные окружения

Нет (все URL модулей зашиты в коде).
