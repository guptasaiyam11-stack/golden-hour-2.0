"""Server-side authentication & RBAC enforcement."""

import base64
import hashlib
import hmac
import json
from typing import Any, Dict, Iterable, Optional

from app.config import Settings
from app.models.domain import VALID_ROLES
from app.utils.http_utils import utc_now_ts


class AuthError(Exception):
    def __init__(self, message: str, status_code: int = 401):
        super().__init__(message)
        self.status_code = status_code


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_demo_token(
    role: str,
    settings: Settings,
    hospital_id: Optional[str] = None,
    display_name: Optional[str] = None,
    ttl_seconds: int = 43200,
) -> Dict[str, Any]:
    if not settings.demo_mode:
        raise AuthError("Demo login is disabled in deployed production AWS mode.", status_code=403)
    role_up = str(role or "").strip().upper()
    if role_up not in VALID_ROLES:
        raise AuthError(f"Invalid role '{role}'.", status_code=400)
    if role_up == "HOSPITAL" and not hospital_id:
        raise AuthError("hospital_id is required when signing in with HOSPITAL role.", status_code=400)

    payload = {
        "sub": f"demo-{role_up.lower()}-{hospital_id or 'ops'}",
        "role": role_up,
        "hospital_id": hospital_id if role_up == "HOSPITAL" else None,
        "name": display_name or (f"Hospital Staff ({hospital_id})" if role_up == "HOSPITAL" else f"Demo {role_up.title()}"),
        "demo": True,
        "exp": utc_now_ts() + ttl_seconds,
    }
    raw = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(settings.demo_secret_key.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).digest()
    token = f"demo.{raw}.{_b64url_encode(sig)}"
    return {"token": token, "user": payload, "mode": "LOCAL_DEMO", "runtime_label": "LOCAL DEMO MODE"}


def verify_demo_token(token: str, settings: Settings) -> Dict[str, Any]:
    if not settings.demo_mode:
        raise AuthError("Demo tokens are rejected when DEMO_MODE is disabled.", status_code=401)
    parts = token.split(".")
    if len(parts) != 3 or parts[0] != "demo":
        raise AuthError("Invalid demo token format.", status_code=401)
    _, raw, sig_b64 = parts
    expected_sig = hmac.new(settings.demo_secret_key.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).digest()
    if not hmac.compare_digest(_b64url_encode(expected_sig), sig_b64):
        raise AuthError("Invalid demo token signature.", status_code=401)
    try:
        payload = json.loads(_b64url_decode(raw).decode("utf-8"))
    except Exception as exc:
        raise AuthError("Malformed demo token payload.", status_code=401) from exc
    if int(payload.get("exp", 0)) < utc_now_ts():
        raise AuthError("Demo session token has expired.", status_code=401)
    return {
        "user_id": payload["sub"],
        "role": payload["role"],
        "hospital_id": payload.get("hospital_id"),
        "name": payload.get("name", "Demo User"),
        "auth_mode": "LOCAL_DEMO",
    }


def _extract_cognito_actor(event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    ctx = event.get("requestContext") or {}
    authorizer = ctx.get("authorizer") or {}
    jwt_block = authorizer.get("jwt") or {}
    claims = jwt_block.get("claims") or authorizer.get("claims")
    if not claims:
        return None
    groups_raw = claims.get("cognito:groups") or claims.get("custom:role") or ""
    if isinstance(groups_raw, list):
        groups = [str(g).upper() for g in groups_raw]
    else:
        groups = [g.strip(" []'\"").upper() for g in str(groups_raw).split(",") if g.strip(" []'\"")]
    role = next((g for g in groups if g in VALID_ROLES), None)
    if not role:
        raise AuthError("Authenticated user has no valid Golden Hour role group assigned.", status_code=403)
    return {
        "user_id": str(claims.get("sub") or claims.get("username") or "cognito-user"),
        "role": role,
        "hospital_id": claims.get("custom:hospital_id") if role == "HOSPITAL" else None,
        "name": str(claims.get("name") or claims.get("email") or claims.get("sub") or "Cognito User"),
        "auth_mode": "AWS_COGNITO",
    }


def authenticate_request(event: Dict[str, Any], settings: Settings) -> Dict[str, Any]:
    cognito_actor = _extract_cognito_actor(event)
    if cognito_actor:
        return cognito_actor

    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    auth_header = headers.get("authorization", "")
    demo_header = headers.get("x-demo-token", "")
    token = ""
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
    elif demo_header:
        token = demo_header.strip()

    if token.startswith("demo."):
        return verify_demo_token(token, settings)

    raise AuthError("Authentication required. Sign in via Cognito or Demo Mode.", status_code=401)


def require_roles(actor: Dict[str, Any], allowed_roles: Iterable[str]) -> None:
    allowed = {r.upper() for r in allowed_roles}
    if actor.get("role") not in allowed:
        raise AuthError(
            f"Access denied. Role '{actor.get('role')}' is not permitted for this action.",
            status_code=403,
        )


def enforce_hospital_scope(actor: Dict[str, Any], target_hospital_id: str) -> None:
    if actor.get("role") == "HOSPITAL":
        enforce_cedar_policy(
            actor=actor,
            action="UpdateHospitalAvailability",
            resource_type="HospitalResource",
            resource_id=target_hospital_id,
            resource_attrs={"hospital_id": target_hospital_id},
        )


def enforce_cedar_policy(
    actor: Dict[str, Any],
    action: str,
    resource_type: str = "Emergency",
    resource_id: str = "global",
    resource_attrs: Optional[Dict[str, Any]] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    from app.auth.cedar_authorizer import evaluate_cedar_authorization

    decision = evaluate_cedar_authorization(
        actor=actor,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        resource_attrs=resource_attrs,
        context=context,
    )
    if not decision["allowed"]:
        raise AuthError(
            f"Cedar Policy Denied ({action}): {decision.get('reason', 'Not authorized')}",
            status_code=403,
        )
    return decision
