#!/usr/bin/env bash
# Copy data/local (the gitignored runtime data directory: db, caches, uploads)
# to a timestamped folder under backups/. Idempotent: each run creates a new,
# uniquely named backup and never overwrites a previous one.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE_DIR="$ROOT_DIR/data/local"
BACKUPS_DIR="$ROOT_DIR/backups"
TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
DEST_DIR="$BACKUPS_DIR/$TIMESTAMP"

if [ ! -d "$SOURCE_DIR" ]; then
  echo "No data/local directory found — nothing to back up." >&2
  exit 1
fi

mkdir -p "$DEST_DIR"
# Copy everything except the placeholder .gitkeep; skip run/ (dev-server pid/log files).
rsync -a --exclude '.gitkeep' --exclude 'run/' "$SOURCE_DIR/" "$DEST_DIR/" 2>/dev/null \
  || cp -R "$SOURCE_DIR/." "$DEST_DIR/"

echo "Backed up data/local to $DEST_DIR"
