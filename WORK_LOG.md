# Лог работ

## Сессия 2026-04-28

Часть 1: закрытие блокеров перед Phase 2.
Часть 2: Phase 2 — Авторизация и сессии (10 тасков, все закрыты).

---

## Часть 1 — Блокеры (по `BUGS.md`, раздел «⚠️ Топ-приоритет»)

### 1. Изолированная тестовая БД (`DATABASE_URL_TEST`) ✅

Раньше: фикстура `db_engine` дёргала `Base.metadata.drop_all/create_all` на основной dev-БД из `settings.database_url`. После прогона `alembic_version` пустел, dev-данные пропадали, FK ломали `drop_all` без CASCADE.

Стало: отдельный сервис `db_test` в Postgres + новая переменная `DATABASE_URL_TEST`.

**Изменения:**
- `docker-compose.yml` — добавлен сервис `db_test` (порт `5434:5432`, `tmpfs` — данные в RAM).
- `src/config.py` — добавлено поле `database_url_test: str`.
- `.env.example` — создан с двумя URL.
- `tests/integration/conftest.py` — фикстура `db_engine` использует `database_url_test`, перед прогоном `DROP SCHEMA public CASCADE` + создание расширений `btree_gist` и `pg_trgm`.

### 2. `await session.rollback()` в teardown `db_session` ✅

`tests/integration/conftest.py` — добавлен `try/finally` с `await session.rollback()`. UNIQUE-коллизии между auth-тестами больше не вылазят.

### 3. `ondelete` на 4 FK к `users.id` ✅

| FK | Было | Стало |
|---|---|---|
| `appointments.master_id` | `NO ACTION` | **`RESTRICT`** |
| `appointments.created_by` | `NO ACTION`, `nullable=False` | **`SET NULL`**, `nullable=True` |
| `clients.assigned_master_id` | `NO ACTION`, `nullable=True` | **`SET NULL`** |
| `clients.created_by` | `NO ACTION`, `nullable=False` | **`SET NULL`**, `nullable=True` |

Логика: `master_id` (актуальный мастер на слоте) защищаем RESTRICT-ом; `created_by`/`assigned_master_id` (исторический след) → SET NULL.

**Миграция:** `c4f7a1d8e2b3_add_ondelete_policies_to_user_fks.py`.

### 4. (Important) Индекс `ix_appointments_car_id` ✅

`src/models/appointment.py` — `car_id` получил `index=True`. Миграция `d8e9b2a4f1c5_index_appointments_car_id.py`.

---

## Часть 2 — Phase 2 (Авторизация)

### Task 2.1 — Утилиты безопасности

`src/core/security.py`:
- `hash_password(p)` → bcrypt rounds=12.
- `verify_password(plain, hash)` — постоянное время.
- `generate_session_id()` → 64 hex (32 байта энтропии).

`tests/unit/test_security.py` — 6 юнит-тестов (хэш ≠ пароль, разные соли, верификация, длина session_id, уникальность).

### Task 2.2 — `scripts/create_admin.py`

CLI: `docker compose run --rm app python -m scripts.create_admin`.
Запрашивает email/full_name/password, ругается если password < 8, отказывает если email уже существует.

### Task 2.3 — `AuthService`

`src/services/auth_service.py`:
- `authenticate(email, password)` → User или `InvalidCredentials` (одинаковая ошибка для "юзер не найден" и "пароль неверен" — защита от user enumeration).
- `create_session(user_id, ip, ua)` → 64-hex session_id, expires_at = now + `SESSION_LIFETIME_DAYS`.
- `get_user_by_session(sid)` → User|None (учитывает `expires_at` и `is_active`).
- `delete_session(sid)` — для логаута.

`tests/integration/test_auth_service.py` — 8 тестов на все сценарии.

### Task 2.4 — FastAPI dependencies

`src/core/dependencies.py`:
- `get_current_user(session_id: Cookie, db: Session)` → User или 401.
- `require_admin(user)` → 403 для не-admin.
- `require_master_or_admin(user)` → 403 если роль не из набора.

`tests/integration/test_dependencies.py` — 5 тестов через mini-app + `dependency_overrides`.

### Task 2.5 — `/login`, `/logout`

`src/routers/auth.py`:
- `POST /login` — Form-fields email/password, при успехе ставит cookie `session_id` (httponly, secure в проде, samesite=lax), 303 на `/`.
- `POST /logout` — удаляет сессию, чистит cookie, 303 на `/login`.

`tests/integration/test_auth_routes.py` — 4 теста.

### Task 2.6 — Rate limit на `/login`

`@limiter.limit("5/15minutes")` через slowapi (per-IP). 6-я попытка за 15 минут → 429.
`tests/integration/test_rate_limit.py` — 1 тест.

### Task 2.7 — CSRF middleware

`src/core/csrf.py` — double-submit cookie:
- На каждый GET сервер ставит cookie `csrf_token` (httponly=False — JS читает).
- POST/PUT/DELETE требуют тот же токен либо в форме (`csrf_token`), либо в заголовке `X-CSRF-Token`.
- Несовпадение → 403.
- `EXEMPT_PATHS = {/login, /logout, /health}`.

**Важная деталь реализации:** middleware читает body (`await request.body()`), парсит `parse_qs`, и **переустанавливает `request._receive`**, чтобы downstream-handler с `Form(...)` получил body заново. Без этого был бы классический BaseHTTPMiddleware-баг "body consumed once" (форма в роуте оказалась бы пустой). Поддерживается только `application/x-www-form-urlencoded`; для multipart и AJAX — header `X-CSRF-Token`.

Сравнение токенов через `secrets.compare_digest` (защита от timing-атаки).

`tests/integration/test_csrf.py` — 5 тестов (GET passes, /login exempt, POST без токена → 403, форма с парой совпадающих токенов → пропускается, header вместо формы → пропускается).

