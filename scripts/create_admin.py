"""Создание первого админа.

Запуск:
    docker compose run --rm app python -m scripts.create_admin
"""

import asyncio
import getpass
import sys

from sqlalchemy import select

from src.core.constants import ROLE_ADMIN
from src.core.database import AsyncSessionLocal
from src.core.security import hash_password
from src.models.user import User


async def main() -> int:
    email = input("Email: ").strip()
    full_name = input("Full name: ").strip()
    password = getpass.getpass("Password (min 8): ")
    if len(password) < 8:
        print("Password too short", file=sys.stderr)
        return 1

    async with AsyncSessionLocal() as session:
        existing = await session.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none() is not None:
            print(f"User {email} already exists", file=sys.stderr)
            return 1

        admin = User(
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
            role=ROLE_ADMIN,
        )
        session.add(admin)
        await session.commit()
        await session.refresh(admin)
        print(f"Created admin id={admin.id}")
        return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
