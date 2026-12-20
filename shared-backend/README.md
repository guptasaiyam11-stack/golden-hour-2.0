# Golden Hour 2.0 – Shared Backend

Single source of truth REST API serving **both** Website 1 (`golden-hour-main`, port `5173`) and Website 2 (`golden-hour-hospital`, port `5174`).

## Run Locally (FastAPI + Uvicorn + SQLite)
```bash
cd shared-backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- **Health Check:** http://localhost:8000/api/health
- **Interactive Swagger API Docs:** http://localhost:8000/docs

## Zero-Dependency Fallback Runner
If you want to start immediately without installing pip packages:
```bash
python app/standalone_server.py
```

## Runtime Modes
- `APP_MODE=local` -> Local SQLite database (`golden_hour_shared.db`), timer-based timeout escalation, local notification feed (**LOCAL DEMO MODE**).
- `APP_MODE=cloud` -> Amazon DynamoDB, EventBridge Scheduler, SNS, S3, Cognito JWT (**CLOUD MODE**).
