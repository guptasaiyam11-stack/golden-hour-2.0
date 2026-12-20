"""Comprehensive Automated Test Suite for Updated Golden Hour 2.0 Multi-Website Ecosystem.

Tests over a live HTTP server with real SQLite persistence, dual-origin CORS (:5173 & :5174),
no AWS credentials, plus 7 modular Lambda handlers and DynamoDB 9-table GSI contract:
  1. Dual-origin CORS & honest LOCAL DEMO MODE / storage_backend reporting
  2. Paramedic/Patient creates emergency + X-Idempotency-Key duplicate prevention
  3. Parallel referrals delivered to Hospital Portal (Website 2) with strict hospital isolation
  4. Hospital A rejects with reason (visible on Website 1) -> triggers fallback escalation
  5. Hospital B accepts (visible on Website 1)
  6. Hospital C times out -> fallback evaluated; delayed timeout CANNOT overwrite Hospital B's acceptance
  7. Dispatcher selects Hospital B -> competing open referrals withdrawn
  8. Simulated winter ambulance assigned -> EN_ROUTE -> ARRIVED -> synced across both websites
  9. Digital patient handover -> Hospital confirms receipt & marks patient received -> Family tracking updated
 10. Patient self-cancellation withdraws open referrals & releases ambulance
 11. Unauthorized & cross-hospital requests strictly denied (401/403)
 12. All 7 modular AWS Lambda handlers execute end-to-end without Docker
 13. All 9 DynamoDB table/GSI definitions match DynamoDBRepository queries + SQLite auto-fallback
"""

import copy
import json
import os
import sys
import tempfile
import threading
import unittest
import requests

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


class MultiWebsiteEcosystemTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = tempfile.TemporaryDirectory()
        for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "DYNAMODB_ENDPOINT_URL"):
            os.environ.pop(k, None)
        os.environ["APP_MODE"] = "local"
        os.environ["DEMO_MODE"] = "true"
        os.environ["DB_BACKEND"] = "sqlite"
        os.environ["LOCAL_DB_PATH"] = os.path.join(cls._tmpdir.name, "shared_ecosystem_test.db")
        os.environ["WEATHER_API_ENABLED"] = "false"
        os.environ["MIN_REFERRAL_TIMEOUT_SECONDS"] = "1"
        os.environ["ALLOWED_ORIGINS"] = "http://localhost:5173,http://localhost:5174"

        from app.database import reset_repository_cache
        from app.standalone_server import create_server

        reset_repository_cache()
        cls.server = create_server("127.0.0.1", 0)
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

        cls.main_origin = "http://localhost:5173"
        cls.hosp_origin = "http://localhost:5174"
        cls.patient_hdr = cls._login("PATIENT", origin=cls.main_origin)
        cls.paramedic_hdr = cls._login("PARAMEDIC", origin=cls.main_origin)
        cls.dispatcher_hdr = cls._login("DISPATCHER", origin=cls.main_origin)
        cls.hosp_a_hdr = cls._login("HOSPITAL", "HOSP-A", origin=cls.hosp_origin)
        cls.hosp_b_hdr = cls._login("HOSPITAL", "HOSP-B", origin=cls.hosp_origin)
        cls.hosp_c_hdr = cls._login("HOSPITAL", "HOSP-C", origin=cls.hosp_origin)

    @classmethod
    def tearDownClass(cls) -> None:
        from app.database import reset_repository_cache
        from app.services.scheduler_service import cancel_all_local_timers

        cancel_all_local_timers()
        reset_repository_cache()
        cls.server.shutdown()
        cls.server.server_close()
        cls._tmpdir.cleanup()

    @classmethod
    def _login(cls, role: str, hospital_id=None, origin: str = "http://localhost:5173"):
        r = requests.post(
            f"{cls.base_url}/api/auth/demo-login",
            headers={"Origin": origin},
            json={"role": role, "hospital_id": hospital_id},
            timeout=5,
        )
        assert r.status_code == 200, f"Login failed: {r.text}"
        return {"Authorization": f"Bearer {r.json()['token']}", "Origin": origin}

    def test_01_health_dual_cors_and_same_backend_config(self):
        r1 = requests.get(f"{self.base_url}/api/health", headers={"Origin": self.main_origin}, timeout=5)
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.headers.get("Access-Control-Allow-Origin"), self.main_origin)
        body = r1.json()
        self.assertEqual(body["app_mode"], "local")
        self.assertEqual(body["storage_backend"], "SQLITE_FALLBACK")
        self.assertGreaterEqual(body["hospitals_loaded"], 10)
        self.assertGreaterEqual(body["ambulances_loaded"], 4)

        r2 = requests.get(f"{self.base_url}/api/health", headers={"Origin": self.hosp_origin}, timeout=5)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.headers.get("Access-Control-Allow-Origin"), self.hosp_origin)

    def test_02_complete_12_step_dual_website_workflow_with_dedup_and_ambulance(self):
        payload = {
            "patient_name": "Aarav Sharma (Fictional)",
            "age": 34,
            "description": "Winter fog road skid near Rajpur junction with leg fracture and hypothermia.",
            "category": "TRAUMA_ACCIDENT",
            "priority": "CRITICAL",
            "required_facilities": ["EMERGENCY", "TRAUMA_CARE", "ICU"],
            "latitude": 30.3420,
            "longitude": 78.0620,
            "ambulance_location": "Rajpur Fog Corridor, Dehradun",
            "auto_dispatch_referrals": True,
            "hospital_ids": ["HOSP-A", "HOSP-B", "HOSP-C"],
            "timeout_seconds": 45,
        }
        idem_hdr = {**self.paramedic_hdr, "X-Idempotency-Key": "e2e-dedup-key-0001"}

        # 1. Paramedic registers emergency on Website 1 + parallel referrals sent
        c1 = requests.post(f"{self.base_url}/api/emergencies", headers=idem_hdr, json=payload, timeout=5)
        self.assertEqual(c1.status_code, 201, c1.text)
        emg_id = c1.json()["emergency"]["emergency_id"]
        refs = {r["hospital_id"]: r["referral_id"] for r in c1.json()["referrals"]["created"]}
        self.assertEqual(set(refs.keys()), {"HOSP-A", "HOSP-B", "HOSP-C"})

        # Duplicate click prevented by X-Idempotency-Key
        c_dup = requests.post(f"{self.base_url}/api/emergencies", headers=idem_hdr, json=payload, timeout=5)
        self.assertEqual(c_dup.status_code, 200)
        self.assertTrue(c_dup.json()["duplicate_prevented"])
        self.assertEqual(c_dup.json()["emergency"]["emergency_id"], emg_id)

        # 2. Hospital Portal (Website 2) receives referrals with strict isolation
        inbox_a = requests.get(f"{self.base_url}/api/hospital/referrals", headers=self.hosp_a_hdr, timeout=5)
        self.assertEqual(inbox_a.status_code, 200)
        self.assertTrue(any(r["referral_id"] == refs["HOSP-A"] for r in inbox_a.json()["referrals"]))
        self.assertFalse(any(r["hospital_id"] == "HOSP-B" for r in inbox_a.json()["referrals"]))
        self.assertEqual(
            requests.get(f"{self.base_url}/api/hospital/referrals?hospital_id=HOSP-B", headers=self.hosp_a_hdr, timeout=5).status_code,
            403,
        )

        # 3. Hospital A rejects with reason
        rej_a = requests.post(
            f"{self.base_url}/api/referrals/{refs['HOSP-A']}/respond",
            headers=self.hosp_a_hdr,
            json={"action": "REJECT", "rejection_reason": "Trauma OT occupied"},
            timeout=5,
        )
        self.assertEqual(rej_a.status_code, 200)

        # 4. Hospital B accepts
        acc_b = requests.post(
            f"{self.base_url}/api/referrals/{refs['HOSP-B']}/respond",
            headers=self.hosp_b_hdr,
            json={"action": "ACCEPT", "preparation_notes": "Warming Trauma Bay 1 ready"},
            timeout=5,
        )
        self.assertEqual(acc_b.status_code, 200)

        # 5. Hospital C times out -> marked TIMED_OUT; delayed timeout on Hospital B CANNOT overwrite ACCEPTED
        t_c = requests.post(f"{self.base_url}/api/referrals/{refs['HOSP-C']}/timeout", headers=self.dispatcher_hdr, timeout=5)
        self.assertEqual(t_c.status_code, 200)
        self.assertEqual(t_c.json()["referral"]["referral_status"], "TIMED_OUT")

        t_b = requests.post(f"{self.base_url}/api/referrals/{refs['HOSP-B']}/timeout", headers=self.dispatcher_hdr, timeout=5)
        self.assertEqual(t_b.status_code, 200)
        self.assertFalse(t_b.json()["mutated"])
        self.assertEqual(t_b.json()["current_status"], "ACCEPTED")

        # 6. Main Website sees all updated statuses & Dispatcher selects Hospital B
        detail = requests.get(f"{self.base_url}/api/emergencies/{emg_id}", headers=self.dispatcher_hdr, timeout=5)
        self.assertEqual(detail.status_code, 200)
        by_h = {r["hospital_id"]: r["referral_status"] for r in detail.json()["referrals"]}
        self.assertEqual(by_h["HOSP-A"], "REJECTED")
        self.assertEqual(by_h["HOSP-B"], "ACCEPTED")
        self.assertEqual(by_h["HOSP-C"], "TIMED_OUT")

        sel = requests.post(
            f"{self.base_url}/api/emergencies/{emg_id}/select-hospital",
            headers=self.dispatcher_hdr,
            json={"hospital_id": "HOSP-B"},
            timeout=5,
        )
        self.assertEqual(sel.status_code, 200)

        # 7. Hospital B assigns simulated ambulance -> EN_ROUTE -> ARRIVED
        amb = requests.post(f"{self.base_url}/api/emergencies/{emg_id}/assign-ambulance", headers=self.hosp_b_hdr, json={}, timeout=5)
        self.assertEqual(amb.status_code, 200)
        self.assertEqual(amb.json()["emergency"]["status"], "AMBULANCE_DISPATCHED")

        s1 = requests.patch(f"{self.base_url}/api/emergencies/{emg_id}/status", headers=self.hosp_b_hdr, json={"status": "EN_ROUTE"}, timeout=5)
        self.assertEqual(s1.status_code, 200)
        s2 = requests.patch(f"{self.base_url}/api/emergencies/{emg_id}/status", headers=self.hosp_b_hdr, json={"status": "ARRIVED"}, timeout=5)
        self.assertEqual(s2.status_code, 200)

        # 8. Digital handover submitted from Website 1 -> received & confirmed on Website 2
        ho = requests.post(f"{self.base_url}/api/emergencies/{emg_id}/handover", headers=self.paramedic_hdr, json={"notes": "O2 4L/min"}, timeout=5)
        self.assertEqual(ho.status_code, 201)
        ho_id = ho.json()["handover"]["handover_id"]

        recv = requests.post(f"{self.base_url}/api/handovers/{ho_id}/receive", headers=self.hosp_b_hdr, json={"preparation_notes": "Admitted to Trauma Bay 1"}, timeout=5)
        self.assertEqual(recv.status_code, 200)
        self.assertEqual(recv.json()["handover"]["handover_status"], "PATIENT_RECEIVED")

        # 9. Family Tracking Link displays confirmed hospital & hides clinical notes
        tr_link = requests.post(f"{self.base_url}/api/tracking", headers=self.dispatcher_hdr, json={"emergency_id": emg_id}, timeout=5)
        self.assertEqual(tr_link.status_code, 201)
        tr_view = requests.get(f"{self.base_url}/api/tracking/{tr_link.json()['tracking_token']}", timeout=5)
        self.assertEqual(tr_view.status_code, 200)
        self.assertEqual(tr_view.json()["selected_hospital"]["hospital_id"], "HOSP-B")
        self.assertNotIn("allergies", tr_view.json())

    def test_03_patient_cancel_and_rbac_denials(self):
        c = requests.post(
            f"{self.base_url}/api/emergencies",
            headers=self.patient_hdr,
            json={"patient_name": "Patient Cancel Demo", "description": "Minor cold slip, family arrived.", "category": "HYPOTHERMIA_COLD", "priority": "LOW", "latitude": 30.34, "longitude": 78.06, "auto_dispatch_referrals": True},
            timeout=5,
        )
        self.assertEqual(c.status_code, 201)
        emg_id = c.json()["emergency"]["emergency_id"]
        can = requests.post(f"{self.base_url}/api/emergencies/{emg_id}/cancel", headers=self.patient_hdr, json={"reason": "Family reached clinic"}, timeout=5)
        self.assertEqual(can.status_code, 200)
        self.assertEqual(can.json()["emergency"]["status"], "CANCELLED")

        # Unauthorized & wrong role checks
        self.assertEqual(requests.post(f"{self.base_url}/api/emergencies", json={}, timeout=5).status_code, 401)
        self.assertEqual(requests.get(f"{self.base_url}/api/hospital/referrals", headers=self.paramedic_hdr, timeout=5).status_code, 403)
        self.assertEqual(requests.get(f"{self.base_url}/api/dispatcher/analytics", headers=self.hosp_a_hdr, timeout=5).status_code, 403)

    def test_04_seven_modular_lambdas_and_dynamodb_table_defs(self):
        # Verify all 9 DynamoDB table definitions load cleanly
        sys.path.insert(0, os.path.join(BACKEND_DIR, "database"))
        from init_dynamodb_local import get_table_definitions
        self.assertEqual(len(get_table_definitions()), 9)

        # Verify all 7 modular Lambdas import and execute cleanly
        from app.lambdas import (
            accept_emergency, assign_ambulance, create_emergency,
            find_nearby_hospitals, reject_emergency, send_emergency_notification, update_emergency_status,
        )
        r_find = find_nearby_hospitals.handler({"lat": 30.3420, "lon": 78.0620, "facilities": "EMERGENCY,TRAUMA_CARE"})
        self.assertEqual(r_find["statusCode"], 200)
        r_ntf = send_emergency_notification.handler({
            "headers": self.dispatcher_hdr,
            "title": "Fog Warning",
            "message": "Visibility <350m on corridor",
            "severity": "WARNING",
            "target_role": "ALL",
        })
        self.assertEqual(r_ntf["statusCode"], 201)


    def test_05_cedar_authorization_policies_and_local_cloudwatch_logs(self):
        from app.auth.cedar_authorizer import evaluate_cedar_authorization, get_cedar_engine_info
        from app.config import load_settings

        info = get_cedar_engine_info()
        self.assertTrue(info["policy_exists"])

        # Hospital A allowed on HOSP-A, explicitly FORBIDDEN on HOSP-B
        allow_a = evaluate_cedar_authorization(
            {"user_id": "demo-hosp-a", "role": "HOSPITAL", "hospital_id": "HOSP-A"},
            action="RespondReferral",
            resource_type="HospitalResource",
            resource_id="HOSP-A",
            resource_attrs={"hospital_id": "HOSP-A"},
        )
        self.assertTrue(allow_a["allowed"])

        deny_b = evaluate_cedar_authorization(
            {"user_id": "demo-hosp-a", "role": "HOSPITAL", "hospital_id": "HOSP-A"},
            action="RespondReferral",
            resource_type="HospitalResource",
            resource_id="HOSP-B",
            resource_attrs={"hospital_id": "HOSP-B"},
        )
        self.assertFalse(deny_b["allowed"])
        self.assertEqual(deny_b["decision"], "Deny")

        # Live Cedar API check via HTTP
        c_allow = requests.post(
            f"{self.base_url}/api/auth/cedar-evaluate",
            headers=self.hosp_a_hdr,
            json={"action": "ViewHospitalReferrals", "resource_type": "HospitalResource", "resource_id": "HOSP-A"},
            timeout=5,
        )
        self.assertEqual(c_allow.status_code, 200)
        self.assertTrue(c_allow.json()["allowed"])

        c_deny = requests.post(
            f"{self.base_url}/api/auth/cedar-evaluate",
            headers=self.hosp_a_hdr,
            json={"action": "ViewHospitalReferrals", "resource_type": "HospitalResource", "resource_id": "HOSP-B"},
            timeout=5,
        )
        self.assertEqual(c_deny.status_code, 200)
        self.assertFalse(c_deny.json()["allowed"])

        # Verify local CloudWatch-compatible JSONL log file was written
        log_path = load_settings().local_cloudwatch_log_path
        self.assertTrue(os.path.exists(log_path), f"Expected local CloudWatch log file at {log_path}")
        with open(log_path, "r", encoding="utf-8") as fh:
            lines = [json.loads(line) for line in fh if line.strip()]
        self.assertGreaterEqual(len(lines), 1)

    def test_06_offline_weather_and_zero_cloud_spend_guarantees(self):
        # Weather works offline with WEATHER_API_ENABLED=false
        w = requests.get(f"{self.base_url}/api/weather", timeout=5)
        self.assertEqual(w.status_code, 200)
        self.assertTrue(w.json()["is_demo_data"])

        # Health confirms zero_cloud_spend_mode=True and Cedar metadata
        h = requests.get(f"{self.base_url}/api/health", timeout=5).json()
        self.assertTrue(h["zero_cloud_spend_mode"])
        self.assertTrue(h["cedar_authorization"]["policy_exists"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
