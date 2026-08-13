"""Настройка loguru: stdout (читаемо в dev) + файл с ротацией (для прода).

Также фильтр секретов: подозрительные ключи (password, secret_key, token)
в записях логов заменяются на <redacted>, чтобы не утекали в файл/Sentry.
"""

import re
import sys

from loguru import logger

from src.config import settings

# Регэкспы вида key=VALUE, "key": "VALUE", 'key': 'VALUE' для подозрительных ключей.
_SECRET_PATTERNS = [
    re.compile(
        rf"({key}\s*[=:]\s*['\"]?)([^'\"\s,}}]+)",
        re.IGNORECASE,
    )
    for key in ("password", "secret_key", "secret", "token", "csrf_token")
]


def _redact(message: str) -> str:
    for pat in _SECRET_PATTERNS:
        message = pat.sub(r"\1<redacted>", message)
    return message


def _filter_secrets(record) -> bool:
    """Loguru-фильтр: модифицирует record["message"] in-place."""
    record["message"] = _redact(record["message"])
    return True


def setup_logging() -> None:
    logger.remove()
    logger.add(
        sys.stdout,
        level=settings.log_level,
        colorize=settings.debug,
        filter=_filter_secrets,
    )
    logger.add(
        settings.log_file_path,
        level=settings.log_level,
        rotation="00:00",
        retention="14 days",
        compression="gz",
        serialize=not settings.debug,
        enqueue=True,                       # асинхронная запись, не блокирует event loop
        filter=_filter_secrets,
    )
