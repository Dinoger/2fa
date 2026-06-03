# Веб-приложение для двухфакторной аутентификации
# Отдаёт HTML-страницу (login.html) и REST API для регистрации, входа,
# привязки мессенджеров, отправки/проверки OTP-кодов.
# Проксирует запросы к Telegram-модулю и OTP-сервису.

import os
import logging
import json
import uuid
import base64
import io
import asyncpg
import bcrypt
import pyotp
import qrcode
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import httpx

# URL сервисов внутри Docker-сети
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://twofa_user:twofa_password@postgres:5432/twofa")
OTP_SERVICE_URL = os.getenv("OTP_SERVICE_URL", "http://otp-service:8002")
TELEGRAM_MODULE_URL = os.getenv("TELEGRAM_MODULE_URL", "http://messenger-telegram:8010")
VKTEAMS_MODULE_URL = os.getenv("VKTEAMS_MODULE_URL", "http://messenger-vkteams:8011")
EXPRESS_MODULE_URL = os.getenv("EXPRESS_MODULE_URL", "http://messenger-express:8012")
COMPASS_MODULE_URL = os.getenv("COMPASS_MODULE_URL", "http://messenger-compass:8013")
YANDEX_MODULE_URL = os.getenv("YANDEX_MODULE_URL", "http://messenger-yandex:8027")
MAX_MODULE_URL = os.getenv("MAX_MODULE_URL", "http://messenger-max:8020")
SQUADUS_MODULE_URL = os.getenv("SQUADUS_MODULE_URL", "http://messenger-squadus:8024")

SESSION_TTL = 3600  # 1 час

sessions = {}

