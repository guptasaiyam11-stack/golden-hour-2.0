# AWS Local & Open-Source Tools Guide (Zero Cloud Spend)

This guide explains every AWS open-source tool integrated into Golden Hour 2.0 on Windows 11—**without creating an AWS cloud bill or running `sam deploy`**.

---

## 1. DynamoDB Local (Recommended Primary Local AWS Database — No Docker Required!)
**Why:** Official Amazon DynamoDB Local runs natively via Java with zero container overhead, zero account signup, and zero auth tokens.
1. Start DynamoDB Local (`http://localhost:8001`):
   ```powershell
   .\scripts\start-local-aws.ps1 -Mode dynamodb
   ```
2. Verify all 9 tables with AWS CLI v2 (dummy local credentials only):
   ```powershell
   $env:AWS_ACCESS_KEY_ID="fakeMyKeyId"
   $env:AWS_SECRET_ACCESS_KEY="fakeSecretAccessKey"
   $env:AWS_DEFAULT_REGION="ap-south-1"
   & "C:\Program Files\Amazon\AWSCLIV2\aws.exe" dynamodb list-tables --endpoint-url http://localhost:8001
   ```
   **Expected output:** JSON listing `GoldenHourAmbulances`, `GoldenHourAudit`, `GoldenHourEmergencies`, `GoldenHourHandovers`, `GoldenHourHospitals`, `GoldenHourNotifications`, `GoldenHourPatients`, `GoldenHourReferrals`, `GoldenHourTracking`.
3. **Automatic SQLite Fallback:** If DynamoDB Local is stopped, `shared-backend` detects port `8001` is closed within 1 second and falls back automatically to `shared-backend/database/golden_hour_shared.db`.

---

## 2. AWS SAM CLI (Serverless Template Validation & Local Lambda Testing)
Install on Windows 11:
```powershell
winget install -e --id Amazon.SAM-CLI
sam --version
```
* **Without Docker (works on any laptop):**
  ```powershell
  .\scripts\validate-sam-local.ps1          # Runs `sam validate --lint` + `sam build` (NO deploy!)
  python scripts\invoke-lambdas-local.py --all
  ```
* **With Docker Desktop or Finch installed (optional container Lambda invocation):**
  ```powershell
  cd aws-infrastructure
  sam local invoke FindNearbyHospitalsFunction -e ..\shared-backend\events\find_nearby_hospitals.json
  ```
> **Never run `sam deploy`** if you want to keep cloud spending strictly at $0.

---

## 3. Container Runtime on Windows 11: AWS Finch vs. Docker Desktop
* **AWS Finch (Open Source, Apache-2.0, Zero License Fees):**
  - Requires Windows 11 with **WSL 2** enabled (`wsl --install`, then verify with `wsl -l -v`).
  - Download `Finch.msi` from https://github.com/runfinch/finch/releases -> install -> run `finch vm init` -> `finch --version`.
* **Docker Desktop (Free Personal Edition for students):**
  - Download from https://www.docker.com/products/docker-desktop/ if you prefer a GUI.
* **No Container Runtime?** You can skip both Finch and Docker! DynamoDB Local (Java) + `scripts\invoke-lambdas-local.py` + `shared-backend` run 100% natively on Windows 11.

---

## 4. LocalStack (Optional All-in-One Local Emulator for DynamoDB + SNS + EventBridge + S3)
> **Important 2026 Note:** Starting March 2026, LocalStack's Docker images (`localstack/localstack`) require a **free LocalStack Hobby account auth token** (`LOCALSTACK_AUTH_TOKEN`, no credit card required) to start.
```powershell
$env:LOCALSTACK_AUTH_TOKEN="<your-free-hobby-token>"
.\scripts\start-local-aws.ps1 -Mode localstack
```
This creates all 9 DynamoDB tables, SNS topic `golden-hour-alerts-local`, EventBridge rule `golden-hour-referral-timeout-rule`, and S3 bucket `golden-hour-handovers-local` on `http://localhost:4566`. Stop anytime with `.\scripts\stop-local-aws.ps1`.

---

## 5. AWS Cedar Policy Language (Open Source Authorization — Apache-2.0)
- Real Cedar policies live in **`shared-backend/app/auth/policies/golden_hour.cedar`** and schema in **`golden_hour.cedarschema.json`**.
- Enforces `permit` rules for `ADMIN`, `DISPATCHER`, `PARAMEDIC`, `PATIENT`, `HOSPITAL`, `FAMILY` and an explicit **`forbid`** rule blocking `HOSP-A` from ever accessing `HOSP-B`.
- Optional native Rust engine: `pip install cedarpy` (works automatically without `cedarpy` via our exact Cedar-compatible Python evaluator).
- Test live via `POST http://localhost:8000/api/auth/cedar-evaluate` in Swagger `/docs`!

---

## 6. Why We Intentionally Skipped Heavy Local Strands Agents / LLMs
Per good architecture practice, we chose the **smallest reliable AWS toolset** for a low-spec Windows 11 laptop. Emergency intake structuring uses a fast, deterministic, non-diagnostic rule-based helper (`app/services/ai_helper_service.py`) requiring zero GPU RAM and zero paid AI API keys.