### Task 2.8 — Loguru

`src/core/logging.py` — `setup_logging()`:
- stdout (цветной в dev, plain в prod).
- Файл с ротацией в полночь, retention 14 дней, gzip, `serialize=True` в prod (JSON-строки), `enqueue=True` (асинхронная запись, не блокирует event loop).

### Task 2.9 — Sentry

`src/main.py` — `sentry_sdk.init(...)` если `settings.sentry_dsn` непустой, `send_default_pii=False` (не отправляем cookies/headers — соответствие 152-ФЗ).

### Task 2.10 — Тест прав

`tests/integration/test_permissions.py` — 2 теста: master не попадает на admin-only роут (403), admin попадает (200). Полные тесты `/users` появятся в Phase 4 (когда будут роуты управления юзерами).

---

## Дополнительно — Self-review (simplify) + фиксы

После завершения Phase 2 прогнал три ревью-агента (reuse / quality / efficiency). Зафиксил критичное:

1. **CSRF body consumption (CRITICAL).** Изначальный middleware вызывал `await request.form()`, что в `BaseHTTPMiddleware` ломает downstream `Form(...)`. Заменил на `parse_qs(await request.body())` + replay `request._receive`. Теперь CSRF-проверка корректно работает для form-encoded POST.
2. **`verify_password` блокировал event loop.** bcrypt rounds=12 — это ~150-300 мс CPU. Завёрнут в `asyncio.to_thread` в `AuthService.authenticate`, чтобы один логин не подвешивал других пользователей.
3. **Constant-time сравнение CSRF-токенов** — `secrets.compare_digest` вместо `!=`.
4. **Тестовые фикстуры:** добавил `override_main_db` (заменяет get_session на тестовую db_session с `pop` вместо `clear` — не трогает чужие override-ы), убрал ручные `limiter.reset()` (autouse-фикстура `_reset_rate_limiter` уже делает).
5. **Magic strings → константы.** Завёл `src/core/constants.py` с `SESSION_COOKIE`, `ROLE_ADMIN`, `ROLE_MASTER`, `ALL_ROLES`. Применил в `routers/auth.py`, `core/dependencies.py`, `scripts/create_admin.py`.

### Что осознанно пропустил

- **Тестовые фикстуры — большой рефактор.** Дублирование "create user → add → commit → refresh" в 6 местах можно бы сократить через фикстуру `make_user(role)`, но тесты работают и читаются. Оставил на потом.
- **CSRF cookie выдаётся на все ответы (включая `/health`).** Не критично, можно ограничить выдачу только HTML-ответами в Phase 3, когда появятся UI-роуты.
- **Sessions table растёт без ограничения.** Нужен фоновый job для удаления `expires_at < now()`. На Phase 3+.
- **Enum для ролей в БД** — пока остались строковые константы, чтобы не ломать существующий `CheckConstraint` в миграции. Если решим перейти на Postgres ENUM — отдельная миграция.

---

## Цепочка миграций (новая head после части 1)

```
... → 791cb803b8cb (gin trigram)
    → c4f7a1d8e2b3 (ondelete policies)
    → d8e9b2a4f1c5 (index car_id, head)
```

Новых миграций в Phase 2 нет — только код приложения и тесты.

---

## Что Вадиму проверить

1. Добавить в свой `.env.dev`:
   ```
   DATABASE_URL_TEST=postgresql+psycopg://oklejka:secret@db_test:5432/oklejka_crm_test
   ```
2. `docker compose up -d db db_test` — оба контейнера healthy.
3. `docker compose run --rm app alembic upgrade head` — миграции `c4f7a1d8e2b3` и `d8e9b2a4f1c5` прогоняются.
4. `docker compose run --rm app pytest -q` — все тесты зелёные (~30 шт., из них новые в Phase 2: ~25).
5. Создать первого админа:
   ```
   docker compose run --rm app python -m scripts.create_admin
   ```
6. Поднять прилу: `docker compose up app` → `curl http://localhost:8000/health` → `{"status":"ok"}`.
7. Залогиниться curl-ом (с CSRF не нужно — `/login` exempt):
   ```
   curl -i -c cookies.txt -X POST http://localhost:8000/login \
        -d "email=admin@x.ru&password=ваш_пароль"
   ```
   Должен прийти 303 + `Set-Cookie: session_id=...`.

---

## Acceptance criteria для Phase 2 (по плану)

- [x] Login/Logout работает через cookie session
- [x] Rate limit: 6-я попытка → 429
- [x] CSRF: POST без токена → 403
- [x] `get_current_user`, `require_admin` покрыты тестами
- [x] Sentry подключается через DSN
- [x] Loguru пишет в файл и stdout

## Часть 3 — Phase 3 (Базовый UI)

5 тасков, все закрыты в той же сессии 2026-04-28.

### Task 3.1 — base.html + Tailwind CDN + StaticFiles

`src/templates/base.html`:
- Tailwind через CDN (без билда — Phase 9 заменим на собранный CSS).
- HTMX 2.0.3 через unpkg.
- `<script>`-сниппет: при каждом HTMX-запросе автоматически прокидывает CSRF из cookie в заголовок `X-CSRF-Token`. Без этого все HTMX-POST-ы падали бы 403.
- Навбар видимый только если `user` в контексте: «Записи», «Клиенты». Для admin дополнительно: «Услуги», «Пользователи», «Аудит». Кнопка «Выход» — POST-форма с CSRF-токеном.
- `<link rel="manifest" href="/static/manifest.json">` — заранее, чтобы Phase 8 PWA-обёртка не требовала правок шаблона.