# Список поддерживаемых мессенджеров для UI
# Порядок: сначала REAL (рабочие), затем MOCK с возможностью REAL,
# затем корпоративные (требуют сервер), затем навсегда MOCK (нет API)
MESSENGERS = [
    {"id": "telegram", "name": "Telegram"},
    {"id": "vkteams", "name": "VK Teams"},
    {"id": "email", "name": "Email"},
    {"id": "yandex", "name": "Яндекс Мессенджер"},
    {"id": "max", "name": "Max"},
    {"id": "express", "name": "eXpress"},
    {"id": "compass", "name": "Compass"},
    {"id": "r7command", "name": "Р7-Команда"},
    {"id": "squadus", "name": "Squadus"},
    {"id": "trueconf", "name": "TrueConf"},
    {"id": "dialog", "name": "Dialog"},
    {"id": "sberjazz", "name": "SberJazz"},
    {"id": "roschat", "name": "Росчат"},
    {"id": "pachka", "name": "Пачка"},
]

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("web-app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # При старте создаём пул соединений к PostgreSQL
    app.state.db_pool = await asyncpg.create_pool(DATABASE_URL)
    async with app.state.db_pool.acquire() as conn:
        await conn.fetchval("SELECT 1")
    logger.info("Web App запущен, БД подключена")
    yield
    # При остановке закрываем пул
    await app.state.db_pool.close()
    logger.info("Web App остановлен")


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://127.0.0.1:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ---------- Страница входа ----------
@app.get("/", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


def _cleanup_sessions():
    now = time.time()
    expired = [sid for sid, s in sessions.items() if now - s.get("created_at", 0) > SESSION_TTL]
    for sid in expired:
        del sessions[sid]
    if expired:
        logger.info(f"Очищено {len(expired)} просроченных сессий")


def _get_session(session_id: str):
    s = sessions.get(session_id)
    if not s:
        return None
    if time.time() - s.get("created_at", 0) > SESSION_TTL:
        del sessions[session_id]
        return None
    return s


# ---------- API регистрации ----------
from pydantic import BaseModel


class RegisterRequest(BaseModel):
    username: str
    password: str


@app.post("/api/register")
async def register(body: RegisterRequest):
    pool = app.state.db_pool
    # Проверка: не занят ли логин
    existing = await pool.fetchval("SELECT id FROM users WHERE username = $1", body.username)
    if existing:
        return JSONResponse(status_code=400, content={
            "status": "error", "error": "username_exists", "message": "Логин уже занят"
        })
    # Хеширование пароля bcrypt
    hashed = bcrypt.hashpw(body.password.encode(), bcrypt.gensalt()).decode()
    user_id = await pool.fetchval(
        "INSERT INTO users (username, password_hash) VALUES ($1, $2) RETURNING id",
        body.username, hashed
    )
    return {"status": "success", "user_id": user_id}


# ---------- API логина ----------
class LoginRequest(BaseModel):
    username: str
    password: str


@app.post("/api/login")
async def login(body: LoginRequest):
    pool = app.state.db_pool
    # Ищем пользователя в БД
    row = await pool.fetchrow(
        "SELECT id, password_hash FROM users WHERE username = $1", body.username
    )
    if not row:
        return JSONResponse(status_code=401, content={
            "status": "error", "error": "invalid_credentials", "message": "Неверный логин или пароль"
        })
    # Проверка пароля
    if not bcrypt.checkpw(body.password.encode(), row["password_hash"].encode()):
        return JSONResponse(status_code=401, content={
            "status": "error", "error": "invalid_credentials", "message": "Неверный логин или пароль"
        })
    # Создаём сессию с TTL
    session_id = str(uuid.uuid4())
    sessions[session_id] = {"user_id": row["id"], "username": body.username, "created_at": time.time()}
    _cleanup_sessions()
    return {"status": "success", "session_id": session_id, "messengers": MESSENGERS}


# ---------- API привязки мессенджера ----------
class AttachMessengerRequest(BaseModel):
    session_id: str
    messenger_type: str
    messenger_user_id: str


@app.post("/api/attach-messenger")
async def attach_messenger(body: AttachMessengerRequest):
    sess = _get_session(body.session_id)
    if not sess:
        return JSONResponse(status_code=401, content={"status": "error", "error": "invalid_session"})
    user_id = sess["user_id"]
    pool = app.state.db_pool
    # Проверка: не привязан ли уже такой мессенджер
    exists = await pool.fetchval(
        "SELECT 1 FROM user_messengers WHERE user_id = $1 AND messenger_type = $2",
        user_id, body.messenger_type
    )
    if exists:
        return JSONResponse(status_code=400, content={
            "status": "error", "error": "already_attached", "message": "Мессенджер уже привязан"
        })
    # Сохраняем привязку
    await pool.execute(
        "INSERT INTO user_messengers (user_id, messenger_type, messenger_user_id, is_primary) VALUES ($1, $2, $3, false)",
        user_id, body.messenger_type, body.messenger_user_id
    )
    return {"status": "success", "message": f"Мессенджер {body.messenger_type} привязан"}


# ---------- API отвязки мессенджера ----------
class DetachMessengerRequest(BaseModel):
    session_id: str
    messenger_type: str


@app.post("/api/detach-messenger")
async def detach_messenger(body: DetachMessengerRequest):
    sess = _get_session(body.session_id)
    if not sess:
        return JSONResponse(status_code=401, content={"status": "error", "error": "invalid_session"})
    user_id = sess["user_id"]
    pool = app.state.db_pool
    await pool.execute(
        "DELETE FROM user_messengers WHERE user_id = $1 AND messenger_type = $2",
        user_id, body.messenger_type
    )
    return {"status": "success", "message": f"Мессенджер {body.messenger_type} отвязан"}


# ---------- API отправки OTP-кода ----------
class SendOTPRequest(BaseModel):
    session_id: str
    messenger_id: str


@app.post("/api/send-otp")
async def send_otp(body: SendOTPRequest, request: Request):
    sess = _get_session(body.session_id)
    if not sess:
        return JSONResponse(status_code=401, content={"status": "error", "error": "invalid_session"})
    user_id = sess["user_id"]
    req_id = str(uuid.uuid4())[:8]
    client_ip = request.client.host if request.client else ""
    pool = app.state.db_pool
    row = await pool.fetchrow(
        "SELECT messenger_user_id FROM user_messengers WHERE user_id = $1 AND messenger_type = $2",
        user_id, body.messenger_id
    )
    if not row:
        return JSONResponse(status_code=400, content={
            "status": "error", "error": "messenger_not_bound", "message": "Этот мессенджер не привязан"
        })
    real_user_id = row["messenger_user_id"]

    async with httpx.AsyncClient(timeout=20.0) as client:
        try:
            resp = await client.post(
                f"{OTP_SERVICE_URL}/api/otp/generate",
                json={
                    "user_id": user_id,
                    "messenger_type": body.messenger_id,
                    "messenger_user_id": real_user_id,
                    "request_id": req_id,
                    "client_ip": client_ip
                }
            )
            if resp.status_code >= 500:
                logger.error(f"[{req_id}] OTP service вернул {resp.status_code}: {resp.text[:500]}")
                return JSONResponse(status_code=503, content={
                    "status": "error", "error": "otp_service_error", "message": "Сервис OTP временно недоступен"
                })
            result = resp.json()
        except httpx.TimeoutException:
            return JSONResponse(status_code=504, content={
                "status": "error", "error": "timeout", "message": "Сервис OTP не отвечает (таймаут)"
            })
        except json.JSONDecodeError as e:
            logger.error(f"[{req_id}] OTP service вернул невалидный JSON: {e}")
            return JSONResponse(status_code=502, content={
                "status": "error", "error": "invalid_response", "message": "Сервис OTP вернул некорректный ответ"
            })
        except httpx.RequestError as e:
            logger.error(f"[{req_id}] Ошибка подключения к OTP service: {e}")
            return JSONResponse(status_code=503, content={
                "status": "error", "error": "service_unavailable", "message": "Сервис OTP недоступен"
            })
    if result.get("status") == "success":
        return {"status": "success", "message": "Код отправлен"}
    else:
        return JSONResponse(status_code=400, content=result)


# ---------- API проверки OTP-кода ----------
class VerifyOTPFullRequest(BaseModel):
    session_id: str
    otp_code: str
    messenger_type: str


@app.post("/api/verify-otp")
async def verify_otp_full(body: VerifyOTPFullRequest):
    sess = _get_session(body.session_id)
    if not sess:
        return JSONResponse(status_code=401, content={"status": "error", "error": "invalid_session"})
    user_id = sess["user_id"]
    req_id = str(uuid.uuid4())[:8]
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.post(
                f"{OTP_SERVICE_URL}/api/otp/verify",
                json={
                    "user_id": user_id,
                    "otp_code": body.otp_code,
                    "messenger_type": body.messenger_type,
                    "request_id": req_id
                }
            )
            if resp.status_code >= 500:
                logger.error(f"[{req_id}] OTP service вернул {resp.status_code}: {resp.text[:500]}")
                return JSONResponse(status_code=503, content={
                    "status": "error", "error": "otp_service_error", "message": "Сервис OTP временно недоступен"
                })
            result = resp.json()
        except httpx.TimeoutException:
            return JSONResponse(status_code=504, content={
                "status": "error", "error": "timeout", "message": "Сервис OTP не отвечает (таймаут)"
            })
        except json.JSONDecodeError as e:
            logger.error(f"[{req_id}] OTP service вернул невалидный JSON ({resp.status_code}): {resp.text[:500]}")
            return JSONResponse(status_code=502, content={
                "status": "error", "error": "invalid_response", "message": "Сервис OTP вернул некорректный ответ"
            })
        except httpx.RequestError as e:
            logger.error(f"[{req_id}] Ошибка подключения к OTP service: {e}")
            return JSONResponse(status_code=503, content={
                "status": "error", "error": "service_unavailable", "message": "Сервис OTP недоступен"
            })
    if result.get("status") == "success":
        return {"status": "success", "message": "Аутентификация успешна"}
    else:
        return JSONResponse(status_code=400, content=result)


# ---------- API получения списка привязанных мессенджеров ----------
@app.get("/api/user-messengers")
async def get_user_messengers(session_id: str):
    sess = _get_session(session_id)
    if not sess:
        return JSONResponse(status_code=401, content={"status": "error", "error": "invalid_session"})
    user_id = sess["user_id"]
    pool = app.state.db_pool
    rows = await pool.fetch(
        "SELECT messenger_type, messenger_user_id, is_primary FROM user_messengers WHERE user_id = $1",
        user_id
    )
    return {"status": "success", "messengers": [dict(r) for r in rows]}


# ---------- API выхода из системы ----------
@app.get("/api/logout/{session_id}")
async def logout(session_id: str):
    if session_id in sessions:
        del sessions[session_id]
    _cleanup_sessions()
    return {"status": "success"}


# ---------- API диагностики системы (health check всех сервисов) ----------
@app.get("/api/system-status")
async def system_status():
    services = {
        "База данных": {"url": "", "type": "db"},
        "OTP-сервис": {"url": f"{OTP_SERVICE_URL}/health", "type": "http"},
        "Диспетчер": {"url": "http://messenger-dispatcher:8003/health", "type": "http"},
        "Telegram": {"url": "http://messenger-telegram:8010/health", "type": "http"},
        "VK Teams": {"url": "http://messenger-vkteams:8011/health", "type": "http"},
        "eXpress": {"url": "http://messenger-express:8012/health", "type": "http"},
        "Compass": {"url": "http://messenger-compass:8013/health", "type": "http"},
        "Email": {"url": "http://messenger-email:8014/health", "type": "http"},
        "Max": {"url": "http://messenger-max:8020/health", "type": "http"},
        "Dialog": {"url": "http://messenger-dialog:8021/health", "type": "http"},
        "SberJazz": {"url": "http://messenger-sberjazz:8022/health", "type": "http"},
        "Р7-Команда": {"url": "http://messenger-r7command:8023/health", "type": "http"},
        "Squadus": {"url": "http://messenger-squadus:8024/health", "type": "http"},
        "TrueConf": {"url": "http://messenger-trueconf:8025/health", "type": "http"},
        "Росчат": {"url": "http://messenger-roschat:8026/health", "type": "http"},
        "Яндекс": {"url": "http://messenger-yandex:8027/health", "type": "http"},
        "Пачка": {"url": "http://messenger-pachka:8028/health", "type": "http"},
    }
    results = {}
    for name, svc in services.items():
        if svc["type"] == "db":
            try:
                async with app.state.db_pool.acquire() as conn:
                    await conn.fetchval("SELECT 1")
                results[name] = {"status": "healthy"}
            except Exception as e:
                results[name] = {"status": "unhealthy", "error": str(e)}
        else:
            try:
                async with httpx.AsyncClient(timeout=3.0) as client:
                    resp = await client.get(svc["url"])
                    results[name] = resp.json() if resp.status_code == 200 else {"status": "error"}
            except Exception as e:
                results[name] = {"status": "unhealthy", "error": str(e)}
    return results


# ---------- Прокси для Telegram-модуля (чтобы фронт не стучался напрямую) ----------
@app.get("/api/telegram/bot-info")
async def telegram_bot_info():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{TELEGRAM_MODULE_URL}/api/telegram/bot-info")
            return resp.json()
        except Exception as e:
            return {"status": "error", "message": f"Telegram модуль недоступен: {str(e)}"}


@app.post("/api/telegram/resolve-chat-id")
async def telegram_resolve_chat_id(body: dict):
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.post(f"{TELEGRAM_MODULE_URL}/api/telegram/resolve-chat-id", json=body)
            return resp.json()
        except Exception as e:
            return {"status": "error", "error": str(e), "message": "Telegram модуль недоступен"}


@app.get("/api/telegram/check-connection")
async def telegram_check_connection():
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(f"{TELEGRAM_MODULE_URL}/api/telegram/check-connection")
            return resp.json()
        except Exception as e:
            return {"status": "error", "reachable": False, "message": f"Telegram модуль недоступен: {str(e)}"}


# ---------- Прокси для Yandex ----------
@app.get("/api/yandex/bot-info")
async def yandex_bot_info():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{YANDEX_MODULE_URL}/api/yandex/bot-info")
            return resp.json()
        except Exception as e:
            return {"status": "error", "message": f"Yandex модуль недоступен: {str(e)}"}


@app.get("/api/yandex/check-connection")
async def yandex_check_connection():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{YANDEX_MODULE_URL}/api/yandex/check-connection")
            return resp.json()
        except Exception as e:
            return {"status": "error", "reachable": False, "message": f"Yandex модуль недоступен: {str(e)}"}


# ---------- Прокси для Max ----------
@app.get("/api/max/bot-info")
async def max_bot_info():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{MAX_MODULE_URL}/api/max/bot-info")
            return resp.json()
        except Exception as e:
            return {"status": "error", "message": f"Max модуль недоступен: {str(e)}"}


@app.get("/api/max/check-connection")
async def max_check_connection():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{MAX_MODULE_URL}/api/max/check-connection")
            return resp.json()
        except Exception as e:
            return {"status": "error", "reachable": False, "message": f"Max модуль недоступен: {str(e)}"}


# ---------- Прокси для Squadus ----------
@app.get("/api/squadus/bot-info")
async def squadus_bot_info():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{SQUADUS_MODULE_URL}/api/squadus/bot-info")
            return resp.json()
        except Exception as e:
            return {"status": "error", "message": f"Squadus модуль недоступен: {str(e)}"}


@app.get("/api/squadus/check-connection")
async def squadus_check_connection():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{SQUADUS_MODULE_URL}/api/squadus/check-connection")
            return resp.json()
        except Exception as e:
            return {"status": "error", "reachable": False, "message": f"Squadus модуль недоступен: {str(e)}"}


# ---------- Прокси для VK Teams ----------
@app.get("/api/vkteams/bot-info")
async def vkteams_bot_info():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{VKTEAMS_MODULE_URL}/api/vkteams/bot-info")
            return resp.json()
        except Exception as e:
            return {"status": "error", "message": f"VK Teams модуль недоступен: {str(e)}"}


@app.get("/api/vkteams/check-connection")
async def vkteams_check_connection():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{VKTEAMS_MODULE_URL}/api/vkteams/check-connection")
            return resp.json()
        except Exception as e:
            return {"status": "error", "reachable": False, "message": f"VK Teams модуль недоступен: {str(e)}"}


@app.post("/api/vkteams/resolve-user")
async def vkteams_resolve_user(body: dict):
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.post(f"{VKTEAMS_MODULE_URL}/api/vkteams/resolve-user", json=body)
            return resp.json()
        except Exception as e:
            return {"status": "error", "error": str(e), "message": "VK Teams модуль недоступен"}


# ---------- Прокси для eXpress ----------
@app.get("/api/express/check-connection")
async def express_check_connection():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{EXPRESS_MODULE_URL}/api/express/check-connection")
            return resp.json()
        except Exception as e:
            return {"status": "error", "reachable": False, "message": f"eXpress модуль недоступен: {str(e)}"}


@app.post("/api/express/resolve-user")
async def express_resolve_user(body: dict):
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.post(f"{EXPRESS_MODULE_URL}/api/express/resolve-user", json=body)
            return resp.json()
        except Exception as e:
            return {"status": "error", "error": str(e), "message": "eXpress модуль недоступен"}


# ---------- Прокси для Compass ----------
@app.get("/api/compass/check-connection")
async def compass_check_connection():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{COMPASS_MODULE_URL}/api/compass/check-connection")
            return resp.json()
        except Exception as e:
            return {"status": "error", "reachable": False, "message": f"Compass модуль недоступен: {str(e)}"}


@app.post("/api/compass/resolve-user")
async def compass_resolve_user(body: dict):
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.post(f"{COMPASS_MODULE_URL}/api/compass/resolve-user", json=body)
            return resp.json()
        except Exception as e:
            return {"status": "error", "error": str(e), "message": "Compass модуль недоступен"}

            
# ---------- API режима мессенджеров (MOCK/REAL) ----------
@app.get("/api/messenger-mode")
async def messenger_mode():
    messengers = {
        "telegram": "http://messenger-telegram:8010/health",
        "vkteams": "http://messenger-vkteams:8011/health",
        "express": "http://messenger-express:8012/health",
        "compass": "http://messenger-compass:8013/health",
        "email": "http://messenger-email:8014/health",
        "max": "http://messenger-max:8020/health",
        "dialog": "http://messenger-dialog:8021/health",
        "sberjazz": "http://messenger-sberjazz:8022/health",
        "r7command": "http://messenger-r7command:8023/health",
        "squadus": "http://messenger-squadus:8024/health",
        "trueconf": "http://messenger-trueconf:8025/health",
        "roschat": "http://messenger-roschat:8026/health",
        "yandex": "http://messenger-yandex:8027/health",
        "pachka": "http://messenger-pachka:8028/health",
    }
    result = {}
    async with httpx.AsyncClient(timeout=3.0) as client:
        for name, url in messengers.items():
            try:
                resp = await client.get(url)
                data = resp.json()
                result[name] = {"mode": data.get("mode", "unknown")}
            except Exception:
                result[name] = {"mode": "unreachable"}
    return result


# ---------- TOTP (Google Authenticator) ----------
class TOTPSetupResponse(BaseModel):
    status: str
    secret: str = ""
    qr_code: str = ""  # base64 PNG
    provisioning_uri: str = ""


@app.get("/api/totp/setup")
async def totp_setup(session_id: str):
    sess = _get_session(session_id)
    if not sess:
        return JSONResponse(status_code=401, content={"status": "error", "error": "invalid_session"})
    user_id = sess["user_id"]
    username = sess["username"]
    pool = app.state.db_pool

    # Проверка, есть ли уже активный TOTP
    row = await pool.fetchrow("SELECT secret, is_active FROM user_totp WHERE user_id = $1", user_id)
    if row and row["is_active"]:
        return JSONResponse(status_code=400, content={"status": "error", "error": "totp_already_active", "message": "TOTP уже настроен"})

    # Генерация нового секрета
    secret = pyotp.random_base32()
    totp = pyotp.TOTP(secret)
    provisioning_uri = totp.provisioning_uri(name=username, issuer_name="2FA System")

    # Генерация QR-кода в base64
    qr = qrcode.make(provisioning_uri)
    buf = io.BytesIO()
    qr.save(buf, format="PNG")
    qr_b64 = base64.b64encode(buf.getvalue()).decode()

    # Сохраняем или обновляем секрет
    if row:
        await pool.execute("UPDATE user_totp SET secret = $1, is_active = FALSE WHERE user_id = $2", secret, user_id)
    else:
        await pool.execute("INSERT INTO user_totp (user_id, secret) VALUES ($1, $2)", user_id, secret)

    return {"status": "success", "qr_code": qr_b64}


class TOTPVerifyRequest(BaseModel):
    session_id: str
    code: str


@app.post("/api/totp/verify")
async def totp_verify(body: TOTPVerifyRequest):
    sess = _get_session(body.session_id)
    if not sess:
        return JSONResponse(status_code=401, content={"status": "error", "error": "invalid_session"})
    user_id = sess["user_id"]
    pool = app.state.db_pool

    row = await pool.fetchrow("SELECT secret FROM user_totp WHERE user_id = $1", user_id)
    if not row:
        return JSONResponse(status_code=400, content={"status": "error", "error": "totp_not_setup", "message": "TOTP не настроен"})

    totp = pyotp.TOTP(row["secret"])
    if totp.verify(body.code, valid_window=1):
        await pool.execute("UPDATE user_totp SET is_active = TRUE WHERE user_id = $1", user_id)
        return {"status": "success", "message": "TOTP активирован"}
    return JSONResponse(status_code=400, content={"status": "error", "error": "invalid_code", "message": "Неверный код"})


@app.get("/api/totp/status")
async def totp_status(session_id: str):
    sess = _get_session(session_id)
    if not sess:
        return JSONResponse(status_code=401, content={"status": "error", "error": "invalid_session"})
    user_id = sess["user_id"]
    pool = app.state.db_pool
    row = await pool.fetchrow("SELECT is_active FROM user_totp WHERE user_id = $1", user_id)
    return {"status": "success", "active": row["is_active"] if row else False}


@app.post("/api/totp/disable")
async def totp_disable(body: dict):
    sid = body.get("session_id", "")
    sess = _get_session(sid)
    if not sess:
        return JSONResponse(status_code=401, content={"status": "error", "error": "invalid_session"})
    user_id = sess["user_id"]
    pool = app.state.db_pool
    await pool.execute("DELETE FROM user_totp WHERE user_id = $1", user_id)
    return {"status": "success", "message": "TOTP отключён"}


# ---------- TOTP-верификация для 2FA (без сессии — прямая проверка) ----------
class TOTPLoginVerifyRequest(BaseModel):
    user_id: int
    code: str


@app.post("/api/totp/login-verify")
async def totp_login_verify(body: TOTPLoginVerifyRequest):
    pool = app.state.db_pool
    row = await pool.fetchrow(
        "SELECT secret FROM user_totp WHERE user_id = $1 AND is_active = TRUE", body.user_id
    )
    if not row:
        return JSONResponse(status_code=400, content={"status": "error", "error": "totp_not_active", "message": "TOTP не активен"})
    totp = pyotp.TOTP(row["secret"])
    if totp.verify(body.code, valid_window=1):
        return {"status": "success", "message": "Код верный"}
    return JSONResponse(status_code=400, content={"status": "error", "error": "invalid_code", "message": "Неверный код"})


@app.get("/health")
async def health():
    return {"status": "healthy"}
