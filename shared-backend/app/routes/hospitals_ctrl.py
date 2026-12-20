"""Hospital discovery, profile retrieval, and capacity update handlers."""

from typing import Any, Dict, List

from app.config import Settings
from app.database_base import BaseRepository
from app.models.domain import ValidationError, validate_coordinates, validate_hospital_capacity_payload
from app.auth.rbac import AuthError, authenticate_request, enforce_hospital_scope, require_roles
from app.services.geo_service import estimate_travel_eta, haversine_km
from app.utils.audit_logger import record_audit_event
from app.utils.http_utils import error_response, json_response, parse_json_body, utc_now_iso


def handle_discover_hospitals(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        qs = event.get("queryStringParameters") or {}
        lat_raw = qs.get("lat") or qs.get("latitude")
        lon_raw = qs.get("lon") or qs.get("longitude")
        fac_param = qs.get("facilities") or qs.get("facility") or ""
        status_filter = (qs.get("status") or "").strip().upper()
        emergency_id = qs.get("emergency_id")

        req_facs: List[str] = [f.strip().upper() for f in fac_param.split(",") if f.strip()]
        has_coords = lat_raw is not None and lon_raw is not None
        lat, lon = validate_coordinates(lat_raw, lon_raw) if has_coords else (30.3420, 78.0620)

        hospitals = db.list_hospitals()
        ref_map: Dict[str, Dict[str, Any]] = {}
        if emergency_id:
            for r in db.list_referrals_by_emergency(emergency_id):
                ref_map[r["hospital_id"]] = r

        results = []
        for h in hospitals:
            h_facs = {f.upper() for f in h.get("facilities", [])}
            if req_facs and not all(f in h_facs for f in req_facs):
                continue
            if status_filter and h.get("status", "").upper() != status_filter:
                continue

            dist = haversine_km(lat, lon, float(h["latitude"]), float(h["longitude"]))
            eta = estimate_travel_eta(dist)
            ref = ref_map.get(h["hospital_id"])
            results.append(
                {
                    **h,
                    "distance_km": dist,
                    "estimated_road_km": eta["estimated_road_km"],
                    "eta_minutes": eta["eta_minutes"],
                    "referral_status": ref["referral_status"] if ref else None,
                    "referral_id": ref["referral_id"] if ref else None,
                }
            )

        results.sort(key=lambda item: (item["distance_km"], -int(item.get("emergency_beds", 0))))
        return json_response(
            200,
            {
                "hospitals": results,
                "count": len(results),
                "reference_coordinates": {"latitude": lat, "longitude": lon, "provided": has_coords},
                "simulated_data_notice": "All hospital records and capacity figures are simulated demonstration data.",
            },
            settings,
        )
    except ValidationError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_get_hospital(event: Dict[str, Any], hospital_id: str, settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "HOSPITAL"})
        hospital = db.get_hospital(hospital_id)
        if not hospital:
            return error_response(404, f"Hospital '{hospital_id}' not found.", "NOT_FOUND", settings=settings)

        referrals = []
        handovers = []
        if actor["role"] in {"ADMIN", "DISPATCHER"} or (
            actor["role"] == "HOSPITAL" and actor.get("hospital_id") == hospital_id
        ):
            referrals = db.list_referrals_by_hospital(hospital_id)
            handovers = db.list_handovers_by_hospital(hospital_id)

        return json_response(200, {"hospital": hospital, "referrals": referrals, "handovers": handovers}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_update_hospital_availability(
    event: Dict[str, Any], hospital_id: str, settings: Settings, db: BaseRepository
) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "HOSPITAL"})
        enforce_hospital_scope(actor, hospital_id)

        body = parse_json_body(event)
        updates = validate_hospital_capacity_payload(body)
        if "status" in updates:
            updates["reported_availability"] = updates["status"]
        updates["last_updated"] = utc_now_iso()

        updated = db.update_hospital(hospital_id, updates)
        if not updated:
            return error_response(404, f"Hospital '{hospital_id}' not found.", "NOT_FOUND", settings=settings)

        record_audit_event(
            db,
            action="HOSPITAL_CAPACITY_UPDATED",
            entity_type="HOSPITAL",
            entity_id=hospital_id,
            actor=actor,
            details=updates,
        )
        return json_response(200, {"hospital": updated}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except (ValidationError, ValueError) as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)


