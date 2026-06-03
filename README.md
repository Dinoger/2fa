# 2FA System

Многосервисная система двухфакторной аутентификации (2FA) с поддержкой 14 мессенджеров и Google Authenticator (TOTP).

## Архитектура

```
┌──────────────┐     ┌───────────┐     ┌──────────────────┐
│   Браузер    │────▶│  web-app  │────▶│   otp-service    │
│  (HTML/JS)   │     │ (FastAPI) │     │  (PBKDF2 + БД)   │
└──────────────┘     │  :8080    │     │    :8002         │
                     └─────┬─────┘     └────────┬─────────┘
                           │                    │
                           │           ┌────────▼─────────┐
                           │           │  messenger-      │
                           └──────────▶│  dispatcher      │
                                       │  :8003           │
                                       └────────┬─────────┘
                                                │
                    ┌───────────────────────────┼───────────────────────────┐
                    │                           │                           │
              ┌─────▼──────┐             ┌──────▼────────┐         ┌────────▼──────┐
              │  telegram  │             │   vkteams     │         │    email      │
              │  :8010     │             │   :8011       │         │    :8014      │
              │  REAL      │             │   REAL        │         │    REAL       │
              └────────────┘             └───────────────┘         └───────────────┘
              ┌────────────┐             ┌───────────────┐         ┌───────────────┐
              │  express   │             │   compass     │         │     max       │
              │  :8012     │             │   :8013       │         │    :8020      │
              │  MOCK/REAL │             │   MOCK/REAL   │         │   MOCK/REAL   │
              └────────────┘             └───────────────┘         └───────────────┘
              ┌────────────┐             ┌───────────────┐         ┌───────────────┐
              │  r7command │             │   squadus     │         │   trueconf    │
              │  :8023     │             │   :8024       │         │    :8025      │
              │  MOCK/REAL │             │   MOCK/REAL   │         │   MOCK/REAL   │
              └────────────┘             └───────────────┘         └───────────────┘
              ┌────────────┐             ┌───────────────┐         ┌───────────────┐
              │   yandex   │             │   dialog      │         │   sberjazz    │
              │  :8027     │             │   :8021       │         │    :8022      │
              │  MOCK/REAL │             │   MOCK-only   │         │   MOCK-only   │
              └────────────┘             └───────────────┘         └───────────────┘
              ┌────────────┐             ┌───────────────┐
              │  roschat   │             │    pachka     │
              │  :8026     │             │    :8028      │
              │  MOCK-only │             │   MOCK-only   │
              └────────────┘             └───────────────┘
```

### Компоненты

| Сервис | Порт | Назначение |
|--------|------|-----------|
| `postgres` | 5432 | База данных (PostgreSQL 16) |
| `otp-service` | 8002 | Генерация и проверка OTP-кодов |
| `messenger-dispatcher` | 8003 | Маршрутизация сообщений в модули |
| `messenger-telegram` | 8010 | Отправка через Telegram Bot API |
| `messenger-vkteams` | 8011 | Отправка через VK Teams Bot API |
| `messenger-express` | 8012 | Отправка через eXpress |
| `messenger-compass` | 8013 | Отправка через Compass |
| `messenger-email` | 8014 | Отправка через SMTP (Email) |
| `messenger-max` | 8020 | Отправка через Max (Максимум) |
| `messenger-dialog` | 8021 | Dialog (MOCK, нет API) |
| `messenger-sberjazz` | 8022 | SberJazz (MOCK, нет API) |
| `messenger-r7command` | 8023 | Отправка через Р7-Команда |
| `messenger-squadus` | 8024 | Отправка через Squadus |
| `messenger-trueconf` | 8025 | Отправка через TrueConf |
| `messenger-roschat` | 8026 | Росчат (MOCK, нет API) |
| `messenger-yandex` | 8027 | Отправка через Яндекс Мессенджер |
| `messenger-pachka` | 8028 | Пачка (MOCK, нет API) |
| `web-app` | 8080 | Веб-интерфейс |

## Быстрый старт

```bash
# 1. Клонировать и настроить
cp .env.example .env
# отредактировать .env — указать токены мессенджеров

# 2. Запустить
docker compose up -d

# 3. Открыть в браузере
# http://localhost:8080
```

## Статусы мессенджеров

Каждый модуль может находиться в одном из трёх состояний:

