"""Юнит-тесты на маскирование секретов в логах."""

from src.core.logging import _redact


def test_password_in_kv_replaced():
    msg = "login attempt password=hunter2 from 1.2.3.4"
    assert "<redacted>" in _redact(msg)
    assert "hunter2" not in _redact(msg)


def test_token_in_json_replaced():
    msg = '{"token": "abc123", "user": "x"}'
    out = _redact(msg)
    assert "abc123" not in out
    assert "<redacted>" in out


def test_secret_key_replaced():
    msg = "config secret_key='abcdef' loaded"
    assert "abcdef" not in _redact(msg)


def test_csrf_token_replaced():
    msg = "csrf_token=deadbeef matched"
    assert "deadbeef" not in _redact(msg)


def test_non_secret_unchanged():
    msg = "user@example.com logged in successfully"
    assert _redact(msg) == msg


def test_case_insensitive_key():
    msg = "PASSWORD=secret123"
    assert "secret123" not in _redact(msg)
