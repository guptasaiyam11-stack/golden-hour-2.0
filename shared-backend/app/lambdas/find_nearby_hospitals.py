"""AWS Lambda Handler 2: FindNearbyHospitals."""
from typing import Any, Dict
from app.routes.hospitals_ctrl import handle_discover_hospitals
from app.lambdas._adapter import get_runtime_deps, log_lambda_invocation, normalize_api_event

def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings, db = get_runtime_deps()
    if isinstance(event, dict) and "queryStringParameters" not in event and "rawPath" not in event:
        qs = {k: str(v) for k, v in event.items() if k in {"lat", "lon", "latitude", "longitude", "facilities", "facility", "status", "emergency_id"}}
        event = {"queryStringParameters": qs, "headers": event.get("headers") or {}}
    resp = handle_discover_hospitals(normalize_api_event(event, "GET", "/hospitals"), settings, db)
    log_lambda_invocation("FindNearbyHospitals", resp.get("statusCode", 500), context)
    return resp
