"""FastAPI Application Entrypoint for Golden Hour 2.0 Shared Backend.

Run locally with Uvicorn:
    uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

Interactive OpenAPI docs available at:
    http://localhost:8000/docs
"""

import json
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import load_settings
from app.core_router import dispatch_request
from app.database import get_repository
from app.schemas.contracts import (
    AIExtractRequest,
    AssignAmbulanceRequest,
    CancelEmergencyRequest,
    EmergencyStatusUpdateRequest,
    NotificationSendRequest,
    PatientCreateRequest,
    CloseReferralsRequest,
    DemoLoginRequest,
    EmergencyCreateRequest,
    HandoverConfirmRequest,
    HandoverCreateRequest,
    HospitalAvailabilityUpdateRequest,
    ReferralCreateRequest,
    ReferralRespondRequest,
    SelectHospitalRequest,
    TrackingCreateRequest,
    WinterDemoRequest,
)

settings = load_settings()

app = FastAPI(
    title="Golden Hour 2.0 – Shared Emergency & Hospital Coordination API",
    version="2.0.0",
    description=(
        "Single source of truth backend serving both Website 1 (Golden Hour Main Platform) "
        "and Website 2 (Golden Hour Hospital Portal). Supports APP_MODE=local (SQLite) and APP_MODE=cloud (AWS)."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup_seed() -> None:
    get_repository(load_settings())


def _forward(request: Request, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> JSONResponse:
    event = {
        "rawPath": path,
        "httpMethod": method,
        "headers": dict(request.headers),
        "queryStringParameters": dict(request.query_params),
        "body": json.dumps(body) if body is not None else "",
        "requestContext": {"http": {"method": method, "path": path}},
    }
    resp = dispatch_request(event)
    payload = json.loads(resp["body"]) if resp.get("body") else {}
    return JSONResponse(status_code=int(resp["statusCode"]), content=payload)


# --- Health & Auth ---
@app.get("/api/health", tags=["System"])
@app.get("/health", tags=["System"], include_in_schema=False)
def health(request: Request):
    return _forward(request, "GET", "/api/health")


@app.post("/api/auth/demo-login", tags=["Auth"])
def demo_login(payload: DemoLoginRequest, request: Request):
    return _forward(request, "POST", "/api/auth/demo-login", payload.model_dump(exclude_none=True))


@app.get("/api/auth/me", tags=["Auth"])
def auth_me(request: Request):
    return _forward(request, "GET", "/api/auth/me")


@app.get("/api/notifications", tags=["Notifications"])
def list_notifications(request: Request):
    return _forward(request, "GET", "/api/notifications")


@app.get("/api/audit-logs", tags=["Audit"])
def list_audit_logs(request: Request):
    return _forward(request, "GET", "/api/audit-logs")


@app.post("/api/demo/winter-fog-scenario", tags=["Demo"])
def winter_fog_demo(payload: WinterDemoRequest, request: Request):
    return _forward(request, "POST", "/api/demo/winter-fog-scenario", payload.model_dump())


# --- Emergencies (Website 1) ---
@app.post("/api/emergencies", tags=["Emergencies"])
def create_emergency(payload: EmergencyCreateRequest, request: Request):
    return _forward(request, "POST", "/api/emergencies", payload.model_dump(exclude_none=True))


@app.get("/api/emergencies", tags=["Emergencies"])
def list_emergencies(request: Request):
    return _forward(request, "GET", "/api/emergencies")


@app.get("/api/emergencies/{emergency_id}", tags=["Emergencies"])
def get_emergency(emergency_id: str, request: Request):
    return _forward(request, "GET", f"/api/emergencies/{emergency_id}")


@app.post("/api/emergencies/{emergency_id}/refer", tags=["Referrals"])
def refer_emergency(emergency_id: str, payload: ReferralCreateRequest, request: Request):
    return _forward(request, "POST", f"/api/emergencies/{emergency_id}/refer", payload.model_dump(exclude_none=True))


@app.get("/api/emergencies/{emergency_id}/referrals", tags=["Referrals"])
def get_emergency_referrals(emergency_id: str, request: Request):
    return _forward(request, "GET", f"/api/emergencies/{emergency_id}/referrals")


@app.get("/api/emergencies/{emergency_id}/ranking", tags=["Emergencies"])
def get_emergency_ranking(emergency_id: str, request: Request):
    return _forward(request, "GET", f"/api/emergencies/{emergency_id}/ranking")


@app.post("/api/emergencies/{emergency_id}/select-hospital", tags=["Emergencies"])
def select_hospital(emergency_id: str, payload: SelectHospitalRequest, request: Request):
    return _forward(request, "POST", f"/api/emergencies/{emergency_id}/select-hospital", payload.model_dump())


@app.post("/api/emergencies/{emergency_id}/close-referrals", tags=["Referrals"])
def close_referrals(emergency_id: str, payload: CloseReferralsRequest, request: Request):
    return _forward(request, "POST", f"/api/emergencies/{emergency_id}/close-referrals", payload.model_dump())


@app.get("/api/emergencies/{emergency_id}/tracking", tags=["Tracking"])
def get_emergency_tracking(emergency_id: str, request: Request):
    return _forward(request, "GET", f"/api/emergencies/{emergency_id}/tracking")


@app.post("/api/emergencies/{emergency_id}/handover", tags=["Handover"])
def create_emergency_handover(emergency_id: str, payload: HandoverCreateRequest, request: Request):
    return _forward(request, "POST", f"/api/emergencies/{emergency_id}/handover", payload.model_dump(exclude_none=True))


@app.get("/api/emergencies/{emergency_id}/handover", tags=["Handover"])
def get_emergency_handover(emergency_id: str, request: Request):
    return _forward(request, "GET", f"/api/emergencies/{emergency_id}/handover")


# --- Hospitals & Hospital Portal (Website 2) ---
@app.get("/api/hospitals", tags=["Hospitals"])
def list_hospitals(request: Request):
    return _forward(request, "GET", "/api/hospitals")


@app.get("/api/hospitals/{hospital_id}", tags=["Hospitals"])
def get_hospital(hospital_id: str, request: Request):
    return _forward(request, "GET", f"/api/hospitals/{hospital_id}")


@app.patch("/api/hospitals/{hospital_id}/availability", tags=["Hospital Portal"])
@app.put("/api/hospitals/{hospital_id}/availability", tags=["Hospital Portal"], include_in_schema=False)
def update_availability(hospital_id: str, payload: HospitalAvailabilityUpdateRequest, request: Request):
    return _forward(request, "PATCH", f"/api/hospitals/{hospital_id}/availability", payload.model_dump(exclude_none=True))


@app.get("/api/hospital/referrals", tags=["Hospital Portal"])
def hospital_referrals(request: Request):
    return _forward(request, "GET", "/api/hospital/referrals")


@app.get("/api/hospital/handovers", tags=["Hospital Portal"])
def hospital_handovers(request: Request):
    return _forward(request, "GET", "/api/hospital/handovers")


@app.get("/api/hospital/analytics", tags=["Analytics"])
def hospital_analytics(request: Request):
    return _forward(request, "GET", "/api/hospital/analytics")


# --- Referrals & Handovers ---
@app.post("/api/referrals", tags=["Referrals"])
def create_referrals(payload: ReferralCreateRequest, request: Request):
    return _forward(request, "POST", "/api/referrals", payload.model_dump(exclude_none=True))


@app.get("/api/referrals", tags=["Referrals"])
def list_referrals(request: Request):
    return _forward(request, "GET", "/api/referrals")


@app.post("/api/referrals/{referral_id}/respond", tags=["Hospital Portal"])
def respond_referral(referral_id: str, payload: ReferralRespondRequest, request: Request):
    return _forward(request, "POST", f"/api/referrals/{referral_id}/respond", payload.model_dump(exclude_none=True))


@app.post("/api/referrals/{referral_id}/timeout", tags=["Referrals"])
def trigger_timeout(referral_id: str, request: Request):
    return _forward(request, "POST", f"/api/referrals/{referral_id}/timeout")


@app.post("/api/handovers", tags=["Handover"])
def submit_handover(payload: HandoverCreateRequest, request: Request):
    return _forward(request, "POST", "/api/handovers", payload.model_dump(exclude_none=True))


@app.post("/api/handovers/{handover_id}/confirm", tags=["Hospital Portal"])
def confirm_handover(handover_id: str, payload: HandoverConfirmRequest, request: Request):
    return _forward(request, "POST", f"/api/handovers/{handover_id}/confirm", payload.model_dump(exclude_none=True))


@app.post("/api/handovers/{handover_id}/receive", tags=["Hospital Portal"])
def receive_patient(handover_id: str, payload: HandoverConfirmRequest, request: Request):
    return _forward(request, "POST", f"/api/handovers/{handover_id}/receive", payload.model_dump(exclude_none=True))


# --- Family Tracking, Weather, Analytics, AI Assist ---
@app.post("/api/tracking", tags=["Family Tracking"])
def create_tracking_link(payload: TrackingCreateRequest, request: Request):
    return _forward(request, "POST", "/api/tracking", payload.model_dump())


@app.get("/api/tracking/{token}", tags=["Family Tracking"])
def get_tracking_by_token(token: str, request: Request):
    return _forward(request, "GET", f"/api/tracking/{token}")


@app.get("/api/dispatcher/analytics", tags=["Analytics"])
def dispatcher_analytics(request: Request):
    return _forward(request, "GET", "/api/dispatcher/analytics")


@app.get("/api/analytics", tags=["Analytics"])
def general_analytics(request: Request):
    return _forward(request, "GET", "/api/analytics")


@app.get("/api/weather", tags=["Winter Intelligence"])
def weather(request: Request):
    return _forward(request, "GET", "/api/weather")


@app.post("/api/ai/extract", tags=["AI Helper"])
def ai_extract(payload: AIExtractRequest, request: Request):
    return _forward(request, "POST", "/api/ai/extract", payload.model_dump())


# --- Ambulances, Status Transitions, Cancellation, Patients & Direct Accept/Reject ---
@app.get("/api/ambulances", tags=["Ambulances"])
def list_ambulances(request: Request):
    return _forward(request, "GET", "/api/ambulances")


@app.post("/api/emergencies/{emergency_id}/assign-ambulance", tags=["Ambulances"])
def assign_ambulance(emergency_id: str, payload: AssignAmbulanceRequest, request: Request):
    return _forward(request, "POST", f"/api/emergencies/{emergency_id}/assign-ambulance", payload.model_dump(exclude_none=True))


@app.patch("/api/emergencies/{emergency_id}/status", tags=["Emergencies"])
def update_emergency_status(emergency_id: str, payload: EmergencyStatusUpdateRequest, request: Request):
    return _forward(request, "PATCH", f"/api/emergencies/{emergency_id}/status", payload.model_dump(exclude_none=True))


@app.post("/api/emergencies/{emergency_id}/cancel", tags=["Emergencies"])
def cancel_emergency(emergency_id: str, payload: CancelEmergencyRequest, request: Request):
    return _forward(request, "POST", f"/api/emergencies/{emergency_id}/cancel", payload.model_dump(exclude_none=True))


@app.delete("/api/emergencies/{emergency_id}", tags=["Emergencies"])
def delete_emergency(emergency_id: str, request: Request):
    return _forward(request, "DELETE", f"/api/emergencies/{emergency_id}")


@app.post("/api/referrals/{referral_id}/accept", tags=["Hospital Portal"])
def accept_referral_direct(referral_id: str, request: Request):
    return _forward(request, "POST", f"/api/referrals/{referral_id}/accept", {})


@app.post("/api/referrals/{referral_id}/reject", tags=["Hospital Portal"])
def reject_referral_direct(referral_id: str, payload: ReferralRespondRequest, request: Request):
    return _forward(request, "POST", f"/api/referrals/{referral_id}/reject", payload.model_dump(exclude_none=True))


@app.post("/api/notifications/send", tags=["Notifications"])
def send_notification(payload: NotificationSendRequest, request: Request):
    return _forward(request, "POST", "/api/notifications/send", payload.model_dump(exclude_none=True))


@app.get("/api/patients", tags=["Patients"])
def list_patients(request: Request):
    return _forward(request, "GET", "/api/patients")


@app.post("/api/patients", tags=["Patients"])
def create_patient(payload: PatientCreateRequest, request: Request):
    return _forward(request, "POST", "/api/patients", payload.model_dump(exclude_none=True))


@app.post("/api/auth/cedar-evaluate", tags=["Auth & Cedar"])
async def cedar_evaluate(request: Request):
    body = await request.json()
    return _forward(request, "POST", "/api/auth/cedar-evaluate", body)