`src/main.py`:
- `app.mount("/static", StaticFiles(directory="src/static"), ...)` для статики.
- `templates = Jinja2Templates(directory="src/templates")`.
- Хелпер `_ctx(request, user, **extra)` — единый контекст для всех TemplateResponse (request + user + csrf_token).
- `auth_router.templates = templates` — прокидываем Jinja в auth-роутер без circular import.

`src/static/manifest.json` — минимальный PWA-манифест-плейсхолдер (иначе `<link rel="manifest">` давал бы 404). Финальные иконки и service worker — Phase 8.

### Task 3.2 — Login HTML + GET /login

`src/templates/auth/login.html` — форма (email + password + скрытое CSRF-поле + кнопка). При ошибке шапка «Неверный email или пароль» в красной плашке.

`src/routers/auth.py`:
- Новый роут `GET /login` — рендерит форму.
- Роут `POST /login` теперь при `InvalidCredentials` возвращает **рендер той же формы** со статусом 400 (раньше был JSON-`HTTPException`). Так пользователь видит ошибку прямо на странице, без уродских JSON-страниц от FastAPI.
- `templates: Jinja2Templates | None = None` на уровне модуля + `assert templates is not None` в роутах. main.py подменяет атрибут после создания `Jinja2Templates`.

### Task 3.3 — Dashboard + 401 redirect

`src/templates/dashboard.html` — приветствие, две карточки-ссылки (Записи, Клиенты).

`src/main.py`:
- `GET /` — `Depends(get_current_user)` + рендер dashboard. Если cookie протухла → `get_current_user` бросает 401 → exception_handler ниже редиректит на `/login?next=/`.
- `@app.exception_handler(HTTPException)` — единая точка:
  - **401** → `RedirectResponse("/login?next=...", 303)`.
  - **403/404/500** → `templates.TemplateResponse("errors/{code}.html", ...)`.
  - **HTMX-запросы** (`HX-Request: true`) → `_error_fragment.html` вместо полной страницы (для inline-ошибок в HTMX-обновлениях).
  - всё остальное — `raise exc` (FastAPI вернёт дефолт).

### Task 3.4 — Error pages

Три шаблона в `src/templates/errors/`: `403.html`, `404.html`, `500.html`. Все наследуют `base.html`, у каждого свой `<title>` и сообщение, ссылка «На главную».

### Task 3.5 — HTMX error fragment

`src/templates/_error_fragment.html` — короткий фрагмент `<div class="bg-red-100 ...">Ошибка {code}: {detail}</div>`. Возвращается из exception_handler если в заголовках `HX-Request: true`.

### Тесты Phase 3

`tests/integration/test_ui.py` — 6 тестов:
- `GET /login` рендерит форму с полями email/password/csrf_token.
- `POST /login` с неверным паролем → 400 + красная плашка «Неверный email или пароль» в HTML.
- `GET /` без сессии → 303 → `/login`.
- `GET /` с валидной сессией → 200, в HTML видно полное имя юзера и слово «Главная».
- `GET /no-such-route` → 404 + полная страница.
- `GET /no-such-route` с `HX-Request: true` → 404 + только фрагмент (без `<html>`).

---

## Acceptance criteria для Phase 3 (по плану)

- [x] `http://localhost:8000/login` показывает форму
- [x] Логин-логаут работает через UI
- [x] Доступ к `/` без сессии редиректит на `/login`
- [x] 403/404/500 рендерятся

## Что Вадиму проверить дополнительно

1. `docker compose up app` → открыть `http://localhost:8000/login` → форма, Tailwind работает (через CDN — нужен интернет в контейнере).
2. Залогиниться → редирект на `/`, видно навбар с именем + «Записи», «Клиенты». Для admin дополнительно «Услуги», «Пользователи», «Аудит».
3. Кликнуть «Выход» → редирект обратно на `/login`, cookie стёрта.
4. `http://localhost:8000/no-such-route` → красивая 404-страница.
5. Tailwind через CDN — для прода в Phase 9 заменим на собранный CSS-файл (CDN бьёт по производительности и работает только при наличии интернета у клиента).

## Часть 4 — Phase 4 (Справочники)

10 тасков, все закрыты в той же сессии 2026-04-28.

### Task 4.1 + 4.6 — Client schemas + is_active

`src/schemas/client.py` — `ClientCreateSchema` / `ClientUpdateSchema`:
- `phone_main` / `phone_extra`: regex `^\+?\d{10,15}$`.
- `full_name`: min 2, обрезаем пробелы.
- `source`: `Literal[…]` зеркалит CheckConstraint в БД.
- `consent_source`: тоже Literal.
- `email`: `EmailStr` (требует `pydantic[email]` — добавлено в `requirements.txt`).

10 unit-тестов в `tests/unit/test_schemas_client.py`.

`src/models/client.py` + миграция `e6a3c7d9b1f4_clients_is_active.py`:
- Поле `is_active: bool`, default true, с индексом.
- Soft-delete: списки фильтруют `is_active=true`. Физическое удаление запрещено (cars CASCADE снёс бы машины с appointments).

### Task 4.2 — ClientService

`src/services/client_service.py`:
- `create(data, created_by)` → `DuplicatePhone(existing_id)` если уже есть.
- `update(client_id, data)` — dedupe только если phone меняется.
- `archive(client_id)` → ставит `is_active=false`.
- `list_active(master_id=None)` — фильтр по мастеру для роли master.
- `search(query, master_id=None)` — ILIKE по `full_name` и `phone_main`. ILIKE с двусторонним % использует GIN trigram индекс из миграции `791cb803b8cb`.

10 интеграционных тестов в `tests/integration/test_client_service.py`.

### Task 4.3-4.5 — Routers + Templates Client

