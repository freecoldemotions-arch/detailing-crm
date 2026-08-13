# Открытые баги и идеи фикса

Журнал багов и улучшений, найденных по ходу работы, но не относящихся к текущей задаче. Чтобы не отвлекаться от scope, фиксим позже отдельной задачей.

## ⚠️ Топ-приоритет: блокеры перед Phase 2 (из финального ревью 2026-04-27)

**Статус: 3 из 3 блокеров + 1 important закрыты в сессии 2026-04-28. См. `WORK_LOG.md`.**

1. ✅ **Изолированная тестовая БД (`DATABASE_URL_TEST`)** — закрыто 2026-04-28. Сервис `db_test` в docker-compose, фикстура `db_engine` использует `settings.database_url_test`, перед прогоном `DROP SCHEMA public CASCADE`.
2. ✅ **`await session.rollback()` в teardown `db_session`** — закрыто 2026-04-28. `try/finally` в фикстуре `db_session`.
3. ✅ **`ondelete` на 4 FK к `users.id`** — закрыто 2026-04-28. Миграция `c4f7a1d8e2b3`. Политика: `master_id` → RESTRICT, `created_by`/`assigned_master_id` → SET NULL (с переходом `created_by` на `nullable=True`).

Important:
- ✅ `appointments.car_id` без `index=True` — закрыто 2026-04-28. Миграция `d8e9b2a4f1c5`.
- ⏳ Тесты не покрывают CheckConstraint для Client/Service/Appointment — оставлено на Phase 4 (вместе с CRUD справочников).

## Закрытые

### 2026-04-27 — `.env.example`/`.env.dev` DATABASE_URL → `db:5432` (был `localhost:5432`)
- **Было:** `localhost:5432` ломал alembic из контейнера app в Task 0.4.
- **Фикс:** перед Task 0.4 поменяли host на `db:5432` (имя docker-сервиса).
- **Trade-off:** локальный запуск без docker (например, pytest на хосте) теперь не разрешит `db` — но в плане не предусмотрено, всегда работаем через `docker compose run`.

### 2026-04-27 — Закомментированный импорт-маркер в `alembic/env.py`
- **Было:** `# from src.models.user import User  # noqa` — закомментированный код-маркер с Task 0.4.
- **Фикс:** при реализации Task 1.1 раскомментирован, заменён на `from src.models.user import User  # noqa: F401` (более точная директива).

## Открытые

### 2026-04-26 — Docker-compose дублирует креды postgres (medium)
- **Где:** [docker-compose.yml:5-7](docker-compose.yml:5-7)
- **Симптом:** `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` захардкожены в docker-compose.yml. Те же значения дублируются в `.env.dev` через `DATABASE_URL`. Если поменять в одном месте — забудешь в другом, контейнер и приложение разъедутся.
- **Идея фикса:** использовать `${POSTGRES_USER:-oklejka}`, `${POSTGRES_PASSWORD:-secret}`, `${POSTGRES_DB:-oklejka_crm}` и читать из `.env.dev`. Тогда `.env.dev` — единственный источник правды.
- **Найдено:** Task 0.2 (review). Этот же фикс должен быть синхронизирован с планом продакшен-конфига (`docker-compose.prod.yml`).

### 2026-04-26 — Порт 5433:5432 на хосте (отклонение от плана, low)
- **Где:** [docker-compose.yml:9](docker-compose.yml:9)
- **Симптом:** План указывает `"5432:5432"`, но локальный brew-postgresql@17 уже занял 5432 на хосте. Поменяли на `"5433:5432"`. Внутри docker-сети ничего не меняется (контейнер слушает 5432).
- **Идея фикса:** при необходимости пробрасывать другие порты — синхронизировать с DATABASE_URL для случая запуска с хоста (`localhost:5433`).
- **Найдено:** Task 0.2 (deploy).

## Идеи для рефакторинга

### 2026-04-27 — Tests: смежные слоты и cancelled overlap (minor, Task 1.7 review)
- **Где:** [tests/integration/test_models_appointment.py](tests/integration/test_models_appointment.py)
- **Симптом:** не покрыты случаи: (a) смежные слоты `[10:00,12:00)` + `[12:00,14:00)` должны разрешаться (защищает значение интервала `[)`); (b) overlap с `cancelled` должен разрешаться так же как с `completed`.
- **Идея фикса:** добавить 2 теста.
- **Решено:** оставить, добавить позже при усилении тестового покрытия.

