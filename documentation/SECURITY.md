# Security & Multi-Website Access Control

- **Server-Side Enforcement Only:** Both websites authenticate via `Authorization: Bearer <token>`. The shared backend verifies Cognito JWT claims (`APP_MODE=cloud`, `DEMO_MODE=false`) or HMAC-SHA256 demo tokens (`APP_MODE=local`, `DEMO_MODE=true`). Frontend route guards are UX conveniences only—every authorization rule is enforced server-side.
- **Strict Hospital Isolation:** `HOSPITAL` tokens carry a server-verified `hospital_id`. Any request from Hospital A attempting to read Hospital B's referrals (`/api/hospital/referrals?hospital_id=HOSP-B`), respond to Hospital B's referral, update Hospital B's availability, or confirm Hospital B's handover is rejected with `403 Forbidden`.
- **Cross-Site Role Separation:** Website 1 rejects `HOSPITAL` sessions and hides hospital management; Website 2 accepts only verified `HOSPITAL` accounts.
- **Data Protection:** Encrypted DynamoDB tables, private AES-256 S3 handover bucket, SHA-256 hashed expiring family tracking tokens, least-privilege IAM, and structured JSON audit logs.