| Статус | Описание |
|--------|----------|
| **REAL** | Токен/API заданы, модуль отправляет реальные сообщения |
| **MOCK** | Токен не задан — код логируется, но не отправляется |
| **MOCK-only** | Нет публичного Bot API — модуль всегда в MOCK |

**REAL (работают сейчас):**
- Telegram — токен задан, но Docker не имеет доступа к `api.telegram.org`
- VK Teams — токен задан, требуется первое сообщение от пользователя
- Email — SMTP Gmail настроен, письма отправляются

**MOCK с возможностью REAL** (нужен корпоративный аккаунт/сервер):
- Яндекс, Max, eXpress, Compass, Р7-Команда, Squadus, TrueConf

**MOCK навсегда** (нет публичного API):
- Dialog, SberJazz, Росчат, Пачка

## Обзор платформ

Сравнительный анализ мессенджеров по требованиям задания: наличие в реестре отечественного ПО, сертификация ФСТЭК, функциональные возможности и безопасность.

| Платформа | Реестр ПО | ФСТЭК | Bot API | Тип развёртывания | Поддержка 2FA |
|-----------|-----------|-------|---------|-------------------|:-------------:|
| Telegram | Нет (зарубежное) | Нет | Полноценный (HTTP) | Облачный | ✅ |
| VK Teams | ✅ (Приказ Минцифры) | ✅ | Полноценный (HTTP) | Облачный / On-premise | ✅ |
| eXpress | ✅ | ✅ | REST API | On-premise / Облачный | ✅ |
| Compass | ✅ (АО «Нетрика») | — | REST API | On-premise | ✅ |
| Max | ✅ (VK) | ✅ | REST API | On-premise / Облачный | ✅ |
| Dialog | ✅ | ✅ | Нет публичного | On-premise | ⚠️ MOCK |
| SberJazz | ✅ (Сбер) | ✅ | Нет публичного | Облачный / On-premise | ⚠️ MOCK |
| Р7-Команда | ✅ | ✅ (сертификат) | Mattermost API | On-premise | ✅ |
| Squadus | ✅ | — | Matrix API | On-premise | ✅ |
| TrueConf | ✅ | ✅ (№ 4066) | REST API | On-premise | ✅ |
| Росчат | ✅ (Ростелеком) | — | Нет публичного | On-premise | ⚠️ MOCK |
| Яндекс Мессенджер | ✅ (Яндекс) | — | Bot API (Яндекс 360) | Облачный (бизнес) | ✅ |
| Пачка | ✅ | ✅ | Нет публичного | On-premise | ⚠️ MOCK |
| Email (SMTP) | — | — | SMTP (стандарт) | — | ✅ |

**Условные обозначения:**
- ✅ — поддерживается / присутствует
- ⚠️ — только MOCK-режим (нет публичного API для ботов)
- — — информация не найдена в открытых источниках

### Характеристики безопасности

| Платформа | Сквозное шифрование | Аудит | 2FA встроенная | On-premise |
|-----------|:-------------------:|:-----:|:--------------:|:----------:|
| Telegram | ✅ (секретные чаты) | ❌ | ✅ | ❌ |
| VK Teams | ✅ | ✅ | ✅ | ✅ |
| eXpress | ✅ | ✅ | ✅ | ✅ |
| Compass | ✅ | ✅ | ✅ | ✅ |
| Max | ✅ | ✅ | ✅ | ✅ |
| Dialog | ✅ | ✅ | ✅ | ✅ |
| SberJazz | ✅ | ✅ | ✅ | ✅ |
| Р7-Команда | ✅ | ✅ | ✅ | ✅ |
| Squadus | ✅ (Matrix) | ✅ | ✅ | ✅ |
| TrueConf | ✅ | ✅ | ✅ | ✅ |
| Росчат | ✅ | ✅ | ✅ | ✅ |
| Яндекс Мессенджер | ✅ | ✅ | ✅ | ❌ (только облако) |
| Пачка | ✅ | ✅ | ✅ | ✅ |

*Примечание: данные о сертификации ФСТЭК и регистрации в реестре отечественного ПО приведены по состоянию на 2025–2026 гг. Актуальный статус рекомендуется проверять на сайте reestr.digital.gov.ru и в реестре ФСТЭК.*

## API Endpoints

