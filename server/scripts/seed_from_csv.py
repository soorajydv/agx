#!/usr/bin/env python3
import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.db.session import async_session_factory
from app.db.seed_data import seed_database_from_csv


async def main():
    print("Seeding database from CSV dataset...")
    async with async_session_factory() as session:
        try:
            result = await seed_database_from_csv(session)
            print(f"Seeded: {result['vehicles']} vehicles, {result['users']} users, {result['listings']} listings")

            if "test_credentials" in result:
                print("\nTest accounts:")
                for email, name in result["test_credentials"].items():
                    print(f"  {email} / password123 - {name}")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
