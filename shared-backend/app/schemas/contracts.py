"""Pydantic request/response schemas defining the shared API contract
consumed by both Website 1 (Golden Hour Main) and Website 2 (Hospital Portal).
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class DemoLoginRequest(BaseModel):
    role: str = Field(..., description="ADMIN | DISPATCHER | PARAMEDIC | HOSPITAL | FAMILY")
    hospital_id: Optional[str] = Field(None, description="Required when role is HOSPITAL")
    display_name: Optional[str] = None


class EmergencyCreateRequest(BaseModel):
    patient_name: Optional[str] = None
    patient_id: Optional[str] = None
    age: Optional[int] = Field(None, ge=0, le=125)
    description: str = Field(..., min_length=5)
    category: str = "GENERAL_EMERGENCY"
    priority: Optional[str] = None
    required_facilities: Optional[List[str]] = None
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    ambulance_location: Optional[str] = None
    ambulance_unit: Optional[str] = "AMB-WINTER-01"
    allergies: Optional[str] = "None reported"
    medical_history: Optional[str] = "None reported"
    first_aid_given: Optional[str] = "Standard stabilization & warming blanket"
    auto_dispatch_referrals: bool = False
    hospital_ids: Optional[List[str]] = None
    timeout_seconds: Optional[int] = Field(None, ge=5, le=300)
    max_hospitals: int = Field(3, ge=1, le=5)


class ReferralCreateRequest(BaseModel):
    emergency_id: Optional[str] = None
    hospital_ids: Optional[List[str]] = None
    timeout_seconds: Optional[int] = Field(None, ge=5, le=300)
    max_hospitals: int = Field(3, ge=1, le=5)


class ReferralRespondRequest(BaseModel):
    action: str = Field(..., description="ACCEPT | REJECT | PENDING | CLARIFICATION_REQUESTED")
    rejection_reason: Optional[str] = ""
    clarification_note: Optional[str] = ""
    preparation_notes: Optional[str] = ""


class SelectHospitalRequest(BaseModel):
    hospital_id: str
    manual_override: bool = False
    override_reason: Optional[str] = ""


class CloseReferralsRequest(BaseModel):
    reason: Optional[str] = "Closed by dispatcher"


class HospitalAvailabilityUpdateRequest(BaseModel):
    emergency_beds: Optional[int] = Field(None, ge=0, le=500)
    icu_beds: Optional[int] = Field(None, ge=0, le=500)
    specialist_availability: Optional[Dict[str, bool]] = None
    facilities: Optional[List[str]] = None
    status: Optional[str] = None
    preparation_status: Optional[str] = None


class HandoverCreateRequest(BaseModel):
    emergency_id: Optional[str] = None
    notes: Optional[str] = ""
    estimated_arrival_minutes: Optional[int] = Field(None, ge=1, le=360)


class HandoverConfirmRequest(BaseModel):
    preparation_notes: Optional[str] = ""
    preparation_status: Optional[str] = None


class TrackingCreateRequest(BaseModel):
    emergency_id: str
    ttl_minutes: Optional[int] = Field(180, ge=1, le=1440)
    share_ambulance_location: bool = True


class AIExtractRequest(BaseModel):
    text: str = Field(..., min_length=5)


class WinterDemoRequest(BaseModel):
    reset: bool = False
    timeout_seconds: int = Field(45, ge=5, le=300)


class AssignAmbulanceRequest(BaseModel):
    ambulance_id: Optional[str] = None


class EmergencyStatusUpdateRequest(BaseModel):
    status: str = Field(..., description="AMBULANCE_DISPATCHED | EN_ROUTE | ARRIVED | HANDOVER_RECEIVED | CLOSED")
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    ambulance_location: Optional[str] = None


class CancelEmergencyRequest(BaseModel):
    reason: Optional[str] = "Cancelled by requester"


class NotificationSendRequest(BaseModel):
    title: str = Field(..., min_length=3)
    message: str = Field(..., min_length=3)
    severity: str = "INFO"
    target_role: str = "DISPATCHER"
    target_hospital_id: Optional[str] = None
    emergency_id: Optional[str] = None
    referral_id: Optional[str] = None


class PatientCreateRequest(BaseModel):
    patient_id: Optional[str] = None
    name: str = Field(..., min_length=2)
    age: Optional[int] = Field(None, ge=0, le=125)
    blood_group: Optional[str] = "Unknown"
    allergies: Optional[str] = "None reported"
    medical_history: Optional[str] = "None reported"
    emergency_contact: Optional[str] = None
