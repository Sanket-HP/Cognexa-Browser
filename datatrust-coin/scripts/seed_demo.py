#!/usr/bin/env python3
"""Seed the database with demo users and sample datasets."""

import asyncio
import json
import sys
from pathlib import Path

# Allow running from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.database import init_db, async_session  # noqa: E402
from backend.models.user import User  # noqa: E402
from backend.models.dataset import Dataset  # noqa: E402
from backend.utils.auth import hash_password  # noqa: E402
from backend.config import STORAGE_DIR  # noqa: E402


DEMO_USERS = [
    {
        "id": "demo-user-1",
        "username": "alice",
        "email": "alice@example.com",
        "hashed_password": hash_password("password123"),
        "full_name": "Alice Johnson",
        "is_company": False,
        "token_balance": 25.0,
    },
    {
        "id": "demo-company-1",
        "username": "acme_research",
        "email": "data@acme.example.com",
        "hashed_password": hash_password("company123"),
        "full_name": "ACME Research Inc.",
        "is_company": True,
        "token_balance": 500.0,
    },
]

DEMO_RECORDS = [
    {"age": 28, "income": 62000, "occupation": "software_engineer", "region": "west"},
    {"age": 35, "income": 78000, "occupation": "data_scientist", "region": "east"},
    {"age": 42, "income": 95000, "occupation": "manager", "region": "north"},
    {"age": 24, "income": 45000, "occupation": "designer", "region": "south"},
    {"age": 31, "income": 58000, "occupation": "analyst", "region": "west"},
]


async def main():
    await init_db()
    async with async_session() as db:
        for u in DEMO_USERS:
            existing = await db.get(User, u["id"])
            if not existing:
                db.add(User(**u))
                print(f"  Created user: {u['username']}")
            else:
                print(f"  User exists: {u['username']}")

        # Create a sample dataset for alice
        ds_id = "demo-dataset-1"
        existing_ds = await db.get(Dataset, ds_id)
        if not existing_ds:
            dest = STORAGE_DIR / f"{ds_id}.json"
            dest.write_text(json.dumps(DEMO_RECORDS, indent=2))
            fields = sorted({k for r in DEMO_RECORDS for k in r.keys()})
            ds = Dataset(
                id=ds_id,
                owner_id="demo-user-1",
                title="Workforce Demographics Sample",
                description="Anonymized workforce data including age, income, occupation, and region.",
                category="demographics",
                file_path=str(dest),
                original_filename="workforce_demo.json",
                file_format="json",
                record_count=len(DEMO_RECORDS),
                fields=json.dumps(fields),
                sample_data=json.dumps(DEMO_RECORDS[:5]),
                token_reward=2.5,
                price=5.0,
                status="processed",
            )
            db.add(ds)
            print("  Created demo dataset: Workforce Demographics Sample")
        else:
            print("  Demo dataset already exists")

        await db.commit()
    print("\nDone! Demo data seeded.")


if __name__ == "__main__":
    asyncio.run(main())
