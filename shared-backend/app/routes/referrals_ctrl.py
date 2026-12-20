"""Parallel referral creation, listing, hospital response, timeout, and close handlers."""

from typing import Any, Dict

from app.config import Settings
from app.database_base import BaseRepository
from app.models.domain import ValidationError, validate_referral_response_payload
from app.auth.rbac import AuthError, authenticate_request, require_roles
from app.services.referral_service import ReferralService
from app.utils.http_utils import error_response, json_response, parse_json_body


def handle_create_referrals(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC"})
        body = parse_json_body(event)
        emergency_id = str(body.get("emergency_id") or "").strip()
        if not emergency_id:
            return error_response(400, "emergency_id is required.", "VALIDATION_ERROR", settings=settings)

        hospital_ids = body.get("hospital_ids")
        if hospital_ids is not None and not isinstance(hospital_ids, list):
            return error_response(400, "hospital_ids must be a list of hospital IDs.", "VALIDATION_ERROR", settings=settings)

        ref_svc = ReferralService(db, settings)
        result = ref_svc.create_parallel_referrals(
            emergency_id=emergency_id,
            actor=actor,
            hospital_ids=hospital_ids,
            timeout_seconds=body.get("timeout_seconds"),
            max_hospitals=int(body.get("max_hospitals", 3)),
        )
        return json_response(201, result, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except KeyError as exc:
        return error_response(404, str(exc), "NOT_FOUND", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_list_referrals(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "HOSPITAL"})
        qs = event.get("queryStringParameters") or {}
        emergency_id = qs.get("emergency_id")
        hospital_id = qs.get("hospital_id")

        if actor["role"] == "HOSPITAL":
            if hospital_id and hospital_id != actor["hospital_id"]:
                return error_response(
                    403,
                    "Hospital users may only view referrals assigned to their own hospital.",
                    "FORBIDDEN",
                    settings=settings,
                )
            referrals = db.list_referrals_by_hospital(actor["hospital_id"])
            if emergency_id:
                referrals = [r for r in referrals if r["emergency_id"] == emergency_id]
        else:
            if emergency_id:
                referrals = db.list_referrals_by_emergency(emergency_id)
            elif hospital_id:
                referrals = db.list_referrals_by_hospital(hospital_id)
            else:
                referrals = db.list_all_referrals()

        grouped = {
            "accepted": [r for r in referrals if r["referral_status"] in {"ACCEPTED", "SELECTED"}],
            "pending": [r for r in referrals if r["referral_status"] in {"PENDING", "CLARIFICATION_REQUESTED"}],
            "rejected": [r for r in referrals if r["referral_status"] == "REJECTED"],
            "timed_out": [r for r in referrals if r["referral_status"] == "TIMED_OUT"],
            "withdrawn": [r for r in referrals if r["referral_status"] == "WITHDRAWN"],
        }
        return json_response(200, {"referrals": referrals, "grouped": grouped, "count": len(referrals)}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_respond_referral(event: Dict[str, Any], referral_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "HOSPITAL"})
        body = parse_json_body(event)
        validated = validate_referral_response_payload(body)

        ref_svc = ReferralService(db, settings)
        result = ref_svc.respond_to_referral(
            referral_id=referral_id,
            actor=actor,
            status=validated["status"],
            rejection_reason=validated["rejection_reason"],
            clarification_note=validated["clarification_note"],
            preparation_notes=validated["preparation_notes"],
        )
        return json_response(200, result, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except PermissionError as exc:
        return error_response(403, str(exc), "FORBIDDEN", settings=settings)
    except KeyError as exc:
        return error_response(404, str(exc), "NOT_FOUND", settings=settings)
    except (ValidationError, ValueError) as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_trigger_timeout(event: Dict[str, Any], referral_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER"})
        ref_svc = ReferralService(db, settings)
        result = ref_svc.process_referral_timeout(referral_id=referral_id)
        return json_response(200, result, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_close_referrals(event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER"})
        body = parse_json_body(event)
        reason = str(body.get("reason") or "Closed by dispatcher").strip()
        ref_svc = ReferralService(db, settings)
        result = ref_svc.close_open_referrals(emergency_id=emergency_id, actor=actor, reason=reason)
        return json_response(200, result, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_refer_emergency(event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    """POST /api/emergencies/{id}/refer - Canonical parallel referral endpoint."""
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC"})
        body = parse_json_body(event)
        hospital_ids = body.get("hospital_ids")
        if hospital_ids is not None and not isinstance(hospital_ids, list):
            return error_response(400, "hospital_ids must be a list.", "VALIDATION_ERROR", settings=settings)
        ref_svc = ReferralService(db, settings)
        result = ref_svc.create_parallel_referrals(
            emergency_id=emergency_id,
            actor=actor,
            hospital_ids=hospital_ids,
            timeout_seconds=body.get("timeout_seconds"),
            max_hospitals=int(body.get("max_hospitals", 3)),
        )
        return json_response(201, result, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except KeyError as exc:
        return error_response(404, str(exc), "NOT_FOUND", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_get_emergency_referrals(event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    """GET /api/emergencies/{id}/referrals"""
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "HOSPITAL"})
        referrals = db.list_referrals_by_emergency(emergency_id)
        if actor["role"] == "HOSPITAL":
            referrals = [r for r in referrals if r["hospital_id"] == actor["hospital_id"]]
        grouped = {
            "accepted": [r for r in referrals if r["referral_status"] in {"ACCEPTED", "SELECTED"}],
            "pending": [r for r in referrals if r["referral_status"] in {"PENDING", "CLARIFICATION_REQUESTED"}],
            "rejected": [r for r in referrals if r["referral_status"] == "REJECTED"],
            "timed_out": [r for r in referrals if r["referral_status"] == "TIMED_OUT"],
            "withdrawn": [r for r in referrals if r["referral_status"] == "WITHDRAWN"],
        }
        return json_response(200, {"emergency_id": emergency_id, "referrals": referrals, "grouped": grouped, "count": len(referrals)}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
