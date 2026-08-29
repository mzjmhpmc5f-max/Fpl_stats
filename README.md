# Fpl_stats

A weekly-updating local dataset of Premier League player stats — shooting,
xG/xA, defensive contributions, and passing-adjacent metrics — built for
medium-term (3–5 gameweek) FPL transfer planning rather than single-week
reactions.

See [`docs/data-sources.md`](docs/data-sources.md) for the research behind
the data source choice: FBref lost its Opta license in January 2026, so this
pipeline is built on the **official Fantasy Premier League API**, which
already ships Opta-sourced `expected_goals`, `expected_assists`,
`expected_goal_involvements`, `expected_goals_conceded`, and
`defensive_contribution` per player per gameweek, for free, with no scraping
involved.

## Setup

```bash
pip install -r requirements.txt
```

## Weekly update

```bash
python scripts/update_data.py
```

This fetches:

- `bootstrap-static` — teams and season-to-date totals for every player
- `fixtures` — full-season fixture list with FDR, for fixture-run planning
- `element-summary/{id}` — per-gameweek history and prior-season history,
  for every player who has played at least 1 minute this season (raise or
  drop this filter with `--min-minutes`, or pass explicit `--player-ids`)

and writes/updates the CSVs described below. Run it again each week (e.g.
after gameweek deadlines/results) — the per-gameweek and per-season tables
are **upserted**, so re-running never duplicates rows and the dataset
compounds over time instead of being re-derived from scratch. Commit the
updated `data/` files so the history persists across sessions/machines.

Useful flags:

```bash
python scripts/update_data.py --dry-run           # check connectivity, print current GW, no writes
python scripts/update_data.py --all --sleep 0.5   # pull every player, not just ones who've played
python scripts/update_data.py --player-ids 351,233  # restrict to specific FPL element IDs
```

`--sleep` (default 0.3s) is the delay between per-player requests — keep it
polite since a full pull is one HTTP request per player.

## Output files (all under `data/`)

| File | Shape | Refresh behavior |
|---|---|---|
| `teams.csv` | one row per team | overwritten each run |
| `players_static_latest.csv` | one row per player, season-to-date totals as of the last fetch | overwritten each run |
| `snapshots/players_static_gw{N}.csv` | same as above, frozen per gameweek | never overwritten — one file per GW |
| `fixtures.csv` | full-season fixture list with FDR | overwritten each run |
| `players_gw_history.csv` | one row per (player, gameweek) — the core dataset for rolling-form/fixture-run analysis | upserted, keyed on (element_id, round) |
| `players_season_history.csv` | one row per (player, prior season) | upserted, keyed on (element_id, season_name) |

## Tests

```bash
python -m pytest tests/ -q
```

Tests run entirely against fixture JSON in `tests/fixtures/` (no network
calls), covering CSV upsert/overwrite semantics and the full pipeline
transform end-to-end.

## Next step

Bring the generated CSVs (or a summary of them) back to the FPL strategy
chat thread for squad-specific interpretation and transfer/chip
recommendations — this repo only produces the clean, compounding dataset.
