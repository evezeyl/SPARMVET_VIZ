"""The samples line of the right panel (D-1650): samples are different ids, not rows; no id column gives no count; nothing is invented."""
import polars as pl

from utils.entity_words import EntityWords
from app.modules.place_samples import SampleCounts, sample_counts, samples_line


def _lf(ids, extra=None):
    data = {"sample_id": ids}
    data["x"] = extra if extra is not None else list(range(len(ids)))
    return pl.DataFrame(data).lazy()


def test_rows_and_samples_differ():
    before = _lf(["a", "a", "b", "c"])
    got = sample_counts(before, None, ["sample_id"])
    assert got == SampleCounts("sample_id", 3, 3)      # 4 rows, 3 samples


def test_removed_samples_counted_not_rows():
    before = _lf(["a", "a", "b", "c"])
    after = _lf(["a", "c"])      # b lost all rows; one row of a is gone but a stays
    got = sample_counts(before, after, ["sample_id"])
    assert (got.before, got.after) == (3, 2)
    assert samples_line(got, EntityWords("sample", "samples")) == "samples: 3 before, 2 after"


def test_rows_removed_but_no_sample_removed():
    got = sample_counts(_lf(["a", "a", "b"]), _lf(["a", "b"]), ["sample_id"])
    assert (got.before, got.after) == (2, 2)


def test_no_entity_id_column_gives_nothing():
    assert sample_counts(_lf(["a"]), None, ["other_id"]) is None
    assert sample_counts(_lf(["a"]), None, []) is None


def test_column_gone_after_gives_nothing():
    assert sample_counts(_lf(["a", "b"]), pl.DataFrame({"x": [1]}).lazy(), ["sample_id"]) is None


def test_empty_table_and_nulls():
    empty = pl.DataFrame({"sample_id": pl.Series([], dtype=pl.String)}).lazy()
    assert sample_counts(empty, empty, ["sample_id"]) == SampleCounts("sample_id", 0, 0)
    assert sample_counts(_lf(["a", None, "a"]), None, ["sample_id"]).before == 1


def test_numeric_ids_counted_as_text_like_the_audit_log():
    before = pl.DataFrame({"sample_id": [1, 1, 2]}).lazy()
    assert sample_counts(before, None, ["sample_id"]).before == 2


def plain_samples(table: pl.DataFrame) -> tuple:
    """(before, after) with plain Polars on the collected T1 table of ResFinder: all its ids, and the ids that keep a row with identity below 99 (the table has the recipe's own steps and the completion lines)."""
    return table["sample_id"].n_unique(), table.filter(pl.col("identity") < 99)["sample_id"].n_unique()


def test_demo_resfinder_number_through_the_real_places(tmp_path):
    """The numbers of the wired path (the orchestrator's T1 and the audit copy's T1, the two tables the panel reads) equal the numbers counted from the raw files."""
    from pathlib import Path
    from app.modules.audit_log_use import entity_id_columns
    from app.modules.audit_view import PlaceAudit
    from app.modules.orchestrator import DataOrchestrator
    from app.modules.session_manager import make_audit_step
    from app.shared.build import tier1_path_for
    from utils.table_keys import load_data_analysis_recipe
    recipes = Path(__file__).resolve().parents[2] / "testing" / "recipes"
    orch = DataOrchestrator(recipes)
    rid = "1_test_data_ST22_dummy"
    raw = load_data_analysis_recipe(orch.recipe_file(rid)).raw
    original = orch.materialize_tier1(data_analysis_recipe_id=rid, collection_id="ResFinder", output_path=tier1_path_for(tmp_path / "t", rid, "ResFinder"))
    node = make_audit_step("filter_row", {"column": "identity", "op": "lt", "value": 99, "na": "remove"}, reason="r", place="T1:ResFinder", started_from="subtab_amr_heatmap")
    audited = PlaceAudit(orch, tmp_path / "a1", tmp_path / "a2").place_lazy(rid, "T1:ResFinder", [node])
    got = sample_counts(original, audited, entity_id_columns(raw))
    table = original.collect()
    assert plain_samples(table) == (got.before, got.after) == (42, 24)     # 24: counted from the hits file with the csv module (identity below 99)
    data = Path(__file__).resolve().parents[2] / "testing" / "data" / "1_test_data_ST22_dummy"      # the 42 are the ids of the two raw files together (38 in the hits file, 4 only in the metadata: completion lines)
    ids = set(pl.read_csv(data / "test_data_ResFinder_20260307_105756.tsv", separator="\t", infer_schema_length=0)["sample_id"])
    ids |= set(pl.read_csv(data / "test_metadata_20260307_105756.tsv", separator="\t", infer_schema_length=0)["sample_id"])
    assert len(ids) == got.before
