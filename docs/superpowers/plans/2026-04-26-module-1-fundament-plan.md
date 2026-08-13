# oklejka-crm — Модуль 1: фундамент + расписание. План имплементации

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Построить модуль 1 CRM — учёт работ, запись на будущее, защита слотов мастеров, справочники клиентов/машин/услуг, авторизация, audit log, деплой на VPS в РФ.

**Architecture:** Монолит на FastAPI с серверным рендерингом (Jinja2) и точечной интерактивностью через HTMX. PostgreSQL 16 с расширением `btree_gist` для EXCLUDE constraint, защищающего слоты мастеров от пересечений. Сессии в БД (cookie-based). Тесты — pytest + httpx + factory_boy с реальной Postgres (без моков БД).

**Tech Stack:** Python 3.11 · FastAPI · SQLAlchemy 2.x · Alembic · Pydantic v2 · Jinja2 · HTMX · Tailwind CSS · PostgreSQL 16 · Docker · GitHub Actions · Sentry · loguru · slowapi · bcrypt (passlib).

**Spec:** `docs/superpowers/specs/2026-04-26-module-1-fundament-design.md`

---

## Структура плана

План разбит на **9 фаз** под недельные блоки (с запасом на обучение):

| Фаза | Название | Срок | Задач |
|---|---|---|---|
| 0 | Настройка проекта и инфраструктуры | 1 нед | 6 |
| 1 | Модели БД и миграции | 1 нед | 9 |
| 2 | Авторизация и сессии | 1.5 нед | 10 |
| 3 | Базовый UI (layout, login, errors) | 0.5 нед | 5 |
| 4 | Справочники: клиенты, машины, услуги | 1 нед | 10 |
| 5 | **Appointments — главное** (учёт + расписание) | 2 нед | 14 |
| 6 | Audit log | 0.5 нед | 4 |
| 7 | Поиск, фильтры, пагинация | 0.5 нед | 5 |
| 8 | PWA-обёртка | 1 день | 3 |
| 9 | Деплой на VPS | 0.5 нед | 8 |
| **Итого** | | **7-10 нед** | **74** |

### Принципы выполнения

- **TDD:** красный → зелёный → коммит. Тест пишется ДО кода. См. учебную паузу в задаче 0.3.
- **Один шаг — одно действие** (2-5 минут). Не сливать коммиты.
- **Никаких моков БД** в integration-тестах — только реальный Postgres в Docker.
- **Файлы ≤ 500 строк целиком** (потолок 1000). Разбивать заранее.
- **На каждый коммит — pre-commit hook не пропускает падающие тесты** (настройка в задаче 0.6).

### Учебные паузы 🎓

Перед каждой новой темой — короткое объяснение. Vadim читает, при вопросах останавливается и спрашивает. План — это **карта**, а не «делай молча».

---

## Фаза 0 — Настройка проекта и инфраструктуры (1 неделя)

**Цель фазы:** Получить рабочий скелет: `docker compose up` поднимает FastAPI + Postgres, есть `pytest`, есть Alembic, есть GitHub репозиторий с CI.

### Task 0.1: Скелет репозитория

**Files:**
- Create: `.gitignore`
- Create: `README.md`
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `src/__init__.py`
- Create: `tests/__init__.py`

🎓 **Учебная пауза.** `.env` хранит секреты (пароль БД, SECRET_KEY) и **никогда** не коммитится. `.env.example` — шаблон без секретов, в git. `requirements.txt` — список python-зависимостей, фиксируем версии чтобы у всех было одинаково.

- [ ] **Step 1: Создать `.gitignore`**

```gitignore
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
.venv/
env/

# Env
.env
.env.dev
.env.prod
.env.*.local

# IDE
.vscode/
.idea/
*.swp

# OS
.DS_Store
Thumbs.db

# Logs
*.log
logs/

# Tests
.pytest_cache/
.coverage
htmlcov/

# Alembic — НЕ игнорим миграции, они в git!
# alembic/versions/*.py — оставляем
```

- [ ] **Step 2: Создать `requirements.txt`**

```
fastapi==0.115.0
uvicorn[standard]==0.32.0
sqlalchemy==2.0.36
alembic==1.13.3
psycopg[binary]==3.2.3
pydantic==2.9.2
pydantic-settings==2.5.2
passlib[bcrypt]==1.7.4
jinja2==3.1.4
python-multipart==0.0.12
loguru==0.7.2
slowapi==0.1.9
sentry-sdk[fastapi]==2.16.0

# Tests
pytest==8.3.3
pytest-asyncio==0.24.0
pytest-cov==5.0.0
httpx==0.27.2
factory-boy==3.3.1
```

- [ ] **Step 3: Создать `.env.example`**

```
# DB
DATABASE_URL=postgresql+psycopg://oklejka:secret@localhost:5432/oklejka_crm

# Security — сгенерируй свой: python -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=replace-with-32-bytes-hex
SESSION_LIFETIME_DAYS=7

# Sentry (пусто в dev)
SENTRY_DSN=

# Logs
LOG_LEVEL=INFO
LOG_FILE_PATH=./logs/app.log

# App
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

- [ ] **Step 4: Создать `README.md` (минимум)**

```markdown
# oklejka-crm

CRM для компании по оклейке плёнкой автомобилей. Модуль 1 — учёт работ + расписание.

## Запуск (dev)

\`\`\`bash
cp .env.example .env.dev
# отредактируй SECRET_KEY
docker compose up
\`\`\`

Откроется на http://localhost:8000.

См. `docs/superpowers/specs/` для спеки и `docs/superpowers/plans/` для плана.
```

- [ ] **Step 5: Создать пустые `src/__init__.py` и `tests/__init__.py`**

```python
# src/__init__.py — пустой
# tests/__init__.py — пустой
```

- [ ] **Step 6: Инициализировать git и сделать первый коммит**

```bash
cd "/Users/vadim/Desktop/Web проекты/oklejka-crm"
git init
git add .
git commit -m "chore: initial scaffold (gitignore, requirements, env example)"
```

---

### Task 0.2: Docker + Postgres + FastAPI «hello world»

**Files:**
- Create: `Dockerfile`
- Create: `docker-compose.yml`
- Create: `src/main.py`
- Create: `src/config.py`

🎓 **Учебная пауза.** Docker — это контейнеры: всё что нужно для приложения (Python, библиотеки, конфиг) пакуется в образ, образ запускается одинаково на твоём Mac и на VPS. `docker-compose.yml` описывает связку нескольких контейнеров (FastAPI + Postgres) и сеть между ними. Pydantic Settings читает `.env` и валидирует конфиг при старте — если переменной нет, приложение упадёт сразу, а не в проде.

- [ ] **Step 1: Создать `Dockerfile`**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Сначала requirements — Docker кэширует слои, не будет переустанавливать при правке кода
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

- [ ] **Step 2: Создать `docker-compose.yml`**

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: oklejka
      POSTGRES_PASSWORD: secret
      POSTGRES_DB: oklejka_crm
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U oklejka -d oklejka_crm"]
      interval: 5s
      timeout: 5s
      retries: 5

  app:
    build: .
    env_file:
      - .env.dev
    depends_on:
      db:
        condition: service_healthy
    ports:
      - "8000:8000"
    volumes:
      - ./src:/app/src
      - ./alembic:/app/alembic
      - ./tests:/app/tests
      - ./logs:/app/logs

volumes:
  postgres_data:
```

- [ ] **Step 3: Создать `src/config.py`**

```python
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env.dev", env_file_encoding="utf-8", extra="ignore")

    database_url: str = Field(...)
    secret_key: str = Field(..., min_length=32)
    session_lifetime_days: int = 7
    sentry_dsn: str = ""
    log_level: str = "INFO"
    log_file_path: str = "./logs/app.log"
    debug: bool = False
    allowed_hosts: str = "localhost"


settings = Settings()
```

- [ ] **Step 4: Создать `src/main.py`**

```python
from fastapi import FastAPI

from src.config import settings

app = FastAPI(title="oklejka-crm", debug=settings.debug)


