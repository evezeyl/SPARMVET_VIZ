"""The @verify runner `debug_assembler.py` writes what the engine gives for a pipeline recipe (ACTION-RECIPES-1).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_debug_assembler.py -q
"""
from pathlib import Path

import polars as pl
import pytest
from polars.testing import assert_frame_equal

import debug_assembler
from utils.example_data import rebased_text

ROOT = Path(__file__).resolve().parents[3]
JOIN_PAIR = "libs/transformer/tests/data/polars_join_data_analysis_recipe.yaml"


def test_it_writes_the_join_of_the_pair(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    debug_assembler.run_assembler_debug(JOIN_PAIR, None, str(tmp_path))
    got = pl.read_parquet(tmp_path / "EVE_contracted_polars_join.parquet")
    left = pl.read_csv(ROOT / "libs/transformer/tests/data/polars_join_test.tsv", separator="\t", infer_schema_length=0)
    right = pl.read_csv(ROOT / "libs/transformer/tests/data/polars_join_test_right.tsv", separator="\t", infer_schema_length=0)
    assert got.columns == ["id", "g", "n", "f", "s", "v"] and got["id"].to_list() == ["a", "b", "c", "d"]
    assert got["v"].to_list() == [10, 20, None, None] and left.height == 4 and right.height == 3
    assert (tmp_path / "EVE_assembly_polars_join.parquet").exists() and (tmp_path / "EVE_contracted_polars_join.tsv").exists()


def test_a_step_that_names_a_missing_ingredient_fails_and_is_not_skipped(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    bad = tmp_path / "bad_data_analysis_recipe.yaml"
    bad.write_text((ROOT / JOIN_PAIR).read_text().replace("right_ingredient: polars_join_right", "right_ingredient: nothing_like_it"))
    listing = ROOT / JOIN_PAIR.replace(".yaml", ".data.yaml")
    (tmp_path / "bad_data_analysis_recipe.data.yaml").write_text(rebased_text(listing.read_text(), listing.parent, tmp_path))      # the paths start at the recipe's folder (D-1148)
    with pytest.raises(Exception, match="nothing_like_it"):
        debug_assembler.run_assembler_debug(str(bad), None, str(tmp_path / "o"))


def test_a_refused_validate_is_explained_in_plain_words_like_in_the_engine(tmp_path, monkeypatch):
    """The runner collects the join itself: it gives the same plain message as the engine, not Polars' raw words (D35b)."""
    monkeypatch.chdir(ROOT)
    right = tmp_path / "right.tsv"
    right.write_text("id\tv\na\t10\na\t11\nb\t20\n")
    (tmp_path / "left.tsv").write_text((ROOT / "libs/transformer/tests/data/polars_join_test.tsv").read_text())
    bad = tmp_path / "bad_data_analysis_recipe.yaml"
    bad.write_text((ROOT / JOIN_PAIR).read_text().replace("        how: left\n", "        how: left\n        validate: m:1\n", 1))
    # the example-data file names the other right table (W5: the recipe names no data file); its paths are relative to the base given
    (tmp_path / "bad_data_analysis_recipe.data.yaml").write_text(
        "recipe_id: polars_join\ntables:\n  polars_join: {path: left.tsv}\n  polars_join_right: {path: right.tsv}\n")
    with pytest.raises(Exception, match=r"validate 'm:1' asks that the key \['id'\] appears at most once in the second table 'polars_join_right'") as caught:
        debug_assembler.run_assembler_debug(str(bad), str(tmp_path), str(tmp_path / "o"))
    message = str(caught.value)
    assert "did not fulfill" not in message and "validate 'm:1'" in message and "'polars_join_right'" in message and "id=" in message


