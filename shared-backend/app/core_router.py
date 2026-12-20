"""Canonical REST API router shared identically by:
1. FastAPI (`app/main.py`) for local Uvicorn development & Swagger `/docs`
2. AWS Lambda (`app/lambda_entry.py`) for API Gateway HTTP API v2
3. Zero-dependency fallback HTTP server (`app/standalone_server.py`)

Guarantees identical API behavior, validation, status codes, and RBAC across
LOCAL DEMO MODE and AWS CLOUD MODE.
"""

import logging
import re
from typing import Any, Dict

from app.config import load_settings
from app.database import get_repository
from app.routes.ai_ctrl import handle_ai_extract
from app.routes.analytics_ctrl import (
    handle_dispatcher_analytics,
    handle_get_analytics,
    handle_hospital_analytics,
)
from app.routes.auth_ctrl import (
    handle_audit_logs,
    handle_cedar_test,
    handle_demo_login,
    handle_demo_seed_scenario,
    handle_health,
    handle_me,
    handle_notifications,
)
from app.lambdas.accept_emergency import handler as lambda_accept_emergency
from app.lambdas.reject_emergency import handler as lambda_reject_emergency
from app.lambdas.send_emergency_notification import handler as lambda_send_notification
from app.routes.emergencies_ctrl import (
    handle_assign_ambulance,
    handle_cancel_emergency,
    handle_create_emergency,
    handle_create_patient,
    handle_delete_emergency,
    handle_get_emergency,
    handle_get_ranking,
    handle_list_ambulances,
    handle_list_emergencies,
    handle_list_patients,
    handle_select_hospital,
    handle_update_emergency_status,
)
from app.routes.handover_ctrl import (
    handle_confirm_handover,
    handle_get_handover,
    handle_mark_patient_received,
    handle_submit_handover,
    handle_submit_handover_for_emergency,
)
from app.routes.hospitals_ctrl import (
    handle_discover_hospitals,
    handle_get_hospital,
    handle_hospital_handovers,
    handle_hospital_portal_inbox,
    handle_update_hospital_availability,
)
from app.routes.referrals_ctrl import (
    handle_close_referrals,
    handle_create_referrals,
    handle_get_emergency_referrals,
    handle_list_referrals,
    handle_refer_emergency,
    handle_respond_referral,
    handle_trigger_timeout,
)
from app.routes.tracking_ctrl import (
    handle_create_tracking,
    handle_get_emergency_tracking,
    handle_get_tracking,
)
from app.routes.weather_ctrl import handle_get_weather
from app.services.referral_service import ReferralService
from app.utils.http_utils import build_cors_headers, error_response

logger = logging.getLogger("golden_hour.router")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)


def _extract_method_path_origin(event: Dict[str, Any]) -> tuple[str, str, str | None]:
    http_ctx = (event.get("requestContext") or {}).get("http") or {}
    method = (http_ctx.get("method") or event.get("httpMethod") or "GET").upper()
    raw_path = event.get("rawPath") or event.get("path") or "/"
    path = raw_path.rstrip("/") or "/"
    # Strip optional API Gateway stage prefix (e.g., /dev/api/...) then normalize /api prefix
    stage_match = re.match(r"^/(dev|staging|prod)(/.*)$", path)
    if stage_match:
        path = stage_match.group(2)
    if path.startswith("/api/"):
        path = path[4:]
    elif path == "/api":
        path = "/"
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    return method, path, headers.get("origin")


def _attach_origin_cors(resp: Dict[str, Any], settings, origin: str | None) -> Dict[str, Any]:
    headers = dict(resp.get("headers") or {})
    headers.update(build_cors_headers(settings, request_origin=origin))
    resp["headers"] = headers
    return resp


def dispatch_request(event: Dict[str, Any]) -> Dict[str, Any]:
    settings = load_settings()
    db = get_repository(settings)
    method, path, origin = _extract_method_path_origin(event)

    if method == "OPTIONS":
        return {"statusCode": 204, "headers": build_cors_headers(settings, request_origin=origin), "body": ""}

    try:
        resp = _route(method, path, event, settings, db)
        return _attach_origin_cors(resp, settings, origin)
    except Exception as exc:
        logger.exception("Unhandled error in dispatch_request: %s", exc)
        return error_response(500, "Internal server error. Inspect backend logs.", "INTERNAL_ERROR", settings=settings, request_origin=origin)


