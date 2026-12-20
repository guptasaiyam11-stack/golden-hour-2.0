"""Transparent, rule-based Hospital Ranking Engine."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.services.geo_service import estimate_travel_eta, haversine_km


def _parse_iso(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def _freshness_score(last_updated: Optional[str]) -> tuple[float, str]:
    dt = _parse_iso(last_updated)
    if not dt:
        return 2.0, "Availability timestamp unavailable (low freshness confidence)."
    age_minutes = max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 60.0)
    if age_minutes <= 30:
        return 10.0, f"Capacity reported {int(age_minutes)}m ago (fresh)."
    if age_minutes <= 180:
        return 6.0, f"Capacity reported {int(age_minutes)}m ago (moderately fresh)."
    return 2.0, f"Capacity reported {int(age_minutes // 60)}h ago (stale - verify by phone)."


def rank_hospitals_for_emergency(
    emergency: Dict[str, Any],
    hospitals: List[Dict[str, Any]],
    referrals: List[Dict[str, Any]],
    required_facilities: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    req_facs = [f.upper() for f in (required_facilities or emergency.get("required_facilities") or ["EMERGENCY"])]
    ref_by_hosp = {r["hospital_id"]: r for r in referrals}

    ranked: List[Dict[str, Any]] = []
    for hosp in hospitals:
        hosp_facs = {f.upper() for f in hosp.get("facilities", [])}
        missing_facs = [f for f in req_facs if f not in hosp_facs]
        has_all_mandatory = len(missing_facs) == 0

        dist_km = haversine_km(
            float(emergency["latitude"]),
            float(emergency["longitude"]),
            float(hosp["latitude"]),
            float(hosp["longitude"]),
        )
        eta_info = estimate_travel_eta(dist_km)
        eta_min = int(eta_info["eta_minutes"])

        ref = ref_by_hosp.get(hosp["hospital_id"])
        ref_status = ref["referral_status"] if ref else "NOT_REFERRED"
        is_confirmed = ref_status in {"ACCEPTED", "SELECTED"}

        reasons: List[str] = []
        score = 0.0

        if not has_all_mandatory:
            reasons.append(f"INELIGIBLE: Missing mandatory facilities: {', '.join(missing_facs)}.")
            suitable = False
        elif ref_status in {"REJECTED", "TIMED_OUT", "WITHDRAWN"}:
            reasons.append(f"Excluded from top recommendations because referral status is {ref_status}.")
            suitable = False
        elif hosp.get("status") in {"FULL", "DIVERTING"} and not is_confirmed:
            reasons.append(f"Hospital-reported status is {hosp.get('status')} (simulated data).")
            suitable = False
        else:
            suitable = True
            score += 20.0
            reasons.append(f"Matches all required facilities ({', '.join(req_facs)}).")

        if is_confirmed:
            score += 40.0
            reasons.append("CONFIRMED: Hospital explicitly accepted this referral.")
        elif ref_status == "PENDING":
            score += 8.0
            reasons.append("UNCONFIRMED: Referral is currently pending hospital response.")
        elif ref_status == "CLARIFICATION_REQUESTED":
            score += 5.0
            reasons.append("UNCONFIRMED: Hospital requested clarification before deciding.")
        elif ref_status == "NOT_REFERRED":
            reasons.append("UNCONFIRMED: Hospital has not been referred yet.")

        er_beds = int(hosp.get("emergency_beds", 0))
        icu_beds = int(hosp.get("icu_beds", 0))
        cap_score = min(15.0, er_beds * 1.5 + icu_beds * 1.5)
        score += cap_score
        reasons.append(
            f"Hospital-reported demo capacity: {er_beds} ER beds, {icu_beds} ICU beds (+{cap_score:.1f} pts)."
        )

        dist_score = max(0.0, 20.0 - (eta_min * 0.7))
        score += dist_score
        reasons.append(f"Distance {dist_km} km, estimated travel {eta_min} min (+{dist_score:.1f} pts).")

        response_seconds = None
        if ref and ref.get("response_at") and ref.get("created_at"):
            t0 = _parse_iso(ref["created_at"])
            t1 = _parse_iso(ref["response_at"])
            if t0 and t1:
                response_seconds = max(0, int((t1 - t0).total_seconds()))
                resp_bonus = max(0.0, 10.0 - (response_seconds / 15.0))
                score += resp_bonus
                reasons.append(f"Responded in {response_seconds}s (+{resp_bonus:.1f} pts).")

        fresh_pts, fresh_reason = _freshness_score(hosp.get("last_updated"))
        score += fresh_pts
        reasons.append(fresh_reason)

        score = round(min(score, 19.9), 1) if not suitable else round(score, 1)

        ranked.append(
            {
                "hospital_id": hosp["hospital_id"],
                "hospital_name": hosp["name"],
                "address": hosp["address"],
                "latitude": hosp["latitude"],
                "longitude": hosp["longitude"],
                "facilities": hosp.get("facilities", []),
                "missing_facilities": missing_facs,
                "suitable": suitable,
                "is_confirmed": is_confirmed,
                "confirmation_label": "CONFIRMED ACCEPTANCE" if is_confirmed else "UNCONFIRMED",
                "referral_id": ref["referral_id"] if ref else None,
                "referral_status": ref_status,
                "emergency_beds": er_beds,
                "icu_beds": icu_beds,
                "hospital_status": hosp.get("status", "UNKNOWN"),
                "distance_km": dist_km,
                "estimated_road_km": eta_info["estimated_road_km"],
                "eta_minutes": eta_min,
                "response_seconds": response_seconds,
                "last_updated": hosp.get("last_updated"),
                "score": score,
                "ranking_reasons": reasons,
                "is_simulated": True,
            }
        )

    ranked.sort(key=lambda r: (not r["suitable"], not r["is_confirmed"], -r["score"], r["eta_minutes"]))
    for idx, item in enumerate(ranked, start=1):
        item["rank"] = idx
    return ranked
