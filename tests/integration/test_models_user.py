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

    result = await db_session.execute(
        select(User).where(User.email == "admin@oklejka.ru")
    )
    found = result.scalar_one()
    assert found.id is not None
    assert found.role == "admin"
    assert found.is_active is True