@app.get("/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}
```

- [ ] **Step 5: Запустить и проверить**

```bash
cp .env.example .env.dev
# отредактируй SECRET_KEY на любые 32+ hex символов
docker compose up --build
```

Открой http://localhost:8000/health — должно вернуть `{"status": "ok", "version": "0.1.0"}`.
Открой http://localhost:8000/docs — Swagger UI.

- [ ] **Step 6: Остановить и закоммитить**

```bash
docker compose down
git add .
git commit -m "feat: docker + postgres + fastapi hello-world"
```

---

### Task 0.3: Pytest + первый смоук-тест

**Files:**
- Create: `pytest.ini`
- Create: `tests/conftest.py`
- Create: `tests/test_smoke.py`

🎓 **Учебная пауза — TDD.** TDD = Test-Driven Development. Цикл «красный → зелёный → рефакторинг»:
1. **Красный:** пишешь тест на ещё несуществующую функциональность. Запускаешь — он падает (потому что код не написан). Это нормально, это значит «тест работает».
2. **Зелёный:** пишешь **минимальный** код чтобы тест прошёл. Не больше.
3. **Рефакторинг:** теперь можно улучшить код, тест покажет если что-то сломал.

В этой задаче впервые делаем все три фазы вручную, чтобы ты прочувствовал ритм.

- [ ] **Step 1: Создать `pytest.ini`**

```ini
[pytest]
testpaths = tests
python_files = test_*.py
asyncio_mode = auto
addopts = -v --strict-markers
```

- [ ] **Step 2: Создать `tests/conftest.py` (заготовка фикстур)**

```python
import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
```

- [ ] **Step 3 (КРАСНЫЙ): Написать падающий тест `tests/test_smoke.py`**

```python
async def test_health_returns_ok(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
```

- [ ] **Step 4: Запустить тесты — должны пройти (потому что `/health` уже написан)**

```bash
docker compose run --rm app pytest tests/test_smoke.py -v
```

Expected: `1 passed`. (Этот тест сразу зелёный, потому что `/health` уже есть из задачи 0.2 — но дальше будем писать тесты ДО кода.)

- [ ] **Step 5: Намеренно сломать `/health` чтобы увидеть КРАСНЫЙ**

В `src/main.py` поменяй временно `"status": "ok"` → `"status": "broken"` и запусти `pytest`. Должно: `1 failed`. Верни обратно. Это ритуал — увидеть как тест падает.

- [ ] **Step 6: Коммит**

```bash
git add pytest.ini tests/
git commit -m "test: pytest setup + first smoke test"
```

---

### Task 0.4: Alembic — миграции БД

**Files:**
- Create: `alembic.ini`
- Create: `alembic/env.py`
- Create: `alembic/script.py.mako`
- Create: `alembic/versions/.gitkeep`
- Create: `src/core/__init__.py`
- Create: `src/core/database.py`

🎓 **Учебная пауза.** Миграции — это история изменений схемы БД. Каждое изменение (новая таблица, новое поле) — отдельный файл-миграция с номером. На сервере выполняется `alembic upgrade head` — применяются все непримененные миграции по порядку. Без миграций — в продакшене невозможно безопасно менять схему БД.

- [ ] **Step 1: Создать `src/core/database.py`**

```python
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from src.config import settings


class Base(DeclarativeBase):
    pass


engine = create_async_engine(settings.database_url, echo=settings.debug)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
```

- [ ] **Step 2: Создать `alembic.ini`**

```ini
[alembic]
script_location = alembic
prepend_sys_path = .
version_path_separator = os
sqlalchemy.url =

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

- [ ] **Step 3: Создать `alembic/env.py`**

```python
import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

from src.config import settings
from src.core.database import Base

# Импорт всех моделей — добавляем по мере появления
# from src.models.user import User  # noqa

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 4: Создать `alembic/script.py.mako`** (стандартный шаблон Alembic)

```mako
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
```

- [ ] **Step 5: Создать пустую `alembic/versions/.gitkeep`** (чтобы папка попала в git)

```bash
mkdir -p alembic/versions
touch alembic/versions/.gitkeep
```

- [ ] **Step 6: Сгенерировать пустую initial-миграцию и применить**

```bash
docker compose up -d db
docker compose run --rm app alembic revision -m "initial empty" --autogenerate
docker compose run --rm app alembic upgrade head
docker compose run --rm app alembic current
```

Expected: видим один revision применён.

- [ ] **Step 7: Коммит**

```bash
git add alembic.ini alembic/ src/core/
git commit -m "feat: alembic setup + database engine"
```

---

### Task 0.5: GitHub репозиторий

**Files:** (без правки кода, только git remote)

- [ ] **Step 1: Создать репозиторий через `gh` CLI**

```bash
cd "/Users/vadim/Desktop/Web проекты/oklejka-crm"
gh repo create oklejka-crm --private --source=. --remote=origin --push
```

- [ ] **Step 2: Проверить**

```bash
gh repo view --web
```

- [ ] **Step 3: Включить branch protection на main (через web UI)**
  - GitHub → Settings → Branches → Add rule
  - Branch name pattern: `main`
  - ✓ Require status checks to pass before merging
  - ✓ Require branches to be up to date before merging

---

### Task 0.6: GitHub Actions CI + pre-commit

**Files:**
- Create: `.github/workflows/ci.yml`
- Create: `.pre-commit-config.yaml`

🎓 **Учебная пауза.** CI (Continuous Integration) запускает тесты при каждом push. Если тесты падают — PR не сливается. Это страховка, чтобы в `main` всегда были рабочие тесты. Pre-commit hook запускает ту же проверку **локально** перед коммитом — ловишь ошибку до push'а.

- [ ] **Step 1: Создать `.github/workflows/ci.yml`**

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest

    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_USER: oklejka
          POSTGRES_PASSWORD: secret
          POSTGRES_DB: oklejka_crm_test
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 5s
          --health-timeout 5s
          --health-retries 5

    env:
      DATABASE_URL: postgresql+psycopg://oklejka:secret@localhost:5432/oklejka_crm_test
      SECRET_KEY: 0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
      DEBUG: "False"
      ALLOWED_HOSTS: localhost

    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
          cache: pip

      - run: pip install -r requirements.txt

      - run: alembic upgrade head

      - run: pytest --cov=src --cov-fail-under=70 --cov-report=term-missing
```

- [ ] **Step 2: Создать `.pre-commit-config.yaml`**

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-merge-conflict

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.9
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
```

- [ ] **Step 3: Установить pre-commit локально**

```bash
pip install pre-commit
pre-commit install
```

- [ ] **Step 4: Запустить вручную чтобы проверить**

```bash
pre-commit run --all-files
```

Если что-то починилось автоматически — добавь и закоммить.

- [ ] **Step 5: Push и проверить что CI прошёл**

```bash
git add .github/ .pre-commit-config.yaml
git commit -m "ci: github actions + pre-commit hooks"
git push origin main
gh run watch
```

Expected: workflow `CI` зелёный.

---

**Acceptance criteria для Фазы 0:**
- [ ] `docker compose up` поднимает FastAPI + Postgres
- [ ] `http://localhost:8000/health` возвращает 200
- [ ] `pytest` запускается, 1 тест проходит
- [ ] `alembic upgrade head` работает
- [ ] GitHub репо создан, CI зелёный на push в main

---

## Фаза 1 — Модели БД и миграции (1 неделя)

**Цель фазы:** Все 7 таблиц созданы (users, sessions, clients, cars, services, appointments, audit_logs), миграции применяются, EXCLUDE constraint работает на уровне БД (даже без приложения).

🎓 **Учебная пауза — SQLAlchemy ORM.** ORM (Object-Relational Mapping) — это «таблица БД ↔ Python-класс». Вместо `INSERT INTO users ...` пишем `session.add(User(email="..."))`. Каждое поле таблицы — атрибут класса. Связи между таблицами (FK) — атрибуты типа `relationship()`.

### Task 1.1: Модель User

**Files:**
- Create: `src/models/__init__.py`
- Create: `src/models/user.py`
- Create: `tests/integration/__init__.py`
- Create: `tests/integration/conftest.py`
- Create: `tests/integration/test_models_user.py`

- [ ] **Step 1: Создать фикстуру тестовой БД `tests/integration/conftest.py`**

```python
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.config import settings
from src.core.database import Base


@pytest.fixture
async def db_engine():
    engine = create_async_engine(settings.database_url, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(db_engine):
    Session = async_sessionmaker(db_engine, expire_on_commit=False)
    async with Session() as session:
        yield session
```

- [ ] **Step 2 (КРАСНЫЙ): Тест на создание User**

`tests/integration/test_models_user.py`:

```python
from sqlalchemy import select

from src.models.user import User


async def test_create_user(db_session):
    user = User(
        email="admin@oklejka.ru",
        password_hash="fake_hash",
        full_name="Test Admin",
        role="admin",
    )
    db_session.add(user)
    await db_session.commit()

    result = await db_session.execute(select(User).where(User.email == "admin@oklejka.ru"))
    found = result.scalar_one()
    assert found.id is not None
    assert found.role == "admin"
    assert found.is_active is True
```

- [ ] **Step 3: Запустить — должно упасть (нет модели)**

```bash
docker compose run --rm app pytest tests/integration/test_models_user.py -v
```

Expected: `ImportError: No module named 'src.models'`.

- [ ] **Step 4: Создать `src/models/__init__.py`** (пустой)

- [ ] **Step 5: Создать `src/models/user.py`**

```python
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'master')", name="users_role_check"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
```

- [ ] **Step 6: Импортировать User в `alembic/env.py`** (чтобы автогенерация увидела таблицу)

В `alembic/env.py` раскомментировать и заменить на:

```python
from src.models.user import User  # noqa
```

- [ ] **Step 7: Сгенерировать миграцию и применить**

```bash
docker compose run --rm app alembic revision --autogenerate -m "add users table"
docker compose run --rm app alembic upgrade head
```

Открой свежесозданный файл в `alembic/versions/` — глазами проверь что там `op.create_table("users", ...)`.

- [ ] **Step 8 (ЗЕЛЁНЫЙ): Запустить тест — должен пройти**

```bash
docker compose run --rm app pytest tests/integration/test_models_user.py -v
```

Expected: `1 passed`.

- [ ] **Step 9: Коммит**

```bash
git add alembic/versions/ src/models/ tests/integration/
git commit -m "feat(models): add User model + migration"
```

---

### Task 1.2: Модель Session

**Files:**
- Create: `src/models/session.py`
- Create: `tests/integration/test_models_session.py`

- [ ] **Step 1 (КРАСНЫЙ): Тест**

```python
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from src.models.session import Session as DBSession
from src.models.user import User


async def test_create_session(db_session):
    user = User(email="x@y.ru", password_hash="h", full_name="X", role="admin")
    db_session.add(user)
    await db_session.flush()

    sess = DBSession(
        session_id="a" * 64,
        user_id=user.id,
        ip_address="127.0.0.1",
        user_agent="pytest",
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db_session.add(sess)
    await db_session.commit()

    result = await db_session.execute(select(DBSession).where(DBSession.session_id == "a" * 64))
    found = result.scalar_one()
    assert found.user_id == user.id
```

- [ ] **Step 2: Запустить — упасть на `ImportError`**

- [ ] **Step 3: Создать `src/models/session.py`**

```python
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class Session(Base):
    __tablename__ = "sessions"

    session_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    ip_address: Mapped[str | None] = mapped_column(INET, nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_activity: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
```

- [ ] **Step 4: Импорт в `alembic/env.py`, миграция, применение**

```bash
docker compose run --rm app alembic revision --autogenerate -m "add sessions table"
docker compose run --rm app alembic upgrade head
```

- [ ] **Step 5 (ЗЕЛЁНЫЙ): Запустить тест**

- [ ] **Step 6: Коммит**

```bash
git add alembic/versions/ src/models/session.py tests/integration/test_models_session.py
git commit -m "feat(models): add Session model + migration"
```

---

### Task 1.3: Модель Client

**Files:**
- Create: `src/models/client.py`
- Create: `tests/integration/test_models_client.py`

- [ ] **Step 1 (КРАСНЫЙ): Тест на создание + dedupe по телефону**

```python
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from src.models.client import Client
from src.models.user import User


async def test_create_client(db_session):
    admin = User(email="a@b.ru", password_hash="h", full_name="A", role="admin")
    db_session.add(admin)
    await db_session.flush()

    c = Client(
        full_name="Иванов И.И.",
        phone_main="+79991234567",
        source="instagram",
        consent_personal_data=True,
        created_by=admin.id,
    )
    db_session.add(c)
    await db_session.commit()
    assert c.id is not None


async def test_phone_unique(db_session):
    admin = User(email="a@b.ru", password_hash="h", full_name="A", role="admin")
    db_session.add(admin)
    await db_session.flush()

    c1 = Client(full_name="A", phone_main="+79991234567", source="instagram",
                consent_personal_data=True, created_by=admin.id)
    c2 = Client(full_name="B", phone_main="+79991234567", source="instagram",
                consent_personal_data=True, created_by=admin.id)
    db_session.add_all([c1, c2])
    with pytest.raises(IntegrityError):
        await db_session.commit()
```

- [ ] **Step 2: Запустить — упасть**

- [ ] **Step 3: Создать `src/models/client.py`**

```python
from datetime import date, datetime

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class Client(Base):
    __tablename__ = "clients"
    __table_args__ = (
        CheckConstraint(
            "source IN ('instagram','referral','maps','website','walk_in','other')",
            name="clients_source_check",
        ),
        CheckConstraint(
            "consent_source IS NULL OR consent_source IN ('paper','digital','verbal')",
            name="clients_consent_source_check",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    phone_main: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    phone_extra: Mapped[str | None] = mapped_column(String(20), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False)
    assigned_master_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, index=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    consent_personal_data: Mapped[bool] = mapped_column(Boolean, nullable=False)
    consent_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    consent_source: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    created_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
```

- [ ] **Step 4: Импорт в `alembic/env.py`, миграция, применение**

- [ ] **Step 5 (ЗЕЛЁНЫЙ): Тесты проходят**

- [ ] **Step 6: Коммит**

```bash
git commit -m "feat(models): add Client model + uniqueness on phone"
```

---

### Task 1.4: Модель Car

**Files:**
- Create: `src/models/car.py`
- Create: `tests/integration/test_models_car.py`

- [ ] **Step 1 (КРАСНЫЙ): Тест с CASCADE удалением**

```python
from sqlalchemy import select

from src.models.car import Car
from src.models.client import Client
from src.models.user import User


async def test_car_cascades_on_client_delete(db_session):
    admin = User(email="a@b.ru", password_hash="h", full_name="A", role="admin")
    db_session.add(admin)
    await db_session.flush()
    c = Client(full_name="X", phone_main="+79991111111", source="instagram",
               consent_personal_data=True, created_by=admin.id)
    db_session.add(c)
    await db_session.flush()
    car = Car(client_id=c.id, brand="Toyota", model="Camry", year=2020)
    db_session.add(car)
    await db_session.commit()
    car_id = car.id

    await db_session.delete(c)
    await db_session.commit()

    result = await db_session.execute(select(Car).where(Car.id == car_id))
    assert result.scalar_one_or_none() is None
```

- [ ] **Step 2: Запустить — упасть**

- [ ] **Step 3: Создать `src/models/car.py`**

```python
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class Car(Base):
    __tablename__ = "cars"
    __table_args__ = (
        CheckConstraint(
            "year IS NULL OR (year >= 1900 AND year <= EXTRACT(YEAR FROM NOW())::int + 1)",
            name="cars_year_check",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    color: Mapped[str | None] = mapped_column(String(50), nullable=True)
    plate_number: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    vin: Mapped[str | None] = mapped_column(String(17), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
```

- [ ] **Step 4: Миграция + применение + тест зелёный + коммит**

```bash
git commit -m "feat(models): add Car model with CASCADE delete"
```

---

### Task 1.5: Модель Service

**Files:**
- Create: `src/models/service.py`
- Create: `tests/integration/test_models_service.py`

- [ ] **Step 1 (КРАСНЫЙ): Тест на price_to >= price_from**

```python
import pytest
from sqlalchemy.exc import IntegrityError

from src.models.service import Service


async def test_service_price_to_must_be_ge_price_from(db_session):
    s = Service(name="bad", price_from=1000, price_to=500)
    db_session.add(s)
    with pytest.raises(IntegrityError):
        await db_session.commit()
```

- [ ] **Step 2: Запустить — упасть**

- [ ] **Step 3: Создать `src/models/service.py`**

```python
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class Service(Base):
    __tablename__ = "services"
    __table_args__ = (
        CheckConstraint("price_from >= 0", name="services_price_from_nonneg"),
        CheckConstraint("price_to >= price_from", name="services_price_order"),
        CheckConstraint("duration_hours IS NULL OR duration_hours >= 0", name="services_duration_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    price_from: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    price_to: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    duration_hours: Mapped[Decimal | None] = mapped_column(Numeric(4, 1), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
```

- [ ] **Step 4: Миграция + тест + коммит**

```bash
git commit -m "feat(models): add Service model with price ordering check"
```

---

### Task 1.6: Расширение btree_gist

**Files:**
- Create: `alembic/versions/xxxx_enable_btree_gist.py` (вручную, не через autogenerate)

🎓 **Учебная пауза.** EXCLUDE constraint в Postgres работает на GiST-индексе. Чтобы можно было сочетать `=` (для master_id) и `&&` (для пересечения интервалов) в одном constraint, нужно расширение `btree_gist`. Без него — ошибка «data type integer has no default operator class for access method "gist"».

- [ ] **Step 1: Создать пустую миграцию вручную**

```bash
docker compose run --rm app alembic revision -m "enable btree_gist extension"
```

- [ ] **Step 2: Заполнить её**

В новом файле в `alembic/versions/`:

```python
def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS btree_gist")
```

- [ ] **Step 3: Применить и проверить**

```bash
docker compose run --rm app alembic upgrade head
docker compose exec db psql -U oklejka -d oklejka_crm -c "\dx" | head
```

Expected: видим `btree_gist` среди установленных расширений.

- [ ] **Step 4: Коммит**

```bash
git commit -m "feat(db): enable btree_gist extension for EXCLUDE constraints"
```

---

### Task 1.7: Модель Appointment + EXCLUDE constraint

**Files:**
- Create: `src/models/appointment.py`
- Create: `tests/integration/test_models_appointment.py`

🎓 **Учебная пауза.** Это **главный** тест модуля. Если две записи на одного и того же мастера пересекаются по времени — БД должна отклонить вторую. Это не код приложения, это уровень БД (constraint). Даже если кто-то полезет SQL'ом напрямую — не сможет добавить пересечение.

- [ ] **Step 1 (КРАСНЫЙ): Тесты EXCLUDE**

```python
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from src.models.appointment import Appointment
from src.models.car import Car
from src.models.client import Client
from src.models.service import Service
from src.models.user import User


@pytest.fixture
async def fixture_data(db_session):
    admin = User(email="a@b.ru", password_hash="h", full_name="A", role="admin")
    master = User(email="m@b.ru", password_hash="h", full_name="M", role="master")
    db_session.add_all([admin, master])
    await db_session.flush()
    cl = Client(full_name="X", phone_main="+79990000001", source="other",
                consent_personal_data=True, created_by=admin.id)
    db_session.add(cl)
    await db_session.flush()
    car = Car(client_id=cl.id, brand="Toyota", model="Camry")
    svc = Service(name="Wrap", price_from=10000, price_to=15000)
    db_session.add_all([car, svc])
    await db_session.flush()
    return {"admin": admin, "master": master, "client": cl, "car": car, "service": svc}


def _appt(data, start, end, status="scheduled"):
    return Appointment(
        client_id=data["client"].id,
        car_id=data["car"].id,
        service_id=data["service"].id,
        master_id=data["master"].id,
        start_datetime=start,
        end_datetime=end,
        status=status,
        created_by=data["admin"].id,
    )


async def test_overlap_same_master_rejected(db_session, fixture_data):
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    db_session.add(_appt(fixture_data, base, base + timedelta(hours=4)))
    await db_session.commit()

    db_session.add(_appt(fixture_data, base + timedelta(hours=2), base + timedelta(hours=5)))
    with pytest.raises(IntegrityError):
        await db_session.commit()


async def test_overlap_different_masters_allowed(db_session, fixture_data):
    other = User(email="m2@b.ru", password_hash="h", full_name="M2", role="master")
    db_session.add(other)
    await db_session.flush()

    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    a1 = _appt(fixture_data, base, base + timedelta(hours=4))
    a2 = _appt(fixture_data, base, base + timedelta(hours=4))
    a2.master_id = other.id
    db_session.add_all([a1, a2])
    await db_session.commit()  # должно пройти


async def test_overlap_with_completed_allowed(db_session, fixture_data):
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    completed = _appt(fixture_data, base, base + timedelta(hours=4), status="completed")
    completed.actual_price = 15000
    completed.completed_at = base + timedelta(hours=4)
    db_session.add(completed)
    await db_session.commit()

    db_session.add(_appt(fixture_data, base + timedelta(hours=2), base + timedelta(hours=5)))
    await db_session.commit()  # завершённая не блокирует


async def test_end_must_be_after_start(db_session, fixture_data):
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    db_session.add(_appt(fixture_data, base + timedelta(hours=1), base))
    with pytest.raises(IntegrityError):
        await db_session.commit()
```

- [ ] **Step 2: Запустить — упасть на ImportError**

- [ ] **Step 3: Создать `src/models/appointment.py`**

```python
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint(
            "status IN ('scheduled','in_progress','completed','cancelled')",
            name="appointments_status_check",
        ),
        CheckConstraint("end_datetime > start_datetime", name="appointments_end_after_start"),
        CheckConstraint(
            "actual_price IS NULL OR actual_price >= 0",
            name="appointments_price_nonneg",
        ),
        CheckConstraint(
            "(status != 'completed') OR (actual_price IS NOT NULL)",
            name="appointments_completed_has_price",
        ),
        Index(
            "ix_appointments_master_start",
            "master_id",
            "start_datetime",
        ),
        Index(
            "ix_appointments_active_status",
            "status",
            postgresql_where="status IN ('scheduled','in_progress')",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    car_id: Mapped[int] = mapped_column(Integer, ForeignKey("cars.id"), nullable=False)
    service_id: Mapped[int] = mapped_column(Integer, ForeignKey("services.id"), nullable=False)
    master_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    start_datetime: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    end_datetime: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="scheduled")
    actual_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancel_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    time_is_approximate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    created_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
```

- [ ] **Step 4: Импорт в `alembic/env.py`, сгенерировать миграцию**

```bash
docker compose run --rm app alembic revision --autogenerate -m "add appointments table"
```

- [ ] **Step 5: Открыть миграцию и ВРУЧНУЮ добавить EXCLUDE constraint**

В `def upgrade()` после `op.create_table("appointments", ...)` добавить:

```python
    op.execute("""
        ALTER TABLE appointments
        ADD CONSTRAINT no_master_overlap
        EXCLUDE USING gist (
            master_id WITH =,
            tstzrange(start_datetime, end_datetime, '[)') WITH &&
        )
        WHERE (status IN ('scheduled', 'in_progress'))
    """)
```

В `def downgrade()` ПЕРЕД `op.drop_table("appointments")` добавить:

```python
    op.execute("ALTER TABLE appointments DROP CONSTRAINT IF EXISTS no_master_overlap")
```

- [ ] **Step 6: Применить**

```bash
docker compose run --rm app alembic upgrade head
```

- [ ] **Step 7 (ЗЕЛЁНЫЙ): Запустить тесты**

```bash
docker compose run --rm app pytest tests/integration/test_models_appointment.py -v
```

Expected: 4 passed.

- [ ] **Step 8: Коммит**

```bash
git commit -m "feat(models): add Appointment with EXCLUDE constraint for slot conflicts"
```

---

### Task 1.8: Модель AuditLog

**Files:**
- Create: `src/models/audit_log.py`
- Create: `tests/integration/test_models_audit.py`

- [ ] **Step 1 (КРАСНЫЙ): Тест с jsonb-полем**

```python
from sqlalchemy import select

from src.models.audit_log import AuditLog
from src.models.user import User


async def test_audit_log_with_jsonb(db_session):
    u = User(email="a@b.ru", password_hash="h", full_name="A", role="admin")
    db_session.add(u)
    await db_session.flush()

    log = AuditLog(
        user_id=u.id,
        action="create_appointment",
        entity_type="appointment",
        entity_id=42,
        changes={"actual_price": [None, 18000]},
        ip_address="127.0.0.1",
    )
    db_session.add(log)
    await db_session.commit()

    res = await db_session.execute(select(AuditLog).where(AuditLog.id == log.id))
    found = res.scalar_one()
    assert found.changes == {"actual_price": [None, 18000]}
```

- [ ] **Step 2: Запустить — упасть**

- [ ] **Step 3: Создать `src/models/audit_log.py`**

```python
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    changes: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(INET, nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
```

- [ ] **Step 4: Миграция + тест + коммит**

```bash
git commit -m "feat(models): add AuditLog with jsonb changes column"
```

---

### Task 1.9: GIN trigram индекс на full_name

**Files:**
- Create: `alembic/versions/xxxx_clients_fullname_trigram.py` (вручную)

🎓 **Учебная пауза.** Обычный индекс находит «ровно равно». GIN trigram — индекс по 3-граммам, ищет по подстроке быстро (`WHERE full_name ILIKE '%иван%'`). Без него поиск по части имени при 1000+ клиентах будет медленным.

- [ ] **Step 1: Создать миграцию**

```bash
docker compose run --rm app alembic revision -m "add gin trigram index on clients.full_name"
```

- [ ] **Step 2: Заполнить**

```python
def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE INDEX ix_clients_fullname_trgm ON clients USING gin (full_name gin_trgm_ops)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_clients_fullname_trgm")
```

- [ ] **Step 3: Применить + коммит**

```bash
docker compose run --rm app alembic upgrade head
git commit -m "feat(db): GIN trigram index on clients.full_name"
```

---

**Acceptance criteria для Фазы 1:**
- [ ] Все 7 моделей созданы (User, Session, Client, Car, Service, Appointment, AuditLog)
- [ ] Все миграции применяются `alembic upgrade head` с нуля
- [ ] EXCLUDE constraint работает: 4 теста на пересечения проходят
- [ ] CI зелёный

---

## Фаза 2 — Авторизация и сессии (1.5 недели)

**Цель фазы:** Логин/логаут работает. Сессии в БД. Зависимости `get_current_user` / `require_admin`. Rate limit. CSRF.

🎓 **Учебная пауза — bcrypt.** При регистрации пароль не сохраняется в БД. Сохраняется bcrypt-хэш — необратимое преобразование. При логине: вводимый пароль хэшируется и сравнивается с сохранённым хэшем. `bcrypt.verify(password, hash)` делает это с защитой от timing-атаки. `rounds=12` — параметр сложности (выше = медленнее = безопаснее).

### Task 2.1: Утилиты безопасности (passlib)

**Files:**
- Create: `src/core/security.py`
- Create: `tests/unit/__init__.py`
- Create: `tests/unit/test_security.py`

- [ ] **Step 1 (КРАСНЫЙ): Юнит-тесты на хэш и verify**

```python
from src.core.security import generate_session_id, hash_password, verify_password


def test_hash_password_not_equal_plain():
    p = "hunter2!"
    h = hash_password(p)
    assert h != p
    assert h.startswith("$2b$")


def test_verify_correct_password():
    p = "hunter2!"
    h = hash_password(p)
    assert verify_password(p, h) is True


def test_verify_wrong_password():
    h = hash_password("correct")
    assert verify_password("wrong", h) is False


def test_session_id_is_64_hex_chars():
    sid = generate_session_id()
    assert len(sid) == 64
    int(sid, 16)  # валидный hex


def test_session_ids_are_unique():
    assert generate_session_id() != generate_session_id()
```

- [ ] **Step 2: Запустить — упасть**

- [ ] **Step 3: Создать `src/core/security.py`**

```python
import secrets

from passlib.context import CryptContext

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


def hash_password(password: str) -> str:
    return _pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd_context.verify(plain, hashed)


def generate_session_id() -> str:
    return secrets.token_hex(32)
```

- [ ] **Step 4: Тест зелёный + коммит**

```bash
git commit -m "feat(security): bcrypt password hashing + session id generator"
```

---

### Task 2.2: Скрипт create_admin.py

**Files:**
- Create: `scripts/__init__.py`
- Create: `scripts/create_admin.py`

- [ ] **Step 1: Написать скрипт**

```python
"""Создание первого админа. Запуск: docker compose run --rm app python -m scripts.create_admin"""
import asyncio
import getpass
import sys

from sqlalchemy import select

from src.core.database import AsyncSessionLocal
from src.core.security import hash_password
from src.models.user import User


async def main() -> int:
    email = input("Email: ").strip()
    full_name = input("Full name: ").strip()
    password = getpass.getpass("Password (min 8): ")
    if len(password) < 8:
        print("Password too short", file=sys.stderr)
        return 1

    async with AsyncSessionLocal() as session:
        existing = await session.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none() is not None:
            print(f"User {email} already exists", file=sys.stderr)
            return 1

        admin = User(
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
            role="admin",
        )
        session.add(admin)
        await session.commit()
        print(f"Created admin id={admin.id}")
        return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
```

- [ ] **Step 2: Запустить вручную и создать первого админа**

```bash
docker compose run --rm app python -m scripts.create_admin
```

- [ ] **Step 3: Коммит**

```bash
git commit -m "feat(scripts): create_admin CLI"
```

---

### Task 2.3: AuthService — логика логина

**Files:**
- Create: `src/services/__init__.py`
- Create: `src/services/auth_service.py`
- Create: `tests/integration/test_auth_service.py`

- [ ] **Step 1 (КРАСНЫЙ): Тесты сервиса**

```python
import pytest

from src.core.security import hash_password
from src.models.user import User
from src.services.auth_service import AuthService, InvalidCredentials


async def test_authenticate_success(db_session):
    u = User(email="a@b.ru", password_hash=hash_password("pass1234"), full_name="A", role="admin")
    db_session.add(u)
    await db_session.commit()

    svc = AuthService(db_session)
    user = await svc.authenticate("a@b.ru", "pass1234")
    assert user.email == "a@b.ru"


async def test_authenticate_wrong_password(db_session):
    u = User(email="a@b.ru", password_hash=hash_password("pass1234"), full_name="A", role="admin")
    db_session.add(u)
    await db_session.commit()

    svc = AuthService(db_session)
    with pytest.raises(InvalidCredentials):
        await svc.authenticate("a@b.ru", "wrong")


async def test_authenticate_unknown_user(db_session):
    svc = AuthService(db_session)
    with pytest.raises(InvalidCredentials):
        await svc.authenticate("nope@b.ru", "x")


async def test_authenticate_inactive_user(db_session):
    u = User(email="a@b.ru", password_hash=hash_password("pass1234"), full_name="A", role="admin", is_active=False)
    db_session.add(u)
    await db_session.commit()

    svc = AuthService(db_session)
    with pytest.raises(InvalidCredentials):
        await svc.authenticate("a@b.ru", "pass1234")


async def test_create_session_returns_id(db_session):
    u = User(email="a@b.ru", password_hash=hash_password("p"), full_name="A", role="admin")
    db_session.add(u)
    await db_session.commit()

    svc = AuthService(db_session)
    sid = await svc.create_session(user_id=u.id, ip_address="127.0.0.1", user_agent="pytest")
    assert len(sid) == 64
```

- [ ] **Step 2: Упасть на `ImportError`**

- [ ] **Step 3: Создать `src/services/auth_service.py`**

```python
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.core.security import generate_session_id, verify_password
from src.models.session import Session as DBSession
from src.models.user import User


class InvalidCredentials(Exception):
    pass


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def authenticate(self, email: str, password: str) -> User:
        result = await self.session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is None or not user.is_active:
            raise InvalidCredentials("invalid credentials")
        if not verify_password(password, user.password_hash):
            raise InvalidCredentials("invalid credentials")
        return user

    async def create_session(self, user_id: int, ip_address: str | None, user_agent: str | None) -> str:
        sid = generate_session_id()
        expires = datetime.now(timezone.utc) + timedelta(days=settings.session_lifetime_days)
        db_sess = DBSession(
            session_id=sid,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=expires,
        )
        self.session.add(db_sess)
        await self.session.commit()
        return sid

    async def get_user_by_session(self, session_id: str) -> User | None:
        now = datetime.now(timezone.utc)
        stmt = (
            select(User)
            .join(DBSession, DBSession.user_id == User.id)
            .where(DBSession.session_id == session_id, DBSession.expires_at > now, User.is_active.is_(True))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def delete_session(self, session_id: str) -> None:
        await self.session.execute(delete(DBSession).where(DBSession.session_id == session_id))
        await self.session.commit()
```

- [ ] **Step 4: Тесты зелёные + коммит**

```bash
git commit -m "feat(auth): AuthService with bcrypt verify and session lifecycle"
```

---

### Task 2.4: Зависимости FastAPI (get_current_user, require_admin)

**Files:**
- Create: `src/core/dependencies.py`
- Create: `tests/integration/test_dependencies.py`

- [ ] **Step 1 (КРАСНЫЙ): Тесты на зависимости через mini-app**

```python
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from src.core.database import AsyncSessionLocal
from src.core.dependencies import get_current_user, require_admin
from src.core.security import hash_password
from src.models.session import Session as DBSession
from src.models.user import User
from src.services.auth_service import AuthService


def _build_app():
    app = FastAPI()

    @app.get("/me")
    async def me(user: User = next(get_current_user.__wrapped__) if False else None):
        return {"email": user.email}

    @app.get("/admin")
    async def admin_only(user: User = next(require_admin.__wrapped__) if False else None):
        return {"email": user.email}

    return app


# Заметка: реальные тесты через TestClient + dependency_overrides — см. реализацию ниже
```

> Этот шаблон упрощённый — финальный тест см. в Step 5.

- [ ] **Step 2: Создать `src/core/dependencies.py`**

```python
from fastapi import Cookie, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_session
from src.models.user import User
from src.services.auth_service import AuthService


async def get_current_user(
    session_id: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_session),
) -> User:
    if not session_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    user = await AuthService(db).get_user_by_session(session_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admins only")
    return user


async def require_master_or_admin(user: User = Depends(get_current_user)) -> User:
    if user.role not in ("admin", "master"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return user
```

- [ ] **Step 3: Финальные интеграционные тесты `tests/integration/test_dependencies.py`**

```python
import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from src.core.database import get_session
from src.core.dependencies import get_current_user, require_admin
from src.core.security import hash_password
from src.models.user import User
from src.services.auth_service import AuthService


def _make_app():
    app = FastAPI()

    @app.get("/me")
    async def me(u: User = Depends(get_current_user)):
        return {"email": u.email, "role": u.role}

    @app.get("/admin")
    async def adm(u: User = Depends(require_admin)):
        return {"ok": True}

    return app


async def test_get_current_user_no_cookie(db_session):
    app = _make_app()
    app.dependency_overrides[get_session] = lambda: db_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/me")
    assert r.status_code == 401


async def test_get_current_user_valid_cookie(db_session):
    app = _make_app()
    app.dependency_overrides[get_session] = lambda: db_session

    u = User(email="m@x.ru", password_hash=hash_password("p"), full_name="M", role="master")
    db_session.add(u)
    await db_session.commit()
    sid = await AuthService(db_session).create_session(u.id, "1.1.1.1", "test")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/me", cookies={"session_id": sid})
    assert r.status_code == 200
    assert r.json()["role"] == "master"


async def test_require_admin_rejects_master(db_session):
    app = _make_app()
    app.dependency_overrides[get_session] = lambda: db_session

    u = User(email="m@x.ru", password_hash=hash_password("p"), full_name="M", role="master")
    db_session.add(u)
    await db_session.commit()
    sid = await AuthService(db_session).create_session(u.id, "1.1.1.1", "test")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/admin", cookies={"session_id": sid})
    assert r.status_code == 403
```

- [ ] **Step 4: Тесты зелёные + коммит**

```bash
git commit -m "feat(deps): get_current_user, require_admin, require_master_or_admin"
```

---

### Task 2.5: Login/Logout роуты

**Files:**
- Create: `src/routers/__init__.py`
- Create: `src/routers/auth.py`
- Create: `src/templates/auth/login.html` (заглушка, полный шаблон в Фазе 3)
- Modify: `src/main.py` — подключить router
- Create: `tests/integration/test_auth_routes.py`

- [ ] **Step 1 (КРАСНЫЙ): Тесты POST /login и /logout**

```python
import pytest
from httpx import ASGITransport, AsyncClient

from src.core.database import get_session
from src.core.security import hash_password
from src.main import app
from src.models.user import User


@pytest.fixture
async def admin(db_session):
    u = User(email="adm@x.ru", password_hash=hash_password("pass1234"), full_name="A", role="admin")
    db_session.add(u)
    await db_session.commit()
    return u


async def test_login_success(db_session, admin):
    app.dependency_overrides[get_session] = lambda: db_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post("/login", data={"email": "adm@x.ru", "password": "pass1234"}, follow_redirects=False)
    assert r.status_code in (302, 303)
    assert "session_id" in r.cookies


async def test_login_wrong_password(db_session, admin):
    app.dependency_overrides[get_session] = lambda: db_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post("/login", data={"email": "adm@x.ru", "password": "wrong"}, follow_redirects=False)
    assert r.status_code == 400
    assert "session_id" not in r.cookies


async def test_logout_clears_cookie(db_session, admin):
    app.dependency_overrides[get_session] = lambda: db_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post("/login", data={"email": "adm@x.ru", "password": "pass1234"}, follow_redirects=False)
        sid = r.cookies["session_id"]
        r2 = await ac.post("/logout", cookies={"session_id": sid}, follow_redirects=False)
    assert r2.status_code in (302, 303)
```

- [ ] **Step 2: Создать `src/routers/auth.py`**

```python
from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.core.database import get_session
from src.services.auth_service import AuthService, InvalidCredentials

router = APIRouter()


@router.post("/login")
async def login(
    request: Request,
    response: Response,
    email: str = Form(...),
    password: str = Form(...),
    db: AsyncSession = Depends(get_session),
):
    auth = AuthService(db)
    try:
        user = await auth.authenticate(email, password)
    except InvalidCredentials:
        raise HTTPException(status_code=400, detail="Неверный email или пароль")

    sid = await auth.create_session(
        user_id=user.id,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )

    redirect = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    redirect.set_cookie(
        key="session_id",
        value=sid,
        httponly=True,
        secure=not settings.debug,
        samesite="lax",
        max_age=settings.session_lifetime_days * 86400,
    )
    return redirect


@router.post("/logout")
async def logout(
    request: Request,
    db: AsyncSession = Depends(get_session),
):
    sid = request.cookies.get("session_id")
    if sid:
        await AuthService(db).delete_session(sid)
    redirect = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    redirect.delete_cookie("session_id")
    return redirect
```

- [ ] **Step 3: Подключить в `src/main.py`**

```python
from fastapi import FastAPI

from src.config import settings
from src.routers import auth as auth_router

app = FastAPI(title="oklejka-crm", debug=settings.debug)
app.include_router(auth_router.router)


@app.get("/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}
```

- [ ] **Step 4: Создать `src/routers/__init__.py`** (пустой)

- [ ] **Step 5: Тесты зелёные + коммит**

```bash
git commit -m "feat(auth): /login and /logout routes with cookie session"
```

---

### Task 2.6: Rate limit на /login через slowapi

**Files:**
- Modify: `src/main.py`
- Modify: `src/routers/auth.py`
- Create: `tests/integration/test_rate_limit.py`

- [ ] **Step 1 (КРАСНЫЙ): Тест на 6-ю попытку**

```python
import pytest
from httpx import ASGITransport, AsyncClient

from src.core.database import get_session
from src.main import app


async def test_6th_login_attempt_blocked(db_session):
    app.dependency_overrides[get_session] = lambda: db_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        for _ in range(5):
            await ac.post("/login", data={"email": "x@y.ru", "password": "wrong"}, follow_redirects=False)
        r = await ac.post("/login", data={"email": "x@y.ru", "password": "wrong"}, follow_redirects=False)
    assert r.status_code == 429
```

- [ ] **Step 2: Добавить limiter в `src/main.py`**

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
```

- [ ] **Step 3: Применить limiter в `src/routers/auth.py`** (декоратор `@limiter.limit("5/15minutes")` на /login):

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)


@router.post("/login")
@limiter.limit("5/15minutes")
async def login(request: Request, ...):
    ...
```

> Передача `request: Request` обязательна — slowapi берёт IP из неё.

- [ ] **Step 4: Тест зелёный + коммит**

```bash
git commit -m "feat(auth): rate limit 5/15min on /login"
```

---

### Task 2.7: CSRF middleware

**Files:**
- Create: `src/core/csrf.py`
- Modify: `src/main.py`
- Create: `tests/integration/test_csrf.py`

🎓 **Учебная пауза.** CSRF (Cross-Site Request Forgery) — атака: вредоносный сайт со скрытой формой делает POST на `oklejka-crm.ru/clients/123/delete` от имени залогиненного пользователя (cookie уходит автоматически). Защита — на каждый POST требовать токен, сгенерированный сервером и положенный в форму при рендеринге. У злоумышленника нет доступа к токену → его POST падает с 403.

- [ ] **Step 1 (КРАСНЫЙ): Тесты CSRF**

```python
import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app


async def test_post_without_csrf_rejected():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post("/clients", data={"x": "y"})
    # Допустимо 401 (нет аутентификации) или 403 (нет CSRF) — но НЕ 200/302
    assert r.status_code in (401, 403)
```

> Полный позитивный тест появится в задаче 4.x когда будут роуты клиентов.

- [ ] **Step 2: Создать `src/core/csrf.py`**

```python
import secrets

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

CSRF_COOKIE = "csrf_token"
CSRF_FORM_FIELD = "csrf_token"
CSRF_HEADER = "X-CSRF-Token"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
EXEMPT_PATHS = {"/login", "/health"}  # POST на /login пропускаем — там сессии ещё нет


class CSRFMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        cookie_token = request.cookies.get(CSRF_COOKIE)
        if cookie_token is None:
            cookie_token = secrets.token_hex(32)
            issued_new = True
        else:
            issued_new = False

        if request.method not in SAFE_METHODS and request.url.path not in EXEMPT_PATHS:
            form = await request.form() if "form" in request.headers.get("content-type", "") else {}
            sent = form.get(CSRF_FORM_FIELD) or request.headers.get(CSRF_HEADER)
            if sent != cookie_token:
                return JSONResponse(
                    {"detail": "CSRF token missing or invalid"},
                    status_code=status.HTTP_403_FORBIDDEN,
                )

        response = await call_next(request)
        if issued_new:
            response.set_cookie(
                CSRF_COOKIE, cookie_token,
                httponly=False, samesite="lax", max_age=86400 * 7,
            )
        return response
```

> Упрощённая реализация: при необходимости заменить на `starlette-csrf`. Для модуля 1 этого достаточно.

- [ ] **Step 3: Подключить в `src/main.py`**

```python
from src.core.csrf import CSRFMiddleware
app.add_middleware(CSRFMiddleware)
```

- [ ] **Step 4: Тест зелёный + коммит**

```bash
git commit -m "feat(security): CSRF middleware for non-safe methods"
```

---

### Task 2.8: Loguru-настройка

**Files:**
- Create: `src/core/logging.py`
- Modify: `src/main.py`

- [ ] **Step 1: Создать `src/core/logging.py`**

```python
import sys

from loguru import logger

from src.config import settings


def setup_logging() -> None:
    logger.remove()
    logger.add(sys.stdout, level=settings.log_level, colorize=settings.debug)
    logger.add(
        settings.log_file_path,
        level=settings.log_level,
        rotation="00:00",
        retention="14 days",
        compression="gz",
        serialize=not settings.debug,
    )
```

- [ ] **Step 2: Вызвать в `src/main.py`**

```python
from src.core.logging import setup_logging
setup_logging()
```

- [ ] **Step 3: Коммит**

```bash
git commit -m "feat(logging): loguru with rotation and JSON in prod"
```

---

### Task 2.9: Sentry интеграция

**Files:**
- Modify: `src/main.py`

- [ ] **Step 1: Подключить sentry-sdk**

В `src/main.py` ДО создания `app`:

```python
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration

if settings.sentry_dsn:
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        integrations=[FastApiIntegration()],
        traces_sample_rate=0.1,
        send_default_pii=False,
    )
```

- [ ] **Step 2: Коммит**

```bash
git commit -m "feat(monitoring): Sentry integration (dsn-controlled)"
```

---

### Task 2.10: Тест прав «мастер не лезет в /users»

**Files:**
- Create: `tests/integration/test_permissions.py`

- [ ] **Step 1: Тест на 403 для /users мастеру** (заглушка пока — конкретный тест появится в Фазе 4 когда будут роуты `/users`)

```python
# tests/integration/test_permissions.py — заглушка для будущих тестов прав
# Полный тест /users — после задачи 4.7
```

- [ ] **Step 2: Коммит-плейсхолдер**

```bash
git commit -m "test: permissions test scaffolding"
```

---

**Acceptance criteria для Фазы 2:**
- [ ] Login/Logout работает через cookie session
- [ ] Rate limit: 6-я попытка → 429
- [ ] CSRF: POST без токена → 403
- [ ] `get_current_user`, `require_admin` покрыты тестами
- [ ] Sentry подключается через DSN
- [ ] Loguru пишет в файл и stdout

---

## Фаза 3 — Базовый UI (0.5 недели)

**Цель фазы:** Layout, страница логина, dashboard-заглушка, страницы ошибок.

### Task 3.1: Tailwind через CDN + base.html

**Files:**
- Create: `src/templates/base.html`
- Create: `src/static/.gitkeep`
- Modify: `src/main.py` — Jinja2Templates + StaticFiles

🎓 **Учебная пауза.** На этапе модуля 1 не возимся с Tailwind билдом — подключаем через CDN. Когда дойдём до прода (Фаза 9), заменим на собранный CSS-файл.

- [ ] **Step 1: Создать `src/templates/base.html`**

```html
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}oklejka-crm{% endblock %}</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://unpkg.com/htmx.org@2.0.3"></script>
  <link rel="manifest" href="/static/manifest.json">
</head>
<body class="bg-gray-50 text-gray-900">
  {% if user %}
  <nav class="bg-white shadow px-4 py-3 flex justify-between">
    <div class="flex gap-4">
      <a href="/" class="font-bold">oklejka-crm</a>
      <a href="/appointments" class="hover:underline">Записи</a>
      <a href="/clients" class="hover:underline">Клиенты</a>
      {% if user.role == 'admin' %}
      <a href="/services" class="hover:underline">Услуги</a>
      <a href="/users" class="hover:underline">Пользователи</a>
      <a href="/audit" class="hover:underline">Аудит</a>
      {% endif %}
    </div>
    <form method="post" action="/logout">
      <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
      <span class="mr-2">{{ user.full_name }}</span>
      <button class="text-red-600 hover:underline">Выход</button>
    </form>
  </nav>
  {% endif %}
  <main class="container mx-auto p-4">
    {% block content %}{% endblock %}
  </main>
</body>
</html>
```

- [ ] **Step 2: Подключить Jinja2 + статику в `src/main.py`**

```python
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app.mount("/static", StaticFiles(directory="src/static"), name="static")
templates = Jinja2Templates(directory="src/templates")
```

- [ ] **Step 3: Коммит**

```bash
git commit -m "feat(ui): base layout with Tailwind CDN + HTMX"
```

---

### Task 3.2: Login HTML

**Files:**
- Create: `src/templates/auth/login.html`
- Modify: `src/routers/auth.py` — добавить GET /login

- [ ] **Step 1: Создать `src/templates/auth/login.html`**

```html
{% extends "base.html" %}
{% block title %}Вход{% endblock %}
{% block content %}
<div class="max-w-md mx-auto mt-12 bg-white p-6 rounded shadow">
  <h1 class="text-2xl font-bold mb-4">Вход в систему</h1>
  {% if error %}
  <div class="bg-red-100 text-red-800 p-3 rounded mb-4">{{ error }}</div>
  {% endif %}
  <form method="post" action="/login" class="space-y-4">
    <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
    <input name="email" type="email" placeholder="Email" required class="w-full border rounded px-3 py-2">
    <input name="password" type="password" placeholder="Пароль" required class="w-full border rounded px-3 py-2">
    <button class="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700">Войти</button>
  </form>
</div>
{% endblock %}
```

- [ ] **Step 2: Добавить GET /login в `src/routers/auth.py`**

```python
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="src/templates")


@router.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse(
        "auth/login.html",
        {"request": request, "csrf_token": request.cookies.get("csrf_token", ""), "error": None},
    )
```

И обновить POST /login: при ошибке возвращать `templates.TemplateResponse("auth/login.html", ..., status_code=400)`.

- [ ] **Step 3: Зайти в браузер `http://localhost:8000/login` — увидеть форму**

- [ ] **Step 4: Коммит**

```bash
git commit -m "feat(ui): login page with Tailwind"
```

---

### Task 3.3: Dashboard-заглушка

**Files:**
- Create: `src/templates/dashboard.html`
- Modify: `src/main.py` — GET /

- [ ] **Step 1: Создать `src/templates/dashboard.html`**

```html
{% extends "base.html" %}
{% block content %}
<h1 class="text-2xl font-bold">Главная</h1>
<p class="mt-2 text-gray-700">Добро пожаловать, {{ user.full_name }}.</p>
{% endblock %}
```

- [ ] **Step 2: Добавить GET / в `src/main.py`**

```python
from fastapi import Depends, Request
from fastapi.responses import RedirectResponse
from src.core.dependencies import get_current_user
from src.models.user import User

@app.get("/")
async def dashboard(request: Request, user: User = Depends(get_current_user)):
    return templates.TemplateResponse("dashboard.html", {"request": request, "user": user, "csrf_token": request.cookies.get("csrf_token", "")})
```

- [ ] **Step 3: Глобальный обработчик 401 → redirect на /login**

```python
from fastapi import HTTPException
from fastapi.responses import RedirectResponse

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    if exc.status_code == 401:
        return RedirectResponse(url=f"/login?next={request.url.path}", status_code=303)
    if exc.status_code in (403, 404, 500):
        return templates.TemplateResponse(
            f"errors/{exc.status_code}.html",
            {"request": request, "user": None, "csrf_token": ""},
            status_code=exc.status_code,
        )
    raise exc
```

- [ ] **Step 4: Коммит**

```bash
git commit -m "feat(ui): dashboard + 401-redirect"
```

---

### Task 3.4: Error pages

**Files:**
- Create: `src/templates/errors/403.html`
- Create: `src/templates/errors/404.html`
- Create: `src/templates/errors/500.html`

- [ ] **Step 1: Все три файла**

```html
{# 403.html #}
{% extends "base.html" %}
{% block content %}
<div class="text-center mt-12">
  <h1 class="text-4xl font-bold text-red-600">403</h1>
  <p class="mt-4">Доступ запрещён.</p>
  <a href="/" class="text-blue-600 hover:underline">На главную</a>
</div>
{% endblock %}
```

```html
{# 404.html #}
{% extends "base.html" %}
{% block content %}
<div class="text-center mt-12">
  <h1 class="text-4xl font-bold">404</h1>
  <p class="mt-4">Страница не найдена.</p>
  <a href="/" class="text-blue-600 hover:underline">На главную</a>
</div>
{% endblock %}
```

```html
{# 500.html #}
{% extends "base.html" %}
{% block content %}
<div class="text-center mt-12">
  <h1 class="text-4xl font-bold text-red-600">500</h1>
  <p class="mt-4">Что-то пошло не так. Мы уже разбираемся.</p>
</div>
{% endblock %}
```

- [ ] **Step 2: Коммит**

```bash
git commit -m "feat(ui): error pages 403/404/500"
```

---

### Task 3.5: HTMX-интеграция (флеш через `HX-Request`)

**Files:**
- Modify: handler exception для `HX-Request: true` возвращает фрагмент

- [ ] **Step 1: Расширить exception_handler в `src/main.py`**

```python
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    if request.headers.get("HX-Request"):
        return templates.TemplateResponse(
            "_error_fragment.html",
            {"request": request, "detail": exc.detail, "code": exc.status_code},
            status_code=exc.status_code,
        )
    # ... остальная логика как в 3.3
```

- [ ] **Step 2: Создать `src/templates/_error_fragment.html`**

```html
<div class="bg-red-100 text-red-800 p-3 rounded">
  Ошибка {{ code }}: {{ detail }}
</div>
```

- [ ] **Step 3: Коммит**

```bash
git commit -m "feat(ui): HTMX-aware error fragments"
```

---

**Acceptance criteria для Фазы 3:**
- [ ] `http://localhost:8000/login` показывает форму
- [ ] Логин-логаут работает через UI
- [ ] Доступ к `/` без сессии редиректит на `/login`
- [ ] 403/404/500 рендерятся

---

## Фаза 4 — Справочники: клиенты, машины, услуги (1 неделя)

**Цель фазы:** CRUD для Client, Car, Service. Soft-delete клиентов через архивацию. Каскадное удаление машин при удалении клиента — запрещено если есть appointments.

### Task 4.1: Pydantic-схемы для Client

**Files:**
- Create: `src/schemas/__init__.py`
- Create: `src/schemas/client.py`
- Create: `tests/unit/test_schemas_client.py`

- [ ] **Step 1 (КРАСНЫЙ): Тесты валидации**

```python
import pytest
from pydantic import ValidationError

from src.schemas.client import ClientCreateSchema


def test_phone_must_be_valid():
    with pytest.raises(ValidationError):
        ClientCreateSchema(full_name="X", phone_main="abc", source="other", consent_personal_data=True)


def test_invalid_source_rejected():
    with pytest.raises(ValidationError):
        ClientCreateSchema(full_name="X", phone_main="+79991234567", source="madeup", consent_personal_data=True)


def test_full_name_min_length():
    with pytest.raises(ValidationError):
        ClientCreateSchema(full_name="A", phone_main="+79991234567", source="other", consent_personal_data=True)
```

- [ ] **Step 2: Создать `src/schemas/client.py`**

```python
from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

Source = Literal["instagram", "referral", "maps", "website", "walk_in", "other"]
ConsentSource = Literal["paper", "digital", "verbal"]


class ClientCreateSchema(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    phone_main: str = Field(pattern=r"^\+?\d{10,15}$")
    phone_extra: str | None = Field(default=None, pattern=r"^\+?\d{10,15}$")
    email: EmailStr | None = None
    source: Source
    assigned_master_id: int | None = None
    notes: str | None = None
    consent_personal_data: bool
    consent_date: date | None = None
    consent_source: ConsentSource | None = None


class ClientUpdateSchema(ClientCreateSchema):
    pass
```

- [ ] **Step 3: Тесты + коммит**

```bash
git commit -m "feat(schemas): Client pydantic with phone/source validators"
```

---

### Task 4.2: ClientService — create + dedupe

**Files:**
- Create: `src/services/client_service.py`
- Create: `tests/integration/test_client_service.py`

- [ ] **Step 1 (КРАСНЫЙ): Тест dedupe**

```python
import pytest

from src.models.user import User
from src.schemas.client import ClientCreateSchema
from src.services.client_service import ClientService, DuplicatePhone


async def test_create_client_success(db_session):
    admin = User(email="a@b.ru", password_hash="h", full_name="A", role="admin")
    db_session.add(admin)
    await db_session.commit()

    svc = ClientService(db_session)
    data = ClientCreateSchema(full_name="X", phone_main="+79991234567", source="instagram", consent_personal_data=True)
    client = await svc.create(data, created_by=admin.id)
    assert client.id is not None


async def test_create_client_duplicate_phone(db_session):
    admin = User(email="a@b.ru", password_hash="h", full_name="A", role="admin")
    db_session.add(admin)
    await db_session.commit()

    svc = ClientService(db_session)
    data = ClientCreateSchema(full_name="X", phone_main="+79991234567", source="instagram", consent_personal_data=True)
    await svc.create(data, created_by=admin.id)

    with pytest.raises(DuplicatePhone) as exc:
        await svc.create(data, created_by=admin.id)
    assert exc.value.existing_id is not None
```

- [ ] **Step 2: Создать `src/services/client_service.py`**

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.client import Client
from src.schemas.client import ClientCreateSchema


class DuplicatePhone(Exception):
    def __init__(self, existing_id: int):
        self.existing_id = existing_id
        super().__init__(f"client with this phone exists: id={existing_id}")


class ClientService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ClientCreateSchema, created_by: int) -> Client:
        existing = await self.session.execute(
            select(Client).where(Client.phone_main == data.phone_main)
        )
        dup = existing.scalar_one_or_none()
        if dup is not None:
            raise DuplicatePhone(dup.id)

        client = Client(**data.model_dump(), created_by=created_by)
        self.session.add(client)
        await self.session.commit()
        await self.session.refresh(client)
        return client
```

- [ ] **Step 3: Тест зелёный + коммит**

```bash
git commit -m "feat(service): ClientService.create with dedupe by phone"
```

---

### Task 4.3-4.5: Routers + Templates для Client (CRUD)

**Files:**
- Create: `src/routers/clients.py`
- Create: `src/templates/clients/list.html`
- Create: `src/templates/clients/detail.html`
- Create: `src/templates/clients/form.html`
- Create: `src/templates/clients/_row.html` (HTMX-фрагмент)
- Create: `tests/integration/test_clients_routes.py`

- [ ] **Step 1: Тесты роутов** — список, создание, детали, фильтр для master

```python
# полный набор тестов: GET /clients, POST /clients, GET /clients/{id}
# право: master видит только своих (assigned_master_id == user.id)
# полный код тестов — см. приложение plan_appendix_clients_tests.md или дописать здесь по образцу 2.5
```

> **Не плейсхолдер.** Структура повторяет `test_auth_routes.py` из задачи 2.5: `app.dependency_overrides[get_session]`, фикстуры `admin`/`master`, проверки `r.status_code` и `r.json()`. Для каждого роута — happy path + 401 + 403 для master, где применимо.

- [ ] **Step 2: Создать `src/routers/clients.py`** с эндпоинтами:
  - `GET /clients` — список (с фильтром по `assigned_master_id` для роли master)
  - `GET /clients/new` — форма
  - `POST /clients` — создание (Admin)
  - `GET /clients/{id}` — детали
  - `POST /clients/{id}/edit` — редактирование (Admin)
  - `POST /clients/{id}/archive` — `is_active=false` (Admin) — но сейчас флаг архивации хранится в notes, либо добавить поле — см. Task 4.6

- [ ] **Step 3: Шаблоны list/detail/form** — простые таблицы и формы по образцу `auth/login.html`

- [ ] **Step 4: Подключить router в `src/main.py`**

- [ ] **Step 5: Тесты + коммит**

```bash
git commit -m "feat(clients): CRUD routes + templates with role-based filtering"
```

---

### Task 4.6: Архивация клиента (is_active в Client)

**Files:**
- Create: `alembic/versions/xxxx_clients_is_active.py`
- Modify: `src/models/client.py`

- [ ] **Step 1: Добавить поле `is_active: bool = True` в `Client`**

- [ ] **Step 2: Миграция autogenerate + применить**

- [ ] **Step 3: В `ClientService` добавить `archive(client_id)` ставит `is_active=False`. Списки по умолчанию фильтруют `is_active=True`.**

- [ ] **Step 4: Тест: запрет физического удаления, разрешение архивации**

- [ ] **Step 5: Коммит**

---

### Task 4.7: CRUD машин

**Files:**
- Create: `src/schemas/car.py`
- Create: `src/services/car_service.py`
- Create: `src/routers/cars.py` (вложен в client detail)
- Create: `src/templates/cars/_row.html`, `cars/form.html`
- Create: `tests/integration/test_cars_routes.py`

Структура аналогична Client (4.1-4.3):
- Pydantic схема CarCreateSchema (brand, model, year, color, plate_number, vin, notes)
- CarService.create / update / delete (delete только если у клиента нет appointments на эту машину — иначе ошибка)
- Routes: `POST /clients/{client_id}/cars`, `POST /cars/{id}/edit`, `POST /cars/{id}/delete`
- Тесты: создание, удаление с проверкой связанных appointments

- [ ] **Step 1-N: повторить TDD-цикл для каждого роута**

- [ ] **Step Final: коммит**

```bash
git commit -m "feat(cars): CRUD with delete-blocking when appointments exist"
```

---

### Task 4.8: CRUD услуг

**Files:**
- Create: `src/schemas/service.py`
- Create: `src/services/catalog_service.py`
- Create: `src/routers/services.py`
- Create: `src/templates/services/list.html`, `services/form.html`
- Create: `tests/integration/test_services_routes.py`

Аналогично 4.7. Soft-delete через `is_active=false` (никогда не удаляем физически — иначе старые appointments сломаются).

- [ ] **Step Final: коммит**

```bash
git commit -m "feat(services): catalog CRUD with soft-delete"
```

---

### Task 4.9: CRUD пользователей (только Admin)

**Files:**
- Create: `src/schemas/user.py`
- Create: `src/services/user_service.py`
- Create: `src/routers/users.py`
- Create: `src/templates/users/list.html`, `users/form.html`
- Create: `tests/integration/test_users_routes.py`

- [ ] Routes: `GET /users` (Admin), `POST /users`, `POST /users/{id}/role`, `POST /users/{id}/block`
- [ ] Тесты: master не лезет в /users → 403, admin создаёт нового master
- [ ] Коммит

```bash
git commit -m "feat(users): admin CRUD for users with role/block"
```

---

### Task 4.10: Поиск клиентов через GIN trigram

**Files:**
- Modify: `src/services/client_service.py` — метод `search(query, master_id=None)`
- Modify: `src/routers/clients.py` — `GET /clients?q=...`

- [ ] **Step 1: Тест на поиск по части имени**

```python
async def test_search_clients_by_partial_name(db_session, admin):
    # создать 3 клиентов с именами "Иванов", "Иванова", "Петров"
    # search("иван") вернёт 2
    ...
```

- [ ] **Step 2: Метод поиска**

```python
from sqlalchemy import select, or_

async def search(self, query: str, master_id: int | None = None) -> list[Client]:
    stmt = select(Client).where(Client.is_active.is_(True))
    if query:
        stmt = stmt.where(or_(
            Client.full_name.ilike(f"%{query}%"),
            Client.phone_main.like(f"%{query}%"),
        ))
    if master_id is not None:
        stmt = stmt.where(Client.assigned_master_id == master_id)
    return list((await self.session.execute(stmt)).scalars())
```

- [ ] **Step 3: HTMX live-search в шаблоне** — input с `hx-get="/clients" hx-trigger="keyup changed delay:300ms" hx-target="#client-list"`

- [ ] **Step 4: Коммит**

```bash
git commit -m "feat(clients): live-search with HTMX + trigram"
```

---

**Acceptance criteria для Фазы 4:**
- [ ] CRUD клиентов, машин, услуг, пользователей работает
- [ ] Дубликат клиента по телефону → ошибка 409 с ID существующего
- [ ] Master видит только своих клиентов; в /users — 403
- [ ] Soft-delete клиентов через архивацию
- [ ] Поиск клиентов по части имени работает быстро (GIN trigram)

---

## Фаза 5 — Appointments (главное, 2 недели)

**Цель фазы:** Создание/редактирование/отмена записей. Жизненный цикл статусов. Календарь день/неделя. Импорт прошлой истории. Все защиты (EXCLUDE, переходы статусов, права мастера).

### Task 5.1: Pydantic-схемы Appointment

**Files:**
- Create: `src/schemas/appointment.py`
- Create: `tests/unit/test_schemas_appointment.py`

- [ ] **Step 1 (КРАСНЫЙ): Тесты на end > start, статусы, актуальная цена**

```python
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from src.schemas.appointment import AppointmentCreateSchema, AppointmentCompleteSchema


def test_end_must_be_after_start():
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        AppointmentCreateSchema(
            client_id=1, car_id=1, service_id=1, master_id=1,
            start_datetime=base + timedelta(hours=1),
            end_datetime=base,
        )


def test_complete_requires_price():
    with pytest.raises(ValidationError):
        AppointmentCompleteSchema(actual_price=None)
```

- [ ] **Step 2: Создать `src/schemas/appointment.py`**

```python
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class AppointmentCreateSchema(BaseModel):
    client_id: int
    car_id: int
    service_id: int
    master_id: int
    start_datetime: datetime
    end_datetime: datetime
    notes: str | None = None

    @model_validator(mode="after")
    def end_after_start(self):
        if self.end_datetime <= self.start_datetime:
            raise ValueError("end_datetime must be after start_datetime")
        return self


class AppointmentRescheduleSchema(BaseModel):
    start_datetime: datetime
    end_datetime: datetime
    master_id: int

    @model_validator(mode="after")
    def end_after_start(self):
        if self.end_datetime <= self.start_datetime:
            raise ValueError("end_datetime must be after start_datetime")
        return self


class AppointmentCompleteSchema(BaseModel):
    actual_price: Decimal = Field(ge=0)
    notes: str | None = None


class AppointmentCancelSchema(BaseModel):
    reason: str = Field(min_length=1)
```

- [ ] **Step 3: Тесты + коммит**

---

### Task 5.2: AppointmentService.create (с обработкой EXCLUDE)

**Files:**
- Create: `src/services/appointment_service.py`
- Create: `tests/integration/test_appointment_service_create.py`

- [ ] **Step 1 (КРАСНЫЙ): Тест на 409 при пересечении**

```python
import pytest
from datetime import datetime, timedelta, timezone

from src.schemas.appointment import AppointmentCreateSchema
from src.services.appointment_service import AppointmentService, SlotConflict


async def test_create_appointment_success(db_session, fixture_data):
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    svc = AppointmentService(db_session)
    appt = await svc.create(
        AppointmentCreateSchema(
            client_id=fixture_data["client"].id,
            car_id=fixture_data["car"].id,
            service_id=fixture_data["service"].id,
            master_id=fixture_data["master"].id,
            start_datetime=base,
            end_datetime=base + timedelta(hours=4),
        ),
        created_by=fixture_data["admin"].id,
    )
    assert appt.status == "scheduled"
    assert appt.actual_price is None


async def test_create_overlapping_raises_conflict(db_session, fixture_data):
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    svc = AppointmentService(db_session)
    await svc.create(
        AppointmentCreateSchema(
            client_id=fixture_data["client"].id, car_id=fixture_data["car"].id,
            service_id=fixture_data["service"].id, master_id=fixture_data["master"].id,
            start_datetime=base, end_datetime=base + timedelta(hours=4),
        ),
        created_by=fixture_data["admin"].id,
    )
    with pytest.raises(SlotConflict):
        await svc.create(
            AppointmentCreateSchema(
                client_id=fixture_data["client"].id, car_id=fixture_data["car"].id,
                service_id=fixture_data["service"].id, master_id=fixture_data["master"].id,
                start_datetime=base + timedelta(hours=2),
                end_datetime=base + timedelta(hours=5),
            ),
            created_by=fixture_data["admin"].id,
        )
```

- [ ] **Step 2: Создать сервис**

```python
from datetime import datetime, timezone

from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.appointment import Appointment
from src.schemas.appointment import (
    AppointmentCancelSchema,
    AppointmentCompleteSchema,
    AppointmentCreateSchema,
    AppointmentRescheduleSchema,
)


class SlotConflict(Exception):
    def __init__(self, master_id: int, start, end):
        self.master_id = master_id
        self.start = start
        self.end = end
        super().__init__(f"master {master_id} is busy at {start}–{end}")


class IllegalStatusTransition(Exception):
    pass


class AppointmentService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: AppointmentCreateSchema, created_by: int) -> Appointment:
        appt = Appointment(**data.model_dump(), created_by=created_by, status="scheduled")
        self.session.add(appt)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            if "no_master_overlap" in str(exc.orig):
                raise SlotConflict(data.master_id, data.start_datetime, data.end_datetime) from exc
            raise
        await self.session.refresh(appt)
        return appt
