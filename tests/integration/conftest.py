import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.config import settings
from src.core.database import Base


@pytest.fixture
async def db_engine():
    """
    Изолированная тестовая БД.

    Использует DATABASE_URL_TEST (отдельный сервис db_test в docker-compose),
    чтобы не трогать dev-БД и её alembic_version.

    Перед каждым прогоном пересоздаёт схему public через DROP SCHEMA CASCADE —
    надёжно убирает таблицы с FK без ручной чистки.
    """
    engine = create_async_engine(settings.database_url_test, echo=False)
    async with engine.begin() as conn:
        # CASCADE убирает все таблицы и зависимости (FK, индексы, sequences)
        await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
        # btree_gist нужен для EXCLUDE constraint в appointments
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS btree_gist"))
        # pg_trgm нужен для GIN trigram index в clients
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(db_engine):
    Session = async_sessionmaker(db_engine, expire_on_commit=False)
    async with Session() as session:
        try:
            yield session
        finally:
            # Откат незакоммиченных изменений между тестами,
            # чтобы UNIQUE-коллизии не вылазили в auth-тестах Phase 2.
            await session.rollback()


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """slowapi-Limiter держит состояние в памяти процесса между тестами.

    Если предыдущий тест исчерпал /login лимит — следующий получит 429.
    Сбрасываем перед и после каждого теста.
    """
    from src.main import app

    limiter = getattr(app.state, "limiter", None)
    if limiter is not None:
        limiter.reset()
    yield
    if limiter is not None:
        limiter.reset()


@pytest.fixture
def override_main_db(db_session):
    """Подменяет get_session в глобальном app на тестовую сессию.

    pop вместо clear — не трогает override-ы, выставленные другими фикстурами.
    """
    from src.core.database import get_session
    from src.main import app

    app.dependency_overrides[get_session] = lambda: db_session
    yield app
    app.dependency_overrides.pop(get_session, None)


@pytest.fixture
async def admin_user(db_session):
    """Готовый пользователь-admin для роутовых тестов."""
    from src.core.security import hash_password
    from src.models.user import User

    u = User(
        email="adm@x.ru",
        password_hash=hash_password("p" * 8),
        full_name="Админ",
        role="admin",
    )
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)
    return u


@pytest.fixture
async def master_user(db_session):
    """Готовый пользователь-master для роутовых тестов."""
    from src.core.security import hash_password
    from src.models.user import User

    u = User(
        email="m@x.ru",
        password_hash=hash_password("p" * 8),
        full_name="Мастер",
        role="master",
    )
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)
    return u


@pytest.fixture
async def login(db_session):
    """Возвращает функцию `await login(user) -> sid`."""
    from src.services.auth_service import AuthService

    async def _login(user) -> str:
        return await AuthService(db_session).create_session(user.id, None, None)

    return _login


@pytest.fixture
def csrf_token() -> str:
    """Фиксированный CSRF-токен для тестов (cookie + form/header один и тот же)."""
    return "deadbeef" * 8