def handle_hospital_portal_inbox(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    """GET /api/hospital/referrals - Strictly returns referrals for the authenticated hospital."""
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"HOSPITAL", "ADMIN"})
        qs = event.get("queryStringParameters") or {}
        if actor["role"] == "HOSPITAL":
            req_hid = qs.get("hospital_id")
            if req_hid and req_hid != actor["hospital_id"]:
                return error_response(
                    403,
                    "Hospital users may only access referrals assigned to their own hospital.",
                    "FORBIDDEN",
                    settings=settings,
                )
            hospital_id = actor["hospital_id"]
            referrals = db.list_referrals_by_hospital(hospital_id)
        else:
            hospital_id = qs.get("hospital_id")
            referrals = db.list_referrals_by_hospital(hospital_id) if hospital_id else db.list_all_referrals()

        # Enrich each referral with latest ambulance location & emergency status
        enriched = []
        for r in referrals:
            emg = db.get_emergency(r["emergency_id"])
            enriched.append(
                {
                    **r,
                    "emergency_status": emg.get("status") if emg else None,
                    "selected_hospital_id": emg.get("selected_hospital_id") if emg else None,
                    "ambulance_latitude": emg.get("latitude") if emg else None,
                    "ambulance_longitude": emg.get("longitude") if emg else None,
                    "ambulance_location": emg.get("ambulance_location") if emg else None,
                    "ambulance_unit": emg.get("ambulance_unit") if emg else None,
                }
            )
        grouped = {
            "accepted": [r for r in enriched if r["referral_status"] in {"ACCEPTED", "SELECTED"}],
            "pending": [r for r in enriched if r["referral_status"] in {"PENDING", "CLARIFICATION_REQUESTED"}],
            "rejected": [r for r in enriched if r["referral_status"] == "REJECTED"],
            "timed_out": [r for r in enriched if r["referral_status"] == "TIMED_OUT"],
            "withdrawn": [r for r in enriched if r["referral_status"] == "WITHDRAWN"],
        }
        return json_response(
            200,
            {"hospital_id": hospital_id, "referrals": enriched, "grouped": grouped, "count": len(enriched)},
            settings,
        )
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_hospital_handovers(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    """GET /api/hospital/handovers - Returns handovers & incoming ambulance info for authenticated hospital."""
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"HOSPITAL", "ADMIN"})
        qs = event.get("queryStringParameters") or {}
        if actor["role"] == "HOSPITAL":
            req_hid = qs.get("hospital_id")
            if req_hid and req_hid != actor["hospital_id"]:
                return error_response(403, "Cannot access another hospital's handovers.", "FORBIDDEN", settings=settings)
            hid = actor["hospital_id"]
        else:
            hid = qs.get("hospital_id") or ""
        handovers = db.list_handovers_by_hospital(hid) if hid else []
        enriched = []
        for h in handovers:
            emg = db.get_emergency(h["emergency_id"])
            enriched.append(
                {
                    **h,
                    "emergency_status": emg.get("status") if emg else None,
                    "ambulance_latitude": emg.get("latitude") if emg else None,
                    "ambulance_longitude": emg.get("longitude") if emg else None,
                    "ambulance_location": emg.get("ambulance_location") if emg else None,
                    "ambulance_unit": emg.get("ambulance_unit") if emg else None,
                }
            )
        return json_response(200, {"hospital_id": hid, "handovers": enriched, "count": len(enriched)}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
