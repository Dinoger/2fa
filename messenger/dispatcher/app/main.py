import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import httpx
from common.json_formatter import setup_logging

MESSENGER_MODULES = {
    "telegram": "http://messenger-telegram:8010/send",
    "vkteams": "http://messenger-vkteams:8011/send",
    "express": "http://messenger-express:8012/send",
    "compass": "http://messenger-compass:8013/send",
    "email": "http://messenger-email:8014/send",
    "max": "http://messenger-max:8020/send",
    "dialog": "http://messenger-dialog:8021/send",
    "sberjazz": "http://messenger-sberjazz:8022/send",
    "r7command": "http://messenger-r7command:8023/send",
    "squadus": "http://messenger-squadus:8024/send",
    "trueconf": "http://messenger-trueconf:8025/send",
    "roschat": "http://messenger-roschat:8026/send",
    "yandex": "http://messenger-yandex:8027/send",
    "pachka": "http://messenger-pachka:8028/send",
}

logger = setup_logging("messenger-dispatcher")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Messenger Dispatcher запущен")
    yield
    logger.info("Messenger Dispatcher остановлен")


app = FastAPI(
    title="Messenger Dispatcher",
    description="Маршрутизирует OTP-сообщения в модули мессенджеров",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://127.0.0.1:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/send")
async def send_message(payload: dict):
    messenger_type = payload.get("messenger_type", "").lower()
    user_id = payload.get("user_id")
    message = payload.get("message")
    req_id = payload.get("request_id", "—")

    if not messenger_type or not user_id or not message:
        return {
            "status": "error",
            "error": "invalid_payload",
            "message": "Не хватает обязательных полей: messenger_type, user_id, message"
        }

    if messenger_type not in MESSENGER_MODULES:
        return {
            "status": "error",
            "error": "unsupported_messenger",
            "message": f"Мессенджер '{messenger_type}' не поддерживается"
        }

    module_url = MESSENGER_MODULES[messenger_type]
    logger.info(f"[{req_id}] Маршрутизация в {messenger_type}", extra={"messenger": messenger_type})

    last_error = None
    for attempt in range(1, 4):
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    module_url,
                    json={"user_id": user_id, "message": message, "request_id": req_id}
                )
                result = resp.json()
                logger.info(f"[{req_id}] Ответ от {messenger_type}: {result.get('status')}",
                            extra={"messenger": messenger_type})
                return result
        except (httpx.TimeoutException, httpx.RequestError) as e:
            last_error = e
            logger.warning(f"[{req_id}] Попытка {attempt}/3 к {messenger_type} не удалась: {e}",
                           extra={"messenger": messenger_type})
            if attempt < 3:
                await asyncio.sleep(1 * attempt)
    logger.error(f"[{req_id}] Все 3 попытки к {messenger_type} исчерпаны: {last_error}",
                 extra={"messenger": messenger_type})
    return {
        "status": "error",
        "error": "unreachable",
        "message": f"Модуль {messenger_type} не отвечает после 3 попыток."
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "messenger-dispatcher"}
