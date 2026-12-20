# ProbHunt Winter Hacks 2026 — Demo Video Guide (Under 3 Minutes, $0 AWS Cost)

**Goal:** Show judges two completely separate websites synchronized in real time through one shared backend, plus genuine local AWS open-source technologies (**SAM CLI**, **Lambda**, **DynamoDB Local / LocalStack**, **SNS**, **EventBridge**, **Cedar**) — while honestly stating everything runs locally at $0 cloud cost.

### Pre-Recording Checklist (30 seconds before hitting Record)
1. Run `.\scripts\start-local-aws.ps1 -Mode dynamodb` (or `-Mode localstack`).
2. Run `.\scripts\start-all.ps1`.
3. Arrange Chrome with **Tab 1: `http://localhost:5173`** (Website 1) and **Tab 2: `http://localhost:5174`** (Website 2), plus one clean PowerShell terminal window.

### Timed Script (~2 min 45 sec)

* **[0:00 – 0:25] Problem & Dual-Website Architecture**
  - Show Tab 1 (`:5173`) and Tab 2 (`:5174`) side-by-side. Highlight the top banner: **`LOCAL AWS TOOLS: DynamoDB Local (localhost:8001) + Cedar`**.
  - Say: *"Golden Hour 2.0 coordinates winter fog and cold-wave emergencies across two independent websites—an Emergency Platform for paramedics, dispatchers, and families, and a separate Hospital Portal—connected to one shared FastAPI + AWS SAM backend running locally at zero cloud cost."*

* **[0:25 – 0:55] Emergency Registration & Parallel Referrals (Website 1)**
  - In **Tab 1**, sign in as **Paramedic** -> **Register Emergency** -> point out the orange **Winter Fog Visibility Warning** -> click **Load Fictional Winter Fog Case** -> submit to `HOSP-A`, `HOSP-B`, `HOSP-C`.

* **[0:55 – 1:40] Hospital Portal Isolation, Reject, Accept & Timeout (Website 2 -> Website 1)**
  - Switch to **Tab 2 (`:5174`)** -> log in as **`HOSP-A`** -> **Referral Inbox** -> reject with reason `"Trauma bays full"`.
  - Switch to **`HOSP-B`** -> click **Accept Referral**. Leave **`HOSP-C`** untouched so timeout triggers.
  - Return to **Tab 1 (`:5173`)** as **Dispatcher** -> show all 3 statuses synced live (`HOSP-A` Rejected, `HOSP-B` Ranked #1 Confirmed Acceptance, `HOSP-C` Timed Out) -> click **Confirm & Select Hospital (`HOSP-B`)** -> click **Submit Digital Handover**.

* **[1:40 – 2:10] Handover, Preparation Status & Family Tracking**
  - In **Tab 2 (`HOSP-B`)**, open **Incoming Ambulances** -> **Assign Simulated Ambulance** -> **Mark En Route -> Arrived** -> open **Patient Handovers** -> **Confirm Handover Receipt** & **Mark Patient Received**.
  - In **Tab 1**, show live updated status + open the **Family Tracking Link** (privacy-filtered).

* **[2:10 – 2:45] Local AWS Tools Proof in PowerShell (No Cloud Deployment!)**
  - Switch to PowerShell and run:
    ```powershell
    & "C:\Program Files\Amazon\AWSCLIV2\aws.exe" dynamodb list-tables --endpoint-url http://localhost:8001
    python scripts\invoke-lambdas-local.py --all
    cd aws-infrastructure; sam validate --lint
    ```
  - Briefly flash `shared-backend/app/auth/policies/golden_hour.cedar` and `shared-backend/logs/cloudwatch_local.jsonl`.
  - Say: *"We demonstrated real AWS SAM templates, 7 modular Lambda handlers, 9 GSI-indexed DynamoDB Local tables, Cedar hospital-isolation policies, and CloudWatch-formatted JSON logs—100% locally with zero AWS cloud spend."*