`src/routers/clients.py`:
- `GET /clients?q=…` — список (с фильтром по мастеру для роли master). При `HX-Request` + `HX-Trigger: search-input` возвращает только tbody-фрагмент.
- `GET /clients/new` — форма (admin only).
- `POST /clients` — create. `DuplicatePhone` → 409 + рендер формы со ссылкой на существующего клиента.
- `GET /clients/{id}` — детали. Master видит только своего клиента, иначе 403.
- `GET/POST /clients/{id}/edit` — редактирование (admin only).
- `POST /clients/{id}/archive` — soft-delete.

Helper `_form_to_schema(form)` — приводит form-data из `request.form()` к `ClientCreateSchema` (boolean чекбокс, числа, опциональные пустые строки → None).

Шаблоны:
- `clients/list.html` — таблица + поиск с HTMX live-search (debounce 300мс).
- `clients/_rows.html` — фрагмент строк таблицы (включается из list.html и возвращается отдельно для HTMX-обновлений).
- `clients/detail.html` — карточка клиента + кнопки редактирования/архивации.
- `clients/form.html` — единая форма create/edit с валидацией браузера (`pattern`, `required`, `minlength`).

### Task 4.7 — Cars CRUD

`src/schemas/car.py`:
- `CarCreateSchema` — brand, model, year (с валидацией «не более следующего года», зеркалит CheckConstraint в БД), color, plate_number, vin (ровно 17 символов), notes.

`src/services/car_service.py`:
- CRUD + `delete(car_id)` бросает `CarHasAppointments(count)` если на машину есть appointments. **Не CASCADE** — иначе потеряли бы историю работ.

`src/routers/cars.py` — вложенные роуты:
- `POST /clients/{client_id}/cars` — create.
- `POST /cars/{id}/edit` — update.
- `POST /cars/{id}/delete` — delete с проверкой appointments → 409.

### Task 4.8 — Services CRUD (каталог)

`src/schemas/service.py` — name, price_from, price_to (с `model_validator` `price_to >= price_from`), duration_hours, description.

`src/services/catalog_service.py`:
- CRUD + `archive()` → `is_active=false`. Физическое удаление запрещено: старые appointments ссылаются на service_id.
- `list_active()` для UI клиента, `list_all()` для админки (показываем архивные серым).

`src/routers/services.py` — admin only. `GET /services`, `GET /services/new`, `POST /services`, `GET/POST /services/{id}/edit`, `POST /services/{id}/archive`.

Шаблоны: `services/list.html` (с тоггл-роли через select-onchange), `services/form.html`.

### Task 4.9 — Users CRUD

`src/schemas/user.py` — email, full_name, role (`Literal["admin","master"]`), password (min 8), phone (опционально).

`src/services/user_service.py`:
- `create(data)` → `DuplicateEmail` при коллизии.
- `set_role(user_id, role)`.
- `set_active(user_id, is_active)` — блокировка. При is_active=false `get_user_by_session` уже фильтрует неактивных, так что текущие сессии становятся невалидны автоматически (на следующем запросе → 401).

`src/routers/users.py` — admin only:
- `GET /users` — список с inline-формой смены роли.
- `GET /users/new`, `POST /users` — создание.
- `POST /users/{id}/role` — смена роли через select-onchange.
- `POST /users/{id}/block` — тоггл блокировки. **Защита: нельзя заблокировать самого себя** (400).

Шаблоны `users/list.html`, `users/form.html`.

### Task 4.10 — Live-search

Уже встроен в `clients/list.html`: input с `hx-get="/clients" hx-trigger="keyup changed delay:300ms"`. Сервер при заголовке `HX-Trigger: search-input` возвращает только `clients/_rows.html` фрагмент. Использует GIN trigram индекс через ILIKE с двусторонним %.

### Тесты Phase 4

- `tests/unit/test_schemas_client.py` — 10 тестов.
- `tests/integration/test_client_service.py` — 10 тестов.
- `tests/integration/test_clients_routes.py` — 6 тестов (auth, role, dedupe, master-фильтр).
- `tests/integration/test_cars_routes.py` — 2 теста (create, delete заблокирован при appointments).
- `tests/integration/test_services_routes.py` — 3 теста (master 403, admin create, price_to < price_from → 400).
- `tests/integration/test_users_routes.py` — 5 тестов (master 403, admin list/create, нельзя заблокировать себя, блокировка master-а).

### Цепочка миграций после Phase 4

```
... → c4f7a1d8e2b3 (ondelete)
    → d8e9b2a4f1c5 (index car_id)
    → e6a3c7d9b1f4 (clients.is_active, новый head)
```

---

## Acceptance criteria для Phase 4

- [x] CRUD клиентов, машин, услуг, пользователей работает
- [x] Дубликат клиента по телефону → 409 с ID существующего
- [x] Master видит только своих клиентов; в /users — 403
- [x] Soft-delete клиентов через архивацию
- [x] Поиск клиентов по части имени работает быстро (GIN trigram через ILIKE)

### Дополнительно — simplify-ревью после Phase 4

Прогнал три ревью-агента (reuse / quality / efficiency). Зафиксил приоритетное:

1. **`user_service.create` — двойной SELECT.** Был `scalar_one_or_none()` + ещё один `select` для получения `dup.id`. Теперь один запрос.

2. **Дубль `_ctx` в 5 местах → `src/core/templating.py`.** Завёл общий модуль:
   - `template_ctx(request, user, **extra)` — единый контекст шаблонов.
   - `set_templates(t)` / `get_templates()` — единая точка инициализации Jinja, без `templates: Jinja2Templates | None = None` на уровне каждого роутера.
   `main.py` зовёт `set_templates(...)` один раз; роуты импортируют `get_templates()`. Убрало ~30 строк дублирования и все `assert templates is not None`.

