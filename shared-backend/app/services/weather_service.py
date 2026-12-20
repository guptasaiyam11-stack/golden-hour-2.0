"""Winter Emergency Intelligence service using Open-Meteo API with DEMO fallback."""

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List

from app.config import Settings
from app.utils.http_utils import utc_now_iso

WMO_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snowfall",
    73: "Moderate snowfall",
    75: "Heavy snowfall",
    77: "Snow grains",
    85: "Slight snow showers",
    86: "Heavy snow showers",
}


def _build_advisories(temp_c: float, weather_code: int, visibility_m: float, wind_kmh: float) -> Dict[str, Any]:
    alerts: List[Dict[str, str]] = []
    fog_reported = weather_code in {45, 48} or visibility_m < 1000
    cold_wave = temp_c <= 4.0

    if fog_reported:
        alerts.append(
            {
                "type": "FOG_VISIBILITY",
                "severity": "HIGH" if visibility_m < 400 else "MODERATE",
                "title": "Low Visibility / Fog Condition Reported",
                "message": (
                    f"Weather source reports visibility near {int(visibility_m)}m. "
                    "Dispatchers should account for potential travel delays and confirm local ground conditions."
                ),
            }
        )
    if cold_wave:
        alerts.append(
            {
                "type": "COLD_WAVE",
                "severity": "HIGH" if temp_c <= 2.0 else "MODERATE",
                "title": "Cold-Wave Temperature Advisory",
                "message": (
                    f"Ambient temperature is {temp_c:.1f}°C. Prepare hypothermia warming blankets "
                    "and prioritize hospitals with warming facilities when appropriate."
                ),
            }
        )
    if weather_code in {71, 73, 75, 77, 85, 86}:
        alerts.append(
            {
                "type": "SNOWFALL",
                "severity": "HIGH",
                "title": "Snowfall Reported by Weather Source",
                "message": "Snowfall may slow ambulance transit. Confirm route passability with local authorities.",
            }
        )
    if not alerts:
        alerts.append(
            {
                "type": "WINTER_MONITORING",
                "severity": "INFO",
                "title": "Standard Winter Monitoring Active",
                "message": "No severe fog or cold-wave threshold met in weather feed; continue normal winter precautions.",
            }
        )

    if fog_reported and cold_wave:
        route_risk = "ELEVATED_WINTER_CAUTION"
        eta_factor = 1.35
    elif fog_reported or cold_wave or wind_kmh > 35:
        route_risk = "MODERATE_WINTER_CAUTION"
        eta_factor = 1.20
    else:
        route_risk = "NORMAL_WEATHER_FEED"
        eta_factor = 1.05

    return {
        "fog_reported_by_source": fog_reported,
        "cold_wave_advisory": cold_wave,
        "route_risk_indicator": route_risk,
        "suggested_eta_factor": eta_factor,
        "alerts": alerts,
    }


def _demo_weather_payload(lat: float, lon: float, reason: str) -> Dict[str, Any]:
    temp_c = 3.2
    weather_code = 45
    visibility_m = 320.0
    wind_kmh = 11.4
    advisory = _build_advisories(temp_c, weather_code, visibility_m, wind_kmh)
    return {
        "data_source": "DEMO_SAMPLE_WEATHER",
        "is_demo_data": True,
        "fallback_reason": reason,
        "location": {"latitude": lat, "longitude": lon, "label": "Dehradun Winter Corridor (Sample)"},
        "observed_at": utc_now_iso(),
        "temperature_c": temp_c,
        "feels_like_c": 0.8,
        "humidity_pct": 94,
        "wind_speed_kmh": wind_kmh,
        "visibility_meters": visibility_m,
        "weather_code": weather_code,
        "condition": WMO_CODES[weather_code],
        **advisory,
        "disclaimer": (
            "DEMO SAMPLE WEATHER DATA shown because live weather API was unavailable or disabled. "
            "Weather indicators are informational only and do not verify real-time road safety."
        ),
    }


def get_winter_weather(lat: float, lon: float, settings: Settings, force_demo: bool = False) -> Dict[str, Any]:
    if force_demo or not settings.weather_api_enabled:
        return _demo_weather_payload(lat, lon, "Demo weather mode selected.")

    params = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m",
            "hourly": "visibility",
            "forecast_days": 1,
            "timezone": "auto",
        }
    )
    url = f"{settings.open_meteo_url}?{params}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "GoldenHour2.0-Hackathon/1.0"})
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        current = data.get("current") or {}
        hourly_vis = (data.get("hourly") or {}).get("visibility") or []
        temp_c = float(current.get("temperature_2m", 6.0))
        feels_c = float(current.get("apparent_temperature", temp_c))
        humidity = int(current.get("relative_humidity_2m", 75))
        wind_kmh = float(current.get("wind_speed_10m", 8.0))
        weather_code = int(current.get("weather_code", 0))
        visibility_m = float(hourly_vis[0]) if hourly_vis else 5000.0
        advisory = _build_advisories(temp_c, weather_code, visibility_m, wind_kmh)
        return {
            "data_source": "OPEN_METEO_LIVE",
            "is_demo_data": False,
            "location": {"latitude": lat, "longitude": lon, "timezone": data.get("timezone", "UTC")},
            "observed_at": current.get("time") or utc_now_iso(),
            "temperature_c": temp_c,
            "feels_like_c": feels_c,
            "humidity_pct": humidity,
            "wind_speed_kmh": wind_kmh,
            "visibility_meters": visibility_m,
            "weather_code": weather_code,
            "condition": WMO_CODES.get(weather_code, f"Weather code {weather_code}"),
            **advisory,
            "disclaimer": (
                "Live meteorological data from Open-Meteo. Weather indicators are informational only "
                "and do not certify road passability or replace field visibility checks."
            ),
        }
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, OSError) as exc:
        return _demo_weather_payload(lat, lon, f"Open-Meteo unreachable ({exc.__class__.__name__}); using DEMO data.")
