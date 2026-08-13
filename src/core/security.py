"""Утилиты безопасности: bcrypt-хэширование паролей и генерация session_id."""

import secrets

from passlib.context import CryptContext

# bcrypt с rounds=12 — баланс безопасности и скорости (~150-300 мс на верификацию).
# deprecated="auto" — passlib сам помечает устаревшие схемы, если когда-то добавим
# argon2 поверх. Сейчас одна схема.
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


def hash_password(password: str) -> str:
    """Возвращает bcrypt-хэш в формате '$2b$12$...' (60 символов).

    Соль генерируется автоматически, два вызова дают разные хэши.
    """
    return _pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Сверяет открытый пароль с хэшем (постоянное время, защита от timing-атаки)."""
    return _pwd_context.verify(plain, hashed)


def generate_session_id() -> str:
    """64 hex-символа (32 байта энтропии) — достаточно против brute-force."""
    return secrets.token_hex(32)