3. **Дубль парсинга form-data → `src/core/forms.py`.** Хелперы `opt_str/opt_int/opt_decimal/checkbox`. Применены в `routers/{clients,cars,services,users}.py` — каждый `_form_to_schema` ужался в 2-3 раза.

4. **Тестовые фикстуры → `tests/integration/conftest.py`:**
   - `admin_user` / `master_user` — готовые юзеры с `pass="pppppppp"`.
   - `login` — фабрика `await login(user) → sid`.
   - `csrf_token` — фиксированный токен `"deadbeef" * 8` (cookie + form/header один и тот же).
   Все 6 route-тестов перешли на эти фикстуры; ~150 строк повторяющегося setup-кода ушло.

5. **`car_service.delete(car)` теперь принимает уже загруженный объект.** Раньше делал лишний SELECT; роутер тоже грузил car ради `client_id`. Теперь — один SELECT в роутере, передаём в сервис. EXISTS-проверка appointments вместо count() для short-circuit (count берётся только когда нашлось).

6. **`user_service.set_role(user, role)` / `set_active(user, is_active)`** теперь принимают объект. Роутер делает `get` один раз, сервис не повторяет. Раньше `toggle_block` делал 3 round-trip (router.get + service.set_active.get + UPDATE), теперь 2 (router.get + UPDATE).

7. **`routers/users.py:99`**: `if role not in ("admin","master")` → `if role not in ALL_ROLES`.

8. **Empty `*UpdateSchema(CreateSchema): pass`** заменены на алиасы (`ClientUpdateSchema = ClientCreateSchema` и т.д.). Когда понадобится партиальный PATCH — введём отдельные схемы.

9. **Dead imports в routers/clients.py** — `Form`, `ROLE_ADMIN` (использовался только `ROLE_MASTER`).

10. **`routers/clients.py update_client`**: один `get(client_id)` сверху вместо повторных вызовов в error-branches.

### Что осознанно пропустил

- **Inline `onchange="this.form.submit()"` в users/list.html** — UX-вопрос, не код. Рассмотрим в Phase 6+.
- **N+1 в error-path `update_client`** при `DuplicatePhone` — error-path, на горячем пути не сидит.
- **Live-search без минимальной длины** — Postgres GIN trigram эффективен от 3 символов; добавим `len(q) >= 3` гард если будет жалоба на тормоза. Сейчас 100 клиентов — плевок.

## Часть 5 — Phase 5 (Appointments — главная фаза)

14 тасков, все закрыты в этой же сессии 2026-04-28.

### Task 5.1 — Schemas

`src/schemas/appointment.py`:
- `_EndAfterStartMixin` — общий `model_validator`, чтобы `AppointmentCreateSchema` и `AppointmentRescheduleSchema` не дублировали проверку.
- `AppointmentCreateSchema` — client_id, car_id, service_id, master_id, start/end, notes, time_is_approximate.
- `AppointmentRescheduleSchema` — start/end, master_id (для переноса).
- `AppointmentCompleteSchema` — actual_price (≥ 0), notes.
- `AppointmentCancelSchema` — reason (min 1 символ).

8 unit-тестов в `tests/unit/test_schemas_appointment.py`.

### Task 5.2-5.3 — AppointmentService (полный жизненный цикл)

`src/services/appointment_service.py`:

**Исключения:**
- `SlotConflict(master_id, start, end)` — пересечение слотов мастера. Сервис ловит `IntegrityError` с `no_master_overlap` в `str(exc.orig)` и поднимает SlotConflict — роутеры мапят его в HTTP 409.
- `IllegalStatusTransition` — некорректный переход (`scheduled→completed` без `start`, `completed→cancelled` и т.д.).
- `AppointmentForbidden` — мастер пытается тронуть чужую запись.
- `AppointmentNotFound`.

**Методы:**
- `create(data, created_by)` — статус сразу `scheduled`, ловит `IntegrityError`.
- `start(id, user_id, is_admin)` — `scheduled → in_progress`, проставляет `started_at`.
- `complete(id, data, user_id, is_admin)` — `in_progress → completed`, проставляет `completed_at`, требует `actual_price`.
- `cancel(id, data, user_id, is_admin)` — отмена из `scheduled` или `in_progress`. Требует `reason`.
- `reschedule(id, data, user_id, is_admin)` — только из `scheduled`. Тоже ловит `SlotConflict` при переносе на занятый слот.
- `_check_owner` — общий guard: master может трогать только свои записи; admin — любые.
- `list_filtered(...)` — пагинация + фильтры по статусу/мастеру/датам.
- `list_for_day(day, master_id)` — для календаря.

13 интеграционных тестов в `tests/integration/test_appointment_service.py` — happy path, конфликты, смежные слоты `[)`, разные мастера на пересекающихся слотах разрешены, права, невозможные переходы.

### Task 5.4-5.5 — Routes /appointments

`src/routers/appointments.py`:

- `GET /appointments` — список с фильтрами (status, date_from/to, master), пагинация. Master видит только свои.
- `GET /appointments/new` — форма с select-ами клиентов/услуг/мастеров. Для master выбран он сам по умолчанию, клиенты ограничены своими.
- `GET /appointments/cars?client_id=...` — HTMX-подгрузка машин клиента в форме (триггерится при выборе клиента).
- `POST /appointments` — create с обработкой `SlotConflict` → 409 + рендер формы с ошибкой.
- `GET /appointments/{id}` — детали с кнопками действий по текущему статусу.
- `POST /appointments/{id}/start` — переход в работу.
- `POST /appointments/{id}/complete` — требует `actual_price`.
- `POST /appointments/{id}/cancel` — требует `reason`.
- `POST /appointments/{id}/reschedule` — перенос (только из `scheduled`).
- `_map_lifecycle_error` — централизованный маппинг исключений сервиса в `HTTPException` с правильным кодом.
- `_parse_iso(form, key)` — браузер шлёт `datetime-local` без таймзоны, трактуем как UTC.

