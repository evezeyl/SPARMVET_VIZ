"""A step that fails while the table is built is told with its number and action, whatever the failure (a column not found, types that do not fit)."""
import polars as pl
import pytest

from transformer.data_assembler import DataAssembler
from transformer.data_wrangler import DataWrangler
from utils.errors import TransformationError


def _ask_the_names(lf, spec):
    """An action that reads the names while it is built, as several actions do."""
    lf.select(spec["columns"]).collect_schema()
    return lf


def _wrong_types(lf, spec):
    raise pl.exceptions.SchemaError("type Int64 is not type String")


def _register(monkeypatch, module, probe):
    actions = {"first": lambda lf, spec: lf, "probe": probe}
    monkeypatch.setattr(module, "get_action_function", lambda name: actions[name])


@pytest.mark.parametrize("probe, words", [(_ask_the_names, 'the column "nothing" is not in the table at this step; '), (_wrong_types, "the types do not fit: ")], ids=["column", "types"])
def test_a_wrangling_step_is_numbered(monkeypatch, probe, words):
    from transformer import data_wrangler
    _register(monkeypatch, data_wrangler, probe)
    with pytest.raises(TransformationError) as error:
        DataWrangler().run(pl.LazyFrame({"a": [1]}), [{"action": "first"}, {"action": "probe", "columns": ["nothing"]}])
    assert str(error.value).startswith(f"step 2 ('probe') failed: {words}")
    assert "unexpected" not in str(error.value)


@pytest.mark.parametrize("probe, words", [(_ask_the_names, 'the column "nothing" is not in the table at this step; '), (_wrong_types, "the types do not fit: ")], ids=["column", "types"])
def test_a_step_of_a_join_is_numbered(monkeypatch, probe, words):
    from transformer import data_assembler
    _register(monkeypatch, data_assembler, probe)
    assembler = DataAssembler({"left": pl.LazyFrame({"a": [1]})}, recipe_id="r", join_id="j")
    with pytest.raises(TransformationError) as error:
        assembler.assemble([{"action": "first"}, {"action": "probe", "columns": ["nothing"]}])
    assert str(error.value).startswith(f"step 2 ('probe') failed: {words}")
