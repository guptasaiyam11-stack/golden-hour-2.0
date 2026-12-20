"""Validation schemas and domain constants for Golden Hour 2.0."""

from typing import Any, Dict, List, Tuple

VALID_ROLES = {"ADMIN", "DISPATCHER", "PARAMEDIC", "PATIENT", "HOSPITAL", "FAMILY", "FAMILY_TRACKING"}

VALID_PRIORITIES = {"CRITICAL", "HIGH", "MODERATE", "LOW"}

VALID_CATEGORIES = {
    "TRAUMA_ACCIDENT",
    "CARDIAC",
    "NEUROLOGICAL",
    "HYPOTHERMIA_COLD",
    "RESPIRATORY",
    "PEDIATRIC",
    "GENERAL_EMERGENCY",
}

VALID_FACILITIES = {
    "EMERGENCY",
    "ICU",
    "TRAUMA_CARE",
    "CARDIOLOGY",
    "NEUROLOGY",
    "PEDIATRIC_EMERGENCY",
    "COLD_TRAUMA_WARMING",
    "VENTILATOR",
    "BLOOD_BANK",
}

VALID_EMERGENCY_STATUSES = {
    "REGISTERED", "REFERRALS_SENT", "ESCALATING", "HOSPITAL_ACCEPTED", "HOSPITAL_SELECTED",
    "AMBULANCE_DISPATCHED", "EN_ROUTE", "ARRIVED", "HANDOVER_SENT", "HANDOVER_RECEIVED",
    "MANUAL_ESCALATION_REQUIRED", "CANCELLED", "CLOSED",
}

ALLOWED_STATUS_TRANSITIONS = {
    "REGISTERED": {"REFERRALS_SENT", "ESCALATING", "HOSPITAL_ACCEPTED", "HOSPITAL_SELECTED", "AMBULANCE_DISPATCHED", "CANCELLED", "CLOSED"},
    "REFERRALS_SENT": {"ESCALATING", "HOSPITAL_ACCEPTED", "HOSPITAL_SELECTED", "MANUAL_ESCALATION_REQUIRED", "CANCELLED", "CLOSED"},
    "ESCALATING": {"HOSPITAL_ACCEPTED", "HOSPITAL_SELECTED", "MANUAL_ESCALATION_REQUIRED", "CANCELLED", "CLOSED"},
    "HOSPITAL_ACCEPTED": {"HOSPITAL_SELECTED", "AMBULANCE_DISPATCHED", "CANCELLED", "CLOSED"},
    "HOSPITAL_SELECTED": {"AMBULANCE_DISPATCHED", "EN_ROUTE", "HANDOVER_SENT", "CANCELLED", "CLOSED"},
    "AMBULANCE_DISPATCHED": {"EN_ROUTE", "ARRIVED", "HANDOVER_SENT", "HANDOVER_RECEIVED", "CLOSED"},
    "EN_ROUTE": {"ARRIVED", "HANDOVER_SENT", "HANDOVER_RECEIVED", "CLOSED"},
    "ARRIVED": {"HANDOVER_SENT", "HANDOVER_RECEIVED", "CLOSED"},
    "HANDOVER_SENT": {"ARRIVED", "HANDOVER_RECEIVED", "CLOSED"},
    "HANDOVER_RECEIVED": {"CLOSED"},
    "MANUAL_ESCALATION_REQUIRED": {"REFERRALS_SENT", "HOSPITAL_SELECTED", "CANCELLED", "CLOSED"},
    "CANCELLED": set(),
    "CLOSED": set(),
}

VALID_REFERRAL_STATUSES = {
    "PENDING",
    "ACCEPTED",
    "REJECTED",
    "CLARIFICATION_REQUESTED",
    "TIMED_OUT",
    "WITHDRAWN",
    "SELECTED",
}

# Transparent demonstration mapping from category to recommended mandatory facilities.
# Explicitly non-clinical: dispatchers/paramedics can override required_facilities.
CATEGORY_DEFAULT_FACILITIES = {
    "TRAUMA_ACCIDENT": ["EMERGENCY", "TRAUMA_CARE"],
    "CARDIAC": ["EMERGENCY", "CARDIOLOGY", "ICU"],
    "NEUROLOGICAL": ["EMERGENCY", "NEUROLOGY", "ICU"],
    "HYPOTHERMIA_COLD": ["EMERGENCY", "ICU"],
    "RESPIRATORY": ["EMERGENCY", "ICU"],
    "PEDIATRIC": ["EMERGENCY", "PEDIATRIC_EMERGENCY"],
    "GENERAL_EMERGENCY": ["EMERGENCY"],
}


