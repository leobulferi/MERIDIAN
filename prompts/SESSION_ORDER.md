# Meridian Prompt Kit — Recommended Session Order

## Setup (once, before any session)

1. Create an empty project folder on your Mac (e.g., `~/dev/meridian`) and open it in Claude Code.
2. Copy `CLAUDE.md` from this kit into the folder root **before the first session**. Claude Code reads it automatically every session — it is the constitution.
3. Keep the phase prompts outside the repo (or in a `prompts/` folder you gitignore); paste each one as the session's opening message.

## Session plan

Run **one phase per session** (Phase 4 may need two). Fresh sessions per phase keep context clean; `CLAUDE.md` + `docs/IMPLEMENTATION_PLAN.md` + the Git tags carry the state between sessions.

| Session | Paste               | Expected duration/outcome                                                                                                                                                                                                                                                                                              |
| ------- | ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1       | `PHASE_0_PROMPT.md` | Short. Repo, tooling, CI, scripts. Tag `phase-0-complete`.                                                                                                                                                                                                                                                             |
| 2       | `PHASE_1_PROMPT.md` | Medium. Running bilingual dark PWA + backend + DB. Tag `phase-1-complete`.                                                                                                                                                                                                                                             |
| 3       | `PHASE_2_PROMPT.md` | Long. Onboarding, portfolios, CSV, dashboard. Tag `phase-2-complete`.                                                                                                                                                                                                                                                  |
| 4       | `PHASE_3_PROMPT.md` | Medium–long. Providers, real data, provenance. Tag `phase-3-complete`. **Have any needed API key ready** — the prompt tells Claude to ask you only if the chosen provider requires one.                                                                                                                                |
| 5 (–6)  | `PHASE_4_PROMPT.md` | Long. Quant, analysis, decisions, explanations, delivery report. Tags `phase-4-complete`, `v0.1`. If context runs low, end the session at a committed sub-milestone (quant library done → new session: "Continue Phase 4 from the current state; re-read CLAUDE.md and PHASE_4_PROMPT.md; run scripts/test.sh first"). |

## Between sessions (your 5-minute review ritual)

After each phase, before starting the next:

```bash
bash scripts/test.sh          # everything green?
bash scripts/start.sh         # click around, including on your iPhone
git log --oneline -10         # sensible commits + phase tag present?
git status                    # clean, no secrets/db files staged?
```

Also skim the new entry in `docs/IMPLEMENTATION_PLAN.md` — this is where honest deviations must appear. If anything fails, start the next session with: _"Phase N acceptance criteria are failing: \<paste output>. Fix this before any Phase N+1 work, per CLAUDE.md session discipline."_

## Rules already encoded in the prompts (so you don't have to repeat them)

- Each phase gates on the previous tag + green tests and ends with a tagged checkpoint commit.
- Claude must stop at the end of each phase and summarize — it will not roll into the next phase on its own.
- No remote GitHub creation or push without your explicit go-ahead (`docs/GITHUB_SETUP.md` gives you the manual commands).
- No fabricated test results, no unverified providers presented as working, no placeholder screens inside delivered scope.

## After v0.1

Review `DELIVERY_REPORT.md`, use the app with your real Scalable Capital CSV data for a week or two, collect friction notes, and only then commission v0.2 (paper trading + risk-policy engine) as a new prompt set derived from `ROADMAP.md`.
