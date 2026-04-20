"""Seed the SQLite database with a demo profile.

Run with::

    python -m scripts.seed_demo
"""

from __future__ import annotations

import asyncio

from sqlalchemy import select

from backend.database import UserProfile, init_db
from backend.database.db import SessionLocal


async def main() -> None:
    await init_db()
    async with SessionLocal() as session:
        existing = (
            await session.execute(
                select(UserProfile).where(UserProfile.email == "demo@cognexa.ai")
            )
        ).scalar_one_or_none()
        if existing:
            print(f"Demo profile already exists (id={existing.id}).")
            return
        profile = UserProfile(
            name="Demo User",
            email="demo@cognexa.ai",
            phone="+911234567890",
        )
        session.add(profile)
        await session.commit()
        await session.refresh(profile)
        print(f"Created demo profile id={profile.id}")


if __name__ == "__main__":
    asyncio.run(main())
