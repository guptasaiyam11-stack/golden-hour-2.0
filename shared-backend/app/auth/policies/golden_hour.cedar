// ============================================================================
// Golden Hour 2.0 — AWS Cedar Authorization Policies (Apache-2.0 Open Source)
// Enforces role-based access control (RBAC) + attribute-based hospital isolation
// (ABAC) on the shared backend for both Website 1 and Website 2.
// ============================================================================

// 1. ADMIN has full operational permissions
permit(
    principal,
    action,
    resource
) when {
    principal.role == "ADMIN"
};

// 2. Emergency Registration (Paramedic, Dispatcher, Patient)
permit(
    principal,
    action == GoldenHour::Action::"CreateEmergency",
    resource is GoldenHour::Emergency
) when {
    principal.role in ["PARAMEDIC", "DISPATCHER", "PATIENT"]
};

// 3. Parallel Referral Creation & Hospital Selection (Dispatcher)
permit(
    principal,
    action in [
        GoldenHour::Action::"CreateReferrals",
        GoldenHour::Action::"SelectHospital",
        GoldenHour::Action::"ProcessTimeout",
        GoldenHour::Action::"ViewDispatcherAnalytics"
    ],
    resource
) when {
    principal.role == "DISPATCHER"
};

// 4. Paramedic can initiate referrals, submit handover & view dispatcher analytics
permit(
    principal,
    action in [
        GoldenHour::Action::"CreateReferrals",
        GoldenHour::Action::"SubmitHandover",
        GoldenHour::Action::"ViewDispatcherAnalytics"
    ],
    resource
) when {
    principal.role == "PARAMEDIC"
};

// 5. Hospital Staff — Strictly Scoped to Own Hospital ID (ABAC Isolation)
permit(
    principal,
    action in [
        GoldenHour::Action::"ViewHospitalReferrals",
        GoldenHour::Action::"RespondReferral",
        GoldenHour::Action::"UpdateHospitalAvailability",
        GoldenHour::Action::"ViewHospitalHandovers",
        GoldenHour::Action::"ConfirmHandover",
        GoldenHour::Action::"ViewHospitalAnalytics"
    ],
    resource is GoldenHour::HospitalResource
) when {
    principal.role == "HOSPITAL" &&
    principal.hospital_id == resource.hospital_id
};

// 6. Explicit FORBID guardrail: Hospital staff may NEVER access another hospital's records
forbid(
    principal,
    action,
    resource is GoldenHour::HospitalResource
) when {
    principal.role == "HOSPITAL" &&
    principal.hospital_id != resource.hospital_id
};

// 7. Family Tracking — Read-only permitted status when valid token matches
permit(
    principal,
    action == GoldenHour::Action::"ViewFamilyTracking",
    resource is GoldenHour::TrackingLink
) when {
    context.token_valid == true && context.token_expired == false
};
