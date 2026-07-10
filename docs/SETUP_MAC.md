# Setup on the target Mac (MacBook Pro 13" 2019, Intel i5, 8 GB RAM)

This is the primary development and hosting machine for Meridian (see `CLAUDE.md` §3).
These instructions were verified on that class of machine during Phase 0.

## 1. Prerequisites

Meridian needs:

- **Python 3.11+**
- **Node.js 18+ (LTS)**
- **npm** (ships with Node)
- **git**

Check what you have:

```bash
python3 --version
node --version
npm --version
git --version
```

If anything is missing or too old, install via [Homebrew](https://brew.sh/):

```bash
# Homebrew itself, if not already installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

brew install python@3.12   # any 3.11+ works
brew install node          # installs current Node LTS
brew install git
```

Xcode Command Line Tools (`xcode-select --install`) may also be required for some Python
packages that compile native extensions.

## 2. Known environment notes from Phase 0 verification

- The frontend toolchain (Vite, `@vitejs/plugin-react`) is deliberately pinned to majors
  that support Node 18–22 without requiring Node ≥ 22.12 (Vite 8's default bundler,
  Rolldown, ships platform-specific native binaries that npm can fail to install
  correctly — a known npm optional-dependency issue — when the installed Node version is
  just below that floor). If your Node is ≥ 22.12 or on the 20.19+ LTS line, this doesn't
  affect you either way.
- Disk space: keep at least ~2 GB free before running `npm install` for the frontend;
  the dependency tree (React, Vite, ESLint, Vitest, Testing Library, etc.) needs headroom
  to install and cache.

## 3. Clone and set up

```bash
git clone <your-repo-url> meridian
cd meridian
bash scripts/setup.sh
```

`scripts/setup.sh` verifies your Python/Node versions, creates `apps/backend/.venv`, and
installs both backend and frontend dependencies. It's idempotent — safe to re-run.

## 4. Verify everything works

```bash
bash scripts/test.sh                       # lint, type check, tests (backend + frontend)
cd apps/frontend && npm run build && cd ../..  # production build
```

## 5. Running the app locally

```bash
bash scripts/start.sh   # starts dev server(s) in the background
bash scripts/stop.sh    # stops them
```

In Phase 0 there is no backend application yet, so `scripts/start.sh` only starts the
frontend dev server. From Phase 1 onward it also starts the FastAPI backend.

## 6. Accessing from iPhone (same LAN)

Once the frontend dev server is running with `--host` (as `scripts/start.sh` does), it
binds to all network interfaces. Find your Mac's LAN IP (`ipconfig getifaddr en0` on
Wi-Fi) and open `http://<mac-lan-ip>:5173` in Safari on your iPhone, as long as both
devices are on the same network. Monitoring/analysis only works while the Mac and its
dev server are running — there is no cloud deployment in v0.1; 24/7 access from outside
the LAN would require a future cloud deployment (out of scope for v0.1, see
`docs/ROADMAP.md`).

## 7. Backing up local data

```bash
bash scripts/backup.sh
```

Copies `data/local` (the SQLite database and other runtime data, once they exist) to a
timestamped folder under `backups/` (gitignored, stays local to this machine).
