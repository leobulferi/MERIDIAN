#!/usr/bin/env bash
# Start local dev servers in the background. Idempotent: re-running restarts any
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
# Phase 0: no FastAPI application exists yet (app code starts in Phase 1 per
# docs/ROADMAP.md), so there is nothing to start. This step becomes a real
# `uvicorn` launch once apps/backend/src/meridian_backend/main.py exists.
BACKEND_MAIN="$BACKEND_DIR/src/meridian_backend/main.py"
stop_if_running "$RUN_DIR/backend.pid"
if [ -f "$BACKEND_MAIN" ] && [ -d "$BACKEND_DIR/.venv" ]; then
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
else
  log "Backend: no application yet (Phase 0) — skipping. Run scripts/setup.sh if you haven't."
fi

# --- Frontend ---
stop_if_running "$RUN_DIR/frontend.pid"
if [ -d "$FRONTEND_DIR/node_modules" ]; then
  log "Starting frontend dev server"
  (
    cd "$FRONTEND_DIR"
    nohup npm run dev -- --host >"$RUN_DIR/frontend.log" 2>&1 &
    echo $! >"$RUN_DIR/frontend.pid"
  )
  echo "Frontend starting — see data/local/run/frontend.log for the dev server URL"
else
  echo "Frontend: dependencies not installed. Run scripts/setup.sh first." >&2
fi

log "Done. Use 'bash scripts/stop.sh' to stop dev servers."
