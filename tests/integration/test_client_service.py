import pytest

from src.core.security import hash_password
from src.models.user import User
from src.schemas.client import ClientCreateSchema, ClientUpdateSchema
from src.services.client_service import ClientService, DuplicatePhone


def _data(**overrides):
    base = dict(
        full_name="Иван Иванов",
        phone_main="+79991234567",
        source="instagram",
        consent_personal_data=True,
    )
    base.update(overrides)
    return ClientCreateSchema(**base)


async def test_create_client_success(db_session, admin_user):
    svc = ClientService(db_session)
    client = await svc.create(_data(), created_by=admin_user.id)
    assert client.id is not None
    assert client.is_active is True


async def test_create_client_duplicate_phone(db_session, admin_user):
    svc = ClientService(db_session)
    await svc.create(_data(), created_by=admin_user.id)

    with pytest.raises(DuplicatePhone) as exc:
        await svc.create(_data(full_name="Другой"), created_by=admin_user.id)
    assert exc.value.existing_id is not None


async def test_archive_sets_is_active_false(db_session, admin_user):
    svc = ClientService(db_session)
    client = await svc.create(_data(), created_by=admin_user.id)

    archived = await svc.archive(client.id)
    assert archived is not None
    assert archived.is_active is False


async def test_archive_unknown_returns_none(db_session):
    svc = ClientService(db_session)
    assert await svc.archive(999_999) is None


async def test_list_active_excludes_archived(db_session, admin_user):
    svc = ClientService(db_session)
    a = await svc.create(_data(phone_main="+79991111111"), created_by=admin_user.id)
    b = await svc.create(_data(phone_main="+79992222222"), created_by=admin_user.id)
    await svc.archive(a.id)

    active = await svc.list_active()
    ids = {c.id for c in active}
    assert b.id in ids
    assert a.id not in ids


async def test_list_active_filtered_by_master(db_session, admin_user):
    master = User(
        email="m@x.ru",
        password_hash=hash_password("p" * 8),
        full_name="M",
        role="master",
    )
    db_session.add(master)
    await db_session.commit()
    await db_session.refresh(master)

    svc = ClientService(db_session)
    a = await svc.create(
        _data(phone_main="+79991111111", assigned_master_id=master.id),
        created_by=admin_user.id,
    )
    await svc.create(
        _data(phone_main="+79992222222"),  # без мастера
        created_by=admin_user.id,
    )

    only_mine = await svc.list_active(master_id=master.id)
    assert [c.id for c in only_mine] == [a.id]


async def test_update_client(db_session, admin_user):
    svc = ClientService(db_session)
    client = await svc.create(_data(), created_by=admin_user.id)

    updated = await svc.update(
        client.id,
        ClientUpdateSchema(
            full_name="Пётр Петров",
            phone_main="+79991234567",  # тот же телефон
            source="instagram",
            consent_personal_data=True,
        ),
    )
    assert updated is not None
    assert updated.full_name == "Пётр Петров"


async def test_update_client_phone_collision(db_session, admin_user):
    svc = ClientService(db_session)
    a = await svc.create(_data(phone_main="+79991111111"), created_by=admin_user.id)
    b = await svc.create(_data(phone_main="+79992222222"), created_by=admin_user.id)

    with pytest.raises(DuplicatePhone):
        await svc.update(
            b.id,
            ClientUpdateSchema(
                full_name="X",
                phone_main="+79991111111",  # коллизия с a
                source="instagram",
                consent_personal_data=True,
            ),
        )


async def test_search_by_partial_name(db_session, admin_user):
    svc = ClientService(db_session)
    iv1 = await svc.create(
        _data(full_name="Иванов Иван", phone_main="+79991111111"),
        created_by=admin_user.id,
    )
    iv2 = await svc.create(
        _data(full_name="Иванова Анна", phone_main="+79992222222"),
        created_by=admin_user.id,
    )
    await svc.create(
        _data(full_name="Петров Сидор", phone_main="+79993333333"),
        created_by=admin_user.id,
    )

    results = await svc.search("иван")
    found_ids = {c.id for c in results}
    assert iv1.id in found_ids
    assert iv2.id in found_ids
    assert len(results) == 2


async def test_search_excludes_archived(db_session, admin_user):
    svc = ClientService(db_session)
    a = await svc.create(
        _data(full_name="Иванов", phone_main="+79991111111"), created_by=admin_user.id
    )
    await svc.archive(a.id)
    results = await svc.search("иван")
    assert results == []
