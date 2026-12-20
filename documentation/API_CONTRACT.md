# Golden Hour 2.0 — Shared REST API Documentation

Both **Website 1 (`golden-hour-main`, port `5173`)** and **Website 2 (`golden-hour-hospital`, port `5174`)** connect to this exact same REST API on `VITE_API_BASE_URL` (`http://localhost:8000` locally, interactive Swagger UI at `http://localhost:8000/docs`).

| Method | Endpoint | Roles | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | Runtime mode, `storage_backend` (`SQLITE_FALLBACK`/`DYNAMODB_LOCAL`/`AWS_DYNAMODB`), counts |
| `POST` | `/api/auth/demo-login` | Public (Demo) | Signed demo session token (`PATIENT`, `PARAMEDIC`, `DISPATCHER`, `ADMIN`, `HOSPITAL`) |
| `GET` | `/api/auth/me` | Authenticated | Verified user identity & role |
| `POST` | `/api/emergencies` | PATIENT, PARAMEDIC, DISPATCHER, ADMIN | Register emergency (`X-Idempotency-Key` duplicate guard, optional parallel referral auto-dispatch) |
| `GET` | `/api/emergencies` | Authenticated | List emergencies (scoped to own cases for PATIENT, own referrals for HOSPITAL) |
| `GET` | `/api/emergencies/{id}` | Authenticated | Emergency detail, referrals, ranking, assigned simulated ambulance, handover |
| `DELETE` | `/api/emergencies/{id}` | ADMIN, DISPATCHER | Delete emergency record |
| `POST` | `/api/emergencies/{id}/refer` | PARAMEDIC, DISPATCHER, ADMIN | Send parallel hospital referrals (duplicate-safe) |
| `GET` | `/api/emergencies/{id}/referrals` | Authenticated | List referrals for emergency |
| `GET` | `/api/emergencies/{id}/ranking` | PATIENT, PARAMEDIC, DISPATCHER, ADMIN | Transparent rule-based Hospital Ranking Engine |
| `POST` | `/api/emergencies/{id}/select-hospital` | DISPATCHER, ADMIN | Confirm accepted destination & withdraw competing referrals |
| `POST` | `/api/emergencies/{id}/assign-ambulance` | HOSPITAL, DISPATCHER, ADMIN | Assign nearest simulated winter ambulance with fog-adjusted ETA |
| `PATCH` | `/api/emergencies/{id}/status` | HOSPITAL, PARAMEDIC, DISPATCHER, ADMIN | Validated state progression (`AMBULANCE_DISPATCHED -> EN_ROUTE -> ARRIVED -> CLOSED`) |
| `POST` | `/api/emergencies/{id}/cancel` | PATIENT, PARAMEDIC, DISPATCHER, ADMIN | Cancel request, withdraw open referrals & free ambulance |
| `GET` | `/api/emergencies/{id}/tracking` | Authenticated | Ambulance & destination tracking summary |
| `POST/GET` | `/api/emergencies/{id}/handover` | PARAMEDIC, DISPATCHER, ADMIN | Submit/view digital patient handover |
| `GET` | `/api/hospitals` | Public | Discover 10 simulated hospitals (`?lat=&lon=&facilities=&status=`) |
| `GET` | `/api/hospitals/{id}` | Authenticated | Hospital profile & scoped history |
| `PATCH` | `/api/hospitals/{id}/availability` | HOSPITAL (self), ADMIN, DISPATCHER | Update ER/ICU beds, specialists, facilities, operational & prep status |
| `GET` | `/api/hospital/referrals` | HOSPITAL (self), ADMIN | Hospital-isolated incoming referral inbox (Website 2) |
| `GET` | `/api/hospital/handovers` | HOSPITAL (self), ADMIN | Hospital-isolated incoming handovers (Website 2) |
| `POST` | `/api/referrals/{id}/respond` | HOSPITAL (self), ADMIN | Respond (`ACCEPT`, `REJECT`, `PENDING`, `CLARIFICATION_REQUESTED`) |
| `POST` | `/api/referrals/{id}/accept` | HOSPITAL (self), ADMIN | Direct Accept Lambda route |
| `POST` | `/api/referrals/{id}/reject` | HOSPITAL (self), ADMIN | Direct Reject Lambda route |
| `POST` | `/api/referrals/{id}/timeout` | DISPATCHER, ADMIN | Process referral timeout & automatic fallback |
| `POST` | `/api/handovers/{id}/confirm` | HOSPITAL (dest), ADMIN | Confirm handover receipt |
| `POST` | `/api/handovers/{id}/receive` | HOSPITAL (dest), ADMIN | Mark patient physically received at hospital |
| `GET` | `/api/ambulances` | Authenticated | List 4 simulated winter ambulances & availability |
| `GET/POST` | `/api/patients` | Authenticated | List/create fictional demo patient profiles |
| `POST` | `/api/tracking` / `GET /api/tracking/{token}` | Auth / Public Token | Create/view expiring privacy-filtered family tracking link |
| `GET` | `/api/hospital/analytics` / `/api/dispatcher/analytics` | Scoped | Hospital-scoped & system-wide analytics |
| `GET` | `/api/notifications` / `POST /api/notifications/send` | Authenticated | Role/hospital alerts feed & custom winter delay alerts |
| `GET` | `/api/weather` | Public | Open-Meteo winter weather + automatic DEMO fallback |
