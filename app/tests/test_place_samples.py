"""The samples line of the right panel (D-1650): samples are different ids, not rows; no id column gives no count; nothing is invented."""
import polars as pl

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
    assert samples_line(got) == "samples: 3 before, 2 after"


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