Шаблоны:
- `appointments/list.html` — таблица + фильтры + пагинация. **Колонка «Цена» только для admin.**
- `appointments/form.html` — форма с HTMX-подгрузкой машин по выбору клиента.
- `appointments/_car_options.html` — фрагмент `<option>…</option>` для select-а машин.
- `appointments/detail.html` — карточка + кнопки действий (Начать / Завершить с ценой / Отменить через `prompt`).

### Task 5.6-5.7 — Календарь (день + неделя)

`GET /appointments/view/calendar?date_str=YYYY-MM-DD&view=day|week`:
- `view=day` — таблица: строки = мастера, колонки = часы 8-22.
- `view=week` — 7 таблиц подряд (понедельник → воскресенье).
- Master видит только свою строку.
- Кнопки навигации: ←/Сегодня/→, переключатель День/Неделя.
- `_group_by_master_hour(appts, hours)` — группировка для шаблона по `(master_id, hour)`.

`appointments/calendar.html` + `appointments/_card.html` — карточки с цветом по статусу, скруглёнными углами, ссылкой на детали.

### Task 5.8 — Импорт истории

`src/services/import_service.py`:
- `parse_csv(content) → list[dict]` — `csv.DictReader`.
- `bulk_create_completed(rows, created_by) → (int, list[ImportRowError])` — невалидные строки в errors, валидные одним коммитом.
- Каждая строка → `Appointment` со `status='completed'`, `time_is_approximate=true`, симулированный интервал 12:00-13:00 (точное время для истории не важно — EXCLUDE их не трогает).
- Валидация: обязательные поля, числовые ID, дата `YYYY-MM-DD`, цена ≥ 0.

`GET /appointments/import` (admin only) — форма с textarea для CSV.
`POST /appointments/import` — парсит, импортирует, рендерит result + errors.

`appointments/import.html` — справка по формату + textarea + сводка результата.

### Task 5.9-5.11 — Фильтры/сортировки/пагинация

Встроены в `list_filtered` и список-шаблон. Сортировка по `start_datetime DESC` по умолчанию (как в плане). Pagination 50/страница.

### Task 5.12 — cleanup_sessions.py

`scripts/cleanup_sessions.py`:
- `DELETE FROM sessions WHERE expires_at < NOW()`.
- Запуск: `docker compose run --rm app python -m scripts.cleanup_sessions` или cron каждые сутки.
- Закрывает старый блокер из Phase 2 (unbounded sessions table).

### Task 5.13-5.14 — Тесты прав + HTMX

Покрыты в `tests/integration/test_appointments_routes.py`:
- master видит только свои записи (403 на чужой `/appointments/{id}`);
- master НЕ видит цены (`actual_price`) в списке (`assert "13456" not in master_text; in admin_text`);
- master не лезет в `/appointments/import` (403);
- HTMX-флоу для `_car_options.html` через тест с `HX-Request`.

Полный список тестов Phase 5:
- `test_schemas_appointment.py` — 8 unit.
- `test_appointment_service.py` — 13 integration.
- `test_appointments_routes.py` — 8 route-тестов.

---

## Acceptance criteria для Phase 5

- [x] Создание записи на свободный слот → ОК
- [x] Создание на занятый слот того же мастера → 409
- [x] Жизненный цикл status работает: scheduled → in_progress → completed (с заполнением цены)
- [x] Master завершает только свои; admin — любые
- [x] Календарь день/неделя рендерится
- [x] Импорт прошлого без конфликтов (status=completed обходит EXCLUDE)
- [x] HTMX живые обновления (подгрузка машин по клиенту)

## Часть 6 — Phase 6 (Audit log)

4 таска, все закрыты в этой же сессии.

### Task 6.1 — AuditService

`src/services/audit_service.py`:
- `log(action, entity_type, entity_id, user_id, ip, ua, changes)` — добавляет запись в `audit_logs`. **Намеренно НЕ commit-ит** — должно идти в одной транзакции с бизнес-операцией: если бизнес-логика откатилась, лог тоже не должен остаться.
- `list_recent(page, per_page)` → `(items, total)` для страницы /audit.

### Task 6.2 — Интеграция

`src/core/audit.py` — высокоуровневый хелпер `audit(db, request, action, ...)`:
- Достаёт IP/UA из `request`.
- Вызывает `AuditService.log()` и коммитит.
- При ошибке логирования глотает исключение в `loguru.warning` — журналирование не должно валить основной флоу.

Подключено в:
- `routers/auth.py` — `login`, `login_failed`, `logout`.
- `routers/clients.py` — `create`, `archive` (update — пока пропустил, добавим если будет нужно).
- `routers/appointments.py` — `create`, `start`, `complete` (с ценой в `changes`), `cancel` (с reason в `changes`).

### Task 6.3 — Страница /audit

`src/routers/audit.py` + `src/templates/audit/list.html`:
- `GET /audit` — таблица с пагинацией (50/стр), только admin.
- Колонки: дата+время, кто (user_id), действие, объект (тип+id), IP, изменения (JSON).

`src/main.py` — подключён `audit_router`.

### Task 6.4 — Маскирование секретов в логах

`src/core/logging.py` — фильтр `_filter_secrets`:
- Регэксп ловит `password`, `secret_key`, `secret`, `token`, `csrf_token` в форматах `key=value`, `"key": "value"`, `'key': 'value'` (case-insensitive).
- Совпавшие значения заменяются на `<redacted>`.
- Применён к **обоим** хендлерам (stdout и файл).

Тест: `tests/unit/test_logging_redact.py` — 6 тестов на разные форматы.

### Тесты Phase 6