def _route(method: str, path: str, event: Dict[str, Any], settings, db) -> Dict[str, Any]:
    # Health, Auth, Notifications, Audit, Demo Scenario
    if method == "GET" and path in {"/", "/health"}:
        return handle_health(settings, db)
    if method == "POST" and path == "/auth/demo-login":
        return handle_demo_login(event, settings, db)
    if method == "GET" and path == "/auth/me":
        return handle_me(event, settings)
    if method == "POST" and path == "/auth/cedar-evaluate":
        return handle_cedar_test(event, settings)
    if method == "GET" and path == "/notifications":
        return handle_notifications(event, settings, db)
    if method == "POST" and path == "/notifications/send":
        return lambda_send_notification(event, None)
    if method == "GET" and path == "/audit-logs":
        return handle_audit_logs(event, settings, db)
    if method == "POST" and path == "/demo/winter-fog-scenario":
        return handle_demo_seed_scenario(event, settings, db)

    # Emergencies (Website 1)
    if method == "POST" and path == "/emergencies":
        return handle_create_emergency(event, settings, db)
    if method == "GET" and path == "/emergencies":
        return handle_list_emergencies(event, settings, db)

    if (m := re.fullmatch(r"/emergencies/([^/]+)", path)) and method == "GET":
        return handle_get_emergency(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)", path)) and method == "DELETE":
        return handle_delete_emergency(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)/refer", path)) and method == "POST":
        return handle_refer_emergency(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)/referrals", path)) and method == "GET":
        return handle_get_emergency_referrals(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)/ranking", path)) and method == "GET":
        return handle_get_ranking(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)/select-hospital", path)) and method == "POST":
        return handle_select_hospital(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)/close-referrals", path)) and method == "POST":
        return handle_close_referrals(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)/assign-ambulance", path)) and method == "POST":
        return handle_assign_ambulance(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)/status", path)) and method in {"PATCH", "PUT", "POST"}:
        return handle_update_emergency_status(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)/cancel", path)) and method == "POST":
        return handle_cancel_emergency(event, m.group(1), settings, db)
    if method == "GET" and path == "/ambulances":
        return handle_list_ambulances(event, settings, db)
    if method == "GET" and path == "/patients":
        return handle_list_patients(event, settings, db)
    if method == "POST" and path == "/patients":
        return handle_create_patient(event, settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)/tracking", path)) and method == "GET":
        return handle_get_emergency_tracking(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)/handover", path)) and method == "POST":
        return handle_submit_handover_for_emergency(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/emergencies/([^/]+)/handover", path)) and method == "GET":
        return handle_get_handover(event, m.group(1), settings, db)

    # Hospitals & Hospital Portal Scoped Endpoints (Website 2)
    if method == "GET" and path == "/hospitals":
        return handle_discover_hospitals(event, settings, db)
    if method == "GET" and path == "/hospital/referrals":
        return handle_hospital_portal_inbox(event, settings, db)
    if method == "GET" and path == "/hospital/handovers":
        return handle_hospital_handovers(event, settings, db)
    if method == "GET" and path == "/hospital/analytics":
        return handle_hospital_analytics(event, settings, db)

    if (m := re.fullmatch(r"/hospitals/([^/]+)", path)) and method == "GET":
        return handle_get_hospital(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/hospitals/([^/]+)/availability", path)) and method in {"PATCH", "PUT"}:
        return handle_update_hospital_availability(event, m.group(1), settings, db)

    # Referrals
    if method == "POST" and path == "/referrals":
        return handle_create_referrals(event, settings, db)
    if method == "GET" and path == "/referrals":
        return handle_list_referrals(event, settings, db)
    if (m := re.fullmatch(r"/referrals/([^/]+)/respond", path)) and method == "POST":
        return handle_respond_referral(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/referrals/([^/]+)/accept", path)) and method == "POST":
        return lambda_accept_emergency({**event, "pathParameters": {"referral_id": m.group(1)}}, None)
    if (m := re.fullmatch(r"/referrals/([^/]+)/reject", path)) and method == "POST":
        return lambda_reject_emergency({**event, "pathParameters": {"referral_id": m.group(1)}}, None)
    if (m := re.fullmatch(r"/referrals/([^/]+)/timeout", path)) and method == "POST":
        return handle_trigger_timeout(event, m.group(1), settings, db)

    # Handovers
    if method == "POST" and path == "/handovers":
        return handle_submit_handover(event, settings, db)
    if (m := re.fullmatch(r"/handovers/emergency/([^/]+)", path)) and method == "GET":
        return handle_get_handover(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/handovers/([^/]+)/confirm", path)) and method == "POST":
        return handle_confirm_handover(event, m.group(1), settings, db)
    if (m := re.fullmatch(r"/handovers/([^/]+)/receive", path)) and method == "POST":
        return handle_mark_patient_received(event, m.group(1), settings, db)

    # Family Tracking
    if method == "POST" and path == "/tracking":
        return handle_create_tracking(event, settings, db)
    if (m := re.fullmatch(r"/tracking/([^/]+)", path)) and method == "GET":
        return handle_get_tracking(m.group(1), settings, db)

    # Analytics, Weather, AI Extract
    if method == "GET" and path == "/dispatcher/analytics":
        return handle_dispatcher_analytics(event, settings, db)
    if method == "GET" and path == "/analytics":
        return handle_get_analytics(event, settings, db)
    if method == "GET" and path == "/weather":
        return handle_get_weather(event, settings)
    if method == "POST" and path == "/ai/extract":
        return handle_ai_extract(event, settings)

    return error_response(404, f"Route not found: {method} {path}", "ROUTE_NOT_FOUND", settings=settings)


def process_timeout_event(event: Dict[str, Any]) -> Dict[str, Any]:
    settings = load_settings()
    db = get_repository(settings)
    referral_id = str(event.get("referral_id") or "").strip()
    if not referral_id:
        return {"status": "INVALID_EVENT", "mutated": False}
    svc = ReferralService(db, settings)
    return svc.process_referral_timeout(referral_id=referral_id, emergency_id=event.get("emergency_id"))
