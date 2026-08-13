import pytest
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

    c1 = Client(
        full_name="A",
        phone_main="+79991234567",
        source="instagram",
        consent_personal_data=True,
        created_by=admin.id,
    )
    c2 = Client(
        full_name="B",
        phone_main="+79991234567",
        source="instagram",
        consent_personal_data=True,
        created_by=admin.id,
    )
    db_session.add_all([c1, c2])
    with pytest.raises(IntegrityError):
        await db_session.commit()
