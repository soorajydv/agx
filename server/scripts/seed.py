#!/usr/bin/env python3
"""
Standalone database seed script.

Usage:
    python scripts/seed.py                  # Seed 200 vehicles
    python scripts/seed.py --count 500      # Seed 500 vehicles
    python scripts/seed.py --quick           # Seed 50 vehicles
"""
import argparse
import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.db.session import async_session_factory
from app.db.seed_data import seed_database


async def main():
    parser = argparse.ArgumentParser(description="Seed AGX database with test data")
    parser.add_argument("--count", type=int, default=200, help="Number of vehicles to generate")
    parser.add_argument("--quick", action="store_true", help="Quick seed with 50 vehicles")
    args = parser.parse_args()

    vehicle_count = 50 if args.quick else args.count
    print(f"Seeding database with {vehicle_count} vehicles...")

    async with async_session_factory() as session:
        try:
            result = await seed_database(session, vehicle_count=vehicle_count)
            print(f"✓ Seeded: {result['vehicles']} vehicles, {result['users']} users, {result['listings']} listings")

            if "test_credentials" in result:
                print("\nTest accounts:")
                for email, name in result["test_credentials"].items():
                    print(f"  {email} / password123 - {name}")
        except Exception as e:
            print(f"✗ Error: {e}")
            sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
