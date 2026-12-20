"""Authentication, demo login, runtime config, and demo reset handlers."""

from typing import Any, Dict

from app.auth.cedar_authorizer import evaluate_cedar_authorization, get_cedar_engine_info
from app.config import Settings, get_runtime_label
from app.database_base import BaseRepository
from app.local_sqlite_adapter import LocalSQLiteRepository
from app.auth.rbac import AuthError, authenticate_request, create_demo_token, require_roles
from app.services.referral_service import ReferralService
from app.services.scheduler_service import cancel_all_local_timers
from app.utils.http_utils import error_response, json_response, parse_json_body
from app.utils.seed_data import get_sample_hospitals, get_winter_fog_demo_emergency


def handle_health(settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    hospitals = db.list_hospitals()
    return json_response(
        200,
        {
            "status": "ok",
            "service": "Golden Hour 2.0 – Winter Rescue API",
            "runtime_mode": get_runtime_label(settings),
            "app_mode": settings.app_mode,
            "demo_mode": settings.demo_mode,
            "default_timeout_seconds": settings.default_referral_timeout_seconds,
            "storage_backend": getattr(db, "storage_backend", "SQLITE_FALLBACK"),
            "dynamodb_endpoint_url": settings.dynamodb_endpoint_url or None,
            "is_local_emulation": bool(settings.dynamodb_endpoint_url or settings.localstack_endpoint_url or settings.app_mode == "local"),
            "localstack_endpoint_url": settings.localstack_endpoint_url or None,
            "cedar_authorization": get_cedar_engine_info(),
            "zero_cloud_spend_mode": settings.app_mode == "local",
            "hospitals_loaded": len(hospitals),
            "ambulances_loaded": len(db.list_ambulances()),
            "patients_loaded": len(db.list_patients()),
            "cognito_configured": bool(settings.cognito_user_pool_id and settings.cognito_app_client_id),
            "disclaimer": "Hackathon prototype using simulated hospitals and demonstration data.",
        },
        settings,
    )


def handle_demo_login(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        body = parse_json_body(event)
        role = body.get("role", "DISPATCHER")
        hospital_id = body.get("hospital_id")
        display_name = body.get("display_name")
        if str(role).upper() == "HOSPITAL" and hospital_id:
            hosp = db.get_hospital(hospital_id)
            if not hosp:
                return error_response(404, f"Simulated hospital '{hospital_id}' not found.", "NOT_FOUND", settings=settings)
            display_name = display_name or f"{hosp['name']} Desk"
        result = create_demo_token(role=role, settings=settings, hospital_id=hospital_id, display_name=display_name)
        return json_response(200, result, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "BAD_REQUEST", settings=settings)


def handle_me(event: Dict[str, Any], settings: Settings) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        return json_response(200, {"user": actor, "runtime_mode": get_runtime_label(settings)}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_notifications(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        items = db.list_notifications(
            target_role=actor["role"],
            target_hospital_id=actor.get("hospital_id"),
            limit=50,
        )
        return json_response(200, {"notifications": items, "count": len(items)}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_audit_logs(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER"})
        qs = event.get("queryStringParameters") or {}
        entity_id = qs.get("entity_id")
        logs = db.list_audit_logs(entity_id=entity_id, limit=100)
        return json_response(200, {"audit_logs": logs, "count": len(logs)}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)


def handle_demo_seed_scenario(event: Dict[str, Any], settings: Settings, db: BaseRepository) -> Dict[str, Any]:
    if not settings.demo_mode:
        return error_response(403, "Demo scenario generator is only available in DEMO MODE.", "FORBIDDEN", settings=settings)
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC"})
        body = parse_json_body(event)
        reset_first = bool(body.get("reset", False))
        timeout_sec = int(body.get("timeout_seconds", 45))

        if reset_first and isinstance(db, LocalSQLiteRepository):
            cancel_all_local_timers()
            db.reset_all_data()
            for h in get_sample_hospitals():
                db.put_hospital(h)
        elif not db.list_hospitals():
            for h in get_sample_hospitals():
                db.put_hospital(h)

        from app.routes.emergencies import create_emergency_record

        scenario_payload = get_winter_fog_demo_emergency()
        emergency = create_emergency_record(scenario_payload, actor, db)
        ref_svc = ReferralService(db, settings)
        ref_result = ref_svc.create_parallel_referrals(
            emergency_id=emergency["emergency_id"],
            actor=actor,
            hospital_ids=["HOSP-A", "HOSP-B", "HOSP-C"],
            timeout_seconds=timeout_sec,
        )
        return json_response(
            201,
            {
                "message": "Winter Fog Road Accident demo scenario created with 3 parallel referrals (HOSP-A, HOSP-B, HOSP-C).",
                "emergency": db.get_emergency(emergency["emergency_id"]),
                "referrals": ref_result["created"],
                "next_steps": [
                    "1. Log in or simulate Hospital A (HOSP-A) -> REJECT referral with reason.",
                    "2. Leave Hospital B (HOSP-B) unanswered so timeout escalates/marks TIMED_OUT.",
                    "3. Log in or simulate Hospital C (HOSP-C) -> ACCEPT referral.",
                    "4. Return as Dispatcher -> Select Hospital C, submit Digital Handover, and open Family Tracking link.",
                ],
            },
            settings,
        )
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "BAD_REQUEST", settings=settings)


def handle_cedar_test(event: Dict[str, Any], settings: Settings) -> Dict[str, Any]:
    """POST /api/auth/cedar-evaluate — Live Cedar policy authorization demo endpoint."""
    try:
        actor = authenticate_request(event, settings)
        body = parse_json_body(event)
        action = str(body.get("action") or "ViewHospitalReferrals").strip()
        resource_type = str(body.get("resource_type") or "HospitalResource").strip()
        resource_id = str(body.get("resource_id") or actor.get("hospital_id") or "global").strip()
        resource_attrs = body.get("resource_attrs") or (
            {"hospital_id": resource_id} if resource_type == "HospitalResource" else {}
        )
        decision = evaluate_cedar_authorization(
            actor=actor,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            resource_attrs=resource_attrs,
            context=body.get("context") or {},
        )
        return json_response(200, {"actor": actor, "action": action, "resource": resource_id, **decision}, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)
