"""Core Parallel Hospital Referral, Timeout, Fallback Escalation & Selection Engine."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from app.config import Settings
from app.database_base import BaseRepository
from app.services.geo_service import estimate_travel_eta, haversine_km
from app.services.notification_service import NotificationService
from app.services.ranking_service import rank_hospitals_for_emergency
from app.services.scheduler_service import TimeoutSchedulerService
from app.utils.audit_logger import record_audit_event
from app.utils.http_utils import utc_now_iso


class ReferralService:
    def __init__(
        self,
        db: BaseRepository,
        settings: Settings,
        notifier: Optional[NotificationService] = None,
        scheduler: Optional[TimeoutSchedulerService] = None,
    ):
        self.db = db
        self.settings = settings
        self.notifier = notifier or NotificationService(db, settings)
        self.scheduler = scheduler or TimeoutSchedulerService(
            settings,
            local_callback=self._on_local_timeout_fired,
        )

    def _on_local_timeout_fired(self, referral_id: str, emergency_id: str) -> None:
        self.process_referral_timeout(referral_id=referral_id, emergency_id=emergency_id)

    def _eligible_hospitals(self, emergency: Dict[str, Any], exclude_ids: set[str]) -> List[Dict[str, Any]]:
        req_facs = {f.upper() for f in (emergency.get("required_facilities") or ["EMERGENCY"])}
        all_hospitals = self.db.list_hospitals()
        candidates = []
        for h in all_hospitals:
            if h["hospital_id"] in exclude_ids:
                continue
            if h.get("status") in {"FULL", "DIVERTING"}:
                continue
            h_facs = {f.upper() for f in h.get("facilities", [])}
            if not req_facs.issubset(h_facs):
                continue
            dist = haversine_km(
                float(emergency["latitude"]),
                float(emergency["longitude"]),
                float(h["latitude"]),
                float(h["longitude"]),
            )
            eta = estimate_travel_eta(dist)
            candidates.append({**h, "distance_km": dist, "eta_minutes": eta["eta_minutes"]})
        candidates.sort(key=lambda item: (item["distance_km"], -int(item.get("emergency_beds", 0))))
        return candidates

    def create_parallel_referrals(
        self,
        emergency_id: str,
        actor: Dict[str, Any],
        hospital_ids: Optional[List[str]] = None,
        timeout_seconds: Optional[int] = None,
        max_hospitals: int = 3,
        is_escalation: bool = False,
    ) -> Dict[str, Any]:
        emergency = self.db.get_emergency(emergency_id)
        if not emergency:
            raise KeyError(f"Emergency '{emergency_id}' not found.")
        if emergency.get("status") in {"CLOSED"}:
            raise ValueError("Cannot send referrals for a closed emergency.")

        timeout_sec = int(
            timeout_seconds if timeout_seconds is not None else self.settings.default_referral_timeout_seconds
        )
        timeout_sec = max(self.settings.min_referral_timeout_seconds, min(self.settings.max_referral_timeout_seconds, timeout_sec))

        existing_refs = self.db.list_referrals_by_emergency(emergency_id)
        existing_hospital_ids = {r["hospital_id"] for r in existing_refs}

        req_facs = {f.upper() for f in (emergency.get("required_facilities") or ["EMERGENCY"])}
        target_hospitals: List[Dict[str, Any]] = []
        skipped: List[Dict[str, str]] = []

        if hospital_ids:
            for hid in hospital_ids[: self.settings.max_parallel_referrals]:
                if hid in existing_hospital_ids:
                    skipped.append({"hospital_id": hid, "reason": "Duplicate referral prevented (already referred)."})
                    continue
                hosp = self.db.get_hospital(hid)
                if not hosp:
                    skipped.append({"hospital_id": hid, "reason": "Hospital not found."})
                    continue
                h_facs = {f.upper() for f in hosp.get("facilities", [])}
                missing = sorted(req_facs - h_facs)
                if missing:
                    skipped.append(
                        {"hospital_id": hid, "reason": f"Missing mandatory facilities: {', '.join(missing)}."}
                    )
                    continue
                dist = haversine_km(
                    float(emergency["latitude"]),
                    float(emergency["longitude"]),
                    float(hosp["latitude"]),
                    float(hosp["longitude"]),
                )
                eta = estimate_travel_eta(dist)
                target_hospitals.append({**hosp, "distance_km": dist, "eta_minutes": eta["eta_minutes"]})
        else:
            count = max(1, min(self.settings.max_parallel_referrals, int(max_hospitals)))
            target_hospitals = self._eligible_hospitals(emergency, existing_hospital_ids)[:count]

        now_dt = datetime.now(timezone.utc)
        now_iso = now_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")
        timeout_iso = (now_dt + timedelta(seconds=timeout_sec)).replace(microsecond=0).isoformat().replace("+00:00", "Z")

        created_referrals: List[Dict[str, Any]] = []
        for hosp in target_hospitals:
            referral_id = f"REF-{emergency_id}-{hosp['hospital_id']}"
            item = {
                "referral_id": referral_id,
                "emergency_id": emergency_id,
                "hospital_id": hosp["hospital_id"],
                "hospital_name": hosp["name"],
                "referral_status": "PENDING",
                "created_at": now_iso,
                "response_at": None,
                "rejection_reason": None,
                "clarification_note": None,
                "preparation_notes": None,
                "timeout_at": timeout_iso,
                "timeout_seconds": timeout_sec,
                "distance_km": hosp["distance_km"],
                "eta_minutes": hosp["eta_minutes"],
                "is_escalation": is_escalation,
                "patient_snapshot": {
                    "patient_name": emergency.get("patient_name"),
                    "age": emergency.get("age"),
                    "category": emergency.get("category"),
                    "priority": emergency.get("priority"),
                    "description": emergency.get("description"),
                    "required_facilities": emergency.get("required_facilities", []),
                    "ambulance_location": emergency.get("ambulance_location"),
                    "ambulance_unit": emergency.get("ambulance_unit"),
                },
            }
            inserted = self.db.put_referral_if_not_exists(item)
            if not inserted:
                skipped.append({"hospital_id": hosp["hospital_id"], "reason": "Duplicate referral prevented."})
                continue

            sched_meta = self.scheduler.schedule_referral_timeout(
                referral_id=referral_id,
                emergency_id=emergency_id,
                timeout_seconds=timeout_sec,
            )
            item["scheduler_metadata"] = sched_meta

            self.notifier.send(
                title=f"Incoming Emergency Referral ({emergency['priority']})",
                message=(
                    f"Emergency {emergency_id} ({emergency['category']}) referred to {hosp['name']}. "
                    f"ETA ~{hosp['eta_minutes']} min. Respond within {timeout_sec}s."
                ),
                severity="CRITICAL" if emergency["priority"] == "CRITICAL" else "HIGH",
                target_role="HOSPITAL",
                target_hospital_id=hosp["hospital_id"],
                emergency_id=emergency_id,
                referral_id=referral_id,
            )
            created_referrals.append(item)

        if created_referrals:
            new_status = "ESCALATING" if is_escalation else (
                "REFERRALS_SENT" if emergency.get("status") == "REGISTERED" else emergency.get("status")
            )
            self.db.update_emergency(emergency_id, {"status": new_status, "updated_at": now_iso})
            record_audit_event(
                self.db,
                action="FALLBACK_REFERRAL_CREATED" if is_escalation else "PARALLEL_REFERRALS_CREATED",
                entity_type="EMERGENCY",
                entity_id=emergency_id,
                actor=actor,
                details={
                    "hospital_ids": [r["hospital_id"] for r in created_referrals],
                    "timeout_seconds": timeout_sec,
                },
            )

        return {
            "emergency_id": emergency_id,
            "created": created_referrals,
            "skipped": skipped,
            "timeout_seconds": timeout_sec,
        }

    def respond_to_referral(
        self,
        referral_id: str,
        actor: Dict[str, Any],
        status: str,
        rejection_reason: str = "",
        clarification_note: str = "",
        preparation_notes: str = "",
    ) -> Dict[str, Any]:
        ref = self.db.get_referral(referral_id)
        if not ref:
            raise KeyError(f"Referral '{referral_id}' not found.")

        if actor.get("role") == "HOSPITAL" and actor.get("hospital_id") != ref["hospital_id"]:
            raise PermissionError("Hospitals can only respond to referrals addressed to their own hospital.")

        if ref["referral_status"] in {"WITHDRAWN", "SELECTED"}:
            raise ValueError(f"Referral is already finalized ({ref['referral_status']}) and cannot be modified.")

        now = utc_now_iso()
        updates = {
            "referral_status": status,
            "response_at": now,
            "responded_by": actor.get("name") or actor.get("user_id"),
            "rejection_reason": rejection_reason if status == "REJECTED" else ref.get("rejection_reason"),
            "clarification_note": clarification_note if status == "CLARIFICATION_REQUESTED" else ref.get("clarification_note"),
            "preparation_notes": preparation_notes or ref.get("preparation_notes"),
        }

        allowed_from = ["PENDING", "CLARIFICATION_REQUESTED", "TIMED_OUT"]
        updated = self.db.conditional_update_referral_status(referral_id, allowed_from, updates)
        if not updated:
            raise ValueError(f"Referral '{referral_id}' could not be updated from status '{ref['referral_status']}'.")

        if status in {"ACCEPTED", "REJECTED"}:
            self.scheduler.cancel_referral_timeout(referral_id)

        emergency = self.db.get_emergency(ref["emergency_id"])
        fallback_result = None

        if status == "ACCEPTED":
            if emergency and emergency.get("status") not in {"HOSPITAL_SELECTED", "HANDOVER_SENT", "HANDOVER_RECEIVED", "CLOSED"}:
                self.db.update_emergency(ref["emergency_id"], {"status": "HOSPITAL_ACCEPTED", "updated_at": now})
            self.notifier.send(
                title=f"Hospital ACCEPTED Referral: {ref.get('hospital_name')}",
                message=f"{ref.get('hospital_name')} confirmed acceptance for emergency {ref['emergency_id']}. Ready for dispatcher selection.",
                severity="INFO",
                target_role="DISPATCHER",
                emergency_id=ref["emergency_id"],
                referral_id=referral_id,
            )
        elif status == "REJECTED":
            self.notifier.send(
                title=f"Hospital REJECTED Referral: {ref.get('hospital_name')}",
                message=f"Reason: {rejection_reason}. Checking automatic fallback escalation.",
                severity="WARNING",
                target_role="DISPATCHER",
                emergency_id=ref["emergency_id"],
                referral_id=referral_id,
            )
            fallback_result = self.evaluate_and_escalate(ref["emergency_id"], trigger_reason=f"Rejected by {ref['hospital_id']}")
        elif status == "CLARIFICATION_REQUESTED":
            self.notifier.send(
                title=f"Clarification Requested by {ref.get('hospital_name')}",
                message=f"Hospital note: {clarification_note}",
                severity="WARNING",
                target_role="DISPATCHER",
                emergency_id=ref["emergency_id"],
                referral_id=referral_id,
            )

        record_audit_event(
            self.db,
            action=f"REFERRAL_{status}",
            entity_type="REFERRAL",
            entity_id=referral_id,
            actor=actor,
            details={"emergency_id": ref["emergency_id"], "hospital_id": ref["hospital_id"], "rejection_reason": rejection_reason},
        )
        return {"referral": updated, "fallback": fallback_result}

    def process_referral_timeout(self, referral_id: str, emergency_id: Optional[str] = None) -> Dict[str, Any]:
        ref = self.db.get_referral(referral_id)
        if not ref:
            return {"status": "NOT_FOUND", "referral_id": referral_id, "mutated": False}

        if ref["referral_status"] != "PENDING":
            return {
                "status": "NO_OP_ALREADY_RESOLVED",
                "referral_id": referral_id,
                "current_status": ref["referral_status"],
                "mutated": False,
            }

        now = utc_now_iso()
        updated = self.db.conditional_update_referral_status(
            referral_id=referral_id,
            expected_statuses=["PENDING"],
            updates={
                "referral_status": "TIMED_OUT",
                "response_at": now,
                "rejection_reason": "Hospital did not respond within configured timeout window.",
            },
        )
        if not updated:
            latest = self.db.get_referral(referral_id)
            return {
                "status": "NO_OP_RACE_PROTECTED",
                "referral_id": referral_id,
                "current_status": latest["referral_status"] if latest else "UNKNOWN",
                "mutated": False,
            }

        system_actor = {"user_id": "eventbridge-timeout-handler", "role": "ADMIN", "name": "Timeout Handler"}
        record_audit_event(
            self.db,
            action="REFERRAL_TIMED_OUT",
            entity_type="REFERRAL",
            entity_id=referral_id,
            actor=system_actor,
            details={"emergency_id": ref["emergency_id"], "hospital_id": ref["hospital_id"]},
        )

        self.notifier.send(
            title=f"Referral Timed Out: {ref.get('hospital_name')}",
            message=f"No response from {ref.get('hospital_name')} for {ref['emergency_id']} within timeout. Evaluating fallback.",
            severity="WARNING",
            target_role="DISPATCHER",
            emergency_id=ref["emergency_id"],
            referral_id=referral_id,
        )

        fallback = self.evaluate_and_escalate(
            emergency_id=emergency_id or ref["emergency_id"],
            trigger_reason=f"Timeout at {ref['hospital_id']}",
            timeout_seconds=int(ref.get("timeout_seconds") or self.settings.default_referral_timeout_seconds),
        )
        return {
            "status": "TIMED_OUT_PROCESSED",
            "referral": updated,
            "fallback": fallback,
            "mutated": True,
        }

    def evaluate_and_escalate(
        self,
        emergency_id: str,
        trigger_reason: str,
        timeout_seconds: Optional[int] = None,
    ) -> Dict[str, Any]:
        emergency = self.db.get_emergency(emergency_id)
        if not emergency:
            return {"action": "NONE", "reason": "Emergency not found."}
        if emergency.get("selected_hospital_id") or emergency.get("status") in {
            "HOSPITAL_SELECTED",
            "HANDOVER_SENT",
            "HANDOVER_RECEIVED",
            "CLOSED",
        }:
            return {"action": "NONE", "reason": "Destination hospital already selected."}

        referrals = self.db.list_referrals_by_emergency(emergency_id)
        accepted = [r for r in referrals if r["referral_status"] in {"ACCEPTED", "SELECTED"}]
        if accepted:
            return {
                "action": "NONE_ALREADY_ACCEPTED",
                "reason": f"{len(accepted)} suitable hospital(s) have already accepted; no escalation needed.",
                "accepted_hospital_ids": [r["hospital_id"] for r in accepted],
            }

        referred_ids = {r["hospital_id"] for r in referrals}
        next_candidates = self._eligible_hospitals(emergency, exclude_ids=referred_ids)

        if next_candidates:
            next_hosp = next_candidates[0]
            system_actor = {"user_id": "fallback-escalation-engine", "role": "ADMIN", "name": "Fallback Engine"}
            res = self.create_parallel_referrals(
                emergency_id=emergency_id,
                actor=system_actor,
                hospital_ids=[next_hosp["hospital_id"]],
                timeout_seconds=timeout_seconds,
                is_escalation=True,
            )
            self.notifier.send(
                title=f"Automatic Fallback Escalated to {next_hosp['name']}",
                message=f"Triggered by: {trigger_reason}. Escalated emergency {emergency_id} to next eligible hospital.",
                severity="HIGH",
                target_role="DISPATCHER",
                emergency_id=emergency_id,
            )
            return {
                "action": "ESCALATED",
                "trigger_reason": trigger_reason,
                "escalated_to": next_hosp["hospital_id"],
                "escalated_hospital_name": next_hosp["name"],
                "created_referrals": res["created"],
            }

        pending = [r for r in referrals if r["referral_status"] in {"PENDING", "CLARIFICATION_REQUESTED"}]
        if pending:
            return {
                "action": "WAITING_ON_REMAINING_PENDING",
                "reason": f"No more backup hospitals to contact; waiting on {len(pending)} active pending referral(s).",
            }

        now = utc_now_iso()
        self.db.update_emergency(
            emergency_id,
            {
                "status": "MANUAL_ESCALATION_REQUIRED",
                "updated_at": now,
                "escalation_message": (
                    "MANUAL ESCALATION REQUIRED: All eligible simulated hospitals have rejected or timed out. "
                    "Golden Hour 2.0 does not guarantee hospital placement; dispatcher must coordinate manually "
                    "or expand facility/radius criteria."
                ),
            },
        )
        self.notifier.send(
            title=f"MANUAL ESCALATION REQUIRED ({emergency_id})",
            message=(
                "All eligible hospitals have rejected or timed out. Contact regional emergency command "
                "or manually override hospital selection."
            ),
            severity="CRITICAL",
            target_role="DISPATCHER",
            emergency_id=emergency_id,
        )
        return {
            "action": "MANUAL_ESCALATION_REQUIRED",
            "message": "All eligible hospitals rejected or timed out. Manual dispatcher intervention is required.",
        }

    def select_hospital(
        self,
        emergency_id: str,
        hospital_id: str,
        actor: Dict[str, Any],
        manual_override: bool = False,
        override_reason: str = "",
    ) -> Dict[str, Any]:
        emergency = self.db.get_emergency(emergency_id)
        if not emergency:
            raise KeyError(f"Emergency '{emergency_id}' not found.")
        hospital = self.db.get_hospital(hospital_id)
        if not hospital:
            raise KeyError(f"Hospital '{hospital_id}' not found.")

        referrals = self.db.list_referrals_by_emergency(emergency_id)
        target_ref = next((r for r in referrals if r["hospital_id"] == hospital_id), None)

        if not manual_override:
            if not target_ref or target_ref["referral_status"] not in {"ACCEPTED", "SELECTED"}:
                raise ValueError(
                    "Standard selection requires a hospital that has explicitly ACCEPTED the referral. "
                    "Use manual_override=true with a documented override_reason only if authorized."
                )
        else:
            if len(override_reason.strip()) < 5:
                raise ValueError("manual_override requires an override_reason of at least 5 characters.")

        now = utc_now_iso()
        withdrawn_ids: List[str] = []

        for r in referrals:
            if r["hospital_id"] == hospital_id:
                self.db.conditional_update_referral_status(
                    r["referral_id"],
                    expected_statuses=["ACCEPTED", "PENDING", "CLARIFICATION_REQUESTED", "SELECTED"],
                    updates={"referral_status": "SELECTED", "selected_at": now},
                )
                self.scheduler.cancel_referral_timeout(r["referral_id"])
            elif r["referral_status"] in {"PENDING", "ACCEPTED", "CLARIFICATION_REQUESTED"}:
                res = self.db.conditional_update_referral_status(
                    r["referral_id"],
                    expected_statuses=["PENDING", "ACCEPTED", "CLARIFICATION_REQUESTED"],
                    updates={
                        "referral_status": "WITHDRAWN",
                        "withdrawn_at": now,
                        "rejection_reason": f"Closed automatically: dispatcher selected {hospital['name']}.",
                    },
                )
                self.scheduler.cancel_referral_timeout(r["referral_id"])
                if res:
                    withdrawn_ids.append(r["referral_id"])
                    self.notifier.send(
                        title=f"Referral Withdrawn ({emergency_id})",
                        message=f"Dispatcher selected another destination hospital; referral {r['referral_id']} is closed.",
                        severity="INFO",
                        target_role="HOSPITAL",
                        target_hospital_id=r["hospital_id"],
                        emergency_id=emergency_id,
                        referral_id=r["referral_id"],
                    )

        updated_emergency = self.db.update_emergency(
            emergency_id,
            {
                "selected_hospital_id": hospital_id,
                "selected_hospital_name": hospital["name"],
                "status": "HOSPITAL_SELECTED",
                "manual_override": bool(manual_override),
                "override_reason": override_reason.strip() if manual_override else None,
                "updated_at": now,
            },
        )
        self.db.update_hospital(hospital_id, {"preparation_status": "PREPARING_BAY", "last_updated": now})

        self.notifier.send(
            title=f"Destination Confirmed: {hospital['name']}",
            message=f"Dispatcher confirmed {hospital['name']} for emergency {emergency_id}. Prepare receiving bay.",
            severity="HIGH",
            target_role="HOSPITAL",
            target_hospital_id=hospital_id,
            emergency_id=emergency_id,
        )
        record_audit_event(
            self.db,
            action="HOSPITAL_SELECTED",
            entity_type="EMERGENCY",
            entity_id=emergency_id,
            actor=actor,
            details={
                "selected_hospital_id": hospital_id,
                "manual_override": bool(manual_override),
                "withdrawn_referrals": withdrawn_ids,
            },
        )
        return {
            "emergency": updated_emergency,
            "selected_hospital": hospital,
            "withdrawn_referrals": withdrawn_ids,
        }

    def close_open_referrals(self, emergency_id: str, actor: Dict[str, Any], reason: str = "Closed by dispatcher") -> Dict[str, Any]:
        referrals = self.db.list_referrals_by_emergency(emergency_id)
        closed_ids: List[str] = []
        now = utc_now_iso()
        for r in referrals:
            if r["referral_status"] in {"PENDING", "CLARIFICATION_REQUESTED", "ACCEPTED"}:
                updated = self.db.conditional_update_referral_status(
                    r["referral_id"],
                    expected_statuses=["PENDING", "CLARIFICATION_REQUESTED", "ACCEPTED"],
                    updates={"referral_status": "WITHDRAWN", "withdrawn_at": now, "rejection_reason": reason},
                )
                self.scheduler.cancel_referral_timeout(r["referral_id"])
                if updated:
                    closed_ids.append(r["referral_id"])
        record_audit_event(
            self.db,
            action="REFERRALS_CLOSED",
            entity_type="EMERGENCY",
            entity_id=emergency_id,
            actor=actor,
            details={"closed_referral_ids": closed_ids, "reason": reason},
        )
        return {"emergency_id": emergency_id, "closed_referral_ids": closed_ids}

    def get_ranked_hospitals(self, emergency_id: str) -> List[Dict[str, Any]]:
        emergency = self.db.get_emergency(emergency_id)
        if not emergency:
            raise KeyError(f"Emergency '{emergency_id}' not found.")
        hospitals = self.db.list_hospitals()
        referrals = self.db.list_referrals_by_emergency(emergency_id)
        return rank_hospitals_for_emergency(emergency, hospitals, referrals)