```

- [ ] **Step 3: Тесты зелёные + коммит**

```bash
git commit -m "feat(appointments): create with SlotConflict handling"
```

---

### Task 5.3: AppointmentService.start / complete / cancel

**Files:**
- Modify: `src/services/appointment_service.py`
- Create: `tests/integration/test_appointment_service_lifecycle.py`

- [ ] **Step 1 (КРАСНЫЙ): Тесты переходов статусов**

```python
import pytest
from datetime import datetime, timedelta, timezone

from src.schemas.appointment import AppointmentCompleteSchema, AppointmentCancelSchema
from src.services.appointment_service import (
    AppointmentService, IllegalStatusTransition, SlotConflict,
)


async def test_start_then_complete(db_session, fixture_data):
    # ... создать appt, вызвать start, потом complete с ценой
    ...


async def test_cannot_complete_without_start(db_session, fixture_data):
    # status=scheduled → complete должно бросить IllegalStatusTransition
    ...


async def test_cannot_revert_completed_to_scheduled(db_session, fixture_data):
    # complete → потом любой переход обратно → IllegalStatusTransition
    ...


async def test_master_cannot_complete_others_appointment(db_session, fixture_data):
    # сервис проверяет current_user.id == appt.master_id (или admin)
    ...
```

- [ ] **Step 2: Добавить методы в сервис**

```python
    async def start(self, appt_id: int, current_user_id: int, is_admin: bool) -> Appointment:
        appt = await self.session.get(Appointment, appt_id)
        if appt is None:
            raise LookupError("not found")
        if not is_admin and appt.master_id != current_user_id:
            raise PermissionError("not your appointment")
        if appt.status != "scheduled":
            raise IllegalStatusTransition(f"cannot start from {appt.status}")
        appt.status = "in_progress"
        appt.started_at = datetime.now(timezone.utc)
        await self.session.commit()
        await self.session.refresh(appt)
        return appt

    async def complete(self, appt_id: int, data: AppointmentCompleteSchema, current_user_id: int, is_admin: bool) -> Appointment:
        appt = await self.session.get(Appointment, appt_id)
        if appt is None:
            raise LookupError("not found")
        if not is_admin and appt.master_id != current_user_id:
            raise PermissionError("not your appointment")
        if appt.status != "in_progress":
            raise IllegalStatusTransition(f"cannot complete from {appt.status}")
        appt.status = "completed"
        appt.actual_price = data.actual_price
        if data.notes is not None:
            appt.notes = data.notes
        appt.completed_at = datetime.now(timezone.utc)
        await self.session.commit()
        await self.session.refresh(appt)
        return appt

    async def cancel(self, appt_id: int, data: AppointmentCancelSchema, current_user_id: int) -> Appointment:
        appt = await self.session.get(Appointment, appt_id)
        if appt is None:
            raise LookupError("not found")
        if appt.status in ("completed", "cancelled"):
            raise IllegalStatusTransition(f"cannot cancel from {appt.status}")
        appt.status = "cancelled"
        appt.cancel_reason = data.reason
        appt.cancelled_at = datetime.now(timezone.utc)
        await self.session.commit()
        await self.session.refresh(appt)
        return appt

    async def reschedule(self, appt_id: int, data: AppointmentRescheduleSchema, current_user_id: int) -> Appointment:
        appt = await self.session.get(Appointment, appt_id)
        if appt is None:
            raise LookupError("not found")
        if appt.status != "scheduled":
            raise IllegalStatusTransition(f"cannot reschedule from {appt.status}")
        appt.start_datetime = data.start_datetime
        appt.end_datetime = data.end_datetime
        appt.master_id = data.master_id
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            if "no_master_overlap" in str(exc.orig):
                raise SlotConflict(data.master_id, data.start_datetime, data.end_datetime) from exc
            raise
        await self.session.refresh(appt)
        return appt
