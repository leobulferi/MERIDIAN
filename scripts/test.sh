#!/usr/bin/env bash
# Run backend (ruff, mypy, pytest) and frontend (eslint, tsc, vitest) checks.
# Mirrors .github/workflows/ci.yml. Exits non-zero if any step fails.
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/apps/backend"
FRONTEND_DIR="$ROOT_DIR/apps/frontend"

FAILED=0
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

run_step() {
  local desc="$1"; shift
  log "$desc"
  if ! "$@"; then
    echo "FAILED: $desc" >&2
    FAILED=1
  fi
}

# --- Backend ---
if [ ! -d "$BACKEND_DIR/.venv" ]; then
  echo "Backend virtualenv missing. Run scripts/setup.sh first." >&2
  FAILED=1
else
  (
    cd "$BACKEND_DIR"
    # shellcheck disable=SC1091
    source "$(venv_activate "$BACKEND_DIR/.venv")"
    run_step "Backend: ruff check" ruff check .
    run_step "Backend: mypy" mypy .
    run_step "Backend: pytest" pytest -q
    exit $FAILED
  ) || FAILED=1
fi

# --- Frontend ---
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  echo "Frontend dependencies missing. Run scripts/setup.sh first." >&2
  FAILED=1
else
  (
    cd "$FRONTEND_DIR"
    FAILED=0
    run_step "Frontend: eslint" npx eslint .
    run_step "Frontend: prettier --check" npx prettier --check .
    run_step "Frontend: tsc --noEmit" npx tsc -b --noEmit
    run_step "Frontend: vitest" npx vitest run
    exit $FAILED
  ) || FAILED=1
fi

if [ "$FAILED" -ne 0 ]; then
  printf '\n\033[1;31mOne or more checks failed.\033[0m\n'
  exit 1
fi

printf '\n\033[1;32mAll checks passed.\033[0m\n'
