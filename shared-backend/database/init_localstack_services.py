#!/usr/bin/env python3
"""Initialize free local AWS resources inside LocalStack (http://localhost:4566):
  1. All 9 DynamoDB tables + sample hospitals, ambulances & patients
  2. SNS Topic (golden-hour-alerts-local)
  3. EventBridge custom event rule / default bus verification
  4. S3 private handover archive bucket (golden-hour-handovers-local)

Uses dummy credentials only (test/test) — ZERO AWS Cloud account or spending.
"""

import argparse
import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BACKEND_DIR = os.path.join(ROOT_DIR, "shared-backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)
sys.path.insert(0, os.path.dirname(__file__))

from init_dynamodb_local import init_dynamodb_local


def init_localstack(endpoint: str = "http://localhost:4566", region: str = "ap-south-1") -> None:
    os.environ["LOCALSTACK_ENDPOINT_URL"] = endpoint
    os.environ["DYNAMODB_ENDPOINT_URL"] = endpoint
    os.environ["AWS_DEFAULT_REGION"] = region
    os.environ["AWS_ACCESS_KEY_ID"] = "test"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "test"

    import boto3
    from botocore.exceptions import EndpointConnectionError

    print(f"=== Initializing LocalStack Free Services at {endpoint} (ZERO cloud cost) ===")
    # 1. Create & seed all 9 DynamoDB tables
    init_dynamodb_local(endpoint_url=endpoint, region=region, recreate=False)

    kwargs = {"endpoint_url": endpoint, "region_name": region, "aws_access_key_id": "test", "aws_secret_access_key": "test"}

    try:
        # 2. Create SNS Topic
        sns = boto3.client("sns", **kwargs)
        topic = sns.create_topic(Name="golden-hour-alerts-local")
        print(f"  [OK] SNS Topic ready         : {topic['TopicArn']}")

        # 3. Verify EventBridge default bus + create rule for referral timeouts
        eb = boto3.client("events", **kwargs)
        eb.put_rule(
            Name="golden-hour-referral-timeout-rule",
            EventPattern='{"source": ["golden-hour.referrals"]}',
            State="ENABLED",
            Description="Local EventBridge rule capturing Golden Hour referral timeout events",
        )
        print("  [OK] EventBridge rule ready  : golden-hour-referral-timeout-rule")

        # 4. Create local S3 bucket for handover archives
        s3 = boto3.client("s3", **kwargs)
        try:
            s3.create_bucket(
                Bucket="golden-hour-handovers-local",
                CreateBucketConfiguration={"LocationConstraint": region},
            )
        except Exception:
            pass
        print("  [OK] S3 Bucket ready         : golden-hour-handovers-local")
        print("\n[SUCCESS] LocalStack DynamoDB + SNS + EventBridge + S3 initialized ($0 cost)!")
    except EndpointConnectionError:
        print(f"[ERROR] LocalStack is not reachable at {endpoint}.")
        sys.exit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint", default=os.getenv("LOCALSTACK_ENDPOINT_URL", "http://localhost:4566"))
    p.add_argument("--region", default=os.getenv("AWS_DEFAULT_REGION", "ap-south-1"))
    args = p.parse_args()
    init_localstack(args.endpoint, args.region)
