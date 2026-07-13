# Design system (as of Phase 3)

Dark-only in v0.1 (CLAUDE.md §4/§8) — there is no light theme to switch to yet. Tokens
live in `apps/frontend/src/index.css` as a Tailwind v4 `@theme` block, which turns each
variable below into a matching utility class automatically (e.g. `--color-accent` →
`bg-accent`, `text-accent`, `border-accent`, `outline-accent`, ...).

## Color tokens

| Token                   | Value     | Use                                          |
| ------------------------ | --------- | --------------------------------------------- |
| `--color-bg`              | `#0b0d12` | Page background                                |
| `--color-surface`         | `#14171f` | Cards, headers, sidebar                        |
| `--color-surface-hover`   | `#1b1f2a` | Hover state on surfaces                        |
| `--color-border`          | `#262b36` | Card/input borders                             |
| `--color-text`            | `#e5e7eb` | Primary text                                   |
| `--color-text-muted`      | `#9ca3af` | Secondary text                                 |
| `--color-text-faint`      | `#6b7280` | Placeholders, de-emphasized labels              |
| `--color-accent`          | `#2dd4bf` | Brand accent (teal) — primary actions, links   |
| `--color-accent-strong`   | `#14b8a6` | Accent hover/active                            |
| `--color-accent-soft`     | `#99f6e4` | Accent text on dark accent-tinted backgrounds  |
| `--color-danger`          | `#f87171` | Errors only — not used for "loss" framing      |
| `--color-warning`         | `#fbbf24` | Degraded status                                |
| `--color-success`         | `#34d399` | Confirmations only — not used for "gain" framing |

Deliberately **not** a red/green profit-loss palette: CLAUDE.md §8 rules out "casino
aesthetics" and "excessive red/green" on primary screens. Danger/success are reserved for
system-level meaning (an error occurred / an action succeeded), not portfolio performance.

**Resolved in Phase 3** (unrealized P&L is now displayed, on the positions table and the
dashboard): P&L numbers use plain text with an explicit `+`/`-` sign
(`Intl.NumberFormat`'s `signDisplay: 'always'`), the same neutral text color as
surrounding numbers — no red/green coding. Freshness (`ProvenanceBadge`) does use the
existing status-variant colors (success/warning/accent/neutral), but that's about data
*quality*, not gain/loss: EOD/real-time data reads `success`, cached/delayed reads
`warning`, demo/simulated reads `accent`. The red/green convention stays deferred
indefinitely by design, not just until "a later phase" — it may never be added, per
CLAUDE.md §8.

## Other tokens

- `--radius-card` (`1rem`) — cards, empty/error states.
- `--radius-control` (`0.5rem`) — buttons, inputs, selects, pills inside cards.
- `--font-sans` — system font stack (no web font download, keeps the PWA light on the
  2019 MacBook target).

## Base components (`src/components/ui/`)

`Button` (primary/secondary/ghost × sm/md), `Card`, `Input`, `Select`, `Badge`
(neutral/accent/warning/danger/success — used for the DEMO badge and status pills),
`Skeleton` (loading placeholder), `EmptyState` / `ErrorState` (centered icon+title+
description+action, used for "coming later" screens and failed data fetches), `PageHeader`
(title + description + right-aligned actions), `Tooltip` (hover/focus-triggered,
accessible via `aria-describedby` — used for beginner-glossary-style explanations, e.g.
the Low Resource Mode hint in Settings).

All are plain view components with no business logic or data fetching (CLAUDE.md §7).

Phase 2's new screens (onboarding wizard, portfolio list/detail, CSV import) reused this
set as-is — no new primitives were needed. Phase 3 added two domain-aware components
outside `ui/` (not generic enough to belong there): `ProvenanceBadge` (a thin `Badge`
wrapper mapping `FreshnessCategory` → variant) and `ProvenancePanel` (a fixed-layout
detail block, not really a reusable "primitive"). `PriceChart` is a minimal hand-rolled
SVG line chart — no charting library dependency, the lightest option for a single-series
daily close-price line (see `docs/ARCHITECTURE.md`). Phase 4 added `GlossaryTerm` — a
thin `Tooltip` wrapper that underlines a term (dotted, `decoration-text-faint`) and
shows its beginner title + definition from the `glossary.*` i18n namespace on
hover/focus, used throughout the Portfolio Analysis section and reusable anywhere a
technical term appears.

## Logo

An original geometric mark — a circle bisected by a vertical line ("a meridian line on a
globe") — defined inline in `src/components/Logo.tsx` and as static assets in
`public/favicon.svg` / `public/icons/`. Not copied from any existing brand. PNG manifest
icons are generated from the same shape by
`apps/frontend/scripts/generate-pwa-icons.mjs`; re-run it after changing the mark or
accent color.

## Layout

Desktop: fixed left sidebar with the 5 nav items. Mobile (< `md`): top bar (logo + DEMO
badge) and a fixed bottom nav with the same 5 items — usable down to the iPhone SE width
(375px) and tested at 390px.
