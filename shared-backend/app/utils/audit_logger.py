"""Structured JSON audit & CloudWatch-compatible local log writer.

Writes structured JSON lines to stdout AND `shared-backend/logs/cloudwatch_local.jsonl`
(local CloudWatch Logs equivalent) while persisting audit trails in the shared database.
Never logs raw sensitive clinical history.
"""

import json
import logging
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from app.config import load_settings
from app.utils.http_utils import utc_now_iso

logger = logging.getLogger("golden_hour.audit")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(message)s")


def write_local_cloudwatch_log(event_payload: Dict[str, Any]) -> None:
    try:
        log_path = Path(load_settings().local_cloudwatch_log_path)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event_payload, default=str) + "\n")
    except Exception:
        pass


def record_audit_event(
    db: Any,
    action: str,
    entity_type: str,
    entity_id: str,
    actor: Dict[str, Any],
    details: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    entry = {
        "audit_id": f"AUD-{uuid.uuid4().hex[:12].upper()}",
        "timestamp": utc_now_iso(),
        "log_group": "/aws/lambda/golden-hour-local",
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "actor_id": actor.get("user_id", "system"),
        "actor_role": actor.get("role", "SYSTEM"),
        "actor_hospital_id": actor.get("hospital_id"),
        "details": details or {},
    }
    line = {"event": "AUDIT", **entry}
    logger.info(json.dumps(line, default=str))
    write_local_cloudwatch_log(line)
    try:
        db.put_audit_log(entry)
    except Exception as exc:
        logger.warning(json.dumps({"event": "AUDIT_WRITE_FAILED", "error": str(exc)}))
    return entry
