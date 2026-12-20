"""AWS Lambda Handler 7: SendEmergencyNotification."""
from typing import Any, Dict
from app.lambdas._adapter import get_runtime_deps, log_lambda_invocation, normalize_api_event
from app.auth.rbac import AuthError, authenticate_request, require_roles
from app.services.notification_service import NotificationService
from app.utils.http_utils import error_response, json_response, parse_json_body

ALLOWED_SEVERITIES = {"INFO", "WARNING", "HIGH", "CRITICAL"}

def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings, db = get_runtime_deps()
    norm = normalize_api_event(event, "POST", "/notifications/send")
    try:
        actor = authenticate_request(norm, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC", "HOSPITAL"})
        body = parse_json_body(norm)
        title = str(body.get("title") or "").strip()
        message = str(body.get("message") or "").strip()
        if len(title) < 3 or len(message) < 3:
            return error_response(400, "title and message (min 3 chars each) are required.", "VALIDATION_ERROR", settings=settings)
        severity = str(body.get("severity") or "INFO").strip().upper()
        if severity not in ALLOWED_SEVERITIES:
            return error_response(400, f"Invalid severity. Allowed: {sorted(ALLOWED_SEVERITIES)}", "VALIDATION_ERROR", settings=settings)
        target_hospital_id = body.get("target_hospital_id")
        if actor["role"] == "HOSPITAL" and target_hospital_id and target_hospital_id != actor["hospital_id"]:
            return error_response(403, "Hospital users cannot notify another hospital's private feed.", "FORBIDDEN", settings=settings)
        record = NotificationService(db, settings).send(
            title=title, message=message, severity=severity,
            target_role=str(body.get("target_role") or "DISPATCHER").strip().upper(),
            target_hospital_id=target_hospital_id,
            emergency_id=body.get("emergency_id"),
            referral_id=body.get("referral_id"),
        )
        resp = json_response(201, {"notification": record}, settings)
        log_lambda_invocation("SendEmergencyNotification", 201, context)
        return resp
    except AuthError as exc:
        resp = error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
        log_lambda_invocation("SendEmergencyNotification", exc.status_code, context)
        return resp
    except ValueError as exc:
        resp = error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)
        log_lambda_invocation("SendEmergencyNotification", 400, context)
        return resp
