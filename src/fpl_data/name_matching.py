"""Match player names across FBref and Understat.

The two sites don't share IDs, and spell/format names differently (accents,
punctuation, "Jr.", nicknames). This does an exact match on a normalized
name first, then falls back to fuzzy matching within the same team, and
finally consults a small hand-maintained alias file for anything the
automatic matching can't resolve confidently. Unmatched pairs are reported
back so the alias file can grow week over week as odd cases turn up --
that's what makes match quality compound instead of resetting every run.
"""

from __future__ import annotations

import json
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

DEFAULT_THRESHOLD = 0.82

# Letters that don't decompose into a base letter + combining accent under
# NFKD (so unicodedata alone won't ASCII-fold them), but show up often
# enough in player names (Scandinavian, German, Icelandic) to handle
# explicitly.
_EXTRA_LETTER_MAP = str.maketrans(
    {
        "Ø": "O",
        "ø": "o",
        "Æ": "AE",
        "æ": "ae",
        "Œ": "OE",
        "œ": "oe",
        "ß": "ss",
        "Ð": "D",
        "ð": "d",
        "Þ": "TH",
        "þ": "th",
        "Ł": "L",
        "ł": "l",
    }
)


def normalize_name(name: str) -> str:
    if not isinstance(name, str) or not name:
        return ""
    text = name.translate(_EXTRA_LETTER_MAP)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def load_aliases(path: Path | None) -> dict[str, str]:
    """Load a {right_name: left_name} override map, normalized on both sides."""
    if path is None or not Path(path).exists():
        return {}
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return {normalize_name(k): normalize_name(v) for k, v in raw.items()}


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def match_players(
    left: pd.DataFrame,
    right: pd.DataFrame,
    left_name_col: str,
    right_name_col: str,
    left_team_col: str | None = None,
    right_team_col: str | None = None,
    aliases: dict[str, str] | None = None,
    threshold: float = DEFAULT_THRESHOLD,
) -> pd.DataFrame:
    """Return one row per `right` record: its index, the matched `left`
    index (or NA), how the match was made, and a confidence score.
    """
    aliases = aliases or {}
    left = left.reset_index(drop=True)
    right = right.reset_index(drop=True)

    left_norm = left[left_name_col].map(normalize_name)
    right_norm = right[right_name_col].map(normalize_name)
    left_team = left[left_team_col].map(normalize_name) if left_team_col else None
    right_team = right[right_team_col].map(normalize_name) if right_team_col else None

    exact_index: dict[str, list[int]] = {}
    for i, name in left_norm.items():
        exact_index.setdefault(name, []).append(i)

    rows = []
    for j, r_name in right_norm.items():
        candidate_name = aliases.get(r_name, r_name)
        r_team = right_team.iloc[j] if right_team is not None else None

        left_idx = None
        match_type = "unmatched"
        score = 0.0

        candidates = exact_index.get(candidate_name, [])
        if candidates:
            if r_team is not None and left_team is not None:
                team_filtered = [i for i in candidates if left_team.iloc[i] == r_team]
                candidates = team_filtered or candidates
            left_idx = candidates[0]
            match_type = "alias" if candidate_name in aliases.values() else "exact"
            score = 1.0
        else:
            pool = range(len(left_norm))
            if r_team is not None and left_team is not None:
                team_pool = [i for i in pool if left_team.iloc[i] == r_team]
                pool = team_pool or pool
            best_i, best_score = None, 0.0
            for i in pool:
                s = _similarity(candidate_name, left_norm.iloc[i])
                if s > best_score:
                    best_i, best_score = i, s
            if best_i is not None and best_score >= threshold:
                left_idx = best_i
                match_type = "fuzzy"
                score = best_score

        rows.append(
            {
                "right_index": j,
                "left_index": left_idx,
                "match_type": match_type,
                "score": score,
            }
        )

    return pd.DataFrame(rows)
