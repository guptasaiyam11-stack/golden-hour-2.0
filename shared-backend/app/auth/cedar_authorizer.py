"""Cedar Policy Authorization Module for Golden Hour 2.0.

Uses the open-source AWS Cedar policy file (`app/auth/policies/golden_hour.cedar`).
- If `cedarpy` is installed locally, evaluates policies natively with the Cedar Rust engine.
- Otherwise falls back cleanly to a deterministic Python evaluator implementing the
  exact same permit/forbid rules so zero-install local mode always enforces identical security.
"""

import json
from pathlib import Path
from typing import Any, Dict, Optional

POLICY_FILE = Path(__file__).parent / "policies" / "golden_hour.cedar"

try:
    import cedarpy  # type: ignore
    _HAS_CEDARPY = True
except ImportError:
    cedarpy = None
    _HAS_CEDARPY = False


def get_cedar_engine_info() -> Dict[str, Any]:
    return {
        "policy_file": "app/auth/policies/golden_hour.cedar",
        "policy_exists": POLICY_FILE.exists(),
        "engine": "cedarpy_native" if _HAS_CEDARPY else "cedar_compatible_python_evaluator",
        "license": "Apache-2.0 (Cedar Policy Language)",
    }


def evaluate_cedar_authorization(
    actor: Dict[str, Any],
    action: str,
    resource_type: str = "Emergency",
    resource_id: str = "global",
    resource_attrs: Optional[Dict[str, Any]] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Evaluate whether `actor` is allowed to perform `action` on `resource`."""
    role = str(actor.get("role") or "").upper()
    actor_hid = actor.get("hospital_id") or ""
    res_attrs = dict(resource_attrs or {})
    ctx = dict(context or {})

    if _HAS_CEDARPY and POLICY_FILE.exists():
        policies_text = POLICY_FILE.read_text(encoding="utf-8")
        principal_uid = f'GoldenHour::User::"{actor.get("user_id", "anon")}"'
        action_uid = f'GoldenHour::Action::"{action}"'
        resource_uid = f'GoldenHour::{resource_type}::"{resource_id}"'
        entities = [
            {
                "uid": {"type": "GoldenHour::User", "id": str(actor.get("user_id", "anon"))},
                "attrs": {"role": role, **({"hospital_id": actor_hid} if actor_hid else {})},
                "parents": [],
            },
            {
                "uid": {"type": f"GoldenHour::{resource_type}", "id": str(resource_id)},
                "attrs": res_attrs,
                "parents": [],
            },
        ]
        request = {
            "principal": principal_uid,
            "action": action_uid,
            "resource": resource_uid,
            "context": ctx,
        }
        result = cedarpy.is_authorized(request, policies_text, json.dumps(entities))
        return {
            "allowed": bool(result.allowed),
            "decision": "Allow" if result.allowed else "Deny",
            "engine": "cedarpy_native",
            "diagnostics": getattr(result, "diagnostics", None),
        }

    # Exact mirror of golden_hour.cedar permit + forbid rules (forbid always wins)
    if role == "HOSPITAL" and resource_type == "HospitalResource":
        target_hid = res_attrs.get("hospital_id") or ""
        if not actor_hid or actor_hid != target_hid:
            return {
                "allowed": False,
                "decision": "Deny",
                "engine": "cedar_compatible_python_evaluator",
                "reason": "Explicit Cedar FORBID: hospital user cannot access another hospital's resource.",
            }

    if role == "ADMIN":
        return {"allowed": True, "decision": "Allow", "engine": "cedar_compatible_python_evaluator", "reason": "Permit: ADMIN"}

    if action == "CreateEmergency" and role in {"PARAMEDIC", "DISPATCHER", "PATIENT"}:
        return {"allowed": True, "decision": "Allow", "engine": "cedar_compatible_python_evaluator", "reason": f"Permit: {role}"}

    if action in {"CreateReferrals", "SelectHospital", "ProcessTimeout", "ViewDispatcherAnalytics"} and role == "DISPATCHER":
        return {"allowed": True, "decision": "Allow", "engine": "cedar_compatible_python_evaluator", "reason": "Permit: DISPATCHER"}

    if action in {"CreateReferrals", "SubmitHandover", "ViewDispatcherAnalytics"} and role == "PARAMEDIC":
        return {"allowed": True, "decision": "Allow", "engine": "cedar_compatible_python_evaluator", "reason": "Permit: PARAMEDIC"}

    if (
        role == "HOSPITAL"
        and resource_type == "HospitalResource"
        and action in {
            "ViewHospitalReferrals",
            "RespondReferral",
            "UpdateHospitalAvailability",
            "ViewHospitalHandovers",
            "ConfirmHandover",
            "ViewHospitalAnalytics",
        }
        and actor_hid
        and actor_hid == res_attrs.get("hospital_id")
    ):
        return {"allowed": True, "decision": "Allow", "engine": "cedar_compatible_python_evaluator", "reason": f"Permit: HOSPITAL({actor_hid})"}

    if action == "ViewFamilyTracking" and ctx.get("token_valid") is True and ctx.get("token_expired") is False:
        return {"allowed": True, "decision": "Allow", "engine": "cedar_compatible_python_evaluator", "reason": "Permit: valid tracking token"}

    return {
        "allowed": False,
        "decision": "Deny",
        "engine": "cedar_compatible_python_evaluator",
        "reason": f"Default Deny: role '{role}' not permitted for '{action}'.",
    }
