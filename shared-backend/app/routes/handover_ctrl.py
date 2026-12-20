"""Digital patient handover submission and hospital receipt confirmation handlers."""

from typing import Any, Dict

from app.config import Settings
from app.database_base import BaseRepository
from app.auth.rbac import AuthError, authenticate_request, require_roles
from app.services.handover_service import HandoverService
from app.services.notification_service import NotificationService
from app.utils.http_utils import error_response, json_response, parse_json_body


def handle_submit_handover(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC"})
        body = parse_json_body(event)
        emergency_id = str(body.get("emergency_id") or "").strip()
        if not emergency_id:
            return error_response(400, "emergency_id is required.", "VALIDATION_ERROR", settings=settings)
        svc = HandoverService(db, settings, NotificationService(db, settings))
        handover = svc.submit_handover(
            emergency_id=emergency_id,
            actor=actor,
            extra_notes=str(body.get("notes") or ""),
            eta_override=body.get("estimated_arrival_minutes"),
        )
        return json_response(201, {"handover": handover}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except KeyError as exc:
        return error_response(404, str(exc), "NOT_FOUND", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_confirm_handover(event: Dict[str, Any], handover_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "HOSPITAL"})
        body = parse_json_body(event)
        svc = HandoverService(db, settings, NotificationService(db, settings))
        handover = svc.confirm_receipt(
            handover_id=handover_id,
            actor=actor,
            preparation_notes=str(body.get("preparation_notes") or ""),
        )
        return json_response(200, {"handover": handover}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except PermissionError as exc:
        return error_response(403, str(exc), "FORBIDDEN", settings=settings)
    except KeyError as exc:
        return error_response(404, str(exc), "NOT_FOUND", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_get_handover(event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "HOSPITAL"})
        handover = db.get_handover_by_emergency(emergency_id)
        if not handover:
            return error_response(404, f"No handover found for emergency '{emergency_id}'.", "NOT_FOUND", settings=settings)
        if actor["role"] == "HOSPITAL" and handover["hospital_id"] != actor["hospital_id"]:
            return error_response(403, "Hospital may only view handovers sent to their own hospital.", "FORBIDDEN", settings=settings)
        return json_response(200, {"handover": handover}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_submit_handover_for_emergency(
    event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository
) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC"})
        body = parse_json_body(event)
        svc = HandoverService(db, settings, NotificationService(db, settings))
        handover = svc.submit_handover(
            emergency_id=emergency_id,
            actor=actor,
            extra_notes=str(body.get("notes") or ""),
            eta_override=body.get("estimated_arrival_minutes"),
        )
        return json_response(201, {"handover": handover}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except KeyError as exc:
        return error_response(404, str(exc), "NOT_FOUND", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_mark_patient_received(
    event: Dict[str, Any], handover_id: str, settings: Settings, db: BaseRepository
) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "HOSPITAL"})
        body = parse_json_body(event)
        svc = HandoverService(db, settings, NotificationService(db, settings))
        handover = svc.mark_patient_received(
            handover_id=handover_id,
            actor=actor,
            preparation_notes=str(body.get("preparation_notes") or ""),
        )
        return json_response(200, {"handover": handover}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except PermissionError as exc:
        return error_response(403, str(exc), "FORBIDDEN", settings=settings)
    except KeyError as exc:
        return error_response(404, str(exc), "NOT_FOUND", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)
