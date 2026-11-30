#!/usr/bin/env python3
"""Import the repository's vehicle Parquet dataset into PostgreSQL."""

import csv
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timezone

import pyarrow.parquet as pq


DB_NAME = os.environ.get("PGDATABASE", "agx")
DB_HOST = os.environ.get("PGHOST", "127.0.0.1")
DB_PORT = os.environ.get("PGPORT", "5432")
DB_USER = os.environ.get("PGUSER", os.environ.get("USER", "soorajydv"))


DDL = """
CREATE TABLE IF NOT EXISTS vehicles (
    id uuid PRIMARY KEY,
    make varchar(100) NOT NULL,
    model varchar(100) NOT NULL,
    year integer NOT NULL,
    fuel_type varchar(50) NOT NULL,
    body_type varchar(50),
    transmission varchar(50),
    mileage integer NOT NULL,
    price double precision NOT NULL,
    currency varchar(10) NOT NULL DEFAULT 'USD',
    location varchar(255) NOT NULL,
    description text,
    features jsonb,
    images jsonb,
    status varchar(20) NOT NULL DEFAULT 'available',
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
"""


def psql(*args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    command = [
        "psql",
        "-X",
        "-v",
        "ON_ERROR_STOP=1",
        "-h",
        DB_HOST,
        "-p",
        DB_PORT,
        "-U",
        DB_USER,
        "-d",
        DB_NAME,
        *args,
    ]
    return subprocess.run(command, input=stdin, text=True, capture_output=True, check=True)


def main(path: str) -> None:
    table = pq.ParquetFile(path)
    expected = {
        "body_type", "city", "daysonmarket", "engine_displacement", "frame_damaged",
        "fuel_type", "has_accidents", "is_new", "make_name", "mileage", "model_name",
        "price", "salvage", "theft_title", "transmission", "trim_name", "year",
        "engine_displacement_liters", "transmission_clean",
    }
    actual = set(table.schema_arrow.names)
    missing = expected - actual
    if missing:
        raise RuntimeError(f"Parquet file is missing columns: {sorted(missing)}")

    psql("-c", DDL)
    existing = psql("-At", "-c", "SELECT count(*) FROM vehicles;").stdout.strip()
    if existing != "0":
        raise RuntimeError(f"vehicles already contains {existing} rows; refusing to append duplicates")

    columns = [
        "id", "make", "model", "year", "fuel_type", "body_type", "transmission",
        "mileage", "price", "currency", "location", "description", "features", "images", "status",
    ]
    copy_sql = (
        "COPY vehicles (" + ", ".join(columns) + ") "
        "FROM STDIN WITH (FORMAT csv, NULL '\\N')"
    )
    proc = subprocess.Popen(
        [
            "psql", "-X", "-v", "ON_ERROR_STOP=1", "-h", DB_HOST, "-p", DB_PORT,
            "-U", DB_USER, "-d", DB_NAME, "-c", copy_sql,
        ],
        stdin=subprocess.PIPE,
        text=True,
    )
    assert proc.stdin is not None
    writer = csv.writer(proc.stdin, lineterminator="\n")
    imported = 0
    now = datetime.now(timezone.utc).isoformat()
    try:
        for batch in table.iter_batches(batch_size=25_000):
            for row in batch.to_pylist():
                features = {
                    "trim_name": row["trim_name"],
                    "days_on_market": row["daysonmarket"],
                    "engine_displacement": row["engine_displacement"],
                    "engine_displacement_liters": row["engine_displacement_liters"],
                    "frame_damaged": row["frame_damaged"],
                    "has_accidents": row["has_accidents"],
                    "is_new": row["is_new"],
                    "salvage": row["salvage"],
                    "theft_title": row["theft_title"],
                    "source_transmission": row["transmission"],
                }
                values = [
                    str(uuid.uuid4()), row["make_name"], row["model_name"], row["year"],
                    row["fuel_type"], row["body_type"], row["transmission_clean"] or row["transmission"],
                    int(row["mileage"] or 0), row["price"], "USD", row["city"], row["trim_name"],
                    json.dumps(features, separators=(",", ":")), "[]", "available",
                ]
                writer.writerow(values)
                imported += 1
            if imported % 250_000 < 25_000:
                print(f"prepared {imported:,} rows", flush=True)
    finally:
        proc.stdin.close()
    result = proc.wait()
    if result != 0:
        raise RuntimeError(f"psql COPY failed with exit code {result}")

    psql(
        "-c",
        "CREATE INDEX IF NOT EXISTS ix_vehicles_make ON vehicles (make);",
        "-c",
        "CREATE INDEX IF NOT EXISTS ix_vehicles_model ON vehicles (model);",
        "-c",
        "CREATE INDEX IF NOT EXISTS ix_vehicles_fuel_type ON vehicles (fuel_type);",
        "-c",
        "CREATE INDEX IF NOT EXISTS ix_vehicles_location ON vehicles (location);",
        "-c",
        "CREATE INDEX IF NOT EXISTS ix_vehicles_status ON vehicles (status);",
        "-c",
        "CREATE INDEX IF NOT EXISTS ix_vehicles_make_model_year ON vehicles (make, model, year);",
        "-c",
        "CREATE INDEX IF NOT EXISTS ix_vehicles_price_fuel ON vehicles (price, fuel_type);",
        "-c",
        "CREATE INDEX IF NOT EXISTS ix_vehicles_location_status ON vehicles (location, status);",
        "-c",
        "ANALYZE vehicles;",
    )
    print(f"imported {imported:,} rows")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: import_parquet_to_postgres.py vehicles_dataset.parquet")
    main(sys.argv[1])