### 2026-04-27 — Tests: магическое число 15000 в test_overlap_with_completed_allowed (nitpick, Task 1.7 review)
- **Где:** [tests/integration/test_models_appointment.py:76](tests/integration/test_models_appointment.py:76)
- **Симптом:** `actual_price = 15000` в тесте оторвано от fixture `service.price_to=15000`. Лучше брать `Decimal("15000")` явно или из `fixture_data["service"].price_to`, чтобы при изменении прайса фикстуры тест не сломался молча.
- **Идея фикса:** заменить на `completed.actual_price = fixture_data["service"].price_to`.
- **Решено:** оставить, поправить в следующем заходе по покрытию.

### 2026-04-27 — Appointment.car_id без index=True (minor, Task 1.7 review)
- **Где:** [src/models/appointment.py:74](src/models/appointment.py:74)
- **Симптом:** при выборке «история работ по машине» (`SELECT * FROM appointments WHERE car_id=?`) будет seq scan по большой таблице. `client_id` индексирован, `car_id` — нет.
- **Идея фикса:** добавить `index=True` в `mapped_column` для `car_id` + миграция `op.create_index("ix_appointments_car_id", "appointments", ["car_id"])`.
- **Решено:** оставить, фиксить когда появится реальный экран «история по машине».

### 2026-04-27 — Дрейф стиля кавычек/пробелов между моделью и autogenerate (nitpick, Task 1.7 review)
- **Где:** [src/models/appointment.py:25](src/models/appointment.py:25), [alembic/versions/811b2f80f99a_add_appointments_table_with_no_master_.py](alembic/versions/811b2f80f99a_add_appointments_table_with_no_master_.py)
- **Симптом:** разный пробел после запятой в SQL-литералах модели (`'scheduled','in_progress'`) vs миграции (`'scheduled', 'in_progress'`) даёт ложные diff'ы при `alembic check` / autogenerate.
- **Решено:** исправлено в коммите `2fc9ece` — выделена константа `_ACTIVE_STATUSES_SQL = "status IN ('scheduled', 'in_progress')"` (с пробелом, как в миграции).

## Идеи улучшений (не баги)

### 2026-04-27 — `Base.metadata.drop_all` без CASCADE падает при наличии FK на users (medium, Task 1.3 review)
- **Где:** [tests/integration/conftest.py:11](tests/integration/conftest.py:11)
- **Симптом:** После `alembic upgrade head` таблицы остаются в БД (см. известную проблему ниже про `db_engine`). На следующем прогоне фикстура зовёт `Base.metadata.drop_all`, который пытается дропать в обратном порядке, но FK от `clients`/`sessions` к `users` блокируют DROP без CASCADE: `psycopg.errors.DependentObjectsStillExist: cannot drop table users because other objects depend on it`. Полностью ломает запуск integration-тестов до ручной чистки БД.
- **Воспроизведение:** `alembic upgrade head` → `pytest tests/integration/...` → ошибка.
- **Идея фикса:**
  - Вариант А: в фикстуре `db_engine` перед `drop_all` выполнить `await conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))` — грубо но надёжно для тестовой БД.
  - Вариант Б: использовать отдельную тестовую БД (см. идею ниже про `DATABASE_URL_TEST`) и не делиться ею с alembic.
  - Вариант В: до `drop_all` пройтись по `Base.metadata.sorted_tables` в обратном порядке и явно `DROP TABLE ... CASCADE`.
- **Найдено:** Task 1.3. Обошёл вручную: дропнул таблицы через `DROP TABLE ... CASCADE` + `alembic_version` перед прогоном. После прогона — `alembic stamp head` (как в инструкции).

### Integration-фикстура `db_engine` уничтожает схему основной БД (medium)
- **Где:** [tests/integration/conftest.py:7-12](tests/integration/conftest.py:7)
- **Симптом:** `Base.metadata.drop_all` + `create_all` сносят и создают схему в БД из `settings.database_url` (= наша основная dev-БД `oklejka_crm`). После integration-тестов alembic_version пуст, alembic считает что миграций не было.
- **Идея фикса:**
  - Вариант А: отдельный `DATABASE_URL_TEST` или override через env var в pytest. БД `oklejka_crm_test` поднимать в docker-compose отдельным сервисом.
  - Вариант Б: фикстура запускает `alembic upgrade head` вместо `Base.metadata.create_all`, на ту же тестовую БД.
