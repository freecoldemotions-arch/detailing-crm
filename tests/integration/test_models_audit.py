from sqlalchemy import select

from src.models.audit_log import AuditLog
from src.models.user import User


async def test_audit_log_with_jsonb(db_session):
    u = User(email="a@b.ru", password_hash="h", full_name="A", role="admin")
    db_session.add(u)
    await db_session.flush()

    log = AuditLog(
        user_id=u.id,
        action="create_appointment",
        entity_type="appointment",
        entity_id=42,
        changes={"actual_price": [None, 18000]},
        ip_address="127.0.0.1",
    )
    db_session.add(log)
    await db_session.commit()

    res = await db_session.execute(select(AuditLog).where(AuditLog.id == log.id))
    found = res.scalar_one()
    assert found.changes == {"actual_price": [None, 18000]}
