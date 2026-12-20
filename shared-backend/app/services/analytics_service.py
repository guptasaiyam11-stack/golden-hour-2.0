"""Operational analytics for Dispatcher Command Center and Hospital Dashboard."""

from collections import Counter
from datetime import datetime
from typing import Any, Dict, Optional

from app.database_base import BaseRepository


def _seconds_between(start_iso: Optional[str], end_iso: Optional[str]) -> Optional[float]:
    if not start_iso or not end_iso:
        return None
    try:
        t0 = datetime.fromisoformat(start_iso.replace("Z", "+00:00"))
        t1 = datetime.fromisoformat(end_iso.replace("Z", "+00:00"))
        return max(0.0, (t1 - t0).total_seconds())
    except ValueError:
        return None


def compute_analytics(db: BaseRepository, hospital_id: Optional[str] = None) -> Dict[str, Any]:
    emergencies = db.list_emergencies(limit=500)
    hospitals = db.list_hospitals()
    referrals = db.list_referrals_by_hospital(hospital_id) if hospital_id else db.list_all_referrals()

    active_statuses = {
        "REGISTERED",
        "REFERRALS_SENT",
        "ESCALATING",
        "HOSPITAL_ACCEPTED",
        "HOSPITAL_SELECTED",
        "HANDOVER_SENT",
        "MANUAL_ESCALATION_REQUIRED",
    }

    ref_status_counts = Counter(r.get("referral_status", "UNKNOWN") for r in referrals)
    response_times = []
    for r in referrals:
        if r.get("referral_status") in {"ACCEPTED", "REJECTED", "SELECTED", "CLARIFICATION_REQUESTED"}:
            sec = _seconds_between(r.get("created_at"), r.get("response_at"))
            if sec is not None:
                response_times.append(sec)

    avg_resp_sec = round(sum(response_times) / len(response_times), 1) if response_times else 0.0

    hosp_map = {h["hospital_id"]: h["name"] for h in hospitals}
    per_hospital: Dict[str, Dict[str, Any]] = {}
    for r in referrals:
        hid = r["hospital_id"]
        if hid not in per_hospital:
            per_hospital[hid] = {
                "hospital_id": hid,
                "hospital_name": hosp_map.get(hid, r.get("hospital_name", hid)),
                "total": 0,
                "accepted": 0,
                "rejected": 0,
                "pending": 0,
                "timed_out": 0,
                "withdrawn": 0,
            }
        entry = per_hospital[hid]
        entry["total"] += 1
        st = r.get("referral_status")
        if st in {"ACCEPTED", "SELECTED"}:
            entry["accepted"] += 1
        elif st == "REJECTED":
            entry["rejected"] += 1
        elif st in {"PENDING", "CLARIFICATION_REQUESTED"}:
            entry["pending"] += 1
        elif st == "TIMED_OUT":
            entry["timed_out"] += 1
        elif st == "WITHDRAWN":
            entry["withdrawn"] += 1

    category_counts = Counter(e.get("category", "UNKNOWN") for e in emergencies)
    priority_counts = Counter(e.get("priority", "UNKNOWN") for e in emergencies)
    status_counts = Counter(e.get("status", "UNKNOWN") for e in emergencies)

    return {
        "scope": f"HOSPITAL:{hospital_id}" if hospital_id else "SYSTEM_WIDE",
        "summary": {
            "total_emergencies": len(emergencies),
            "active_emergencies": sum(1 for e in emergencies if e.get("status") in active_statuses),
            "total_hospitals": len(hospitals),
            "available_hospitals": sum(1 for h in hospitals if h.get("status") == "AVAILABLE"),
            "total_referrals": len(referrals),
            "accepted_referrals": ref_status_counts["ACCEPTED"] + ref_status_counts["SELECTED"],
            "rejected_referrals": ref_status_counts["REJECTED"],
            "pending_referrals": ref_status_counts["PENDING"] + ref_status_counts["CLARIFICATION_REQUESTED"],
            "timed_out_referrals": ref_status_counts["TIMED_OUT"],
            "withdrawn_referrals": ref_status_counts["WITHDRAWN"],
            "average_response_seconds": avg_resp_sec,
        },
        "referral_breakdown": [
            {"status": "Accepted/Selected", "count": ref_status_counts["ACCEPTED"] + ref_status_counts["SELECTED"]},
            {"status": "Pending", "count": ref_status_counts["PENDING"] + ref_status_counts["CLARIFICATION_REQUESTED"]},
            {"status": "Rejected", "count": ref_status_counts["REJECTED"]},
            {"status": "Timed Out", "count": ref_status_counts["TIMED_OUT"]},
            {"status": "Withdrawn", "count": ref_status_counts["WITHDRAWN"]},
        ],
        "emergencies_by_category": [{"category": k, "count": v} for k, v in category_counts.items()],
        "emergencies_by_priority": [{"priority": k, "count": v} for k, v in priority_counts.items()],
        "emergencies_by_status": [{"status": k, "count": v} for k, v in status_counts.items()],
        "daily_statistics": [
            {"date": day, "count": cnt}
            for day, cnt in sorted(
                Counter((r.get("created_at") or "")[:10] for r in (referrals if hospital_id else emergencies) if r.get("created_at")).items()
            )
        ],
        "hospital_performance": list(per_hospital.values()),
        "is_simulated": True,
    }
