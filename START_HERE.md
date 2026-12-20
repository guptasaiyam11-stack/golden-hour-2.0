# START HERE – Golden Hour 2.0 Zero-Cost Local AWS Setup Guide

Welcome to **Golden Hour 2.0 – Winter Rescue** for **ProbHunt Winter Hacks 2026**!
This project runs **100% locally on your Windows 11 laptop at $0 AWS cloud cost** while demonstrating genuine AWS open-source technologies (**AWS SAM CLI**, **Lambda**, **DynamoDB Local / LocalStack**, **SNS**, **EventBridge**, **Cedar Authorization**, and **CloudWatch-format JSON logs**).

> **Zero-Cost Guarantee:** No AWS cloud account, no credit card, no `sam deploy`, and no paid API keys are required anywhere in this workflow.

## Step 1: Extract & Open in VS Code
1. Extract **`Golden-Hour-2.0-Complete-Ecosystem.zip`** (e.g., to `D:\saiyam\Golden-Hour-2.0-Ecosystem`).
2. Open that folder in **VS Code** -> press `` Ctrl + ` `` to open the PowerShell terminal.

## Step 2: Check Your Windows 11 Tools
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
.\scripts\check-setup.ps1
```

## Step 3: Start Local AWS Services (Optional — Recommended for Hackathon Demo)
* **Option A (Easiest — Zero Containers, Uses Your Java DynamoDB Local on `:8001`):**
  ```powershell
  .\scripts\start-local-aws.ps1 -Mode dynamodb
  ```
* **Option B (LocalStack Hobby Container via Docker Desktop or AWS Finch on `:4566`):**
  ```powershell
  .\scripts\start-local-aws.ps1 -Mode localstack
  ```
* *(Skip Step 3 completely to run in instant zero-setup **Shared SQLite** offline mode!)*

## Step 4: One-Click Launch (Shared Backend + Both Separate Websites)
```powershell
.\scripts\start-all.ps1
```
*(Add `-OfflineWeather` if testing with Wi-Fi turned completely off.)*

Open both websites side-by-side in Chrome or Edge:
- **Website 1 (Main Emergency Platform):** http://localhost:5173
- **Website 2 (Hospital Portal):** http://localhost:5174
- **Shared FastAPI Backend:** http://localhost:8000
- **Interactive Swagger API Docs:** http://localhost:8000/docs

## Step 5: Run Automated Tests & 7-Lambda Non-Docker Demo
```powershell
python scripts\test-all.py
python scripts\invoke-lambdas-local.py --all
```

## Step 6: Stop Everything Cleanly
```powershell
.\scripts\stop-all.ps1
.\scripts\stop-local-aws.ps1
```

## Read Next
- `documentation/LOCAL_SETUP.md` — Full manual & offline startup commands
- `documentation/AWS_LOCAL_TOOLS_GUIDE.md` — AWS SAM CLI, LocalStack, DynamoDB Local, Finch vs Docker, Cedar
- `documentation/ARCHITECTURE.md` — Exact mapping of AWS services to local implementations
- `documentation/DEMO_VIDEO_GUIDE.md` — Under-3-minute Winter Hacks 2026 video script
- `documentation/TROUBLESHOOTING.md` — Common Windows 11 PowerShell fixes
