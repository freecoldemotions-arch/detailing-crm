"""Единая точка для Jinja2Templates и общего контекста шаблонов.

main.py при старте устанавливает `templates`. Роуты импортируют отсюда —
не нужно прокидывать через атрибуты модулей роутов.
"""

from fastapi import Request
from fastapi.templating import Jinja2Templates

from src.core.csrf import CSRF_COOKIE
from src.models.user import User

# Заполняется в src/main.py до старта приложения.
templates: Jinja2Templates | None = None


def set_templates(t: Jinja2Templates) -> None:
    """Вызывается из main.py один раз при инициализации."""
    global templates
    templates = t


def get_templates() -> Jinja2Templates:
    """Раннее обнаружение конфигурационной ошибки вместо AttributeError позже."""
    if templates is None:
        raise RuntimeError("templates not initialised; call set_templates() in main.py")
    return templates


def template_ctx(request: Request, user: User | None = None, **extra) -> dict:
    """Базовый контекст шаблонов: request, user, csrf_token + произвольные ключи."""
    return {
        "request": request,
        "user": user,
        "csrf_token": request.cookies.get(CSRF_COOKIE, ""),
        **extra,
    }
