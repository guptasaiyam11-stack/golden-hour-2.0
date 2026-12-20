"""Optional AI/rule-based emergency description summarization & extraction handler."""

from typing import Any, Dict

from app.config import Settings
from app.services.ai_helper_service import summarize_and_extract
from app.auth.rbac import AuthError, authenticate_request, require_roles
from app.utils.http_utils import error_response, json_response, parse_json_body


def handle_ai_extract(event: Dict[str, Any], settings: Settings) -> Dict[str, Any]:
    try:
        actor = authenticate_request(event, settings)
        require_roles(actor, {"ADMIN", "DISPATCHER", "PARAMEDIC"})
        body = parse_json_body(event)
        text = str(body.get("text") or body.get("description") or "")
        result = summarize_and_extract(text, settings)
        return json_response(200, result, settings)
    except AuthError as exc:
        return error_response(exc.status_code, str(exc), "AUTH_ERROR", settings=settings)
    except ValueError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)