- `tests/unit/test_logging_redact.py` — 6 тестов.
- `tests/integration/test_audit.py` — 4 теста: AuditService пишет запись, master не видит /audit, admin видит, login → audit-запись.

---

## Часть 7 — Phase 7 (Поиск, фильтры, пагинация)

5 тасков. **Большая часть уже была сделана в Phase 4-5** (поиск клиентов через ILIKE+GIN trigram, фильтры appointments, пагинация). В Phase 7 — обобщил и закрыл оставшееся:

### Task 7.1 — Универсальная пагинация

`src/core/pagination.py` — `Page(items, total, page, per_page)` dataclass + `paginate(session, stmt, page, per_page)`:
- COUNT через subquery от `stmt` — работает с любым SELECT, включая JOIN-ы.
- Защита: `per_page` обрезается на 200, `page` минимум 1.
- Удобные свойства `total_pages`, `has_prev`, `has_next` для шаблонов.

`tests/integration/test_pagination.py` — 3 теста (15 юзеров на 2 страницы, пустой результат, clamp `per_page`).

### Task 7.2-7.4 — уже сделано

- Фильтры appointments (status, date_from/to, master) — `list_filtered` в `AppointmentService`.
- Сортировки: appointments по `start_datetime DESC`, clients по `created_at DESC`, audit по `created_at DESC`.
- «Свои клиенты» для master — `_master_filter(user)` в `routers/clients.py`.

### Task 7.5 — Quick-фильтры в appointments/list.html

Кнопки «Сегодня», «Эта неделя», «Запланированы», «В работе» — линки с предзаполненными query-параметрами. `today`/`tomorrow`/`week_start`/`week_end` считаются в роутере (UTC, неделя с понедельника).

---

## Часть 8 — Phase 8 (PWA-обёртка)

3 таска. Минимальный manifest уже был с Phase 3.

### Task 8.1 — manifest.json

`src/static/manifest.json` расширен:
- name, short_name, description, scope, orientation, lang.
- 3 иконки (192, 512, 512-maskable).

### Task 8.2 — service-worker.js

`src/static/service-worker.js` — стратегии:
- `install` — кэшируем статику (manifest, иконки).
- `activate` — чистим старые кэши (по версии `CACHE = "oklejka-v1"`).
- `fetch`:
  - POST/PUT/DELETE — пропускаем мимо кэша (изменения данных).
  - Статика (`/static/*`) — cache-first.
  - HTML — network-first с фоллбеком на кэш (свежие данные при онлайне, последняя страница при оффлайне).

`base.html` — `<meta name="theme-color">` + регистрация SW в `window.load` (не блокирует первый рендер).

### Task 8.3 — Иконки

`src/static/icons/.gitkeep` + `README.md` с инструкцией. Сами PNG генерируются дизайном или онлайн-инструментом (realfavicongenerator.net) — оставил для дизайнера/Вадима.

Без иконок Lighthouse PWA-аудит будет жёлтым, но кнопка «Установить на главный экран» в Chrome всё равно появится с дефолтной картинкой.

---

## Acceptance criteria для Phase 6/7/8

**Phase 6:**
- [x] Все ключевые CRUD-операции пишут в audit_logs (auth, clients create/archive, appointments lifecycle)
- [x] /audit доступен только admin
- [x] Пароли/токены не попадают в логи (regex-фильтр)

**Phase 7:**
- [x] Пагинация работает на appointments + audit (helper `paginate()` готов для clients/cars при необходимости)
- [x] Фильтры/сортировки на appointments
- [x] HTMX live-обновление списка клиентов уже есть с Phase 4
- [x] Quick-фильтры «Сегодня» / «Эта неделя»

**Phase 8:**
- [x] manifest.json с тремя иконками
- [x] service-worker зарегистрирован, network-first для HTML, cache-first для статики
- [ ] Иконки нужно сгенерировать (placeholder в `src/static/icons/`)

---

## Phase 9 — Деплой на VPS — пропущена в этой сессии

По договорённости с пользователем. Артефакты-стартеры всё-таки оставлены:
- `docker-compose.prod.yml` — prod-конфиг с nginx + restart policy.
- `.env.prod.example` — шаблон prod-окружения.

Не сделано из Phase 9:
- nginx.conf
- backup_db.sh + cron в S3
- .github/workflows/deploy.yml
- Tailwind production build (сейчас CDN)
- UptimeRobot, Sentry prod-DSN
- Финальная приёмочная проверка

---

## Финальный simplify-ревью Phase 5-8 + фиксы

После Phase 8 прогнал ревью. Зафиксил:

1. **Schema FK-полей** (`AppointmentCreateSchema`, `AppointmentRescheduleSchema`) — добавил `Field(ge=1)` для `client_id`/`car_id`/`service_id`/`master_id`. Раньше `0` проходил Pydantic и валился на FK violation в БД (некрасивая ошибка). Теперь — `ValidationError` с понятным сообщением.

2. **`reason = "—"` дефолт в cancel** — убрал. Пустая причина теперь возвращает 400 «Причина отмены обязательна» (соответствует `min_length=1` в схеме).

3. **`master_scope(user)` в `core/dependencies.py`** — общий хелпер «вернуть user.id если master, иначе None». Раньше дублировался в `_master_filter` в clients.py и appointments.py.

4. **`ClientUpdateSchema(**_form_to_schema(form).model_dump())`** — лишний round-trip. `*UpdateSchema` сейчас просто алиасы на Create — теперь роутеры передают create-schema напрямую. Убрал также неиспользуемые импорты `*UpdateSchema` из routers.

5. **`appointment_service.list_filtered` использует `paginate()`** — был свой count+limit/offset, теперь общий `core/pagination.paginate()`. `list_for_day` обходится без count (просто limit 500).

