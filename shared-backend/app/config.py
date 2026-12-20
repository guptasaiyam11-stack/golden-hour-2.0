"""Centralized configuration for Golden Hour 2.0 Shared Backend.

Supports:
- APP_MODE=local + DB_BACKEND=auto/sqlite/dynamodb_local:
    * Uses DynamoDB Local (http://localhost:8001) with dummy local credentials if reachable & initialized.
    * Automatically falls back to local SQLite (golden_hour_shared.db) if DynamoDB Local is offline.
- APP_MODE=cloud:
    * Connects to deployed AWS DynamoDB, EventBridge Scheduler, SNS, S3, and Cognito.
"""

import os
from dataclasses import dataclass
from typing import List


def _as_bool(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return str(val).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    app_mode: str  # "local" | "cloud"
    app_env: str
    demo_mode: bool
    db_backend: str  # "auto" | "dynamodb_local" | "sqlite" | "aws"
    aws_region: str
    dynamodb_endpoint_url: str
    localstack_endpoint_url: str
    local_cloudwatch_log_path: str
    aws_access_key_id: str
    aws_secret_access_key: str
    # 9 DynamoDB tables
    patients_table: str
    emergencies_table: str
    hospitals_table: str
    referrals_table: str
    ambulances_table: str
    notifications_table: str
    handovers_table: str
    tracking_table: str
    audit_table: str
    # AWS Integrations
    sns_topic_arn: str
    scheduler_group_name: str
    scheduler_role_arn: str
    timeout_lambda_arn: str
    s3_bucket_name: str
    # Auth / Cognito
    cognito_user_pool_id: str
    cognito_app_client_id: str
    demo_secret_key: str
    # Operational parameters
    default_referral_timeout_seconds: int
    min_referral_timeout_seconds: int
    max_referral_timeout_seconds: int
    max_parallel_referrals: int
    tracking_token_ttl_minutes: int
    # Dual-website CORS & Local SQLite DB
    allowed_origins: str
    local_db_path: str
    # External weather & optional AI
    weather_api_enabled: bool
    open_meteo_url: str
    llm_api_url: str
    llm_api_key: str
    llm_model: str

    @property
    def cors_origin_list(self) -> List[str]:
        raw = (self.allowed_origins or "").strip()
        if not raw or raw == "*":
            return ["*"]
        return [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]


def load_settings() -> Settings:
    raw_mode = os.getenv("APP_MODE")
    if raw_mode:
        app_mode = "cloud" if raw_mode.strip().lower() in {"cloud", "aws", "production"} else "local"
    else:
        app_env_legacy = os.getenv("APP_ENV", "local").strip().lower()
        app_mode = "cloud" if app_env_legacy in {"aws", "cloud", "production"} else "local"

    app_env = os.getenv("APP_ENV", "production" if app_mode == "cloud" else "local_demo").strip().lower()
    demo_mode = _as_bool(os.getenv("DEMO_MODE"), default=(app_mode == "local"))
    if app_mode == "cloud" and app_env == "production":
        demo_mode = False

    db_backend = os.getenv("DB_BACKEND", "auto" if app_mode == "local" else "aws").strip().lower()
    dynamodb_endpoint_url = os.getenv("DYNAMODB_ENDPOINT_URL", "").strip()
    localstack_endpoint_url = os.getenv("LOCALSTACK_ENDPOINT_URL", "").strip()
    if not dynamodb_endpoint_url and localstack_endpoint_url:
        dynamodb_endpoint_url = localstack_endpoint_url
    if not dynamodb_endpoint_url and db_backend == "dynamodb_local":
        dynamodb_endpoint_url = "http://localhost:8001"

    timeout_default = max(15, min(300, int(os.getenv("REFERRAL_TIMEOUT_SECONDS", "45"))))
    default_origins = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"
    region = os.getenv("AWS_DEFAULT_REGION") or os.getenv("AWS_REGION") or "ap-south-1"

    return Settings(
        app_mode=app_mode,
        app_env=app_env,
        demo_mode=demo_mode,
        db_backend=db_backend,
        aws_region=region,
        dynamodb_endpoint_url=dynamodb_endpoint_url,
        localstack_endpoint_url=localstack_endpoint_url,
        local_cloudwatch_log_path=os.getenv(
            "LOCAL_CLOUDWATCH_LOG_PATH",
            os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "logs", "cloudwatch_local.jsonl")),
        ),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "fakeMyKeyId" if dynamodb_endpoint_url else ""),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "fakeSecretAccessKey" if dynamodb_endpoint_url else ""),
        patients_table=os.getenv("PATIENTS_TABLE", "GoldenHourPatients"),
        emergencies_table=os.getenv("EMERGENCIES_TABLE", "GoldenHourEmergencies"),
        hospitals_table=os.getenv("HOSPITALS_TABLE", "GoldenHourHospitals"),
        referrals_table=os.getenv("REFERRALS_TABLE", "GoldenHourReferrals"),
        ambulances_table=os.getenv("AMBULANCES_TABLE", "GoldenHourAmbulances"),
        notifications_table=os.getenv("NOTIFICATIONS_TABLE", "GoldenHourNotifications"),
        handovers_table=os.getenv("HANDOVERS_TABLE", "GoldenHourHandovers"),
        tracking_table=os.getenv("TRACKING_TABLE", "GoldenHourTracking"),
        audit_table=os.getenv("AUDIT_TABLE", "GoldenHourAudit"),
        sns_topic_arn=os.getenv("SNS_TOPIC_ARN", ""),
        scheduler_group_name=os.getenv("SCHEDULER_GROUP_NAME", "default"),
        scheduler_role_arn=os.getenv("SCHEDULER_ROLE_ARN", ""),
        timeout_lambda_arn=os.getenv("TIMEOUT_LAMBDA_ARN", ""),
        s3_bucket_name=os.getenv("HANDOVER_BUCKET_NAME", ""),
        cognito_user_pool_id=os.getenv("COGNITO_USER_POOL_ID", ""),
        cognito_app_client_id=os.getenv("COGNITO_APP_CLIENT_ID", ""),
        demo_secret_key=os.getenv("DEMO_SECRET_KEY", "local-demo-only-signing-key-change-me"),
        default_referral_timeout_seconds=timeout_default,
        min_referral_timeout_seconds=int(os.getenv("MIN_REFERRAL_TIMEOUT_SECONDS", "5")),
        max_referral_timeout_seconds=int(os.getenv("MAX_REFERRAL_TIMEOUT_SECONDS", "300")),
        max_parallel_referrals=int(os.getenv("MAX_PARALLEL_REFERRALS", "5")),
        tracking_token_ttl_minutes=int(os.getenv("TRACKING_TOKEN_TTL_MINUTES", "180")),
        allowed_origins=os.getenv("ALLOWED_ORIGINS", default_origins),
        local_db_path=os.getenv(
            "LOCAL_DB_PATH",
            os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "database", "golden_hour_shared.db")),
        ),
        weather_api_enabled=_as_bool(os.getenv("WEATHER_API_ENABLED"), default=True),
        open_meteo_url=os.getenv("OPEN_METEO_URL", "https://api.open-meteo.com/v1/forecast"),
        llm_api_url=os.getenv("LLM_API_URL", ""),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        llm_model=os.getenv("LLM_MODEL", "llama-3.1-8b-instant"),
    )


def get_runtime_label(settings: Settings | None = None) -> str:
    s = settings or load_settings()
    if s.app_mode == "cloud" and not s.dynamodb_endpoint_url:
        return "CLOUD MODE"
    if s.dynamodb_endpoint_url:
        return "LOCAL DYNAMODB MODE"
    return "LOCAL DEMO MODE"
