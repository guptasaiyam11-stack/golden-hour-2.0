# Local Setup Guide (Windows 11 PowerShell — 100% Free & Offline-Capable)

## Prerequisites
- **Python 3.12+** (`winget install -e --id Python.Python.3.12`)
- **Node.js 20+ LTS & npm** (`winget install -e --id OpenJS.NodeJS.LTS`)
- **Optional Local AWS Tools:** Java (for DynamoDB Local `:8001`), AWS CLI v2, AWS SAM CLI, Docker Desktop or AWS Finch (for LocalStack `:4566`).

## Method 1: One-Click Startup (Recommended)
```powershell
cd D:\saiyam\Golden-Hour-2.0-Ecosystem
.\scripts\check-setup.ps1
.\scripts\start-local-aws.ps1 -Mode dynamodb   # Optional: starts & seeds DynamoDB Local :8001
.\scripts\start-all.ps1                        # Starts Backend :8000 + Website 1 :5173 + Website 2 :5174
```

## Method 2: Manual 3-Terminal Startup
1. **Terminal 1 — Shared FastAPI Backend (`http://localhost:8000`):**
   ```powershell
   cd shared-backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   *(Zero-pip fallback: `python app\standalone_server.py`)*
2. **Terminal 2 — Website 1: Main Emergency Platform (`http://localhost:5173`):**
   ```powershell
   cd golden-hour-main
   copy .env.example .env
   npm install
   npm run dev
   ```
3. **Terminal 3 — Website 2: Hospital Portal (`http://localhost:5174`):**
   ```powershell
   cd golden-hour-hospital
   copy .env.example .env
   npm install
   npm run dev
   ```

## Offline Operation
After `npm install` and `pip install` complete once, disconnect Wi-Fi and run:
```powershell
.\scripts\start-all.ps1 -OfflineWeather
```
The entire 12-step emergency workflow (including simulated weather advisories, parallel referrals, timeouts, fallback, ambulance dispatch, handover, and Cedar authorization) works 100% offline.
