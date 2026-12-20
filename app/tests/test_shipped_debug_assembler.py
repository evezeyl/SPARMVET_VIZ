"""The @verify runner debug_assembler.py on the shipped demo recipe.

Moved from libs/transformer/tests/test_debug_assembler.py (D-0801, M751 point 2a): these tests read the shipped app recipes, data or examples, so they belong to the app and not to the library.
"""
from pathlib import Path
import polars as pl
import pytest
from polars.testing import assert_frame_equal
import importlib.util

_spec = importlib.util.spec_from_file_location("debug_assembler", Path(__file__).resolve().parents[2] / "libs/transformer/tests/debug_assembler.py")
debug_assembler = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(debug_assembler)

ROOT = Path(__file__).resolve().parents[2]
SHIPPED = "testing/recipes/1_test_data_ST22_dummy.yaml"


def test_a_shipped_pipeline_recipe_is_assembled_for_every_join(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    debug_assembler.run_assembler_debug(SHIPPED, None, str(tmp_path))
    files = sorted(tmp_path.glob("EVE_contracted_*.parquet"))
    assert len(files) >= 5 and all(pl.read_parquet(f).height > 0 for f in files)


def test_a_source_table_a_plot_reads_directly_is_written_under_its_name(tmp_path, monkeypatch):
    """A plot reads one place (`from:`): a source table (QA_year_types), a named T2 (country_year_counts) or a named T3 (hits_no_hit_labelled, which reads the named T2 hits_by_gene_count of ResFinder).
    Each gets its contracted file under the name of the place, as the gallery looks for it. Edge: a table or place no plot reads is not written (ResFinder itself, Curiosity)."""
    monkeypatch.chdir(ROOT)
    debug_assembler.run_assembler_debug(SHIPPED, None, str(tmp_path))
    for table in ("hits_no_hit_labelled", "QA_year_types", "country_year_counts"):
        assert pl.read_parquet(tmp_path / f"EVE_contracted_{table}.parquet").height > 0
        assert (tmp_path / f"EVE_contracted_{table}.tsv").exists()
    assert not (tmp_path / "EVE_contracted_Curiosity.parquet").exists()
    assert not (tmp_path / "EVE_contracted_ResFinder.parquet").exists(), "no plot reads the table ResFinder: only its places"
    assert not (tmp_path / "EVE_contracted_QA_aggregated_no_key.parquet").exists(), "the plot reads the named T2 of this table, not the table"
