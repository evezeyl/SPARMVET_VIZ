"""The retired name of the hash of a stored table (D-0025, D-0345): nothing writes it or reads it, and a table stored under it is still handled safely.

A table stored by an earlier version carries the retired footer entry beside its content key. It is served only under its content key, and the sweep of
another cache version still knows it as a table of this app, without reading the retired name.

Run: PYTHONPATH=. ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_retired_table_hash_name.py -q
"""
from pathlib import Path

import polars as pl

from transformer.anchor import read_anchor_if_key, remove_tables_of_other_version, remove_tables_without_separator, write_anchor

REPO = Path(__file__).resolve().parents[2]
RETIRED = "decision" + "_hash"      # written in two parts so that this file is not a finding of its own
OLD_META = {"sparmvet_" + RETIRED: "k", "sparmvet_tier1_key": "k"}


def _found(root: Path) -> list[str]:
    hits = []
    for folder in ("app", "libs", "assets", "scripts", "config"):
        for path in sorted((root / folder).rglob("*")):
            if path.suffix not in (".py", ".yaml", ".yml", ".js") or "__pycache__" in path.parts or "vendor" in path.parts or "build" in path.parts:
                continue
            text = path.read_text(encoding="utf-8", errors="replace").lower()
            if RETIRED in text or RETIRED.replace("_", " ") in text:
                hits.append(path.relative_to(root).as_posix())
    return hits


def test_nothing_writes_or_reads_the_retired_name():
    assert _found(REPO) == []


def test_the_search_finds_the_retired_name_where_it_is(tmp_path):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "a.py").write_text(f'x = meta["sparmvet_{RETIRED}"]\n')
    assert _found(tmp_path) == ["app/a.py"]


def test_the_footer_of_a_table_written_now_holds_its_key_and_not_the_retired_name(tmp_path):
    path = tmp_path / "r@t.parquet"
    write_anchor(pl.DataFrame({"a": [1]}).lazy(), str(path), key="k", metadata={"sparmvet_tier1_key": "k"})
    footer = pl.read_parquet_metadata(path)
    assert footer["sparmvet_stored_key"] == "k" and not [n for n in footer if RETIRED in n]


def test_an_old_table_is_served_only_under_its_content_key(tmp_path):
    path = tmp_path / "r@t.parquet"
    pl.DataFrame({"a": [1]}).write_parquet(path, metadata=OLD_META)
    assert read_anchor_if_key(path, "sparmvet_tier1_key", "k").collect()["a"].to_list() == [1]
    assert read_anchor_if_key(path, "sparmvet_tier1_key", "other") is None


def test_the_sweeps_still_know_an_old_table_and_leave_a_file_of_another_program(tmp_path):
    for name in ("r@old.parquet", "old.parquet"):
        pl.DataFrame({"a": [1]}).write_parquet(tmp_path / name, metadata={"sparmvet_" + RETIRED: "k"})
    pl.DataFrame({"a": [1]}).write_parquet(tmp_path / "theirs.parquet", metadata={"other": "o"})
    assert remove_tables_without_separator(tmp_path, "@") == ["old.parquet"]
    assert remove_tables_of_other_version(tmp_path, "sparmvet_cache_version", "7") == ["r@old.parquet"]
    assert [p.name for p in tmp_path.iterdir()] == ["theirs.parquet"]
