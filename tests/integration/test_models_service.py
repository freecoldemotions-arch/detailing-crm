import pytest
from sqlalchemy.exc import IntegrityError

from src.models.service import Service


async def test_service_price_to_must_be_ge_price_from(db_session):
    s = Service(name="bad", price_from=1000, price_to=500)
    db_session.add(s)
    with pytest.raises(IntegrityError):
        await db_session.commit()
