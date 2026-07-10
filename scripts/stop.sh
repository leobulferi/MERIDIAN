#!/usr/bin/env bash
# Stop dev servers started by scripts/start.sh. Idempotent: safe to re-run
# even if nothing is running.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="$ROOT_DIR/data/local/run"

stop_pid_file() {
  local name="$1"
  local pid_file="$RUN_DIR/$name.pid"
  if [ -f "$pid_file" ]; then
    local pid
    pid="$(cat "$pid_file")"
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
      echo "Stopped $name (pid $pid)"
    else
      echo "$name was not running"
    fi
    rm -f "$pid_file"
  else
    echo "$name: no pid file, nothing to stop"
  fi
}

stop_pid_file "backend"
stop_pid_file "frontend"
