"""Winter weather intelligence handler."""

from typing import Any, Dict

from app.config import Settings
from app.models.domain import ValidationError, validate_coordinates
from app.services.weather_service import get_winter_weather
from app.utils.http_utils import error_response, json_response


def handle_get_weather(event: Dict[str, Any], settings: Settings) -> Dict[str, Any]:
    try:
        qs = event.get("queryStringParameters") or {}
        lat, lon = validate_coordinates(qs.get("lat", 30.3420), qs.get("lon", 78.0620))
        force_demo = str(qs.get("demo", "false")).strip().lower() in {"1", "true", "yes"}
        weather = get_winter_weather(lat, lon, settings, force_demo=force_demo)
        return json_response(200, weather, settings)
    except ValidationError as exc:
        return error_response(400, str(exc), "VALIDATION_ERROR", settings=settings)
