# Общий JSON-форматтер для логирования во всех микросервисах
# Позволяет добавлять кастомные поля (messenger, event_type, user_id) через extra=

import logging
import json


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for attr in ("messenger", "event_type", "user_id"):
            if hasattr(record, attr):
                log_entry[attr] = getattr(record, attr)
        if record.exc_info and record.exc_info[0]:
            log_entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_entry, ensure_ascii=False)


def setup_logging(name: str, level: int = logging.INFO):
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.addHandler(handler)
    return logger