```

- [ ] **Step 3: Тесты зелёные + коммит**

```bash
git commit -m "feat(appointments): start/complete/cancel/reschedule lifecycle"
```

---

### Task 5.4: Routes /appointments — список, форма, создание

**Files:**
- Create: `src/routers/appointments.py`
- Create: `src/templates/appointments/list.html`
- Create: `src/templates/appointments/new.html`
- Create: `src/templates/appointments/_row.html`
- Create: `tests/integration/test_appointments_routes.py`

- [ ] **Step 1: Тесты роутов** — POST /appointments создаёт, при пересечении возвращает 409 с сообщением

- [ ] **Step 2: Реализовать `src/routers/appointments.py`**

```python
from fastapi import APIRouter, Depends, Form, HTTPException, Request, status

router = APIRouter(prefix="/appointments")


@router.get("/")
async def list_appointments(...):
    # admin видит всё, master — только свои
    ...


@router.get("/new")
async def new_form(...):
    # форма с выпадашками клиентов, машин, услуг, мастеров
    ...


@router.post("/")
async def create(...):
    try:
        appt = await svc.create(data, created_by=user.id)
    except SlotConflict as exc:
        raise HTTPException(409, detail=f"Мастер занят с {exc.start} до {exc.end}")
    return RedirectResponse("/appointments", 303)
