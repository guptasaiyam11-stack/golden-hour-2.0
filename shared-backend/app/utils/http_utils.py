"""HTTP response, multi-origin CORS, JSON serialization, and timestamp helpers."""

import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, Optional

from app.config import Settings, load_settings


class CustomJSONEncoder(json.JSONEncoder):
    def default(self, obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def utc_now_ts() -> int:
    return int(datetime.now(timezone.utc).timestamp())


def resolve_cors_origin(request_origin: Optional[str], settings: Settings) -> str:
    allowed = settings.cors_origin_list
    if "*" in allowed:
        return "*"
    if request_origin:
        clean = request_origin.strip().rstrip("/")
        if clean in allowed:
            return clean
    return allowed[0] if allowed else "*"


def build_cors_headers(settings: Optional[Settings] = None, request_origin: Optional[str] = None) -> Dict[str, str]:
    s = settings or load_settings()
    return {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": resolve_cors_origin(request_origin, s),
        "Access-Control-Allow-Headers": "Content-Type,Authorization,X-Demo-Token,X-Idempotency-Key",
        "Access-Control-Allow-Methods": "GET,POST,PUT,PATCH,DELETE,OPTIONS",
        "Vary": "Origin",
    }


def json_response(
    status_code: int,
    body: Dict[str, Any],
    settings: Optional[Settings] = None,
    request_origin: Optional[str] = None,
) -> Dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": build_cors_headers(settings, request_origin=request_origin),
        "body": json.dumps(body, cls=CustomJSONEncoder),
    }


def error_response(
    status_code: int,
    message: str,
    code: str = "ERROR",
    details: Optional[Any] = None,
    settings: Optional[Settings] = None,
    request_origin: Optional[str] = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"error": {"code": code, "message": message}}
    if details is not None:
        payload["error"]["details"] = details
    return json_response(status_code, payload, settings=settings, request_origin=request_origin)


def parse_json_body(event: Dict[str, Any]) -> Dict[str, Any]:
    raw = event.get("body")
    if raw is None or raw == "":
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON body: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("JSON body must be an object.")
    return parsed
