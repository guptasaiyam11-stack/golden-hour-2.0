"""Analytics endpoint handler."""

from typing import Any, Dict

from app.config import Settings
from app.database_base import BaseRepository
from app.services.analytics_service import compute_analytics
from app.auth.rbac import AuthError, authenticate_request, require_roles
from app.utils.http_utils import error_response, json_response


def handle_get_analytics(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "HOSPITAL"})
        qs = event.get("queryStringParameters") or {}
        hospital_id = actor["hospital_id"] if actor["role"] == "HOSPITAL" else qs.get("hospital_id")
        data = compute_analytics(db, hospital_id=hospital_id)
        return json_response(200, data, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_hospital_analytics(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    """GET /api/hospital/analytics - Strictly scoped to authenticated hospital."""
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"HOSPITAL", "ADMIN"})
        qs = event.get("queryStringParameters") or {}
        if actor["role"] == "HOSPITAL":
            req_hid = qs.get("hospital_id")
            if req_hid and req_hid != actor["hospital_id"]:
                return error_response(403, "Hospital may only view its own analytics.", "FORBIDDEN", settings=settings)
            hid = actor["hospital_id"]
        else:
            hid = qs.get("hospital_id")
        return json_response(200, compute_analytics(db, hospital_id=hid), settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_dispatcher_analytics(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    """GET /api/dispatcher/analytics - System-wide analytics for dispatchers/admins/paramedics."""
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC"})
        qs = event.get("queryStringParameters") or {}
        return json_response(200, compute_analytics(db, hospital_id=qs.get("hospital_id")), settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
