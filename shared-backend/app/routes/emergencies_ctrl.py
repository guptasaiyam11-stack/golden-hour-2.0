"""Emergency CRUD, duplicate protection, patients, simulated ambulance assignment, status updates & cancel."""

import hashlib
import uuid
from typing import Any, Dict

from app.config import Settings
from app.database_base import BaseRepository
from app.models.domain import (
    ValidationError,
    validate_emergency_payload,
    validate_patient_payload,
    validate_status_transition,
)
from app.auth.rbac import AuthError, authenticate_request, require_roles
from app.services.geo_service import estimate_travel_eta, haversine_km
from app.services.notification_service import NotificationService
from app.services.referral_service import ReferralService
from app.utils.audit_logger import record_audit_event
from app.utils.http_utils import error_response, json_response, parse_json_body, utc_now_iso
from app.utils.seed_data import get_sample_ambulances, get_sample_patients


def _ensure_ambulances(db: BaseRepository) -> None:
    if not db.list_ambulances():
        for amb in get_sample_ambulances():
            db.put_ambulance(amb)


def _ensure_patients(db: BaseRepository) -> None:
    if not db.list_patients():
        for pt in get_sample_patients():
            db.put_patient(pt)


def _compute_dedup_key(actor: Dict[str, Any], body: Dict[str, Any], header_key: str) -> str:
    if header_key and len(header_key.strip()) >= 8:
        return f"hdr:{actor.get('user_id')}:{header_key.strip()[:120]}"
    raw = "|".join([
        str(actor.get("user_id", "")),
        str(body.get("patient_name") or body.get("patient_id") or "").strip().lower(),
        str(body.get("description") or "").strip().lower(),
        str(body.get("category") or "").strip().upper(),
        utc_now_iso()[:16],
    ])
    return "fp:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def create_emergency_record(payload: Dict[str, Any], actor: Dict[str, Any], db: BaseRepository) -> Dict[str, Any]:
    validated = validate_emergency_payload(payload)
    now = utc_now_iso()
    emergency_id = f"EMG-{uuid.uuid4().hex[:8].upper()}"
    if not validated["patient_id"]:
        validated["patient_id"] = f"ANON-{uuid.uuid4().hex[:6].upper()}"
    record = {
        "emergency_id": emergency_id,
        **validated,
        "status": "REGISTERED",
        "selected_hospital_id": None,
        "selected_hospital_name": None,
        "assigned_ambulance_id": None,
        "assigned_ambulance": None,
        "escalation_message": None,
        "created_by": actor.get("user_id", "unknown"),
        "created_by_role": actor.get("role", "PARAMEDIC"),
        "created_at": now,
        "updated_at": now,
    }
    db.put_emergency(record)
    record_audit_event(db, action="EMERGENCY_CREATED", entity_type="EMERGENCY", entity_id=emergency_id, actor=actor, details={"category": record["category"], "priority": record["priority"]})
    return record


