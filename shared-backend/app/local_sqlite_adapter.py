"""Thread-safe SQLite local storage adapter for LOCAL_DEMO mode.

Clearly separated from AWS DynamoDB adapter. Supports atomic conditional
updates and unique referral constraints so timeout concurrency and duplicate
prevention behave consistently with DynamoDB.
"""

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.database_base import BaseRepository


class LocalSQLiteRepository(BaseRepository):
    storage_backend = "SQLITE_FALLBACK"
    def __init__(self, db_path: str):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS emergencies (
                    emergency_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    data TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_emergencies_status ON emergencies(status);

                CREATE TABLE IF NOT EXISTS hospitals (
                    hospital_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    data TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS referrals (
                    referral_id TEXT PRIMARY KEY,
                    emergency_id TEXT NOT NULL,
                    hospital_id TEXT NOT NULL,
                    referral_status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    data TEXT NOT NULL,
                    UNIQUE(emergency_id, hospital_id)
                );
                CREATE INDEX IF NOT EXISTS idx_referrals_emergency ON referrals(emergency_id);
                CREATE INDEX IF NOT EXISTS idx_referrals_hospital ON referrals(hospital_id);

                CREATE TABLE IF NOT EXISTS handovers (
                    handover_id TEXT PRIMARY KEY,
                    emergency_id TEXT NOT NULL,
                    hospital_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    data TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_handovers_emergency ON handovers(emergency_id);
                CREATE INDEX IF NOT EXISTS idx_handovers_hospital ON handovers(hospital_id);

                CREATE TABLE IF NOT EXISTS tracking (
                    tracking_token_hash TEXT PRIMARY KEY,
                    emergency_id TEXT NOT NULL,
                    expires_at INTEGER NOT NULL,
                    data TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_tracking_emergency ON tracking(emergency_id);

                CREATE TABLE IF NOT EXISTS notifications (
                    notification_id TEXT PRIMARY KEY,
                    target_role TEXT,
                    target_hospital_id TEXT,
                    created_at TEXT NOT NULL,
                    data TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_logs (
                    audit_id TEXT PRIMARY KEY,
                    entity_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    data TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_logs(entity_id);
                CREATE TABLE IF NOT EXISTS patients (patient_id TEXT PRIMARY KEY, created_at TEXT NOT NULL, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS ambulances (ambulance_id TEXT PRIMARY KEY, status TEXT NOT NULL, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS idempotency_keys (idem_key TEXT PRIMARY KEY, emergency_id TEXT NOT NULL, created_at TEXT NOT NULL);
                """
            )

    def reset_all_data(self) -> None:
        with self._lock, self._connect() as conn:
            for tbl in ("emergencies", "hospitals", "referrals", "handovers", "tracking", "notifications", "audit_logs", "patients", "ambulances", "idempotency_keys"):
                conn.execute(f"DELETE FROM {tbl}")

    # --- Emergencies ---
    def put_emergency(self, item: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO emergencies (emergency_id, status, created_at, data) VALUES (?, ?, ?, ?)",
                (item["emergency_id"], item["status"], item["created_at"], json.dumps(item)),
            )
        return item

    def get_emergency(self, emergency_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data FROM emergencies WHERE emergency_id = ?", (emergency_id,)).fetchone()
            return json.loads(row["data"]) if row else None

    def list_emergencies(self, status: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT data FROM emergencies WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT data FROM emergencies ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [json.loads(r["data"]) for r in rows]

    def update_emergency(self, emergency_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data FROM emergencies WHERE emergency_id = ?", (emergency_id,)).fetchone()
            if not row:
                return None
            item = json.loads(row["data"])
            item.update(updates)
            conn.execute(
                "UPDATE emergencies SET status = ?, data = ? WHERE emergency_id = ?",
                (item["status"], json.dumps(item), emergency_id),
            )
            return item

    # --- Hospitals ---
    def put_hospital(self, item: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO hospitals (hospital_id, status, data) VALUES (?, ?, ?)",
                (item["hospital_id"], item["status"], json.dumps(item)),
            )
        return item

    def get_hospital(self, hospital_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data FROM hospitals WHERE hospital_id = ?", (hospital_id,)).fetchone()
            return json.loads(row["data"]) if row else None

    def list_hospitals(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT data FROM hospitals ORDER BY hospital_id ASC").fetchall()
            return [json.loads(r["data"]) for r in rows]

    def update_hospital(self, hospital_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data FROM hospitals WHERE hospital_id = ?", (hospital_id,)).fetchone()
            if not row:
                return None
            item = json.loads(row["data"])
            item.update(updates)
            conn.execute(
                "UPDATE hospitals SET status = ?, data = ? WHERE hospital_id = ?",
                (item["status"], json.dumps(item), hospital_id),
            )
            return item

    # --- Referrals ---
    def put_referral_if_not_exists(self, item: Dict[str, Any]) -> bool:
        with self._lock, self._connect() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO referrals (referral_id, emergency_id, hospital_id, referral_status, created_at, data)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["referral_id"],
                        item["emergency_id"],
                        item["hospital_id"],
                        item["referral_status"],
                        item["created_at"],
                        json.dumps(item),
                    ),
                )
                return True
            except sqlite3.IntegrityError:
                return False

    def get_referral(self, referral_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data FROM referrals WHERE referral_id = ?", (referral_id,)).fetchone()
            return json.loads(row["data"]) if row else None

    def list_referrals_by_emergency(self, emergency_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT data FROM referrals WHERE emergency_id = ? ORDER BY created_at ASC",
                (emergency_id,),
            ).fetchall()
            return [json.loads(r["data"]) for r in rows]

    def list_referrals_by_hospital(self, hospital_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT data FROM referrals WHERE hospital_id = ? ORDER BY created_at DESC",
                (hospital_id,),
            ).fetchall()
            return [json.loads(r["data"]) for r in rows]

    def list_all_referrals(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT data FROM referrals ORDER BY created_at DESC").fetchall()
            return [json.loads(r["data"]) for r in rows]

    def conditional_update_referral_status(
        self,
        referral_id: str,
        expected_statuses: List[str],
        updates: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data, referral_status FROM referrals WHERE referral_id = ?", (referral_id,)).fetchone()
            if not row:
                return None
            if row["referral_status"] not in expected_statuses:
                return None
            item = json.loads(row["data"])
            item.update(updates)
            new_status = item["referral_status"]
            cur = conn.execute(
                "UPDATE referrals SET referral_status = ?, data = ? WHERE referral_id = ? AND referral_status = ?",
                (new_status, json.dumps(item), referral_id, row["referral_status"]),
            )
            if cur.rowcount == 0:
                return None
            return item

    # --- Handovers ---
    def put_handover(self, item: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO handovers (handover_id, emergency_id, hospital_id, created_at, data) VALUES (?, ?, ?, ?, ?)",
                (item["handover_id"], item["emergency_id"], item["hospital_id"], item["created_at"], json.dumps(item)),
            )
        return item

    def get_handover_by_emergency(self, emergency_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT data FROM handovers WHERE emergency_id = ? ORDER BY created_at DESC LIMIT 1",
                (emergency_id,),
            ).fetchone()
            return json.loads(row["data"]) if row else None

    def get_handover(self, handover_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data FROM handovers WHERE handover_id = ?", (handover_id,)).fetchone()
            return json.loads(row["data"]) if row else None

    def list_handovers_by_hospital(self, hospital_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT data FROM handovers WHERE hospital_id = ? ORDER BY created_at DESC",
                (hospital_id,),
            ).fetchall()
            return [json.loads(r["data"]) for r in rows]

    def update_handover(self, handover_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data FROM handovers WHERE handover_id = ?", (handover_id,)).fetchone()
            if not row:
                return None
            item = json.loads(row["data"])
            item.update(updates)
            conn.execute("UPDATE handovers SET data = ? WHERE handover_id = ?", (json.dumps(item), handover_id))
            return item

    # --- Tracking ---
    def put_tracking(self, item: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO tracking (tracking_token_hash, emergency_id, expires_at, data) VALUES (?, ?, ?, ?)",
                (item["tracking_token_hash"], item["emergency_id"], int(item["expires_at"]), json.dumps(item)),
            )
        return item

    def get_tracking_by_hash(self, token_hash: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data FROM tracking WHERE tracking_token_hash = ?", (token_hash,)).fetchone()
            return json.loads(row["data"]) if row else None

    def list_tracking_by_emergency(self, emergency_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT data FROM tracking WHERE emergency_id = ?", (emergency_id,)).fetchall()
            return [json.loads(r["data"]) for r in rows]

    # --- Notifications & Audit ---
    def put_notification(self, item: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO notifications (notification_id, target_role, target_hospital_id, created_at, data) VALUES (?, ?, ?, ?, ?)",
                (
                    item["notification_id"],
                    item.get("target_role"),
                    item.get("target_hospital_id"),
                    item["created_at"],
                    json.dumps(item),
                ),
            )
        return item

    def list_notifications(
        self,
        target_role: Optional[str] = None,
        target_hospital_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if target_hospital_id:
                rows = conn.execute(
                    "SELECT data FROM notifications WHERE target_hospital_id = ? OR target_role = 'ALL' ORDER BY created_at DESC LIMIT ?",
                    (target_hospital_id, limit),
                ).fetchall()
            elif target_role and target_role != "ADMIN":
                rows = conn.execute(
                    "SELECT data FROM notifications WHERE target_role = ? OR target_role = 'ALL' ORDER BY created_at DESC LIMIT ?",
                    (target_role, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT data FROM notifications ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [json.loads(r["data"]) for r in rows]

    def put_audit_log(self, item: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO audit_logs (audit_id, entity_id, timestamp, data) VALUES (?, ?, ?, ?)",
                (item["audit_id"], item["entity_id"], item["timestamp"], json.dumps(item)),
            )
        return item

    def list_audit_logs(self, entity_id: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if entity_id:
                rows = conn.execute(
                    "SELECT data FROM audit_logs WHERE entity_id = ? ORDER BY timestamp DESC LIMIT ?",
                    (entity_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT data FROM audit_logs ORDER BY timestamp DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [json.loads(r["data"]) for r in rows]

    def delete_emergency(self, emergency_id: str) -> bool:
        with self._lock, self._connect() as conn:
            return conn.execute("DELETE FROM emergencies WHERE emergency_id = ?", (emergency_id,)).rowcount > 0
    def get_emergency_by_idempotency_key(self, key: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT emergency_id FROM idempotency_keys WHERE idem_key = ?", (key,)).fetchone()
            return self.get_emergency(row["emergency_id"]) if row else None
    def save_idempotency_key(self, key: str, emergency_id: str) -> None:
        from app.utils.http_utils import utc_now_iso
        with self._lock, self._connect() as conn:
            conn.execute("INSERT OR IGNORE INTO idempotency_keys (idem_key, emergency_id, created_at) VALUES (?, ?, ?)", (key, emergency_id, utc_now_iso()))
    def put_patient(self, item: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            conn.execute("INSERT OR REPLACE INTO patients (patient_id, created_at, data) VALUES (?, ?, ?)", (item["patient_id"], item.get("created_at", ""), json.dumps(item)))
        return item
    def get_patient(self, patient_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data FROM patients WHERE patient_id = ?", (patient_id,)).fetchone()
            return json.loads(row["data"]) if row else None
    def list_patients(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            return [json.loads(r["data"]) for r in conn.execute("SELECT data FROM patients ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()]
    def delete_patient(self, patient_id: str) -> bool:
        with self._lock, self._connect() as conn:
            return conn.execute("DELETE FROM patients WHERE patient_id = ?", (patient_id,)).rowcount > 0
    def put_ambulance(self, item: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            conn.execute("INSERT OR REPLACE INTO ambulances (ambulance_id, status, data) VALUES (?, ?, ?)", (item["ambulance_id"], item["status"], json.dumps(item)))
        return item
    def get_ambulance(self, ambulance_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data FROM ambulances WHERE ambulance_id = ?", (ambulance_id,)).fetchone()
            return json.loads(row["data"]) if row else None
    def list_ambulances(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            return [json.loads(r["data"]) for r in conn.execute("SELECT data FROM ambulances ORDER BY ambulance_id ASC").fetchall()]
    def update_ambulance(self, ambulance_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT data FROM ambulances WHERE ambulance_id = ?", (ambulance_id,)).fetchone()
            if not row: return None
            item = json.loads(row["data"])
            item.update(updates)
            conn.execute("UPDATE ambulances SET status = ?, data = ? WHERE ambulance_id = ?", (item["status"], json.dumps(item), ambulance_id))
            return item
    def delete_ambulance(self, ambulance_id: str) -> bool:
        with self._lock, self._connect() as conn:
            return conn.execute("DELETE FROM ambulances WHERE ambulance_id = ?", (ambulance_id,)).rowcount > 0
