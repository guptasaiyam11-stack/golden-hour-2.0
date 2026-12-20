"""Digital Patient Handover service with optional encrypted S3 archival."""

import json
import logging
import uuid
from typing import Any, Dict, Optional

from app.config import Settings
from app.database_base import BaseRepository
from app.services.notification_service import NotificationService
from app.utils.audit_logger import record_audit_event
from app.utils.http_utils import utc_now_iso

logger = logging.getLogger("golden_hour.handover")


class HandoverService:
    def __init__(self, db: BaseRepository, settings: Settings, notifier: NotificationService):
        self.db = db
        self.settings = settings
        self.notifier = notifier

    def _archive_to_s3(self, handover: Dict[str, Any]) -> Optional[str]:
        if self.settings.app_mode == 'local' or not self.settings.s3_bucket_name:
            return None
        try:
            import boto3

            s3 = boto3.client("s3", region_name=self.settings.aws_region)
            key = f"handovers/{handover['emergency_id']}/{handover['handover_id']}.json"
            s3.put_object(
                Bucket=self.settings.s3_bucket_name,
                Key=key,
                Body=json.dumps(handover, default=str).encode("utf-8"),
                ContentType="application/json",
                ServerSideEncryption="AES256",
            )
            return key
        except Exception as exc:
            logger.warning("Optional S3 handover archive failed: %s", exc)
            return None

    def submit_handover(
        self,
        emergency_id: str,
        actor: Dict[str, Any],
        extra_notes: str = "",
        eta_override: Optional[int] = None,
    ) -> Dict[str, Any]:
        emergency = self.db.get_emergency(emergency_id)
        if not emergency:
            raise KeyError(f"Emergency '{emergency_id}' not found.")
        hospital_id = emergency.get("selected_hospital_id")
        if not hospital_id:
            raise ValueError("Select and confirm a destination hospital before submitting patient handover.")
        hospital = self.db.get_hospital(hospital_id)
        referrals = self.db.list_referrals_by_emergency(emergency_id)
        selected_ref = next((r for r in referrals if r["hospital_id"] == hospital_id), None)

        now = utc_now_iso()
        handover_id = f"HND-{uuid.uuid4().hex[:10].upper()}"
        eta_min = eta_override if eta_override is not None else (selected_ref.get("eta_minutes") if selected_ref else 15)

        handover = {
            "handover_id": handover_id,
            "emergency_id": emergency_id,
            "hospital_id": hospital_id,
            "hospital_name": hospital["name"] if hospital else hospital_id,
            "patient_information": {
                "patient_name": emergency.get("patient_name"),
                "patient_id": emergency.get("patient_id"),
                "age": emergency.get("age"),
                "category": emergency.get("category"),
                "priority": emergency.get("priority"),
                "description": emergency.get("description"),
                "medical_history": emergency.get("medical_history"),
                "allergies": emergency.get("allergies"),
                "first_aid_given": emergency.get("first_aid_given"),
                "ambulance_unit": emergency.get("ambulance_unit"),
                "ambulance_location": emergency.get("ambulance_location"),
                "additional_handover_notes": extra_notes.strip(),
            },
            "estimated_arrival_minutes": eta_min,
            "referral_history": [
                {
                    "referral_id": r["referral_id"],
                    "hospital_id": r["hospital_id"],
                    "hospital_name": r.get("hospital_name"),
                    "referral_status": r["referral_status"],
                    "created_at": r["created_at"],
                    "response_at": r.get("response_at"),
                    "rejection_reason": r.get("rejection_reason"),
                }
                for r in referrals
            ],
            "handover_status": "SENT",
            "created_at": now,
            "received_at": None,
            "received_by": None,
            "s3_archive_key": None,
        }
        handover["s3_archive_key"] = self._archive_to_s3(handover)
        self.db.put_handover(handover)
        self.db.update_emergency(emergency_id, {"status": "HANDOVER_SENT", "updated_at": now})

        self.notifier.send(
            title=f"Incoming Digital Patient Handover ({emergency_id})",
            message=(
                f"Ambulance {emergency.get('ambulance_unit')} sent patient handover to "
                f"{handover['hospital_name']}. Estimated arrival: {eta_min} min."
            ),
            severity="HIGH",
            target_role="HOSPITAL",
            target_hospital_id=hospital_id,
            emergency_id=emergency_id,
        )
        record_audit_event(
            self.db,
            action="HANDOVER_SUBMITTED",
            entity_type="HANDOVER",
            entity_id=handover_id,
            actor=actor,
            details={"emergency_id": emergency_id, "hospital_id": hospital_id},
        )
        return handover

    def confirm_receipt(self, handover_id: str, actor: Dict[str, Any], preparation_notes: str = "") -> Dict[str, Any]:
        handover = self.db.get_handover(handover_id)
        if not handover:
            raise KeyError(f"Handover '{handover_id}' not found.")
        if actor.get("role") == "HOSPITAL" and actor.get("hospital_id") != handover["hospital_id"]:
            raise PermissionError("Only the assigned destination hospital may confirm handover receipt.")

        now = utc_now_iso()
        updated = self.db.update_handover(
            handover_id,
            {
                "handover_status": "RECEIVED",
                "received_at": now,
                "received_by": actor.get("name") or actor.get("user_id"),
                "hospital_preparation_notes": preparation_notes.strip() or "Emergency bay and trauma team ready.",
            },
        )
        self.db.update_emergency(handover["emergency_id"], {"status": "HANDOVER_RECEIVED", "updated_at": now})
        self.db.update_hospital(handover["hospital_id"], {"preparation_status": "TEAM_READY", "last_updated": now})

        self.notifier.send(
            title=f"Handover Confirmed by {handover['hospital_name']}",
            message=f"Destination hospital confirmed receipt of handover {handover_id} and is preparing bay.",
            severity="INFO",
            target_role="DISPATCHER",
            emergency_id=handover["emergency_id"],
        )
        record_audit_event(
            self.db,
            action="HANDOVER_RECEIPT_CONFIRMED",
            entity_type="HANDOVER",
            entity_id=handover_id,
            actor=actor,
            details={"emergency_id": handover["emergency_id"], "hospital_id": handover["hospital_id"]},
        )
        return updated or handover


    def mark_patient_received(
        self, handover_id: str, actor: Dict[str, Any], preparation_notes: str = ""
    ) -> Dict[str, Any]:
        handover = self.db.get_handover(handover_id)
        if not handover:
            raise KeyError(f"Handover '{handover_id}' not found.")
        if actor.get("role") == "HOSPITAL" and actor.get("hospital_id") != handover["hospital_id"]:
            raise PermissionError("Only the assigned destination hospital may mark patient received.")

        now = utc_now_iso()
        updated = self.db.update_handover(
            handover_id,
            {
                "handover_status": "PATIENT_RECEIVED",
                "received_at": handover.get("received_at") or now,
                "patient_arrived_at": now,
                "received_by": actor.get("name") or actor.get("user_id"),
                "hospital_preparation_notes": preparation_notes.strip()
                or handover.get("hospital_preparation_notes")
                or "Patient admitted to emergency bay.",
            },
        )
        self.db.update_emergency(
            handover["emergency_id"],
            {"status": "HANDOVER_RECEIVED", "patient_arrived_at": now, "updated_at": now},
        )
        self.db.update_hospital(
            handover["hospital_id"],
            {"preparation_status": "RECEIVING_PATIENT", "last_updated": now},
        )
        self.notifier.send(
            title=f"Patient Received at {handover['hospital_name']}",
            message=f"Hospital confirmed physical arrival of patient for emergency {handover['emergency_id']}.",
            severity="INFO",
            target_role="DISPATCHER",
            emergency_id=handover["emergency_id"],
        )
        record_audit_event(
            self.db,
            action="PATIENT_RECEIVED_AT_HOSPITAL",
            entity_type="HANDOVER",
            entity_id=handover_id,
            actor=actor,
            details={"emergency_id": handover["emergency_id"], "hospital_id": handover["hospital_id"]},
        )
        return updated or handover
