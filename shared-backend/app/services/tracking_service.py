"""Secure, time-limited Family Tracking service."""

import hashlib
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.config import Settings
from app.database_base import BaseRepository
from app.utils.audit_logger import record_audit_event
from app.utils.http_utils import utc_now_iso, utc_now_ts


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class TrackingService:
    def __init__(self, db: BaseRepository, settings: Settings):
        self.db = db
        self.settings = settings

    def create_tracking_link(
        self,
        emergency_id: str,
        actor: Dict[str, Any],
        ttl_minutes: Optional[int] = None,
        share_ambulance_location: bool = True,
    ) -> Dict[str, Any]:
        emergency = self.db.get_emergency(emergency_id)
        if not emergency:
            raise KeyError(f"Emergency '{emergency_id}' not found.")

        ttl = int(ttl_minutes if ttl_minutes is not None else self.settings.tracking_token_ttl_minutes)
        ttl = max(1, min(1440, ttl))
        now_ts = utc_now_ts()
        expires_at = now_ts + (ttl * 60)

        raw_token = secrets.token_urlsafe(32)
        token_hash = _hash_token(raw_token)
        record = {
            "tracking_token_hash": token_hash,
            "emergency_id": emergency_id,
            "created_at": utc_now_iso(),
            "expires_at": expires_at,
            "expires_at_iso": datetime.fromtimestamp(expires_at, tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "permissions": {
                "share_ambulance_location": bool(share_ambulance_location),
                "share_hospital_destination": True,
                "share_eta": True,
            },
            "created_by": actor.get("user_id", "system"),
        }
        self.db.put_tracking(record)
        record_audit_event(
            self.db,
            action="TRACKING_LINK_CREATED",
            entity_type="TRACKING",
            entity_id=emergency_id,
            actor=actor,
            details={"expires_at": record["expires_at_iso"], "share_ambulance_location": bool(share_ambulance_location)},
        )
        return {
            "tracking_token": raw_token,
            "tracking_path": f"/track/{raw_token}",
            "emergency_id": emergency_id,
            "expires_at": expires_at,
            "expires_at_iso": record["expires_at_iso"],
            "permissions": record["permissions"],
        }

    def get_tracking_status(self, raw_token: str) -> Dict[str, Any]:
        if not raw_token or len(raw_token.strip()) < 16:
            raise PermissionError("Invalid tracking token.")
        record = self.db.get_tracking_by_hash(_hash_token(raw_token.strip()))
        if not record:
            raise PermissionError("Tracking link not found or invalid.")
        if int(record["expires_at"]) < utc_now_ts():
            raise PermissionError("This family tracking link has expired.")

        emergency = self.db.get_emergency(record["emergency_id"])
        if not emergency:
            raise KeyError("Associated emergency record is no longer available.")

        referrals = self.db.list_referrals_by_emergency(emergency["emergency_id"])
        selected_hospital = None
        selected_ref = None
        if emergency.get("selected_hospital_id"):
            selected_hospital = self.db.get_hospital(emergency["selected_hospital_id"])
            selected_ref = next((r for r in referrals if r["hospital_id"] == emergency["selected_hospital_id"]), None)

        accepted_count = sum(1 for r in referrals if r["referral_status"] in {"ACCEPTED", "SELECTED"})
        pending_count = sum(1 for r in referrals if r["referral_status"] == "PENDING")

        if selected_hospital:
            acceptance_status = "CONFIRMED_DESTINATION_SELECTED"
        elif accepted_count > 0:
            acceptance_status = "HOSPITAL_ACCEPTED_AWAITING_DISPATCHER_CONFIRMATION"
        elif emergency.get("status") == "MANUAL_ESCALATION_REQUIRED":
            acceptance_status = "MANUAL_COORDINATION_IN_PROGRESS"
        else:
            acceptance_status = "COORDINATING_WITH_HOSPITALS"

        perms = record.get("permissions") or {}
        ambulance_info = None
        if perms.get("share_ambulance_location", True):
            ambulance_info = {
                "ambulance_unit": emergency.get("ambulance_unit"),
                "location_label": emergency.get("ambulance_location"),
                "latitude": emergency.get("latitude"),
                "longitude": emergency.get("longitude"),
            }

        handover = self.db.get_handover_by_emergency(emergency["emergency_id"])

        return {
            "tracking_valid": True,
            "expires_at": record["expires_at"],
            "expires_at_iso": record.get("expires_at_iso"),
            "emergency_status": emergency.get("status"),
            "category": emergency.get("category"),
            "priority": emergency.get("priority"),
            "hospital_acceptance_status": acceptance_status,
            "selected_hospital": (
                {
                    "hospital_id": selected_hospital["hospital_id"],
                    "name": selected_hospital["name"],
                    "address": selected_hospital["address"],
                    "latitude": selected_hospital["latitude"],
                    "longitude": selected_hospital["longitude"],
                    "preparation_status": selected_hospital.get("preparation_status", "STANDBY"),
                }
                if selected_hospital
                else None
            ),
            "estimated_arrival_minutes": selected_ref.get("eta_minutes") if selected_ref else None,
            "ambulance": ambulance_info,
            "handover_status": handover.get("handover_status") if handover else "NOT_SENT",
            "coordination_summary": {
                "hospitals_contacted": len(referrals),
                "hospitals_accepted": accepted_count,
                "hospitals_pending": pending_count,
            },
            "family_updates": [
                {
                    "timestamp": emergency.get("created_at"),
                    "message": "Emergency registered by ambulance crew; hospital coordination started.",
                },
                *(
                    [
                        {
                            "timestamp": selected_ref.get("response_at") or emergency.get("updated_at"),
                            "message": f"Destination confirmed: {selected_hospital['name']}.",
                        }
                    ]
                    if selected_hospital and selected_ref
                    else []
                ),
                *(
                    [
                        {
                            "timestamp": handover.get("received_at") or handover.get("created_at"),
                            "message": f"Hospital digital handover status: {handover.get('handover_status')}.",
                        }
                    ]
                    if handover
                    else []
                ),
            ],
            "privacy_notice": "Sensitive clinical details are withheld from family tracking links.",
            "is_simulated": True,
        }
