from sqlalchemy import select

from src.models.car import Car
from src.models.client import Client
from src.models.user import User


async def test_car_cascades_on_client_delete(db_session):
    admin = User(email="a@b.ru", password_hash="h", full_name="A", role="admin")
    db_session.add(admin)
    await db_session.flush()
    c = Client(
        full_name="X",
        phone_main="+79991111111",
        source="instagram",
        consent_personal_data=True,
        created_by=admin.id,
    )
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
