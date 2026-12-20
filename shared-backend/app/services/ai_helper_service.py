"""Optional AI & rule-based text structuring helper for emergency intake."""

import json
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List

from app.config import Settings


def _rule_based_extract(text: str) -> Dict[str, Any]:
    lower = text.lower()
    age = None
    age_match = re.search(r"(?:age\s*[:=]?\s*(\d{1,3})|(\d{1,3})\s*(?:year|yr|yo|y/o))", lower)
    if age_match:
        val = int(age_match.group(1) or age_match.group(2))
        if 0 <= val <= 120:
            age = val

    suggested_category = "GENERAL_EMERGENCY"
    suggested_facilities: List[str] = ["EMERGENCY"]
    if any(k in lower for k in ("accident", "crash", "fracture", "skid", "collision", "bleed", "trauma", "fall")):
        suggested_category = "TRAUMA_ACCIDENT"
        suggested_facilities = ["EMERGENCY", "TRAUMA_CARE", "ICU"]
    elif any(k in lower for k in ("chest pain", "heart", "cardiac", "palpitation")):
        suggested_category = "CARDIAC"
        suggested_facilities = ["EMERGENCY", "CARDIOLOGY", "ICU"]
    elif any(k in lower for k in ("stroke", "seizure", "unconscious", "slurred", "neuro")):
        suggested_category = "NEUROLOGICAL"
        suggested_facilities = ["EMERGENCY", "NEUROLOGY", "ICU"]
    elif any(k in lower for k in ("hypothermia", "freezing", "cold wave", "frostbite", "shivering")):
        suggested_category = "HYPOTHERMIA_COLD"
        suggested_facilities = ["EMERGENCY", "COLD_TRAUMA_WARMING", "ICU"]
    elif any(k in lower for k in ("child", "infant", "baby", "pediatric", "kid")):
        suggested_category = "PEDIATRIC"
        suggested_facilities = ["EMERGENCY", "PEDIATRIC_EMERGENCY"]
    elif any(k in lower for k in ("breathing", "asthma", "oxygen", "breathless")):
        suggested_category = "RESPIRATORY"
        suggested_facilities = ["EMERGENCY", "ICU"]

    if any(k in lower for k in ("cold", "fog", "hypothermia", "shivering")) and "COLD_TRAUMA_WARMING" not in suggested_facilities:
        suggested_facilities.append("COLD_TRAUMA_WARMING")

    allergies = "None mentioned"
    allergy_match = re.search(r"allerg(?:y|ic)\s*(?:to)?\s*([a-zA-Z0-9,\s-]{2,40})", text, flags=re.IGNORECASE)
    if allergy_match:
        allergies = allergy_match.group(1).strip(" .,;")

    compact_summary = " ".join(text.strip().split())
    if len(compact_summary) > 220:
        compact_summary = compact_summary[:217].rsplit(" ", 1)[0] + "..."

    return {
        "mode": "RULE_BASED_DEMO_FALLBACK",
        "summary": compact_summary,
        "extracted_fields": {
            "age": age,
            "suggested_category": suggested_category,
            "suggested_facilities": suggested_facilities,
            "allergies_detected": allergies,
        },
        "safety_disclaimer": (
            "Non-clinical text helper only. Does NOT diagnose patients, assign clinical severity, "
            "or select hospitals. Paramedic/dispatcher must verify all fields."
        ),
    }


def summarize_and_extract(text: str, settings: Settings) -> Dict[str, Any]:
    cleaned = (text or "").strip()
    if len(cleaned) < 5:
        raise ValueError("Provide at least 5 characters of emergency description to structure.")

    if settings.llm_api_url and settings.llm_api_key and not settings.demo_mode:
        try:
            body = json.dumps(
                {
                    "model": settings.llm_model,
                    "temperature": 0.1,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You summarize paramedic dispatch notes into JSON with keys: "
                                "summary (string <= 200 chars), age (int or null), "
                                "suggested_category (one of TRAUMA_ACCIDENT, CARDIAC, NEUROLOGICAL, "
                                "HYPOTHERMIA_COLD, RESPIRATORY, PEDIATRIC, GENERAL_EMERGENCY), "
                                "allergies_detected (string). Never diagnose or prescribe treatment."
                            ),
                        },
                        {"role": "user", "content": cleaned},
                    ],
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                settings.llm_api_url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {settings.llm_api_key}",
                },
            )
            with urllib.request.urlopen(req, timeout=6.0) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            content = raw["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            fallback = _rule_based_extract(cleaned)
            return {
                "mode": "OPTIONAL_LLM_ASSIST",
                "summary": parsed.get("summary") or fallback["summary"],
                "extracted_fields": {
                    "age": parsed.get("age", fallback["extracted_fields"]["age"]),
                    "suggested_category": parsed.get(
                        "suggested_category", fallback["extracted_fields"]["suggested_category"]
                    ),
                    "suggested_facilities": fallback["extracted_fields"]["suggested_facilities"],
                    "allergies_detected": parsed.get(
                        "allergies_detected", fallback["extracted_fields"]["allergies_detected"]
                    ),
                },
                "safety_disclaimer": fallback["safety_disclaimer"],
            }
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, OSError):
            pass

    return _rule_based_extract(cleaned)
