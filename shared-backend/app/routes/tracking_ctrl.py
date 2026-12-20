"""Secure time-limited family tracking handlers."""

from typing import Any, Dict

from app.config import Settings
from app.database_base import BaseRepository
from app.auth.rbac import AuthError, authenticate_request, require_roles
from app.services.tracking_service import TrackingService
from app.utils.http_utils import error_response, json_response, parse_json_body


def handle_create_tracking(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC"})
        body = parse_json_body(event)
        emergency_id = str(body.get("emergency_id") or "").strip()
        if not emergency_id:
            return error_response(400, "emergency_id is required.", "VALIDATION_ERROR", settings=settings)
        svc = TrackingService(db, settings)
        link = svc.create_tracking_link(
            emergency_id=emergency_id,
            actor=actor,
            ttl_minutes=body.get("ttl_minutes"),
            share_ambulance_location=bool(body.get("share_ambulance_location", True)),
        )
        return json_response(201, link, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except KeyError as exc:
        return error_response(404, str(exc), "NOT_FOUND", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_get_tracking(token: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        svc = TrackingService(db, settings)
        data = svc.get_tracking_status(token)
        return json_response(200, data, settings)
    except PermissionError as exc:
        return error_response(403, str(exc), "TRACKING_TOKEN_INVALID_OR_EXPIRED", settings=settings)
    except KeyError as exc:
        return error_response(404, str(exc), "NOT_FOUND", settings=settings)


def handle_get_emergency_tracking(
    event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository
) -> Dict[str, Any]:
    """GET /api/emergencies/{id}/tracking - Returns ambulance & destination tracking summary."""
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "HOSPITAL"})
        emergency = db.get_emergency(emergency_id)
        if not emergency:
            return error_response(404, f"Emergency '{emergency_id}' not found.", "NOT_FOUND", settings=settings)
        referrals = db.list_referrals_by_emergency(emergency_id)
        if actor["role"] == "HOSPITAL":
            if not any(r["hospital_id"] == actor["hospital_id"] for r in referrals):
                return error_response(403, "Hospital may only track emergencies referred to it.", "FORBIDDEN", settings=settings)
        selected_hospital = db.get_hospital(emergency["selected_hospital_id"]) if emergency.get("selected_hospital_id") else None
        selected_ref = next((r for r in referrals if r["hospital_id"] == emergency.get("selected_hospital_id")), None)
        handover = db.get_handover_by_emergency(emergency_id)
        return json_response(
            200,
            {
                "emergency_id": emergency_id,
                "status": emergency.get("status"),
                "priority": emergency.get("priority"),
                "ambulance": {
                    "ambulance_unit": emergency.get("ambulance_unit"),
                    "ambulance_location": emergency.get("ambulance_location"),
                    "latitude": emergency.get("latitude"),
                    "longitude": emergency.get("longitude"),
                },
                "selected_hospital": selected_hospital,
                "estimated_arrival_minutes": selected_ref.get("eta_minutes") if selected_ref else None,
                "handover_status": handover.get("handover_status") if handover else "NOT_SENT",
                "updated_at": emergency.get("updated_at"),
            },
            settings,
        )
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
