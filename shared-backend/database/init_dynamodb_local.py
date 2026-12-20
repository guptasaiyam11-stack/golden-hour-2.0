#!/usr/bin/env python3
"""Initialize & seed all 9 Golden Hour 2.0 tables in DynamoDB Local (http://localhost:8001).
Uses dummy local credentials only — ZERO AWS cloud account or payment required.
"""

import argparse
import os
import sys
from typing import Any, Dict, List

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.config import load_settings
from app.utils.seed_data import get_sample_ambulances, get_sample_hospitals, get_sample_patients


def get_table_definitions(settings=None) -> List[Dict[str, Any]]:
    s = settings or load_settings()
    return [
        {
            "TableName": s.patients_table, "BillingMode": "PAY_PER_REQUEST",
            "AttributeDefinitions": [{"AttributeName": "patient_id", "AttributeType": "S"}, {"AttributeName": "entity_partition", "AttributeType": "S"}, {"AttributeName": "created_at", "AttributeType": "S"}],
            "KeySchema": [{"AttributeName": "patient_id", "KeyType": "HASH"}],
            "GlobalSecondaryIndexes": [{"IndexName": "partition-created-index", "KeySchema": [{"AttributeName": "entity_partition", "KeyType": "HASH"}, {"AttributeName": "created_at", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}}],
        },
        {
            "TableName": s.hospitals_table, "BillingMode": "PAY_PER_REQUEST",
            "AttributeDefinitions": [{"AttributeName": "hospital_id", "AttributeType": "S"}, {"AttributeName": "entity_partition", "AttributeType": "S"}],
            "KeySchema": [{"AttributeName": "hospital_id", "KeyType": "HASH"}],
            "GlobalSecondaryIndexes": [{"IndexName": "partition-hospital-index", "KeySchema": [{"AttributeName": "entity_partition", "KeyType": "HASH"}, {"AttributeName": "hospital_id", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}}],
        },
        {
            "TableName": s.emergencies_table, "BillingMode": "PAY_PER_REQUEST",
            "AttributeDefinitions": [{"AttributeName": "emergency_id", "AttributeType": "S"}, {"AttributeName": "status", "AttributeType": "S"}, {"AttributeName": "created_at", "AttributeType": "S"}, {"AttributeName": "entity_partition", "AttributeType": "S"}],
            "KeySchema": [{"AttributeName": "emergency_id", "KeyType": "HASH"}],
            "GlobalSecondaryIndexes": [
                {"IndexName": "status-created-index", "KeySchema": [{"AttributeName": "status", "KeyType": "HASH"}, {"AttributeName": "created_at", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}},
                {"IndexName": "partition-created-index", "KeySchema": [{"AttributeName": "entity_partition", "KeyType": "HASH"}, {"AttributeName": "created_at", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}},
            ],
        },
        {
            "TableName": s.referrals_table, "BillingMode": "PAY_PER_REQUEST",
            "AttributeDefinitions": [{"AttributeName": "referral_id", "AttributeType": "S"}, {"AttributeName": "emergency_id", "AttributeType": "S"}, {"AttributeName": "hospital_id", "AttributeType": "S"}, {"AttributeName": "created_at", "AttributeType": "S"}, {"AttributeName": "entity_partition", "AttributeType": "S"}],
            "KeySchema": [{"AttributeName": "referral_id", "KeyType": "HASH"}],
            "GlobalSecondaryIndexes": [
                {"IndexName": "emergency-created-index", "KeySchema": [{"AttributeName": "emergency_id", "KeyType": "HASH"}, {"AttributeName": "created_at", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}},
                {"IndexName": "hospital-created-index", "KeySchema": [{"AttributeName": "hospital_id", "KeyType": "HASH"}, {"AttributeName": "created_at", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}},
                {"IndexName": "partition-created-index", "KeySchema": [{"AttributeName": "entity_partition", "KeyType": "HASH"}, {"AttributeName": "created_at", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}},
            ],
        },
        {
            "TableName": s.ambulances_table, "BillingMode": "PAY_PER_REQUEST",
            "AttributeDefinitions": [{"AttributeName": "ambulance_id", "AttributeType": "S"}, {"AttributeName": "entity_partition", "AttributeType": "S"}],
            "KeySchema": [{"AttributeName": "ambulance_id", "KeyType": "HASH"}],
            "GlobalSecondaryIndexes": [{"IndexName": "partition-ambulance-index", "KeySchema": [{"AttributeName": "entity_partition", "KeyType": "HASH"}, {"AttributeName": "ambulance_id", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}}],
        },
        {
            "TableName": s.notifications_table, "BillingMode": "PAY_PER_REQUEST",
            "AttributeDefinitions": [{"AttributeName": "target_key", "AttributeType": "S"}, {"AttributeName": "created_at_id", "AttributeType": "S"}, {"AttributeName": "entity_id", "AttributeType": "S"}],
            "KeySchema": [{"AttributeName": "target_key", "KeyType": "HASH"}, {"AttributeName": "created_at_id", "KeyType": "RANGE"}],
            "GlobalSecondaryIndexes": [{"IndexName": "entity-created-index", "KeySchema": [{"AttributeName": "entity_id", "KeyType": "HASH"}, {"AttributeName": "created_at_id", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}}],
        },
        {
            "TableName": s.handovers_table, "BillingMode": "PAY_PER_REQUEST",
            "AttributeDefinitions": [{"AttributeName": "handover_id", "AttributeType": "S"}, {"AttributeName": "emergency_id", "AttributeType": "S"}, {"AttributeName": "hospital_id", "AttributeType": "S"}, {"AttributeName": "created_at", "AttributeType": "S"}],
            "KeySchema": [{"AttributeName": "handover_id", "KeyType": "HASH"}],
            "GlobalSecondaryIndexes": [
                {"IndexName": "emergency-created-index", "KeySchema": [{"AttributeName": "emergency_id", "KeyType": "HASH"}, {"AttributeName": "created_at", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}},
                {"IndexName": "hospital-created-index", "KeySchema": [{"AttributeName": "hospital_id", "KeyType": "HASH"}, {"AttributeName": "created_at", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}},
            ],
        },
        {
            "TableName": s.tracking_table, "BillingMode": "PAY_PER_REQUEST",
            "AttributeDefinitions": [{"AttributeName": "tracking_token_hash", "AttributeType": "S"}, {"AttributeName": "emergency_id", "AttributeType": "S"}],
            "KeySchema": [{"AttributeName": "tracking_token_hash", "KeyType": "HASH"}],
            "GlobalSecondaryIndexes": [{"IndexName": "emergency-index", "KeySchema": [{"AttributeName": "emergency_id", "KeyType": "HASH"}], "Projection": {"ProjectionType": "ALL"}}],
        },
        {
            "TableName": s.audit_table, "BillingMode": "PAY_PER_REQUEST",
            "AttributeDefinitions": [{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}, {"AttributeName": "record_type", "AttributeType": "S"}],
            "KeySchema": [{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            "GlobalSecondaryIndexes": [{"IndexName": "record-type-sk-index", "KeySchema": [{"AttributeName": "record_type", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}], "Projection": {"ProjectionType": "ALL"}}],
        },
    ]


def init_dynamodb_local(endpoint_url: str, region: str, recreate: bool = False) -> None:
    os.environ["DYNAMODB_ENDPOINT_URL"] = endpoint_url
    os.environ["AWS_DEFAULT_REGION"] = region
    os.environ.setdefault("AWS_ACCESS_KEY_ID", "fakeMyKeyId")
    os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "fakeSecretAccessKey")

    import boto3
    from botocore.exceptions import ClientError, EndpointConnectionError

    settings = load_settings()
    client = boto3.client(
        "dynamodb",
        endpoint_url=endpoint_url,
        region_name=region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )
    try:
        existing_tables = set(client.list_tables().get("TableNames", []))
    except EndpointConnectionError:
        print(f"[ERROR] Could not connect to DynamoDB Local at {endpoint_url}.")
        print('Start DynamoDB Local first: java "-Djava.library.path=./DynamoDBLocal_lib" -jar DynamoDBLocal.jar -sharedDb -port 8001 -dbPath ./data')
        sys.exit(1)

    for tbl_def in get_table_definitions(settings):
        name = tbl_def["TableName"]
        if name in existing_tables and recreate:
            client.delete_table(TableName=name)
            existing_tables.remove(name)
        if name in existing_tables:
            print(f"  [OK]   Exists: {name}")
        else:
            try:
                client.create_table(**tbl_def)
                print(f"  [NEW]  Created: {name}")
            except ClientError as exc:
                print(f"  [ERR]  {name}: {exc}")
                sys.exit(1)

    from app.database.dynamodb_adapter import DynamoDBRepository
    repo = DynamoDBRepository(settings)
    for h in get_sample_hospitals(): repo.put_hospital(h)
    for a in get_sample_ambulances(): repo.put_ambulance(a)
    for p in get_sample_patients(): repo.put_patient(p)

    print(f"\n[VERIFIED] DynamoDB Local ({endpoint_url}): Hospitals={len(repo.list_hospitals())}, Ambulances={len(repo.list_ambulances())}, Patients={len(repo.list_patients())}")
    print("Tables:", sorted(client.list_tables().get("TableNames", [])))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint", default=os.getenv("DYNAMODB_ENDPOINT_URL", "http://localhost:8001"))
    p.add_argument("--region", default=os.getenv("AWS_DEFAULT_REGION", "ap-south-1"))
    p.add_argument("--recreate", action="store_true")
    args = p.parse_args()
    init_dynamodb_local(args.endpoint, args.region, recreate=args.recreate)
