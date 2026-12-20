"""AWS Lambda Handler 1: CreateEmergency."""
from typing import Any, Dict
from app.routes.emergencies_ctrl import handle_create_emergency
from app.lambdas._adapter import get_runtime_deps, log_lambda_invocation, normalize_api_event

def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings, db = get_runtime_deps()
    resp = handle_create_emergency(normalize_api_event(event, "POST", "/emergencies"), settings, db)
    log_lambda_invocation("CreateEmergency", resp.get("statusCode", 500), context)
    return resp