class ValidationError(ValueError):
    """Raised when incoming request data fails validation."""


def validate_coordinates(lat: Any, lon: Any) -> Tuple[float, float]:
    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError) as exc:
        raise ValidationError("latitude and longitude must be valid numbers.") from exc
    if not (-90.0 <= lat_f <= 90.0) or not (-180.0 <= lon_f <= 180.0):
        raise ValidationError("latitude must be in [-90, 90] and longitude in [-180, 180].")
    return round(lat_f, 6), round(lon_f, 6)


def validate_emergency_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")

    patient_name = str(payload.get("patient_name") or "").strip()
    anonymous_id = str(payload.get("patient_id") or "").strip()
    if not patient_name and not anonymous_id:
        raise ValidationError("Either patient_name or an anonymous patient_id is required.")

    description = str(payload.get("description") or "").strip()
    if len(description) < 5:
        raise ValidationError("Emergency description must be at least 5 characters.")

    age_raw = payload.get("age")
    age = None
    if age_raw is not None and str(age_raw).strip() != "":
        try:
            age = int(age_raw)
        except (TypeError, ValueError) as exc:
            raise ValidationError("age must be an integer.") from exc
        if age < 0 or age > 125:
            raise ValidationError("age must be between 0 and 125.")

    category = str(payload.get("category") or "GENERAL_EMERGENCY").strip().upper()
    if category not in VALID_CATEGORIES:
        raise ValidationError(f"Invalid category. Allowed: {sorted(VALID_CATEGORIES)}")

    priority = str(payload.get("priority") or "").strip().upper()
    if not priority:
        # Transparent rule-based demo default (NOT clinical triage)
        priority = "HIGH" if category in {"TRAUMA_ACCIDENT", "CARDIAC", "NEUROLOGICAL"} else "MODERATE"
        priority_source = "TRANSPARENT_DEMO_RULE"
    else:
        if priority not in VALID_PRIORITIES:
            raise ValidationError(f"Invalid priority. Allowed: {sorted(VALID_PRIORITIES)}")
        priority_source = "DISPATCHER_OR_PARAMEDIC_ENTERED"

    lat, lon = validate_coordinates(payload.get("latitude"), payload.get("longitude"))

    raw_req_facs = payload.get("required_facilities")
    if raw_req_facs is None:
        required_facilities = list(CATEGORY_DEFAULT_FACILITIES.get(category, ["EMERGENCY"]))
    else:
        if not isinstance(raw_req_facs, list):
            raise ValidationError("required_facilities must be a list of facility codes.")
        required_facilities = []
        for fac in raw_req_facs:
            code = str(fac).strip().upper()
            if code not in VALID_FACILITIES:
                raise ValidationError(f"Invalid facility '{code}'. Allowed: {sorted(VALID_FACILITIES)}")
            if code not in required_facilities:
                required_facilities.append(code)
        if not required_facilities:
            required_facilities = ["EMERGENCY"]

    ambulance_location = str(payload.get("ambulance_location") or f"{lat}, {lon}").strip()
    ambulance_unit = str(payload.get("ambulance_unit") or "AMB-WINTER-01").strip()
    allergies = str(payload.get("allergies") or "None reported").strip()
    medical_history = str(payload.get("medical_history") or "None reported").strip()
    first_aid_given = str(payload.get("first_aid_given") or "Standard stabilization & warming blanket").strip()

    return {
        "patient_name": patient_name or f"Anonymous ({anonymous_id})",
        "patient_id": anonymous_id,
        "age": age,
        "description": description,
        "category": category,
        "priority": priority,
        "priority_source": priority_source,
        "required_facilities": required_facilities,
        "latitude": lat,
        "longitude": lon,
        "ambulance_location": ambulance_location,
        "ambulance_unit": ambulance_unit,
        "allergies": allergies,
        "medical_history": medical_history,
        "first_aid_given": first_aid_given,
        "is_simulated": True,
    }


