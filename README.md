# Fpl_stats

A local, weekly-updating Premier League player stats pipeline for medium-term FPL
planning (fixture runs, chip timing, transfer/captaincy calls spanning 3-5
gameweeks) — not just next-week reactions.

Each week you run the pipeline once, and it pulls that gameweek's per-player
shooting/passing/defensive-action stats plus season-to-date xG/xA, then adds
them to a local history file. The dataset compounds gameweek over gameweek
instead of being pulled fresh (and un-comparable) every time you ask a
question about the squad.

## Data sources and why

- **FBref** (via [soccerdata](https://soccerdata.readthedocs.io/)) — the
  primary source. FBref supports a genuine "Share & Export" CSV flow in the
  browser; soccerdata automates the same publicly served pages and caches
  everything it downloads. Gives per-player, per-match shooting, passing and
  defensive-action counts, plus season-cumulative standard/shooting/misc/
  playing-time/keeper tables.
- **Understat** (via [understatapi](https://github.com/534n5/understatapi))
  — a documented, public Python wrapper around Understat's own JSON
  endpoints. Gives season-to-date xG/xA/npxG per player.
- **Not used**: direct scraping of Understat's rendered HTML pages
  (disallowed by their robots.txt) and WhoScored (Imperva-protected — scraping
  it would violate their ToS). Both are deliberately out of scope.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

FBref now requires a real browser to render its stats tables (plain HTTP
requests are blocked), so soccerdata drives an actual Chrome/Chromium
instance under the hood. You need Chrome or Chromium installed locally. If
it isn't on your default PATH, point at it explicitly:

```bash
python -m fpl_data.cli --gameweek 4 --path-to-browser /path/to/chrome
```

**Known limitation**: this only works from a machine/environment with (a) an
installed, launchable Chrome/Chromium and (b) unrestricted outbound network
access to `fbref.com` and `understat.com`. It will not run inside a
network-sandboxed CI/cloud container that only allowlists a handful of hosts
(package registries, etc.) — there's no way around that without bypassing
the sandbox's network policy, which this project deliberately doesn't do.
Run it from your own machine.

## Usage

```bash
python -m fpl_data.cli --gameweek 4
```

This writes, under `data/`:

```
data/gw04/fbref_player_match_summary.csv     # per-player, per-match: shots, passing, tackles, interceptions, blocks...
data/gw04/fbref_season_standard.csv          # season-to-date snapshot (one file per stat type)
data/gw04/fbref_season_shooting.csv
data/gw04/fbref_season_misc.csv
data/gw04/fbref_season_playing_time.csv
data/gw04/fbref_season_keeper.csv
data/gw04/understat_season_snapshot.csv      # season-to-date xG/xA/npxG per player
data/gw04/players_combined.csv               # this gameweek's FBref rows + matched Understat xG/xA
data/gw04/unmatched_understat_players.csv    # only written if some players couldn't be name-matched
data/history/players_history.csv             # players_combined.csv from every gameweek run so far, keyed on (gameweek, player, team)
```

Useful flags:

- `--fbref-season` / `--understat-season` — override the auto-detected
  season codes (FBref: `"2627"` for 2026-27; Understat: `"2026"` for the
  season starting in 2026). Defaults are computed from today's date.
- `--skip-understat` — FBref-only run (no xG/xA merge).
- `--skip-season-tables` — skip the season-cumulative FBref tables, only
  fetch this gameweek's match stats.
- `--no-headless` — show the browser window (useful for debugging).
- `--out-dir` — write somewhere other than `data/`.

Re-running a gameweek overwrites that gameweek's rows in the history file
rather than duplicating them, so it's safe to re-run after a correction.

### Player name matching

FBref and Understat use different name spellings/formats for the same
player. The pipeline exact-matches normalized names first, then falls back
to fuzzy matching within the same team. Anything it can't confidently
resolve is written to `unmatched_understat_players.csv` — check that file,
and add a manual override to `config/name_aliases.json`:

```json
{
  "Understat Name": "FBref Name"
}
```

This file is meant to grow over time as you spot mismatches, so match
quality compounds along with the data.

## Next step

Once you've got a few gameweeks of `players_combined.csv` / history data,
bring the CSVs into the Claude.ai chat thread that has the squad context
(team, formation, chips, preferences) for FPL-specific interpretation and
recommendations — this repo only handles data collection, not squad advice.

## Project layout

```
src/fpl_data/
  config.py            season/league defaults, shared paths
  fbref_source.py       FBref fetch + schedule/gameweek filtering
  understat_source.py   Understat fetch
  name_matching.py       cross-source player name matching
  merge.py                combine sources, maintain history file
  cli.py                  weekly update entrypoint
config/name_aliases.json  manual name-matching overrides
tests/                    unit tests for matching/merge/fbref-parsing logic (no network needed)
```

Run tests with:

```bash
pip install pytest
python -m pytest
```
