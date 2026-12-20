#!/usr/bin/env python3
"""Seed 10 fictional simulated hospitals into Local SQLite or AWS DynamoDB."""

import argparse
import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.join(ROOT_DIR, "shared-backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.utils.seed_data import get_sample_hospitals


def seed_local() -> None:
    os.environ["APP_MODE"] = "local"
    os.environ["DEMO_MODE"] = "true"
    from app.config import load_settings
    from app.database import get_repository

    settings = load_settings()
    repo = get_repository(settings)
    for h in get_sample_hospitals():
        repo.put_hospital(h)
    print(f"[OK] Seeded {len(repo.list_hospitals())} simulated hospitals into local SQLite: {settings.local_db_path}")


def seed_cloud(table_name: str, region: str) -> None:
    os.environ["APP_MODE"] = "cloud"
    os.environ["DEMO_MODE"] = "false"
    os.environ["HOSPITALS_TABLE"] = table_name
    os.environ["AWS_REGION"] = region
    from app.config import load_settings
    from app.dynamodb_adapter import DynamoDBRepository

    repo = DynamoDBRepository(load_settings())
    for h in get_sample_hospitals():
        repo.put_hospital(h)
    verified = repo.list_hospitals()
    print(f"[OK] Seeded DynamoDB '{table_name}' ({region}). Verified count: {len(verified)}.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["local", "cloud"], default="local")
    p.add_argument("--table", default=os.getenv("HOSPITALS_TABLE", "GoldenHourHospitals-dev"))
    p.add_argument("--region", default=os.getenv("AWS_REGION", "ap-south-1"))
    args = p.parse_args()
    seed_local() if args.mode == "local" else seed_cloud(args.table, args.region)
