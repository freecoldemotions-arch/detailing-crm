"""Хелперы парсинга form-данных в HTML-роутах."""

from decimal import Decimal, InvalidOperation


def opt_str(form: dict, key: str) -> str | None:
    """Возвращает строку или None, если ключ отсутствует / значение пустое."""
    v = form.get(key)
    return v if v not in (None, "") else None


def opt_int(form: dict, key: str) -> int | None:
    v = form.get(key)
    if v in (None, ""):
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        raise ValueError(f"invalid integer for {key!r}: {v!r}")


def opt_decimal(form: dict, key: str) -> Decimal | None:
    v = form.get(key)
    if v in (None, ""):
        return None
    try:
        return Decimal(v)
    except InvalidOperation:
        raise ValueError(f"invalid decimal for {key!r}: {v!r}")


def checkbox(form: dict, key: str) -> bool:
    """HTML-чекбокс: значение приходит как 'on'/'true'/'1' если отмечен,
    отсутствует если снят."""
    return form.get(key) in ("true", "on", "1", True)
