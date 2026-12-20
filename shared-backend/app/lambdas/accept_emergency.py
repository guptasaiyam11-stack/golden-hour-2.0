"""AWS Lambda Handler 3: AcceptEmergency."""
import json
from typing import Any, Dict
from app.routes.referrals_ctrl import handle_respond_referral
from app.lambdas._adapter import extract_path_param, get_runtime_deps, log_lambda_invocation, normalize_api_event
from app.utils.http_utils import error_response, parse_json_body

def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings, db = get_runtime_deps()
    rid = extract_path_param(event, "referral_id", "id")
    if not rid:
        return error_response(400, "referral_id is required.", "VALIDATION_ERROR", settings=settings)
    norm = normalize_api_event(event, "POST", f"/referrals/{rid}/accept")
    try:
        body = parse_json_body(norm)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)
    body["action"] = "ACCEPT"
    norm["body"] = json.dumps(body)
    resp = handle_respond_referral(norm, rid, settings, db)
    log_lambda_invocation("AcceptEmergency", resp.get("statusCode", 500), context)
    return resp