def validate_referral_response_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")

    action = str(payload.get("action") or payload.get("referral_status") or "").strip().upper()
    action_map = {
        "ACCEPT": "ACCEPTED",
        "ACCEPTED": "ACCEPTED",
        "REJECT": "REJECTED",
        "REJECTED": "REJECTED",
        "PENDING": "PENDING",
        "CLARIFY": "CLARIFICATION_REQUESTED",
        "CLARIFICATION": "CLARIFICATION_REQUESTED",
        "CLARIFICATION_REQUESTED": "CLARIFICATION_REQUESTED",
    }
    if action not in action_map:
        raise ValidationError("action must be ACCEPT, REJECT, PENDING, or CLARIFICATION_REQUESTED.")

    status = action_map[action]
    rejection_reason = str(payload.get("rejection_reason") or "").strip()
    clarification_note = str(payload.get("clarification_note") or payload.get("notes") or "").strip()

    if status == "REJECTED" and len(rejection_reason) < 3:
        raise ValidationError("A rejection_reason (at least 3 characters) is required when rejecting a referral.")
    if status == "CLARIFICATION_REQUESTED" and len(clarification_note) < 3:
        raise ValidationError("A clarification_note is required when requesting clarification.")

    return {
        "status": status,
        "rejection_reason": rejection_reason,
        "clarification_note": clarification_note,
        "preparation_notes": str(payload.get("preparation_notes") or "").strip(),
    }


def validate_hospital_capacity_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")
    updates: Dict[str, Any] = {}
    for int_field in ("emergency_beds", "icu_beds"):
        if int_field in payload:
            try:
                val = int(payload[int_field])
            except (TypeError, ValueError) as exc:
                raise ValidationError(f"{int_field} must be a non-negative integer.") from exc
            if val < 0 or val > 500:
                raise ValidationError(f"{int_field} must be between 0 and 500.")
            updates[int_field] = val

    if "specialist_availability" in payload:
        if not isinstance(payload["specialist_availability"], dict):
            raise ValidationError("specialist_availability must be an object mapping specialty to boolean.")
        updates["specialist_availability"] = {
            str(k).upper(): bool(v) for k, v in payload["specialist_availability"].items()
        }

    if "status" in payload:
        st = str(payload["status"]).strip().upper()
        if st not in {"AVAILABLE", "LIMITED", "FULL", "DIVERTING"}:
            raise ValidationError("status must be AVAILABLE, LIMITED, FULL, or DIVERTING.")
        updates["status"] = st

    if "preparation_status" in payload:
        prep = str(payload["preparation_status"]).strip().upper()
        if prep not in {"STANDBY", "PREPARING_BAY", "TEAM_READY", "RECEIVING_PATIENT"}:
            raise ValidationError("Invalid preparation_status.")
        updates["preparation_status"] = prep

    if "facilities" in payload:
        if not isinstance(payload["facilities"], list):
            raise ValidationError("facilities must be a list of facility codes.")
        cleaned = []
        for f in payload["facilities"]:
            code = str(f).strip().upper()
            if code not in VALID_FACILITIES:
                raise ValidationError(f"Invalid facility '{code}'. Allowed: {sorted(VALID_FACILITIES)}")
            if code not in cleaned:
                cleaned.append(code)
        updates["facilities"] = cleaned or ["EMERGENCY"]

    if not updates:
        raise ValidationError("Provide at least one capacity or status field to update.")
    return updates


def validate_status_transition(current_status: str, new_status: str) -> str:
    target = str(new_status or "").strip().upper()
    if target not in VALID_EMERGENCY_STATUSES:
        raise ValidationError(f"Invalid status '{new_status}'. Allowed: {sorted(VALID_EMERGENCY_STATUSES)}")
    if target == current_status:
        return target
    allowed = ALLOWED_STATUS_TRANSITIONS.get(current_status, set())
    if target not in allowed:
        raise ValidationError(f"Invalid status transition from '{current_status}' to '{target}'. Allowed: {sorted(allowed)}")
    return target


def validate_patient_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")
    name = str(payload.get("name") or payload.get("patient_name") or "").strip()
    if len(name) < 2:
        raise ValidationError("Patient name must be at least 2 characters.")
    age = None
    if payload.get("age") is not None and str(payload.get("age")).strip() != "":
        try:
            age = int(payload["age"])
        except (TypeError, ValueError) as exc:
            raise ValidationError("age must be an integer.") from exc
        if age < 0 or age > 125:
            raise ValidationError("age must be between 0 and 125.")
    return {
        "name": name,
        "age": age,
        "blood_group": str(payload.get("blood_group") or "Unknown").strip(),
        "allergies": str(payload.get("allergies") or "None reported").strip(),
        "medical_history": str(payload.get("medical_history") or "None reported").strip(),
        "emergency_contact": str(payload.get("emergency_contact") or "Demo Contact (+91-000-555-0199)").strip(),
        "is_simulated": True,
    }
