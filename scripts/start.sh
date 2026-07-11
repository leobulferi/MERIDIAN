#!/usr/bin/env bash
# Start local dev servers in the background: applies pending database migrations,
# then starts the backend and frontend. Idempotent: re-running restarts any
# already-running servers started by this script. Use scripts/stop.sh to stop them.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/apps/backend"
FRONTEND_DIR="$ROOT_DIR/apps/frontend"
RUN_DIR="$ROOT_DIR/data/local/run"
mkdir -p "$RUN_DIR"

log() { printf '\n\033[1;34m==> %s\033[0m\n' "$1"; }

# POSIX venvs place the activate script in bin/; Windows venvs (including
# python launched from Git Bash) place it in Scripts/. Detect whichever exists.
venv_activate() {
  local venv_dir="$1"
  if [ -f "$venv_dir/bin/activate" ]; then
    echo "$venv_dir/bin/activate"
  elif [ -f "$venv_dir/Scripts/activate" ]; then
    echo "$venv_dir/Scripts/activate"
  fi
}

stop_if_running() {
  local pid_file="$1"
  if [ -f "$pid_file" ]; then
    local pid
    pid="$(cat "$pid_file")"
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
    fi
    rm -f "$pid_file"
  fi
}

# --- Backend ---
BACKEND_MAIN="$BACKEND_DIR/src/meridian_backend/main.py"
stop_if_running "$RUN_DIR/backend.pid"
BACKEND_STARTED=0
if [ -f "$BACKEND_MAIN" ] && [ -d "$BACKEND_DIR/.venv" ]; then
  log "Applying database migrations"
  (
    cd "$BACKEND_DIR"
    # shellcheck disable=SC1091
    source "$(venv_activate "$BACKEND_DIR/.venv")"
    alembic upgrade head
  )

  log "Starting backend dev server"
  (
    cd "$BACKEND_DIR"
    # shellcheck disable=SC1091
    source "$(venv_activate "$BACKEND_DIR/.venv")"
    nohup uvicorn meridian_backend.main:app --reload --port 8000 \
      >"$RUN_DIR/backend.log" 2>&1 &
    echo $! >"$RUN_DIR/backend.pid"
  )
  echo "Backend running at http://127.0.0.1:8000 (log: data/local/run/backend.log)"
  BACKEND_STARTED=1
else
  log "Backend: no application yet — skipping. Run scripts/setup.sh if you haven't."
fi

# --- Frontend ---
stop_if_running "$RUN_DIR/frontend.pid"
FRONTEND_STARTED=0
if [ -d "$FRONTEND_DIR/node_modules" ]; then
  log "Starting frontend dev server"
  (
    cd "$FRONTEND_DIR"
    nohup npm run dev -- --host >"$RUN_DIR/frontend.log" 2>&1 &
    echo $! >"$RUN_DIR/frontend.pid"
  )
  echo "Frontend starting at http://127.0.0.1:5173 (log: data/local/run/frontend.log)"
  FRONTEND_STARTED=1
else
  echo "Frontend: dependencies not installed. Run scripts/setup.sh first." >&2
fi

# --- LAN URLs (for iPhone access, see docs/IPHONE_ACCESS.md) ---
# The backend computes its own LAN-facing address (meridian_backend.network.get_lan_ip);
# ask it directly rather than re-implementing OS-specific IP detection here.
if [ "$BACKEND_STARTED" -eq 1 ]; then
  log "Waiting for backend to become ready"
  READY=0
  for _ in $(seq 1 30); do
    if curl -sf http://127.0.0.1:8000/api/v1/system/health >/dev/null 2>&1; then
      READY=1
      break
    fi
    sleep 0.5
  done

  if [ "$READY" -eq 1 ]; then
    DIAGNOSTICS_JSON="$(curl -sf http://127.0.0.1:8000/api/v1/system/diagnostics)"
    LAN_BACKEND_URL="$(
      cd "$BACKEND_DIR" && source "$(venv_activate ".venv")" \
        && python -c "import json,sys; print(json.loads(sys.argv[1])['network']['backend'])" "$DIAGNOSTICS_JSON"
    )"
    LAN_FRONTEND_URL="$(
      cd "$BACKEND_DIR" && source "$(venv_activate ".venv")" \
        && python -c "import json,sys; print(json.loads(sys.argv[1])['network']['frontend'])" "$DIAGNOSTICS_JSON"
    )"
    log "iPhone / LAN access (same Wi-Fi network required)"
    echo "Backend:  $LAN_BACKEND_URL"
    echo "Frontend: $LAN_FRONTEND_URL"
    echo "See docs/IPHONE_ACCESS.md for the full walkthrough."
  else
    echo "Backend did not become ready in time — skipping LAN URL lookup." >&2
  fi
fi

log "Done. Use 'bash scripts/stop.sh' to stop dev servers."
