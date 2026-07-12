#!/usr/bin/env bash
# Reset the DEMO portfolio to its committed seed state (data/demo/portfolio_seed.json).
# Deletes any existing demo portfolio and recreates it from scratch. Idempotent.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/apps/backend"

log() { printf '\n\033[1;34m==> %s\033[0m\n' "$1"; }
fail() { printf '\033[1;31mERROR: %s\033[0m\n' "$1" >&2; exit 1; }

venv_activate() {
  local venv_dir="$1"
  if [ -f "$venv_dir/bin/activate" ]; then
    echo "$venv_dir/bin/activate"
  elif [ -f "$venv_dir/Scripts/activate" ]; then
    echo "$venv_dir/Scripts/activate"
  else
    fail "No activate script found under $venv_dir/bin or $venv_dir/Scripts. Run scripts/setup.sh first."
  fi
}

if [ ! -d "$BACKEND_DIR/.venv" ]; then
  fail "Backend virtualenv missing. Run scripts/setup.sh first."
fi

log "Resetting demo portfolio"
cd "$BACKEND_DIR"
# shellcheck disable=SC1091
source "$(venv_activate "$BACKEND_DIR/.venv")"
alembic upgrade head
python -m meridian_backend.demo_reset
