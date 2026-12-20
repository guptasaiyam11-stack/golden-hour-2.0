"""Distance (Haversine) and basic winter-aware ETA estimation service.

Note: ETA is a straight-line road-factor heuristic for hackathon demonstration,
not a certified live-traffic ambulance routing guarantee.
"""

import math
from typing import Dict


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return round(r * c, 2)


def estimate_travel_eta(distance_km: float, winter_fog_factor: float = 1.25) -> Dict[str, object]:
    road_km = round(max(0.3, distance_km * 1.30), 2)
    effective_speed_kmh = max(15.0, 34.0 / max(1.0, winter_fog_factor))
    eta_minutes = max(3, int(math.ceil((road_km / effective_speed_kmh) * 60.0)))
    return {
        "straight_line_km": distance_km,
        "estimated_road_km": road_km,
        "eta_minutes": eta_minutes,
        "eta_disclaimer": "Estimated heuristic ETA for demo; verify with live ambulance navigation.",
    }
