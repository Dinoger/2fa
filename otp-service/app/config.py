# Централизованные настройки OTP-сервиса

# OTP-код
OTP_LENGTH = 6
OTP_TTL_SECONDS = 300          # 5 минут
PBKDF2_ITERATIONS = 50_000     # Итераций PBKDF2 (OTP с TTL 5 мин — 100k избыточно)
MAX_ATTEMPTS = 3               # Попыток ввода

# Rate limiting
RATE_LIMIT_WINDOW = 60         # Окно в секундах (1 минута)
RATE_LIMIT_MAX = 3             # Макс. запросов в окне

# Таймауты
DISPATCHER_TIMEOUT = 15.0      # Таймаут запроса к диспетчеру (сек)

# URL сервисов (переопределяются через переменные окружения)
import os
DISPATCHER_URL = os.getenv("DISPATCHER_URL", "http://messenger-dispatcher:8003/send")