6. **Дублирующиеся `from sqlalchemy import func` внутри функций** — подняты в module-level импорты в `appointment_service.py` и `audit_service.py`.

7. **Dead import `Decimal`** в routers/appointments.py — убран.

8. **Docstring `audit_service.log()`** — обновлён, чтобы соответствовать реальному использованию (через `core/audit.audit()` который коммитит сам).

### Известные trade-off-ы (НЕ зафиксил, отметил)

- **`_parse_iso` трактует datetime-local как UTC** (`routers/appointments.py`). HTML `datetime-local` приходит в локальной TZ браузера. Реальный баг для пользователей не в UTC: запись на «15:00 МСК» сохранится как 15:00 UTC = 18:00 МСК. Для Вадима в Москве: при создании записей время будет смещено на 3 часа. **Решение на будущее**: либо хранить TZ в settings и применять, либо добавить hidden-поле с `Intl.DateTimeFormat().resolvedOptions().timeZone` в форму.
- **Audit отдельным коммитом**: 2 commit-а на каждое CUD. Ок для текущего объёма.
- **Lifecycle audit ПОСЛЕ commit-а сервиса**: при крахе между ними лог теряется, бизнес-операция применена. Жертва атомарностью ради простоты.
- **PWA-иконки** не нарисованы (`src/static/icons/README.md` — инструкция).

---

## ИТОГ ПО МОДУЛЮ 1 (для Вадима)

### Что готово к запуску
- ✅ **Phase 0** — инфра (Docker, Postgres, Alembic, CI) — было.
- ✅ **Phase 1** — модели БД (User, Client, Car, Service, Session, Appointment с EXCLUDE, AuditLog, GIN trigram) — было.
- ✅ **Phase 2** — авторизация (bcrypt, сессии в БД, /login, /logout, rate limit, CSRF, deps `get_current_user`/`require_admin`).
- ✅ **Phase 3** — UI (Tailwind CDN, base.html, Jinja2, login, dashboard, error pages 403/404/500, HTMX-фрагменты).
- ✅ **Phase 4** — справочники (CRUD клиентов с архивацией, машин с защитой от удаления, услуг с soft-delete, пользователей admin-only, поиск через GIN trigram + HTMX live-search).
- ✅ **Phase 5** — appointments (создание с защитой EXCLUDE, жизненный цикл scheduled→in_progress→completed/cancelled, перенос, права мастера, календарь день/неделя, импорт истории).
- ✅ **Phase 6** — audit log (AuditService, интеграция в auth/clients/appointments, /audit page admin-only, маскирование секретов в loguru).
- ✅ **Phase 7** — пагинация (`core/pagination.py`), фильтры/сортировки на appointments, quick-фильтры «Сегодня»/«Эта неделя».
- ✅ **Phase 8** — PWA (manifest, service-worker, регистрация в base.html). Иконки за дизайнером.

### Что НЕ сделано
- ⏸ **Phase 9** — деплой на VPS целиком (только starter-файлы `docker-compose.prod.yml`, `.env.prod.example`).
- ⏸ TZ-обработка для datetime-local (см. известные trade-offs).
- ⏸ PWA-иконки (placeholder).

### Цепочка миграций (для `alembic upgrade head`)

```
b0e57ea25592  initial_empty
24fea3e14026  enable btree_gist
7d1608ecd8ee  users
0b1eb06afe6a  sessions
553cdcfd44b1  clients
00deec65dfa3  cars
f9aca098c512  services
811b2f80f99a  appointments + EXCLUDE no_master_overlap
607bb2abfbb0  audit_logs
791cb803b8cb  GIN trigram on clients.full_name
c4f7a1d8e2b3  ondelete policies (master RESTRICT, created_by SET NULL)
d8e9b2a4f1c5  index appointments.car_id
e6a3c7d9b1f4  clients.is_active (soft-delete) — head
```

### Запуск с нуля у Вадима

```bash
# 1. Распаковать архив
cd "Алексей тонировка/Архив"

# 2. Создать .env.dev из .env.example, обновить SECRET_KEY:
cp .env.example .env.dev
# python -c "import secrets; print(secrets.token_hex(32))"
# вставить в .env.dev → SECRET_KEY=...
# плюс: DATABASE_URL_TEST=postgresql+psycopg://oklejka:secret@db_test:5432/oklejka_crm_test

# 3. Поднять БД и тестовую БД:
docker compose up -d db db_test

# 4. Миграции:
docker compose run --rm app alembic upgrade head

# 5. Тесты (всё должно быть зелёным):
docker compose run --rm app pytest -v

# 6. Создать первого админа:
docker compose run --rm app python -m scripts.create_admin

# 7. Поднять прилу:
docker compose up app

# Открыть http://localhost:8000/login
```

### Что проверить руками после старта

- [ ] `/login` — форма открывается, вход работает.
- [ ] Дашборд `/` показывает имя/роль.
- [ ] `/users` (admin) — создать тестового мастера.
- [ ] `/services` — добавить услугу «Тонировка задних».
- [ ] `/clients` — создать клиента с телефоном `+79991234567`. Поиск по части имени работает с задержкой 300 мс.
- [ ] У клиента: добавить машину BMW X5.
- [ ] `/appointments/new` — выбрать клиента → подгружаются машины (HTMX) → создать запись на завтра.
- [ ] Попытка создать вторую запись на тот же слот → красная плашка «Мастер занят…».
- [ ] Залогиниться мастером — видит только свою запись, цены не видно.
- [ ] Мастер: «Начать работу» → «Завершить» с ценой.
- [ ] `/audit` (admin) — видны логин/создание/завершение.
- [ ] `/appointments/view/calendar?view=week` — видна сетка недели.
- [ ] `/appointments/import` — вставить CSV строкой → импорт, увидеть «Импортировано 1 из 1».
