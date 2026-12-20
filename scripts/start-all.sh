#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=== Starting Golden Hour 2.0 Multi-Website Ecosystem (LOCAL DEMO MODE) ==="
command -v python3 >/dev/null || { echo "[ERROR] python3 is required."; exit 1; }
command -v npm >/dev/null || { echo "[ERROR] npm (Node.js LTS) is required."; exit 1; }

[ -f "$ROOT_DIR/shared-backend/.env" ] || cp "$ROOT_DIR/shared-backend/.env.example" "$ROOT_DIR/shared-backend/.env"
[ -f "$ROOT_DIR/golden-hour-main/.env" ] || cp "$ROOT_DIR/golden-hour-main/.env.example" "$ROOT_DIR/golden-hour-main/.env"
[ -f "$ROOT_DIR/golden-hour-hospital/.env" ] || cp "$ROOT_DIR/golden-hour-hospital/.env.example" "$ROOT_DIR/golden-hour-hospital/.env"

echo "[1/3] Starting Shared Backend on http://localhost:8000 ..."
(
  cd "$ROOT_DIR/shared-backend"
  export APP_MODE=local
  export DEMO_MODE=true
  if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
  fi
  if [ -x ".venv/bin/uvicorn" ]; then
    .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
  else
    python3 app/standalone_server.py
  fi
) &
PID_API=$!

echo "[2/3] Starting Website 1 (Main) on http://localhost:5173 ..."
(cd "$ROOT_DIR/golden-hour-main" && [ -d node_modules ] || npm install; cd "$ROOT_DIR/golden-hour-main" && npm run dev) &
PID_MAIN=$!

echo "[3/3] Starting Website 2 (Hospital Portal) on http://localhost:5174 ..."
(cd "$ROOT_DIR/golden-hour-hospital" && [ -d node_modules ] || npm install; cd "$ROOT_DIR/golden-hour-hospital" && npm run dev) &
PID_HOSP=$!

cleanup() {
  echo "Stopping all Golden Hour 2.0 services..."
  kill "$PID_API" "$PID_MAIN" "$PID_HOSP" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Services running:"
echo "  Backend  : http://localhost:8000 (Docs: http://localhost:8000/docs)"
echo "  Main Web : http://localhost:5173"
echo "  Hospital : http://localhost:5174"
wait
