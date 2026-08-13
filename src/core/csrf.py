"""CSRF middleware (double-submit cookie).

Логика:
- Сервер при первом GET ставит cookie `csrf_token` (httponly=False — JS читает).
- При POST/PUT/DELETE клиент должен прислать тот же токен либо в форме
  (поле `csrf_token`), либо в заголовке `X-CSRF-Token`.
- Если токен не совпадает — 403.

Атакующий с другого домена не может прочитать cookie (Same-Origin Policy),
значит не сможет правильно подписать запрос.

Реализация важная: при проверке формы middleware читает body и затем
переустанавливает `request._receive`, чтобы downstream-handler с `Form(...)`
получил тот же body заново. Иначе body был бы прочитан дважды и второй
читатель получил бы пустоту (известная проблема BaseHTTPMiddleware + form).
"""

import secrets
from urllib.parse import parse_qs

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

CSRF_COOKIE = "csrf_token"
CSRF_FORM_FIELD = "csrf_token"
CSRF_HEADER = "X-CSRF-Token"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
# /login сам не имеет сессии, защищён rate-limit + bcrypt.
# /logout — POST с уже невалидной cookie не нанесёт вреда.
# /health — публичный.
EXEMPT_PATHS = {"/login", "/logout", "/health"}

_FORM_URLENCODED = "application/x-www-form-urlencoded"


class CSRFMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        cookie_token = request.cookies.get(CSRF_COOKIE)
        issued_new = cookie_token is None
        if issued_new:
            cookie_token = secrets.token_hex(32)

        needs_check = (
            request.method not in SAFE_METHODS
            and request.url.path not in EXEMPT_PATHS
        )
        if needs_check:
            sent: str | None = request.headers.get(CSRF_HEADER)
            if sent is None:
                # Только для form-urlencoded парсим тело.
                # multipart намеренно не поддерживаем — для AJAX используйте header.
                ctype = request.headers.get("content-type", "")
                if _FORM_URLENCODED in ctype:
                    body = await request.body()
                    parsed = parse_qs(body.decode("utf-8"), keep_blank_values=True)
                    values = parsed.get(CSRF_FORM_FIELD, [])
                    sent = values[0] if values else None

                    # Body уже вычитан — переустанавливаем receive,
                    # чтобы downstream-handler получил body заново через Form(...).
                    async def _replay() -> dict:
                        return {
                            "type": "http.request",
                            "body": body,
                            "more_body": False,
                        }

                    request._receive = _replay  # type: ignore[attr-defined]

            if sent is None or not secrets.compare_digest(sent, cookie_token):
                return JSONResponse(
                    {"detail": "CSRF token missing or invalid"},
                    status_code=status.HTTP_403_FORBIDDEN,
                )

        response = await call_next(request)
        if issued_new:
            response.set_cookie(
                CSRF_COOKIE,
                cookie_token,
                httponly=False,         # JS должен прочитать для AJAX
                samesite="lax",
                max_age=86400 * 7,
            )
        return response
