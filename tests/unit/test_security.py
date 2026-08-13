from src.core.security import generate_session_id, hash_password, verify_password


def test_hash_password_not_equal_plain():
    p = "hunter2!"
    h = hash_password(p)
    assert h != p
    assert h.startswith("$2b$")


def test_hash_password_two_calls_different_salts():
    p = "hunter2!"
    assert hash_password(p) != hash_password(p)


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