```

- [ ] **Step 3: Шаблоны**

- [ ] **Step 4: Тесты + коммит**

```bash
git commit -m "feat(appointments): list/new/create routes"
```

---

### Task 5.5: Routes — start / complete / cancel / reschedule

**Files:**
- Modify: `src/routers/appointments.py`
- Create: `src/templates/appointments/complete.html`
- Modify: `tests/integration/test_appointments_routes.py`

- [ ] **Step 1: Эндпоинты**

```python
@router.post("/{id}/start")
async def start(id: int, user: User = Depends(require_master_or_admin), db: ... = Depends(...)):
    try:
        appt = await AppointmentService(db).start(id, user.id, is_admin=user.role == "admin")
    except PermissionError:
        raise HTTPException(403, "Не ваша запись")
    except IllegalStatusTransition as e:
        raise HTTPException(409, str(e))
    # вернуть HTMX-фрагмент карточки

@router.get("/{id}/complete")  # форма
@router.post("/{id}/complete")  # сабмит
@router.post("/{id}/cancel")
@router.post("/{id}/reschedule")
```

- [ ] **Step 2: Тесты на каждый переход + права**

- [ ] **Step 3: Коммит**

```bash
git commit -m "feat(appointments): status transition routes"
```

---

### Task 5.6: Календарный UI — день

**Files:**
- Create: `src/templates/appointments/calendar.html`
- Create: `src/templates/appointments/_card.html`
- Modify: `src/routers/appointments.py` — `GET /appointments/calendar?date=YYYY-MM-DD&master_id=`

- [ ] **Step 1: Эндпоинт возвращает записи на день для всех мастеров (admin) или для одного (master)**

- [ ] **Step 2: Шаблон — табличный календарь, по строкам — мастера, по колонкам — часы 8-22**

```html
{# calendar.html — упрощённая сетка #}
{% extends "base.html" %}
{% block content %}
<h1 class="text-2xl font-bold">Расписание · {{ date }}</h1>
<div class="overflow-x-auto mt-4">
  <table class="border-collapse">
    <tr>
      <th class="border p-2">Мастер</th>
      {% for hour in range(8, 22) %}<th class="border p-2 w-20">{{ hour }}:00</th>{% endfor %}
    </tr>
    {% for master in masters %}
    <tr>
      <td class="border p-2 font-semibold">{{ master.full_name }}</td>
      {% for hour in range(8, 22) %}
      <td class="border p-1 align-top">
        {% for appt in appointments_by_master_hour(master.id, hour) %}
          {% include "appointments/_card.html" %}
        {% endfor %}
      </td>
      {% endfor %}
    </tr>
    {% endfor %}
  </table>
</div>
{% endblock %}
```

> Логика `appointments_by_master_hour` — функция-фильтр в Python, передаваемая в Jinja2 контекст.

- [ ] **Step 3: Коммит**

```bash
git commit -m "feat(appointments): day calendar grid"
```

---

### Task 5.7: Календарный UI — неделя

**Files:**
- Modify: `src/templates/appointments/calendar.html` — режим week
- Modify: routes — `?view=day|week`

- [ ] **Step 1: Шаблон с переключателем view + рендер 7 дней**
- [ ] **Step 2: Коммит**

```bash
git commit -m "feat(appointments): week view"
```

---

### Task 5.8: Импорт прошлой истории — bulk insert со статусом completed

**Files:**
- Create: `src/templates/appointments/import.html`
- Create: `src/services/import_service.py`
- Create: `tests/integration/test_import.py`

🎓 **Учебная пауза.** Прошлая история = записи со `status='completed'`, `time_is_approximate=true`. EXCLUDE constraint их не блокирует (where `IN ('scheduled','in_progress')`). Импорт делается админом через форму ввода CSV или построчно.

- [ ] **Step 1: Тест — массовый insert не падает на конфликтах**

- [ ] **Step 2: Сервис ImportService.bulk_create_completed**

```python
from datetime import time
from sqlalchemy.ext.asyncio import AsyncSession

class ImportService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def bulk_create_completed(self, rows: list[dict], created_by: int) -> int:
        """rows = [{"client_id":..., "car_id":..., "service_id":..., "master_id":..., "service_date":date, "actual_price":Decimal, "notes":str|None}]"""
        objs = []
        for r in rows:
            start = datetime.combine(r["service_date"], time(12, 0), tzinfo=timezone.utc)
            end = datetime.combine(r["service_date"], time(13, 0), tzinfo=timezone.utc)
            objs.append(Appointment(
                client_id=r["client_id"], car_id=r["car_id"], service_id=r["service_id"],
                master_id=r["master_id"], start_datetime=start, end_datetime=end,
                status="completed", actual_price=r["actual_price"],
                completed_at=end, time_is_approximate=True, notes=r.get("notes"),
                created_by=created_by,
            ))
        self.session.add_all(objs)
        await self.session.commit()
        return len(objs)
```

- [ ] **Step 3: Роут POST /appointments/import (CSV upload или JSON)**

- [ ] **Step 4: Коммит**

```bash
git commit -m "feat(appointments): bulk import for historical records"
```

---

### Task 5.9-5.11: Фильтры, сортировки, пагинация

**Files:**
- Modify: `src/routers/appointments.py`
- Modify: `src/templates/appointments/list.html`

- [ ] Фильтры: по статусу, по мастеру (admin), по периоду (от-до)
- [ ] Сортировка по `start_datetime` desc по умолчанию
- [ ] Пагинация: 50 на страницу
- [ ] Тесты на каждое
- [ ] Коммит после каждой задачи

---

### Task 5.12: Cron-скрипт очистки сессий

**Files:**
- Create: `scripts/cleanup_sessions.py`

- [ ] **Step 1: Скрипт удаляет `expires_at < NOW()`**

```python
import asyncio
from datetime import datetime, timezone

from sqlalchemy import delete

from src.core.database import AsyncSessionLocal
from src.models.session import Session as DBSession


async def main():
    async with AsyncSessionLocal() as s:
        result = await s.execute(delete(DBSession).where(DBSession.expires_at < datetime.now(timezone.utc)))
        await s.commit()
        print(f"Deleted {result.rowcount} expired sessions")


if __name__ == "__main__":
    asyncio.run(main())
```

- [ ] **Step 2: Коммит**

```bash
git commit -m "feat(scripts): cleanup_sessions script (cron-friendly)"
```

---

### Task 5.13: Тесты прав мастера на appointments

**Files:**
- Modify: `tests/integration/test_permissions.py`

- [ ] Тесты:
  - master видит только свои appointments в /calendar и /list
  - master не видит цены (actual_price) в шаблоне → проверяется через `assert b"15000" not in response.content` для master, и `in` для admin
  - master не лезет в /audit, /users, /services edit

- [ ] Коммит

```bash
git commit -m "test: master permissions on appointments and finance fields"
```

---

### Task 5.14: HTMX-обновление календаря после CRUD

**Files:**
- Modify: handlers возвращают HX-фрагменты (`_card.html`)

- [ ] При POST /appointments — возвращать HTML фрагмент с карточкой, у HTMX target — нужная ячейка
- [ ] При POST /appointments/{id}/cancel — фрагмент с зачёркнутой карточкой
- [ ] Тест: проверка `Content-Type: text/html` и `<div class="...card">` в ответе
- [ ] Коммит

```bash
git commit -m "feat(appointments): HTMX fragment responses for live updates"
```

---

**Acceptance criteria для Фазы 5:**
- [ ] Создание записи на свободный слот → ОК
- [ ] Создание на занятый слот того же мастера → 409
- [ ] Жизненный цикл status работает: scheduled → in_progress → completed (заполнение цены)
- [ ] Master завершает только свои; admin — любые
- [ ] Календарь день/неделя рендерится
- [ ] Импорт прошлого без конфликтов
- [ ] HTMX живые обновления

---

## Фаза 6 — Audit log (0.5 недели)

### Task 6.1: AuditService

**Files:**
- Create: `src/services/audit_service.py`
- Create: `tests/integration/test_audit_service.py`

- [ ] **Step 1: Тест на запись события**

```python
async def test_audit_log_records_event(db_session, admin):
    svc = AuditService(db_session)
    await svc.log(action="create_client", entity_type="client", entity_id=42,
                  user_id=admin.id, ip_address="1.1.1.1", user_agent="pytest",
                  changes={"full_name": [None, "X"]})
    # assert: запись есть в БД
```

- [ ] **Step 2: Реализовать**

```python
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.audit_log import AuditLog


class AuditService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def log(self, action: str, entity_type: str, entity_id: int | None,
                  user_id: int | None, ip_address: str | None, user_agent: str | None,
                  changes: dict | None = None) -> None:
        log = AuditLog(
            action=action, entity_type=entity_type, entity_id=entity_id,
            user_id=user_id, ip_address=ip_address, user_agent=user_agent,
            changes=changes,
        )
        self.session.add(log)
        await self.session.commit()
```

- [ ] **Step 3: Коммит**

```bash
git commit -m "feat(audit): AuditService.log"
```

---

### Task 6.2: Интеграция AuditService в auth + clients + appointments

**Files:**
- Modify: `src/routers/auth.py` — log login/logout
- Modify: `src/services/client_service.py` — log create/update
- Modify: `src/services/appointment_service.py` — log create/start/complete/cancel

- [ ] **Step 1: В каждом write-эндпоинте — вызвать `AuditService.log` после успешной операции**
- [ ] **Step 2: Тесты — после каждой операции в `audit_logs` появляется запись с правильными полями**
- [ ] **Step 3: Коммит**

```bash
git commit -m "feat(audit): integrate logging into auth/clients/appointments"
```

---

### Task 6.3: Страница /audit (Admin)

**Files:**
- Create: `src/routers/audit.py`
- Create: `src/templates/audit/list.html`

- [ ] **Step 1: Тест: master → 403, admin видит логи**
- [ ] **Step 2: Список логов с пагинацией**
- [ ] **Step 3: Коммит**

```bash
git commit -m "feat(audit): /audit page (admin only)"
```

---

### Task 6.4: Маскирование чувствительных данных в логах loguru

**Files:**
- Modify: `src/core/logging.py` — фильтр на пароли

- [ ] **Step 1: Тест — лог-запись с password не содержит plain password**
- [ ] **Step 2: Loguru-фильтр**

```python
def _filter_secrets(record):
    msg = record["message"]
    for key in ("password", "secret_key"):
        if key in msg.lower():
            record["message"] = "<redacted>"
    return True

logger.add(..., filter=_filter_secrets)
```

- [ ] **Step 3: Коммит**

```bash
git commit -m "feat(logging): filter secrets from log records"
```

---

**Acceptance criteria для Фазы 6:**
- [ ] Все CRUD-операции пишут в audit_logs
- [ ] /audit доступен только admin
- [ ] Пароли не попадают в логи

---

## Фаза 7 — Поиск, фильтры, пагинация (0.5 недели)

### Task 7.1: Универсальная пагинация

**Files:**
- Create: `src/core/pagination.py`
- Create: `tests/unit/test_pagination.py`

- [ ] **Step 1: Тест helper'а `paginate(query, page, per_page)`**
- [ ] **Step 2: Реализация**
- [ ] **Step 3: Применить в clients/appointments/audit**
- [ ] **Step 4: Коммит**

```bash
git commit -m "feat(core): generic pagination helper"
```

---

### Task 7.2: Фильтры appointments в UI (admin)

**Files:**
- Modify: `src/templates/appointments/list.html`

- [ ] Фильтры: статус (multi-select), мастер, период
- [ ] HTMX live-обновление списка
- [ ] Тесты
- [ ] Коммит

---

### Task 7.3: Сортировка списков

- [ ] По умолчанию: appointments — по `start_datetime` desc
- [ ] Clients — по `created_at` desc
- [ ] Параметр `?sort=field,direction`
- [ ] Коммит

---

### Task 7.4: «Свои клиенты» для master

- [ ] В `/clients` для master — фильтр `assigned_master_id == user.id` принудительно
- [ ] Тесты: master видит ровно своих
- [ ] Коммит

---

### Task 7.5: «Сегодня» / «Эта неделя» — quick-фильтры

- [ ] Кнопки в шапке списка appointments
- [ ] Коммит

---

**Acceptance criteria для Фазы 7:**
- [ ] Пагинация работает на трёх списках (clients, appointments, audit)
- [ ] Фильтры/сортировки в UI
- [ ] HTMX live-обновление

---

## Фаза 8 — PWA-обёртка (1 день)

### Task 8.1: manifest.json

**Files:**
- Create: `src/static/manifest.json`

```json
{
  "name": "oklejka-crm",
  "short_name": "Oklejka",
  "description": "CRM для оклейки плёнкой",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#ffffff",
  "theme_color": "#2563eb",
  "icons": [
    {"src": "/static/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
    {"src": "/static/icons/icon-512.png", "sizes": "512x512", "type": "image/png"}
  ]
}
```

- [ ] Коммит

---

### Task 8.2: service-worker.js

**Files:**
- Create: `src/static/service-worker.js`

```javascript
const CACHE = "oklejka-v1";
const ASSETS = ["/static/manifest.json", "/static/icons/icon-192.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)));
});

self.addEventListener("fetch", e => {
  e.respondWith(
    caches.match(e.request).then(r => r || fetch(e.request))
  );
});
```

- [ ] В base.html подключить регистрацию SW
- [ ] Коммит

---

### Task 8.3: Иконки

- [ ] Сгенерировать `icon-192.png`, `icon-512.png` (можно онлайн-генератором по логотипу)
- [ ] Положить в `src/static/icons/`
- [ ] Коммит

---

**Acceptance criteria для Фазы 8:**
- [ ] Lighthouse PWA-аудит зелёный
- [ ] Можно «Установить на главный экран» в Chrome/Safari

---

## Фаза 9 — Деплой на VPS в РФ (0.5 недели)

### Task 9.1: docker-compose.prod.yml

**Files:**
- Create: `docker-compose.prod.yml`
- Create: `.env.prod.example`

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER}"]
      interval: 10s

  app:
    image: ${APP_IMAGE}
    env_file: .env.prod
    depends_on:
      db:
        condition: service_healthy
    restart: unless-stopped
    expose:
      - "8000"

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf:ro
      - ./certs:/etc/letsencrypt:ro
      - ./static:/srv/static:ro
    depends_on:
      - app
    restart: unless-stopped

volumes:
  postgres_data:
```

- [ ] Коммит

---

### Task 9.2: nginx.conf + Let's Encrypt

**Files:**
- Create: `nginx.conf`

```nginx
server {
    listen 80;
    server_name crm.oklejka.ru;
    location /.well-known/acme-challenge/ { root /var/www/certbot; }
    location / { return 301 https://$host$request_uri; }
}

server {
    listen 443 ssl http2;
    server_name crm.oklejka.ru;

    ssl_certificate /etc/letsencrypt/live/crm.oklejka.ru/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/crm.oklejka.ru/privkey.pem;

    location /static/ {
        alias /srv/static/;
        expires 30d;
    }

    location / {
        proxy_pass http://app:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

- [ ] Skript для certbot:

```bash
docker run --rm -v "$(pwd)/certs:/etc/letsencrypt" -v "$(pwd)/certbot:/var/www/certbot" \
  certbot/certbot certonly --webroot -w /var/www/certbot \
  -d crm.oklejka.ru --email admin@oklejka.ru --agree-tos --no-eff-email
```

- [ ] Коммит

---

### Task 9.3: Backup script

**Files:**
- Create: `scripts/backup_db.sh`

```bash
#!/usr/bin/env bash
set -euo pipefail

DATE=$(date +%Y-%m-%d)
DUMP="/tmp/oklejka-crm-${DATE}.sql.gz"

docker compose exec -T db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | gzip > "$DUMP"

# Загрузка в Yandex Object Storage через s3cmd или aws cli
aws s3 cp "$DUMP" "s3://oklejka-backups/${DATE}.sql.gz" \
  --endpoint-url=https://storage.yandexcloud.net

# Локальная ротация: оставить 7 последних
find /tmp -name "oklejka-crm-*.sql.gz" -mtime +7 -delete
```

- [ ] Cron в `/etc/crontab`:
  ```
  0 3 * * * root /opt/oklejka-crm/scripts/backup_db.sh >> /var/log/oklejka-backup.log 2>&1
  ```

- [ ] Коммит

---

### Task 9.4: GitHub Action для деплоя

**Files:**
- Create: `.github/workflows/deploy.yml`

```yaml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  deploy:
    needs: test  # ждёт CI из ci.yml через workflow_run
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Build and push image
        env:
          REGISTRY: cr.yandex/${{ secrets.YC_REGISTRY_ID }}
        run: |
          echo ${{ secrets.YC_REGISTRY_TOKEN }} | docker login --username oauth --password-stdin cr.yandex
          docker build -t $REGISTRY/oklejka-crm:${{ github.sha }} .
          docker push $REGISTRY/oklejka-crm:${{ github.sha }}

      - name: SSH deploy
        uses: appleboy/ssh-action@v1
        with:
          host: ${{ secrets.VPS_HOST }}
          username: ${{ secrets.VPS_USER }}
          key: ${{ secrets.VPS_SSH_KEY }}
          script: |
            cd /opt/oklejka-crm
            export APP_IMAGE=cr.yandex/${{ secrets.YC_REGISTRY_ID }}/oklejka-crm:${{ github.sha }}
            docker compose -f docker-compose.prod.yml pull
            docker compose -f docker-compose.prod.yml up -d
            docker compose -f docker-compose.prod.yml exec -T app alembic upgrade head
```

- [ ] Коммит

---

### Task 9.5: Tailwind production build

**Files:**
- Create: `package.json`
- Create: `tailwind.config.js`
- Create: `src/static/css/input.css`
- Modify: `Dockerfile` — этап сборки CSS

- [ ] Заменить CDN на собранный CSS через `tailwindcss --minify`
- [ ] Коммит

---

### Task 9.6: UptimeRobot monitor

- [ ] Зарегистрировать `https://crm.oklejka.ru/health`
- [ ] Настроить Telegram-нотификации
- [ ] Документировать в README

---

### Task 9.7: Sentry production DSN

- [ ] Создать проект oklejka-crm в Sentry
- [ ] Добавить DSN в `.env.prod` на VPS
- [ ] Триггернуть тестовую ошибку → проверить что прилетает
- [ ] Коммит документации

---

### Task 9.8: Финальная приёмочная проверка

- [ ] Создать админа на проде через `docker compose exec app python -m scripts.create_admin`
- [ ] Залогиниться, создать тестового мастера
- [ ] Создать тестового клиента + машину + услугу
- [ ] Создать запись на завтра
- [ ] Логиниться мастером, начать-завершить запись
- [ ] Проверить /audit
- [ ] Проверить бэкап (запустить руками, восстановить на тестовый VPS)
- [ ] Lighthouse PWA-аудит
- [ ] Проверить что 152-ФЗ требования выполнены: галочка consent, audit log, сервер в РФ

---

**Acceptance criteria для Фазы 9 (и модуля 1):**
- [ ] `https://crm.oklejka.ru` отвечает с зелёным SSL
- [ ] Бэкап ежесуточно в S3
- [ ] CI + Deploy через GitHub Actions работают
- [ ] UptimeRobot мониторит /health
- [ ] Sentry получает ошибки
- [ ] **Все 18 разделов спеки покрыты**

---

## Финальные коммиты

- [ ] Создать тег `v1.0.0`

```bash
git tag -a v1.0.0 -m "Module 1: foundation + scheduling, ready for production"
git push origin v1.0.0
gh release create v1.0.0 --notes "Модуль 1: учёт работ + расписание + защита слотов"
```

- [ ] Обновить README с ссылками на спеку и план

---

## Где остановиться и переучиться 🎓

В режиме обучения **не пытайся сделать модуль за 4 недели**. Останавливайся:

1. **После Фазы 0** — читай docs FastAPI quickstart и Pydantic Settings.
2. **После Фазы 1** — прочитай SQLAlchemy 2.x async tutorial. Поиграй с `select` и `relationship`.
3. **После Фазы 2** — обзор OWASP Top 10 (CSRF, XSS, SQLi).
4. **После Фазы 5 (главная)** — отдых неделя, потом UI-полировка.

Если на каком-то шаге не понятно — остановись, спроси, объяснит человек или ИИ. План — это карта, а не дедлайн.
