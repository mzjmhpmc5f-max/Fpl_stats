"""Small CSV upsert/overwrite helpers so the local dataset compounds over
time instead of being re-derived from scratch on every run.
"""
from __future__ import annotations

import csv
from pathlib import Path


def read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_rows(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def overwrite_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> int:
    """Replace the file wholesale. Use for authoritative-as-of-fetch tables
    (teams, fixtures, current static snapshot) where old rows shouldn't
    linger once the source no longer reports them.
    """
    write_rows(path, rows, fieldnames)
    return len(rows)


def upsert_csv(path: Path, new_rows: list[dict], key_fields: list[str], fieldnames: list[str]) -> int:
    """Merge new_rows into the existing CSV at path, keyed by key_fields.

    A row whose key already exists is replaced (values can change on
    re-fetch, e.g. post-match bonus-point corrections); a new key is
    appended. Existing rows whose key isn't in new_rows are kept untouched
    — this is what lets the dataset compound week over week without
    needing to re-pull history that's already stored locally.
    """
    existing = read_rows(path)
    merged: dict[tuple, dict] = {tuple(row.get(k, "") for k in key_fields): row for row in existing}
    for row in new_rows:
        key = tuple(str(row.get(k, "")) for k in key_fields)
        merged[key] = row

    ordered = sorted(merged.values(), key=lambda r: tuple(str(r.get(k, "")) for k in key_fields))
    write_rows(path, ordered, fieldnames)
    return len(ordered)