### Веб-приложение (`web-app`)

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/` | HTML-страница входа |
| POST | `/api/register` | Регистрация пользователя |
| POST | `/api/login` | Вход, создание сессии |
| POST | `/api/attach-messenger` | Привязка мессенджера к пользователю |
| POST | `/api/detach-messenger` | Отвязка мессенджера |
| POST | `/api/send-otp` | Отправить OTP-код |
| POST | `/api/verify-otp` | Проверить OTP-код |
| GET | `/api/user-messengers` | Список привязанных мессенджеров |
| GET | `/api/logout/{session_id}` | Выход из системы |
| GET | `/api/system-status` | Статус всех сервисов |
| GET | `/api/messenger-mode` | Режим каждого мессенджера (MOCK/REAL) |
| GET | `/api/totp/setup` | Настройка TOTP (Google Authenticator) |
| POST | `/api/totp/verify` | Подтверждение TOTP |
| GET | `/api/totp/status` | Статус TOTP |
| POST | `/api/totp/disable` | Отключение TOTP |
| POST | `/api/totp/login-verify` | Проверка TOTP при логине |
| GET | `/api/{messenger}/bot-info` | Информация о боте (для Telegram, VK Teams, Яндекс, Max, Squadus) |
| GET | `/api/{messenger}/check-connection` | Проверка соединения |

### OTP-сервис (`otp-service`)

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/api/otp/generate` | Сгенерировать OTP, отправить через диспетчер |
| POST | `/api/otp/verify` | Проверить OTP-код |
| GET | `/health` | Health check |

### Диспетчер (`messenger-dispatcher`)

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/send` | Принять сообщение и направить в нужный модуль |
| GET | `/health` | Health check |

### Модули мессенджеров (все 14)

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/send` | Отправить сообщение |
| GET | `/health` | Health check |
| GET | `/api/{module}/bot-info` | Информация о боте (если поддерживается) |
| GET | `/api/{module}/check-connection` | Проверка соединения (если поддерживается) |

## Безопасность

- **OTP-коды** генерируются через `secrets.randbelow` (криптостойкий ГСЧ)
- **Хеширование** PBKDF2-HMAC-SHA256 (50 000 итераций) — код не хранится в БД
- **Пароли** bcrypt с солью
- **CORS** ограничен локальными портами
- **Сессии** с TTL 1 час + автоматическая очистка
- **Rate limiting**: 3 OTP/мин на пользователя, 10/мин на IP, 3 попытки ввода
- **TOTP**: secret хранится в БД, не возвращается клиенту

## Переменные окружения

Основные переменные (полный список в `.env.example`):

```
# PostgreSQL
POSTGRES_DB=twofa
POSTGRES_USER=twofa_user
POSTGRES_PASSWORD=twofa_pass

# Telegram
TELEGRAM_BOT_TOKEN=your_token

# VK Teams
VKTEAMS_BOT_TOKEN=your_token
VKTEAMS_API_URL=https://api.icq.net/bot/v1

# Email (SMTP)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your@gmail.com
SMTP_PASSWORD=app_password

# Прочие мессенджеры
{NAME}_API_URL=https://...
{NAME}_BOT_TOKEN=...
```

## Разработка

```bash
# Собрать и запустить
make build

# Посмотреть логи
make logs

# Запустить тесты
make test

# Пересобрать конкретный модуль
docker compose up -d --build messenger-telegram
```

## Тестирование

```bash
pytest tests/
```

Тесты покрывают:
- Генерацию и проверку OTP-кодов (PBKDF2)
- TOTP (Google Authenticator)

## Структура проекта

```
├── common/                  # Общие модули (JSON-логирование)
├── db/                      # Инициализация БД (init.sql)
├── docker-compose.yaml      # Оркестрация всех сервисов
├── messenger/               # Модули мессенджеров
│   ├── dispatcher/          # Центральный маршрутизатор
│   ├── telegram/            # Telegram Bot API
│   ├── vkteams/             # VK Teams Bot API
│   ├── email/               # SMTP-отправка
│   ├── express/             # eXpress
│   ├── compass/             # Compass
│   ├── max/                 # Max
│   ├── dialog/              # Dialog (MOCK)
│   ├── sberjazz/            # SberJazz (MOCK)
│   ├── r7command/           # Р7-Команда
│   ├── squadus/             # Squadus
│   ├── trueconf/            # TrueConf
│   ├── roschat/             # Росчат (MOCK)
│   ├── yandex/              # Яндекс Мессенджер
│   └── pachka/              # Пачка (MOCK)
├── otp-service/             # Генерация и проверка OTP
├── tests/                   # Unit-тесты
└── web-app/                 # Веб-интерфейс + API
```