def handle_create_emergency(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "PATIENT"})
        body = parse_json_body(event)
        headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
        idem_header = headers.get("x-idempotency-key", "") or str(body.get("idempotency_key") or "")
        validate_emergency_payload(body)

        dedup_key = _compute_dedup_key(actor, body, idem_header)
        existing = db.get_emergency_by_idempotency_key(dedup_key)
        if existing:
            return json_response(
                200,
                {
                    "emergency": existing,
                    "referrals": {"created": db.list_referrals_by_emergency(existing["emergency_id"]), "skipped": [], "emergency_id": existing["emergency_id"]},
                    "duplicate_prevented": True,
                    "message": "Duplicate emergency submission prevented; returning existing record.",
                },
                settings,
            )

        record = create_emergency_record(body, actor, db)
        db.save_idempotency_key(dedup_key, record["emergency_id"])
        notifier = NotificationService(db, settings)
        notifier.send(
            title=f"New {record['priority']} Emergency Registered ({record['emergency_id']})",
            message=f"{record['category']} at {record['ambulance_location']}.",
            severity="CRITICAL" if record["priority"] == "CRITICAL" else "HIGH",
            target_role="DISPATCHER",
            emergency_id=record["emergency_id"],
        )
        referrals_result = None
        if bool(body.get("auto_dispatch_referrals", False)):
            referrals_result = ReferralService(db, settings, notifier=notifier).create_parallel_referrals(
                emergency_id=record["emergency_id"],
                actor=actor,
                hospital_ids=body.get("hospital_ids"),
                timeout_seconds=body.get("timeout_seconds"),
                max_hospitals=int(body.get("max_hospitals", 3)),
            )
            record = db.get_emergency(record["emergency_id"]) or record
        return json_response(201, {"emergency": record, "referrals": referrals_result, "duplicate_prevented": False}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except (ValidationError, ValueError) as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_list_emergencies(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "PATIENT", "HOSPITAL"})
        qs = event.get("queryStringParameters") or {}
        items = db.list_emergencies(status=qs.get("status"))
        if actor["role"] == "HOSPITAL":
            allowed_ids = {r["emergency_id"] for r in db.list_referrals_by_hospital(actor["hospital_id"])}
            items = [e for e in items if e["emergency_id"] in allowed_ids]
        elif actor["role"] == "PATIENT":
            items = [e for e in items if e.get("created_by") == actor["user_id"]]
        enriched = []
        for emg in items:
            refs = db.list_referrals_by_emergency(emg["emergency_id"])
            if actor["role"] == "HOSPITAL":
                refs = [r for r in refs if r["hospital_id"] == actor["hospital_id"]]
            enriched.append({
                **emg,
                "referral_counts": {
                    "total": len(refs),
                    "accepted": sum(1 for r in refs if r["referral_status"] in {"ACCEPTED", "SELECTED"}),
                    "pending": sum(1 for r in refs if r["referral_status"] in {"PENDING", "CLARIFICATION_REQUESTED"}),
                    "rejected": sum(1 for r in refs if r["referral_status"] == "REJECTED"),
                    "timed_out": sum(1 for r in refs if r["referral_status"] == "TIMED_OUT"),
                },
            })
        return json_response(200, {"emergencies": enriched, "count": len(enriched)}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_get_emergency(event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "PATIENT", "HOSPITAL"})
        emergency = db.get_emergency(emergency_id)
        if not emergency:
            return error_response(404, f"Emergency '{emergency_id}' not found.", "NOT_FOUND", settings=settings)
        if actor["role"] == "PATIENT" and emergency.get("created_by") != actor["user_id"]:
            return error_response(403, "Patients may only view their own emergency requests.", "FORBIDDEN", settings=settings)
        referrals = db.list_referrals_by_emergency(emergency_id)
        if actor["role"] == "HOSPITAL":
            referrals = [r for r in referrals if r["hospital_id"] == actor["hospital_id"]]
            if not referrals:
                return error_response(403, "Hospital may only view emergencies referred to it.", "FORBIDDEN", settings=settings)
        ranking = [] if actor["role"] == "HOSPITAL" else ReferralService(db, settings).get_ranked_hospitals(emergency_id)
        handover = db.get_handover_by_emergency(emergency_id)
        if actor["role"] == "HOSPITAL" and handover and handover["hospital_id"] != actor["hospital_id"]:
            handover = None
        assigned_amb = db.get_ambulance(emergency["assigned_ambulance_id"]) if emergency.get("assigned_ambulance_id") else None
        return json_response(200, {"emergency": emergency, "referrals": referrals, "ranked_hospitals": ranking, "handover": handover, "assigned_ambulance": assigned_amb}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_delete_emergency(event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER"})
        if not db.get_emergency(emergency_id):
            return error_response(404, f"Emergency '{emergency_id}' not found.", "NOT_FOUND", settings=settings)
        deleted = db.delete_emergency(emergency_id)
        record_audit_event(db, action="EMERGENCY_DELETED", entity_type="EMERGENCY", entity_id=emergency_id, actor=actor)
        return json_response(200, {"deleted": deleted, "emergency_id": emergency_id}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_get_ranking(event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "PATIENT"})
        return json_response(200, {"emergency_id": emergency_id, "ranked_hospitals": ReferralService(db, settings).get_ranked_hospitals(emergency_id)}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except KeyError as exc:
        return error_response(404, str(exc), "NOT_FOUND", settings=settings)


def handle_select_hospital(event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER"})
        body = parse_json_body(event)
        hospital_id = str(body.get("hospital_id") or "").strip()
        if not hospital_id:
            return error_response(400, "hospital_id is required.", "VALIDATION_ERROR", settings=settings)
        return json_response(200, ReferralService(db, settings).select_hospital(emergency_id=emergency_id, hospital_id=hospital_id, actor=actor, manual_override=bool(body.get("manual_override", False)), override_reason=str(body.get("override_reason") or "")), settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except KeyError as exc:
        return error_response(404, str(exc), "NOT_FOUND", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_list_ambulances(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "HOSPITAL", "PATIENT"})
        _ensure_ambulances(db)
        ambulances = db.list_ambulances()
        return json_response(200, {"ambulances": ambulances, "count": len(ambulances), "is_simulated": True}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_assign_ambulance(event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "HOSPITAL"})
        _ensure_ambulances(db)
        emergency = db.get_emergency(emergency_id)
        if not emergency:
            return error_response(404, f"Emergency '{emergency_id}' not found.", "NOT_FOUND", settings=settings)
        if emergency.get("status") in {"CANCELLED", "CLOSED"}:
            return error_response(400, f"Cannot assign ambulance to {emergency['status']} emergency.", "INVALID_STATE", settings=settings)
        body = parse_json_body(event)
        requested_amb_id = str(body.get("ambulance_id") or "").strip()
        ambulances = db.list_ambulances()
        if requested_amb_id:
            ambulance = db.get_ambulance(requested_amb_id)
            if not ambulance:
                return error_response(404, f"Simulated ambulance '{requested_amb_id}' not found.", "NOT_FOUND", settings=settings)
        else:
            available = [a for a in ambulances if a.get("status") == "AVAILABLE"] or ambulances
            available.sort(key=lambda a: haversine_km(float(emergency["latitude"]), float(emergency["longitude"]), float(a["latitude"]), float(a["longitude"])))
            ambulance = available[0]
        dist_km = haversine_km(float(emergency["latitude"]), float(emergency["longitude"]), float(ambulance["latitude"]), float(ambulance["longitude"]))
        eta_info = estimate_travel_eta(dist_km, winter_fog_factor=1.25)
        now = utc_now_iso()
        updated_amb = db.update_ambulance(ambulance["ambulance_id"], {"status": "DISPATCHED", "assigned_emergency_id": emergency_id, "assigned_hospital_id": emergency.get("selected_hospital_id") or actor.get("hospital_id"), "eta_minutes": eta_info["eta_minutes"], "distance_km": dist_km, "last_updated": now})
        updated_emg = db.update_emergency(emergency_id, {"status": "AMBULANCE_DISPATCHED", "assigned_ambulance_id": ambulance["ambulance_id"], "assigned_ambulance": updated_amb, "ambulance_unit": ambulance["ambulance_id"], "estimated_arrival_minutes": eta_info["eta_minutes"], "updated_at": now})
        NotificationService(db, settings).send(title=f"Simulated Ambulance Assigned ({ambulance['ambulance_id']})", message=f"{ambulance['unit_name']} dispatched for {emergency_id}. ETA ~{eta_info['eta_minutes']} min (winter fog factor).", severity="HIGH", target_role="ALL", emergency_id=emergency_id)
        record_audit_event(db, action="AMBULANCE_ASSIGNED", entity_type="EMERGENCY", entity_id=emergency_id, actor=actor, details={"ambulance_id": ambulance["ambulance_id"], "eta_minutes": eta_info["eta_minutes"]})
        return json_response(200, {"emergency": updated_emg, "ambulance": updated_amb}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_update_emergency_status(event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "HOSPITAL"})
        emergency = db.get_emergency(emergency_id)
        if not emergency:
            return error_response(404, f"Emergency '{emergency_id}' not found.", "NOT_FOUND", settings=settings)
        body = parse_json_body(event)
        new_status = validate_status_transition(emergency["status"], body.get("status", ""))
        now = utc_now_iso()
        updates: Dict[str, Any] = {"status": new_status, "updated_at": now}
        if body.get("latitude") is not None and body.get("longitude") is not None:
            updates["latitude"] = float(body["latitude"])
            updates["longitude"] = float(body["longitude"])
        if body.get("ambulance_location"):
            updates["ambulance_location"] = str(body["ambulance_location"]).strip()
        updated = db.update_emergency(emergency_id, updates)
        amb_id = emergency.get("assigned_ambulance_id")
        if amb_id:
            amb_status = "AVAILABLE" if new_status in {"HANDOVER_RECEIVED", "CLOSED", "CANCELLED"} else new_status
            amb_updates: Dict[str, Any] = {"status": amb_status, "last_updated": now}
            if amb_status == "AVAILABLE":
                amb_updates["assigned_emergency_id"] = None
            db.update_ambulance(amb_id, amb_updates)
        NotificationService(db, settings).send(title=f"Emergency {emergency_id} Status: {new_status}", message=f"Transitioned from {emergency['status']} to {new_status}.", severity="INFO", target_role="ALL", emergency_id=emergency_id)
        record_audit_event(db, action="EMERGENCY_STATUS_UPDATED", entity_type="EMERGENCY", entity_id=emergency_id, actor=actor, details={"from": emergency["status"], "to": new_status})
        return json_response(200, {"emergency": updated}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except (ValidationError, ValueError) as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_cancel_emergency(event: Dict[str, Any], emergency_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "PATIENT"})
        emergency = db.get_emergency(emergency_id)
        if not emergency:
            return error_response(404, f"Emergency '{emergency_id}' not found.", "NOT_FOUND", settings=settings)
        if actor["role"] == "PATIENT" and emergency.get("created_by") != actor["user_id"]:
            return error_response(403, "Patients may only cancel their own emergency requests.", "FORBIDDEN", settings=settings)
        validate_status_transition(emergency["status"], "CANCELLED")
        body = parse_json_body(event)
        reason = str(body.get("reason") or "Cancelled by requester").strip()
        closed = ReferralService(db, settings).close_open_referrals(emergency_id, actor=actor, reason=f"Emergency cancelled: {reason}")
        now = utc_now_iso()
        updated = db.update_emergency(emergency_id, {"status": "CANCELLED", "cancellation_reason": reason, "updated_at": now})
        if emergency.get("assigned_ambulance_id"):
            db.update_ambulance(emergency["assigned_ambulance_id"], {"status": "AVAILABLE", "assigned_emergency_id": None, "last_updated": now})
        record_audit_event(db, action="EMERGENCY_CANCELLED", entity_type="EMERGENCY", entity_id=emergency_id, actor=actor, details={"reason": reason})
        return json_response(200, {"emergency": updated, "withdrawn_referrals": closed["closed_referral_ids"]}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except (ValidationError, ValueError) as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_list_patients(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC"})
        _ensure_patients(db)
        patients = db.list_patients()
        return json_response(200, {"patients": patients, "count": len(patients), "is_simulated": True}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_create_patient(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "PATIENT"})
        body = parse_json_body(event)
        validated = validate_patient_payload(body)
        patient_id = str(body.get("patient_id") or f"PT-{uuid.uuid4().hex[:8].upper()}").strip()
        rec = {"patient_id": patient_id, **validated, "created_at": utc_now_iso()}
        db.put_patient(rec)
        return json_response(201, {"patient": rec}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except (ValidationError, ValueError) as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)