- **Решено:** оставить как в плане. Поправить когда тестов станет >5 или появится первый "пропавший данные после прогона тестов" инцидент. После каждого прогона — `alembic stamp head` чтобы вернуть консистентность.
- **Найдено:** Task 1.1.

### CI без `permissions: contents: read` (important, Task 0.6 review)
- **Где:** [.github/workflows/ci.yml:5](.github/workflows/ci.yml:5) (нужно добавить блок `permissions`)
- **Симптом:** `GITHUB_TOKEN` по умолчанию имеет write-доступ ко всему репо. Job только гоняет тесты — нужен только `contents: read`. Это [security hardening recommendation](https://docs.github.com/en/actions/security-guides/automatic-token-authentication).
- **Идея фикса:** добавить после `on:`:
  ```yaml
  permissions:
    contents: read
  ```
- **Решено:** оставить как в плане. При создании репо (Task 0.5) поправить в плане для будущих воркфлоу.

### CI не запускает ruff отдельным шагом (important, Task 0.6 review)
- **Где:** [.github/workflows/ci.yml:39-45](.github/workflows/ci.yml:39-45)
- **Симптом:** Линт делается только в pre-commit на машине разработчика. Если кто-то закоммитит через `--no-verify` или без установленного pre-commit — сломанный формат не поймается в CI.
- **Идея фикса:** добавить шаги до `pytest`:
  ```yaml
  - run: pip install ruff==0.6.9
  - run: ruff check src tests
  - run: ruff format --check src tests
  ```
- **Решено:** оставить как в плане. Уточнить с Vadim'ом перед обновлением плана.

### CI: `secret` дублируется в `services.postgres.env` и `env.DATABASE_URL` (important, Task 0.6 review)
- **Где:** [.github/workflows/ci.yml:13,28](.github/workflows/ci.yml:13)
- **Симптом:** пароль `secret` в двух местах одного файла. Поменяешь в одном — забудешь в другом, тесты упадут с непонятной ошибкой подключения.
- **Идея фикса:** оставить (для CI это терпимо — файл маленький, оба места рядом). При желании — собирать DSN из частей (но в GitHub Actions это требует workaround через `vars` или job-level env).
- **Решено:** оставить как в плане. Дублирование 2 раза терпимо.

### Шаблонные комментарии «please adjust» в пустой initial-миграции (minor, Task 0.6 review)
- **Где:** [alembic/versions/b0e57ea25592_initial_empty.py:18-27](alembic/versions/b0e57ea25592_initial_empty.py:18)
- **Симптом:** ruff удалил unused `op`, `sa`, но шаблонные комментарии `# ### commands auto generated by Alembic - please adjust! ###` остались — они приглашают «дописать сюда `op.create_table()`», что приведёт к `NameError` без импортов.
- **Идея фикса:** удалить эти комментарии в initial-миграции (она специально пустая).
- **Решено:** оставить (риск маловероятный — следующие миграции генерируются в новых файлах с импортами).

### `ruff-pre-commit v0.6.9` устаревает (minor, Task 0.6 review)
- **Где:** [.pre-commit-config.yaml:12](.pre-commit-config.yaml:12)
- **Симптом:** на апрель 2026 актуальная версия ruff — в районе v0.7-0.8.
- **Идея фикса:** `pre-commit autoupdate` локально, закоммитить новые `rev:`.
- **Решено:** оставить как в плане. Обновить когда возникнет реальная необходимость или при первом ruff-incident.

### `--cov-fail-under=70` без объяснения (minor, Task 0.6 review)
- **Где:** [.github/workflows/ci.yml:45](.github/workflows/ci.yml:45)
- **Идея:** разумный стартовый порог, но через месяц никто не вспомнит откуда 70. Можно продублировать в `pytest.ini` или комментарий в `ci.yml`.
- **Решено:** оставить, поднимать порог по мере роста кодовой базы.

### `get_session()` — некорректная аннотация типа возврата (important)
- **Где:** [src/core/database.py:15](src/core/database.py:15)
- **Симптом:** `async def get_session() -> AsyncSession` врёт — функция-генератор (с `yield`) на самом деле возвращает `AsyncGenerator[AsyncSession, None]`. FastAPI через `Depends()` распознаёт генераторы корректно, но mypy/pyright заругаются, и читатель в заблуждении.
- **Идея фикса:** заменить аннотацию на `AsyncIterator[AsyncSession]` (через `from collections.abc import AsyncIterator`).
- **Решено:** оставить как в плане (план явно задаёт `-> AsyncSession`). Пересмотреть когда подключим mypy/pyright (Task 0.6+) — там это всплывёт первой же проверкой типов.

### Integration-тесты: нет rollback в `db_session` teardown (important, Task 1.1 review)
- **Где:** [tests/integration/conftest.py:18-22](tests/integration/conftest.py:18)
- **Симптом:** `db_session` фикстура не делает rollback или truncate в teardown. Сейчас работает потому что `db_engine` пересоздаёт схему через `drop_all+create_all`. Когда добавится второй тест на User (например в Task 1.2+) — UNIQUE на email сразу упадёт.
- **Идея фикса:** добавить `await session.rollback()` после yield в фикстуре `db_session`. Полстроки кода.
- **Решено:** оставить как в плане, починить при первой межтестовой коллизии или явно при Task 1.2.

### Тесты не покрывают CheckConstraint и UNIQUE для User (important, Task 1.1 review)
- **Где:** [tests/integration/test_models_user.py](tests/integration/test_models_user.py)
- **Симптом:** smoke-тест проверяет happy-path. CheckConstraint на role и UNIQUE на email — бизнес-инварианты модели — не покрыты тестами. Если кто-то завтра уберёт constraint, ничего не упадёт.
- **Идея фикса:** добавить `test_user_role_invalid_rejected` (ожидаем `IntegrityError` на `role="superadmin"`) и `test_user_email_unique` (две вставки с одним email).
- **Решено:** оставить как в плане. Добавить позже одним подходом для всех моделей Фазы 1.

### Модели без `__repr__` (minor, Task 1.1 review)
- **Где:** [src/models/user.py:9](src/models/user.py:9), будет в каждой модели Фазы 1
- **Симптом:** в debug-логах и pytest-выводе `<User object at 0x...>` вместо `<User id=1 email=admin@oklejka.ru>`.
- **Идея фикса:** определить `__repr__` один раз в `Base` (DeclarativeBase) через миксин, чтобы не дублировать на каждой модели. К Task 1.7 будет 7 моделей — лучше сразу.
- **Решено:** оставить как в плане, добавить миксин при Task 1.7 или раньше.

### `is_active` без `server_default` (minor, Task 1.1 review)
- **Где:** [src/models/user.py:18](src/models/user.py:18), [alembic/versions/7d1608ecd8ee_add_users_table.py](alembic/versions/7d1608ecd8ee_add_users_table.py)
- **Симптом:** `default=True` — Python-side, в миграции `server_default` отсутствует. Прямой INSERT через psql/seed-скрипт получит `NOT NULL violation`. Через ORM — работает.
- **Идея фикса:** заменить `default=True` на `default=True, server_default=sa.true()` и обновить миграцию через `op.alter_column`. Отложить до первого seed-скрипта.
- **Решено:** оставить как в плане.

### Шаблонные комментарии «please adjust» в autogenerated миграции (minor, Task 1.1 review)
- **Где:** [alembic/versions/7d1608ecd8ee_add_users_table.py:22,48,52,55](alembic/versions/7d1608ecd8ee_add_users_table.py:22) (и в каждой будущей миграции)
- **Симптом:** те же `# ### commands auto generated by Alembic - please adjust! ###`, что в initial-миграции. Бесполезные маркеры.
- **Идея фикса:** удалять руками после `alembic revision --autogenerate` или переопределить `script.py.mako` без них.
- **Решено:** оставить (был аналогичный пункт для initial-миграции, решение «оставить»).

### Импорт каждой модели руками в `alembic/env.py` не масштабируется (minor, Task 1.1 review)
- **Где:** [alembic/env.py:14](alembic/env.py:14), [src/models/__init__.py](src/models/__init__.py)
- **Симптом:** к Task 1.7 будет 7 импортов. Если кто-то забудет добавить — autogenerate тихо пропустит таблицу.
- **Идея фикса:** в `src/models/__init__.py` собрать все модели (`from .user import User`, `from .session import Session`, ...). В `env.py` — один импорт `from src import models`.
- **Решено:** план явно задаёт ручные импорты ("добавляем по мере появления"). Возможно реорганизовать перед или во время Task 1.7.

### `extra="ignore"` → `extra="forbid"` в `Settings`
- **Где:** [src/config.py:6](src/config.py:6)
- **Идея:** строже валидировать env — опечатка в имени переменной (`SECRET_KE` вместо `SECRET_KEY`) сейчас молча игнорируется. С `forbid` Pydantic упадёт с понятной ошибкой.
- **Решено:** оставить `ignore` пока (так в плане и спеке), пересмотреть после первого инцидента "опечатка в .env".

### `allowed_hosts: str` → `list[str]` с `field_validator`
- **Где:** [src/config.py:14](src/config.py:14)
- **Идея:** сейчас `allowed_hosts="localhost,127.0.0.1"` — строка, надо вручную split. Лучше — `list[str]` + парсер запятой.
- **Решено:** оставить как в плане, переделать когда будет нужен middleware с реальной проверкой хостов.

### `Field(...)` без аргументов для `database_url`
- **Где:** [src/config.py:9](src/config.py:9)
- **Идея:** `Field(...)` без других аргументов эквивалентно отсутствию default — можно просто `database_url: str` без `Field`. Минорный код-стайл.
- **Решено:** оставить (так в плане, симметрично с `secret_key` где `Field` оправдан).

### `pytest.ini` смонтирован volume в `app` сервисе
- **Где:** [docker-compose.yml:33](docker-compose.yml:33)
- **Идея:** `./pytest.ini:/app/pytest.ini` нужен только в dev для hot-reload конфига. В будущем `docker-compose.prod.yml` этот mount не нужен (тестов в проде не запускаем).
- **Решено:** оставить пока (есть только один docker-compose.yml). При создании `docker-compose.prod.yml` — не копировать туда этот volume.

### `-v` в `pytest.ini` addopts — может шуметь в CI
- **Где:** [pytest.ini:5](pytest.ini:5)
- **Идея:** `-v` локально удобно, но в CI логи раздуваются. Можно держать `--strict-markers` в `pytest.ini`, а `-v` — в `PYTEST_ADDOPTS` локально или в pre-commit.
- **Решено:** оставить как в плане. Пересмотреть когда тестов станет 50+ или CI начнёт ругаться на размер логов.

### Smoke-тест: фикстура `client` без `scope`
- **Где:** [tests/conftest.py:6](tests/conftest.py:6)
- **Идея:** дефолтный `scope="function"` пересоздаёт ASGITransport на каждый тест. Когда тестов будет 50+, `scope="session"` ускорит прогон.
- **Решено:** оставить function-scope пока тестов мало (изоляция важнее скорости).

### 2026-04-27 — FK к `users.id` без `ondelete=` (important, Phase 1 final review)
- **Где:**
  - [src/models/appointment.py:74](src/models/appointment.py:74) — `master_id`
  - [src/models/appointment.py:108](src/models/appointment.py:108) — `created_by`
  - [src/models/client.py:34](src/models/client.py:34) — `assigned_master_id`
  - [src/models/client.py:42](src/models/client.py:42) — `created_by`
- **Симптом:** дефолтный `ondelete=NO ACTION`. При попытке удалить пользователя (мастера или админа), который где-то записан создателем/назначенным — Postgres откажет с FK violation. Сценарий "уволили мастера" будет ломаться.
- **Идея фикса:** решить политикой:
  - Вариант А: `ondelete="RESTRICT"` явно, плюс soft-delete для users (поле `is_active=False` уже есть). Идеологически чисто: историю не теряем, удалять реально не дадим.
  - Вариант Б: `ondelete="SET NULL"` для всех 4 FK + сделать колонки nullable. Тогда appointment/client останутся, но без привязки. Подходит, если history-tracking не критичен.
  - Рекомендация: Вариант А (RESTRICT + soft-delete) — типичная B2B-CRM-практика, не теряет audit trail.
- **Решено:** сделать перед Phase 2 (auth-слой будет создавать пользователей, надо сразу решить политику удаления).

### 2026-04-27 — `audit_logs` без композитного индекса `(entity_type, entity_id)` (minor, Phase 1 final review)
- **Где:** [src/models/audit_log.py](src/models/audit_log.py)
- **Симптом:** запрос "история действий над объектом X типа Y" будет seq scan'ом. Сейчас индексы только на `user_id` и `created_at`.
- **Идея фикса:** добавить `Index("ix_audit_logs_entity", "entity_type", "entity_id")`.
- **Решено:** оставить, фиксить когда появится экран "история по записи" или таблица перевалит за 100k строк.
