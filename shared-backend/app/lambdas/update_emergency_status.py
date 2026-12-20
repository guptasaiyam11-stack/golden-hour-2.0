"""AWS Lambda Handler 6: UpdateEmergencyStatus."""
from typing import Any, Dict
from app.routes.emergencies_ctrl import handle_update_emergency_status
from app.lambdas._adapter import extract_path_param, get_runtime_deps, log_lambda_invocation, normalize_api_event
from app.utils.http_utils import error_response

def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings, db = get_runtime_deps()
    eid = extract_path_param(event, "emergency_id", "id")
    if not eid:
        return error_response(400, "emergency_id is required.", "VALIDATION_ERROR", settings=settings)
    resp = handle_update_emergency_status(normalize_api_event(event, "PATCH", f"/emergencies/{eid}/status"), eid, settings, db)
    log_lambda_invocation("UpdateEmergencyStatus", resp.get("statusCode", 500), context)
    return resp
