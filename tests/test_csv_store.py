import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fpl_pipeline.csv_store import overwrite_csv, read_rows, upsert_csv


def test_overwrite_csv_replaces_wholesale(tmp_path):
    path = tmp_path / "teams.csv"
    overwrite_csv(path, [{"id": "1", "name": "Arsenal"}], ["id", "name"])
    overwrite_csv(path, [{"id": "2", "name": "Man City"}], ["id", "name"])
    rows = read_rows(path)
    assert rows == [{"id": "2", "name": "Man City"}]


def test_upsert_csv_appends_new_and_keeps_old(tmp_path):
    path = tmp_path / "gw_history.csv"
    upsert_csv(
        path,
        [{"element_id": "1", "round": "1", "points": "10"}],
        key_fields=["element_id", "round"],
        fieldnames=["element_id", "round", "points"],
    )
    upsert_csv(
        path,
        [{"element_id": "1", "round": "2", "points": "5"}],
        key_fields=["element_id", "round"],
        fieldnames=["element_id", "round", "points"],
    )
    rows = read_rows(path)
    assert len(rows) == 2
    assert {r["round"] for r in rows} == {"1", "2"}


def test_upsert_csv_overwrites_matching_key(tmp_path):
    path = tmp_path / "gw_history.csv"
    upsert_csv(
        path,
        [{"element_id": "1", "round": "1", "points": "10"}],
        key_fields=["element_id", "round"],
        fieldnames=["element_id", "round", "points"],
    )
    # Simulate a post-match bonus-point correction on re-fetch of the same GW.
    upsert_csv(
        path,
        [{"element_id": "1", "round": "1", "points": "13"}],
        key_fields=["element_id", "round"],
        fieldnames=["element_id", "round", "points"],
    )
    rows = read_rows(path)
    assert len(rows) == 1
    assert rows[0]["points"] == "13"
