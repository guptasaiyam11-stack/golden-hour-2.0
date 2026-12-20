#!/usr/bin/env python3
"""Direct Python local AWS Lambda test runner (NO Docker required!)."""

import argparse, json, os, sys, uuid
from dataclasses import dataclass

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.join(ROOT_DIR, "shared-backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

os.environ.setdefault("APP_ENV", "local_demo")
os.environ.setdefault("DEMO_MODE", "true")
os.environ.setdefault("DB_BACKEND", "auto")
os.environ.setdefault("DYNAMODB_ENDPOINT_URL", "http://localhost:8001")
os.environ.setdefault("AWS_DEFAULT_REGION", "ap-south-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "fakeMyKeyId")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "fakeSecretAccessKey")

from app.config import load_settings
from app.database import get_repository
from app.lambdas import (
    accept_emergency, assign_ambulance, create_emergency,
    find_nearby_hospitals, reject_emergency, send_emergency_notification, update_emergency_status,
)
from app.auth.rbac import create_demo_token
from app.services.scheduler_service import cancel_all_local_timers
from app.utils.seed_data import get_sample_ambulances, get_sample_hospitals, get_sample_patients


@dataclass
class LocalLambdaContext:
    function_name: str
    aws_request_id: str
    memory_limit_in_mb: int = 256
    invoked_function_arn: str = "arn:aws:lambda:ap-south-1:000000000000:function:local-non-docker"
    def get_remaining_time_in_millis(self) -> int: return 25000


LAMBDA_REGISTRY = {
    "CreateEmergency": create_emergency.handler,
    "FindNearbyHospitals": find_nearby_hospitals.handler,
    "AcceptEmergency": accept_emergency.handler,
    "RejectEmergency": reject_emergency.handler,
    "AssignAmbulance": assign_ambulance.handler,
    "UpdateEmergencyStatus": update_emergency_status.handler,
    "SendEmergencyNotification": send_emergency_notification.handler,
}


def _ensure_seeded():
    db = get_repository(load_settings())
    if not db.list_hospitals():
        for h in get_sample_hospitals(): db.put_hospital(h)
    if not db.list_ambulances():
        for a in get_sample_ambulances(): db.put_ambulance(a)
    if not db.list_patients():
        for p in get_sample_patients(): db.put_patient(p)


def run_all_seven_lambdas() -> None:
    _ensure_seeded()
    settings = load_settings()
    db = get_repository(settings)
    print(f"=== 7-Lambda Local Runner (Storage: {getattr(db, 'storage_backend', 'UNKNOWN')}, No Docker) ===")
    patient_tok = create_demo_token("PATIENT", settings)["token"]
    disp_tok = create_demo_token("DISPATCHER", settings)["token"]
    hosp_a_tok = create_demo_token("HOSPITAL", settings, hospital_id="HOSP-A")["token"]
    hosp_c_tok = create_demo_token("HOSPITAL", settings, hospital_id="HOSP-C")["token"]

    def _call(name, ev):
        r = LAMBDA_REGISTRY[name](ev, LocalLambdaContext(name, f"local-{uuid.uuid4().hex[:8]}"))
        print(f"  [{r['statusCode']}] {name}")
        return r["statusCode"], json.loads(r.get("body") or "{}")

    c1, d1 = _call("FindNearbyHospitals", {"lat": 30.3420, "lon": 78.0620, "facilities": "EMERGENCY,TRAUMA_CARE,ICU"})
    assert c1 == 200 and d1["count"] >= 3
    c2, d2 = _call("CreateEmergency", {"headers": {"Authorization": f"Bearer {patient_tok}", "X-Idempotency-Key": f"cli-{uuid.uuid4().hex[:8]}"}, "patient_name": "Aarav Sharma (Fictional)", "age": 34, "category": "TRAUMA_ACCIDENT", "priority": "CRITICAL", "description": "Winter fog road skid needing trauma & ICU.", "required_facilities": ["EMERGENCY", "TRAUMA_CARE", "ICU"], "latitude": 30.3420, "longitude": 78.0620, "auto_dispatch_referrals": True, "hospital_ids": ["HOSP-A", "HOSP-B", "HOSP-C"], "timeout_seconds": 45})
    assert c2 == 201
    emg_id = d2["emergency"]["emergency_id"]
    refs = {r["hospital_id"]: r["referral_id"] for r in d2["referrals"]["created"]}
    c3, _ = _call("RejectEmergency", {"headers": {"Authorization": f"Bearer {hosp_a_tok}"}, "pathParameters": {"referral_id": refs["HOSP-A"]}, "rejection_reason": "Trauma bays occupied"})
    assert c3 == 200
    c4, _ = _call("AcceptEmergency", {"headers": {"Authorization": f"Bearer {hosp_c_tok}"}, "pathParameters": {"referral_id": refs["HOSP-C"]}, "preparation_notes": "Bay 1 ready"})
    assert c4 == 200
    c5, _ = _call("AssignAmbulance", {"headers": {"Authorization": f"Bearer {hosp_c_tok}"}, "pathParameters": {"emergency_id": emg_id}})
    assert c5 == 200
    c6, _ = _call("UpdateEmergencyStatus", {"headers": {"Authorization": f"Bearer {disp_tok}"}, "pathParameters": {"emergency_id": emg_id}, "status": "EN_ROUTE"})
    assert c6 == 200
    c7, _ = _call("SendEmergencyNotification", {"headers": {"Authorization": f"Bearer {disp_tok}"}, "title": "Winter Fog Delay Warning", "message": f"{emg_id}: dense fog +5m buffer.", "severity": "WARNING", "target_role": "ALL", "emergency_id": emg_id})
    assert c7 == 201
    cancel_all_local_timers()
    print(f"[PASS] All 7 Lambda handlers verified end-to-end for {emg_id}.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--all", action="store_true")
    p.add_argument("--function", choices=sorted(LAMBDA_REGISTRY.keys()))
    p.add_argument("--event")
    args = p.parse_args()
    if args.function and args.event:
        _ensure_seeded()
        with open(args.event, "r", encoding="utf-8") as fh:
            ev = json.load(fh)
        r = LAMBDA_REGISTRY[args.function](ev, LocalLambdaContext(args.function, f"local-{uuid.uuid4().hex[:8]}"))
        print(f"Status: {r['statusCode']}\n{r['body']}")
    else:
        run_all_seven_lambdas()
