# FPL Data Pipeline — Source Research (as of 2026-08-29)

Research pass required before building any scraper/pipeline, per project brief.
Goal: confirm which sources are legitimate to build on for a weekly-updating,
locally-cached dataset covering shooting/xG, xA, defensive actions, and passing
for Premier League players.

## Headline finding

**The official Fantasy Premier League API already ships Opta-sourced advanced
metrics per player, per gameweek, for free, with no scraping involved.** This
should be the backbone of the pipeline, not a scraped third-party site.

- `https://fantasy.premierleague.com/api/bootstrap-static/` — all players/teams,
  season-to-date totals including `expected_goals`, `expected_assists`,
  `expected_goal_involvements`, `expected_goals_conceded`,
  `defensive_contribution` (new since 2025/26, drives the DEF/MID defensive
  points rule), ICT index, minutes, prices, ownership.
- `https://fantasy.premierleague.com/api/element-summary/{id}/` — per-player
  gameweek-by-gameweek history for the current season (`history`) and prior
  seasons (`history_past`), same advanced fields broken out by fixture — this
  is exactly the granularity a 3–5 GW rolling-form view needs.
- `https://fantasy.premierleague.com/api/fixtures/` — fixture list with FDR,
  needed for medium-term fixture-run planning.
- No auth, no key, no documented rate limit; it's the same public JSON the
  official FPL site itself calls, and a large existing ecosystem of
  third-party FPL tools (`fpl` python package, Vaastav's historical archive,
  etc.) already builds on it. This data is licensed to the Premier
  League/FPL directly and is unaffected by Stats Perform pulling FBref's feed.

This alone covers xG, xA, xGI, xG-conceded, and defensive contributions
(clearances/blocks/interceptions/tackles-based) for every PL player, current
season and history, which is most of what the brief asked for — without
touching a single site whose ToS is ambiguous.

## Sources checked

| Source | Status | Verdict |
|---|---|---|
| **FBref** | Confirmed: Stats Perform terminated FBref's Opta license on Jan 20, 2026 and required removal of all Opta-derived stats (xG, progressive passing, defensive actions, SCA). Basic stats (goals/assists/appearances/minutes) and the historical archive pre-dating the cutoff remain, but nothing advanced updates going forward. | **Do not build on it for current-season advanced stats.** Fine only as a source of basic counting stats or pre-2026 historical data. |
| **Official FPL API** | Free, first-party, public JSON, no ToS restriction on personal/analytical use, already includes xG/xA/xGI/xGC/defensive_contribution per GW. | **Primary source.** |
| **Understat** | Best remaining free xG source (top-5 leagues + RPL, shot-level xG/npxG back to 2014/15). No official API — data is embedded JSON in the page HTML, so any pull is a scrape. No published ToS blanket-prohibiting automated access was found (unlike Sofascore/FotMob below), and the community norm is light polling (~8 req/min) with local caching. Could not directly confirm current `robots.txt` from this environment (outbound fetch to the site is blocked here) — **verify `understat.com/robots.txt` directly before scheduling any automated pull**, respect it, cache aggressively, and never re-pull data already stored. | **Optional secondary source**, used sparingly and cached — for shot-map-level detail the FPL API doesn't give (e.g. shot location, xG per shot). Not required for the core use case since FPL API already supplies aggregate xG/xA. |
| **Sofascore** | Terms of service explicitly prohibit "data mining, robots, or similar data gathering and extraction tools." | **Excluded.** Scraping it would violate stated ToS regardless of technical feasibility. |
| **FotMob** | Terms of service explicitly prohibit automated/bulk/systematic data extraction ("screen scraping") without written consent. | **Excluded**, same reason. |
| **StatsBomb open data** (`github.com/statsbomb/open-data`) | Genuinely free and legitimately licensed for research/personal use, but coverage is narrow: mostly international tournaments, women's football, and a handful of historical seasons (e.g. Premier League 2015/16 only — no current-season PL data). | **Not usable as a live source.** Useful only as a schema/methodology reference (their event-data taxonomy is the industry standard), not for 2026/27 data. |

## Recommended pipeline shape

1. **Primary weekly pull**: official FPL API (`bootstrap-static`, `fixtures`,
   `element-summary/{id}` for every rostered/watchlist player) →
   append to a per-gameweek CSV snapshot (`data/gw{N}/players.csv`,
   `fixtures.csv`) so the dataset compounds week over week instead of being
   re-derived from scratch.
2. **Optional enrichment**: a rate-limited, cached Understat pull for
   shot-level xG detail, gated behind an explicit robots.txt/ToS check at
   build time, only for players under active consideration (not the full
   player pool) to keep request volume low.
3. **Explicitly out of scope**: Sofascore, FotMob, or any other source whose
   terms prohibit automated extraction.

## Open item before writing the scraper

Confirm `understat.com/robots.txt` and current Terms of Use directly (this
research pass could not reach the site from this environment) before wiring
up the optional Understat enrichment step. If it turns out to disallow
automated access, drop step 2 and rely on the FPL API alone, which already
covers the core xG/xA/defensive-contribution need.
