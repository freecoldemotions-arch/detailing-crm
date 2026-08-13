import pytest
from pydantic import ValidationError

from src.schemas.client import ClientCreateSchema


def _base(**overrides):
    data = dict(
        full_name="Иван Иванов",
        phone_main="+79991234567",
        source="instagram",
        consent_personal_data=True,
    )
    data.update(overrides)
    return data


def test_create_valid_minimal():
    s = ClientCreateSchema(**_base())
    assert s.phone_main == "+79991234567"


def test_phone_must_be_valid():
    with pytest.raises(ValidationError):
        ClientCreateSchema(**_base(phone_main="abc"))


def test_phone_too_short():
    with pytest.raises(ValidationError):
        ClientCreateSchema(**_base(phone_main="+7999"))


def test_phone_extra_validated_too():
    with pytest.raises(ValidationError):
        ClientCreateSchema(**_base(phone_extra="not-a-phone"))


def test_invalid_source_rejected():
    with pytest.raises(ValidationError):
        ClientCreateSchema(**_base(source="madeup"))


def test_full_name_too_short():
    with pytest.raises(ValidationError):
        ClientCreateSchema(**_base(full_name="A"))


def test_full_name_strips_whitespace():
    s = ClientCreateSchema(**_base(full_name="   Иван Иванов  "))
    assert s.full_name == "Иван Иванов"


def test_full_name_only_whitespace_rejected():
    with pytest.raises(ValidationError):
        ClientCreateSchema(**_base(full_name="   "))


def test_invalid_email_rejected():
    with pytest.raises(ValidationError):
        ClientCreateSchema(**_base(email="not-an-email"))


def test_invalid_consent_source_rejected():
    with pytest.raises(ValidationError):
        ClientCreateSchema(**_base(consent_source="oral"))
