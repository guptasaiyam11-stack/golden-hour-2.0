"""Shared Lambda event normalizer & PII-safe invocation logger."""

import json
import logging
from typing import Any, Dict, Optional

from app.config import Settings, load_settings
from app.database import get_repository

logger = logging.getLogger("golden_hour.lambdas")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)


def normalize_api_event(event: Dict[str, Any], default_method: str, default_path: str) -> Dict[str, Any]:
    if not isinstance(event, dict):
        event = {}
    if "rawPath" in event or "httpMethod" in event or "requestContext" in event:
        return event
    body = event["body"] if "body" in event else {k: v for k, v in event.items() if k not in {"headers", "queryStringParameters", "pathParameters"}}
    return {
        "rawPath": default_path,
        "httpMethod": default_method,
        "headers": dict(event.get("headers") or {}),
        "queryStringParameters": dict(event.get("queryStringParameters") or {}),
        "pathParameters": dict(event.get("pathParameters") or {}),
        "body": body if isinstance(body, str) else json.dumps(body),
        "requestContext": {"http": {"method": default_method, "path": default_path}},
    }


def extract_path_param(event: Dict[str, Any], *keys: str) -> str:
    pp = event.get("pathParameters") or {}
    for k in keys:
        if pp.get(k):
            return str(pp[k]).strip()
    body_raw = event.get("body")
    body = body_raw if isinstance(body_raw, dict) else (json.loads(body_raw) if isinstance(body_raw, str) and body_raw.strip().startswith("{") else {})
    for k in keys:
        if body.get(k): return str(body[k]).strip()
        if event.get(k): return str(event[k]).strip()
    return ""


def get_runtime_deps() -> tuple[Settings, Any]:
    settings = load_settings()
    return settings, get_repository(settings)


def log_lambda_invocation(function_name: str, status_code: int, context: Optional[Any] = None) -> None:
    logger.info(json.dumps({"event": "LAMBDA_EXECUTED", "function": function_name, "request_id": getattr(context, "aws_request_id", "local-direct-python"), "status_code": status_code}))
