"""Abstract database repository interface shared by DynamoDB and Local SQLite adapters."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BaseRepository(ABC):
    # --- Emergencies ---
    @abstractmethod
    def put_emergency(self, item: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    def get_emergency(self, emergency_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def list_emergencies(self, status: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def update_emergency(self, emergency_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]: ...

    # --- Hospitals ---
    @abstractmethod
    def put_hospital(self, item: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    def get_hospital(self, hospital_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def list_hospitals(self) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def update_hospital(self, hospital_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]: ...

    # --- Referrals ---
    @abstractmethod
    def put_referral_if_not_exists(self, item: Dict[str, Any]) -> bool: ...

    @abstractmethod
    def get_referral(self, referral_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def list_referrals_by_emergency(self, emergency_id: str) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def list_referrals_by_hospital(self, hospital_id: str) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def list_all_referrals(self) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def conditional_update_referral_status(
        self,
        referral_id: str,
        expected_statuses: List[str],
        updates: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]: ...

    # --- Handovers ---
    @abstractmethod
    def put_handover(self, item: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    def get_handover_by_emergency(self, emergency_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def get_handover(self, handover_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def list_handovers_by_hospital(self, hospital_id: str) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def update_handover(self, handover_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]: ...

    # --- Tracking ---
    @abstractmethod
    def put_tracking(self, item: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    def get_tracking_by_hash(self, token_hash: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def list_tracking_by_emergency(self, emergency_id: str) -> List[Dict[str, Any]]: ...

    # --- Notifications & Audit ---
    @abstractmethod
    def put_notification(self, item: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    def list_notifications(self, target_role: Optional[str] = None, target_hospital_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def put_audit_log(self, item: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    def list_audit_logs(self, entity_id: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]: ...

    storage_backend: str = "UNKNOWN"
    def delete_emergency(self, emergency_id: str) -> bool: return False
    def get_emergency_by_idempotency_key(self, key: str) -> Optional[Dict[str, Any]]: return None
    def save_idempotency_key(self, key: str, emergency_id: str) -> None: return None
    def put_patient(self, item: Dict[str, Any]) -> Dict[str, Any]: return item
    def get_patient(self, patient_id: str) -> Optional[Dict[str, Any]]: return None
    def list_patients(self, limit: int = 100) -> List[Dict[str, Any]]: return []
    def delete_patient(self, patient_id: str) -> bool: return False
    def put_ambulance(self, item: Dict[str, Any]) -> Dict[str, Any]: return item
    def get_ambulance(self, ambulance_id: str) -> Optional[Dict[str, Any]]: return None
    def list_ambulances(self) -> List[Dict[str, Any]]: return []
    def update_ambulance(self, ambulance_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]: return None
    def delete_ambulance(self, ambulance_id: str) -> bool: return False
