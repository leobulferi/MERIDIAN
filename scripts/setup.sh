#!/usr/bin/env bash
# Verify tooling versions, create the backend virtualenv, and install all dependencies.
# Idempotent: safe to re-run.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/apps/backend"
FRONTEND_DIR="$ROOT_DIR/apps/frontend"

log() { printf '\n\033[1;34m==> %s\033[0m\n' "$1"; }
fail() { printf '\033[1;31mERROR: %s\033[0m\n' "$1" >&2; exit 1; }

# POSIX venvs place the activate script in bin/; Windows venvs (including
# python launched from Git Bash) place it in Scripts/. Detect whichever exists.
venv_activate() {
  local venv_dir="$1"
  if [ -f "$venv_dir/bin/activate" ]; then
    echo "$venv_dir/bin/activate"
  elif [ -f "$venv_dir/Scripts/activate" ]; then
    echo "$venv_dir/Scripts/activate"
  else
    fail "No activate script found under $venv_dir/bin or $venv_dir/Scripts."
  fi
}

# --- Python ---
log "Checking Python version (>= 3.11 required)"
if ! command -v python3 >/dev/null 2>&1; then
  fail "python3 not found. Install Python 3.11+ from https://www.python.org/downloads/ or 'brew install python@3.12'."
fi
PY_VERSION="$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
PY_MAJOR="$(echo "$PY_VERSION" | cut -d. -f1)"
PY_MINOR="$(echo "$PY_VERSION" | cut -d. -f2)"
if [ "$PY_MAJOR" -lt 3 ] || { [ "$PY_MAJOR" -eq 3 ] && [ "$PY_MINOR" -lt 11 ]; }; then
  fail "Python $PY_VERSION found, but >= 3.11 is required. Install with 'brew install python@3.12'."
fi
echo "Python $PY_VERSION OK"

# --- Node ---
log "Checking Node version (>= 18 required)"
if ! command -v node >/dev/null 2>&1; then
  fail "node not found. Install Node 18+ LTS from https://nodejs.org/ or 'brew install node'."
fi
NODE_MAJOR="$(node -e 'console.log(process.versions.node.split(".")[0])')"
if [ "$NODE_MAJOR" -lt 18 ]; then
  fail "Node v$(node -v) found, but >= 18 is required. Install with 'brew install node' or via nodejs.org."
fi
echo "Node $(node -v) OK"

if ! command -v npm >/dev/null 2>&1; then
  fail "npm not found (should ship with Node). Reinstall Node from https://nodejs.org/."
fi
echo "npm $(npm -v) OK"

if ! command -v git >/dev/null 2>&1; then
  fail "git not found. Install with 'brew install git' or Xcode Command Line Tools."
fi
echo "git $(git --version | awk '{print $3}') OK"

# --- Backend: virtualenv + dependencies ---
log "Setting up backend virtualenv"
cd "$BACKEND_DIR"
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source "$(venv_activate "$BACKEND_DIR/.venv")"
python -m pip install --upgrade pip -q
pip install -e ".[dev]" -q
deactivate
echo "Backend dependencies installed in apps/backend/.venv"

# --- Frontend: npm dependencies ---
log "Installing frontend dependencies"
cd "$FRONTEND_DIR"
npm install
echo "Frontend dependencies installed"

log "Setup complete"
