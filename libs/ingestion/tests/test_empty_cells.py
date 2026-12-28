"""An empty cell is "no value" only when the recipe names the empty text in `null_values` (D-1855): otherwise it stays an empty text, as a quoted "" does.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/ingestion/tests/test_empty_cells.py -q
"""
import polars as pl
import pytest

from ingestion.declared import unsaid_empty_cells
from ingestion.ingestor import ingest, ingest_file
from utils.errors import IngestionError

TEXT = 'id\tname\tn\nx1\t\t1\nx2\t""\t2\nx3\t   \t3\n'


def schema(words, strip=False, name="String", n="Int64", **field):
    return {"source": {"type": "local_tsv"}, "null_values": words, "strip": strip,
            "input_fields": {"id": {"type": "String"}, "name": {"type": name, **field}, "n": {"type": n}}}


def read(tmp_path, declared, text=TEXT, how=ingest_file):
    path = tmp_path / "t.tsv"
    path.write_text(text)
    if how is ingest_file:
        return ingest_file(path, "T", declared).collect()
    return ingest(path, "T", declared).collect()


@pytest.mark.parametrize("how", [ingest_file, ingest])
def test_without_the_empty_text_an_empty_cell_stays_an_empty_text(tmp_path, how):
    out = read(tmp_path, schema([]), how=how)
    assert out["name"].to_list() == ["", "", "   "]


@pytest.mark.parametrize("how", [ingest_file, ingest])
def test_with_the_empty_text_empty_and_quoted_empty_cells_are_no_value(tmp_path, how):
    assert read(tmp_path, schema([""]), how=how)["name"].to_list() == [None, None, "   "]


def test_with_strip_a_cell_of_spaces_is_an_empty_cell(tmp_path):
    assert read(tmp_path, schema([""], strip=True))["name"].to_list() == [None, None, None]
    assert read(tmp_path, schema([], strip=True))["name"].to_list() == ["", "", ""]


def test_a_list_of_the_field_takes_the_place_of_the_list_of_the_table(tmp_path):
    assert read(tmp_path, schema([""], null_values=["NA"]))["name"].to_list() == ["", "", "   "]
    assert read(tmp_path, schema([], null_values=[""]))["name"].to_list() == [None, None, "   "]


@pytest.mark.parametrize("name, extra", [("Int64", {}), ("Float64", {}), ("Boolean", {}), ("Date", {"format": "%Y-%m-%d"}), ("Enum", {"categories": ["a"]})])
def test_a_column_that_is_not_text_refuses_an_empty_cell_and_says_it_is_one(tmp_path, name, extra):
    text = "id\tname\tn\nx1\t\t1\n"
    with pytest.raises(IngestionError) as refused:
        read(tmp_path, schema([], name=name, **extra), text)
    assert "The data holds an empty cell" in str(refused.value) and "''" not in str(refused.value)
    assert 'add "" to `null_values`' in refused.value.tip
    assert read(tmp_path, schema([""], name=name, **extra), text)["name"].to_list() == [None]


def test_the_refusal_names_the_other_values_and_the_empty_cell(tmp_path):
    with pytest.raises(IngestionError) as refused:
        read(tmp_path, schema([], name="Int64"), "id\tname\tn\nx1\tabc\t1\nx2\t\t2\n")
    assert "the value 'abc' and an empty cell" in str(refused.value)


def test_the_empty_cells_that_the_recipe_does_not_call_no_value_are_counted_by_column(tmp_path):
    declared = schema([], name="Categorical")
    assert unsaid_empty_cells(read(tmp_path, declared).lazy(), declared, declared["input_fields"]) == {"name": 2}
    declared = schema([""])
    assert unsaid_empty_cells(read(tmp_path, declared).lazy(), declared, declared["input_fields"]) == {}
    declared = schema([""], null_values=["NA"])
    assert unsaid_empty_cells(read(tmp_path, declared).lazy(), declared, declared["input_fields"]) == {"name": 2}


def test_no_empty_cell_says_nothing(tmp_path):
    declared = schema([])
    out = read(tmp_path, declared, "id\tname\tn\nx1\ta\t1\n")
    assert unsaid_empty_cells(out.lazy(), declared, declared["input_fields"]) == {}


def test_a_file_without_a_row_and_an_id_that_is_empty(tmp_path):
    declared = schema([])
    assert unsaid_empty_cells(read(tmp_path, declared, "id\tname\tn\n").lazy(), declared, declared["input_fields"]) == {}
    out = read(tmp_path, declared, "id\tname\tn\n\ta\t1\n")
    assert unsaid_empty_cells(out.lazy(), declared, declared["input_fields"]) == {"id": 1}


@pytest.mark.parametrize("how", [ingest_file, ingest])
def test_a_line_with_too_few_fields_is_told_as_that_and_not_as_an_empty_cell(tmp_path, how):
    with pytest.raises(IngestionError) as refused:
        read(tmp_path, schema([]), "id\tname\tn\nx1\ta\t1\nx2\tb\n", how=how)
    assert "fewer fields" in str(refused.value) and "line 3" in str(refused.value) and "empty cell" not in str(refused.value)


def test_a_typed_parquet_column_takes_a_list_that_names_the_empty_text(tmp_path):
    path = tmp_path / "t.parquet"
    pl.DataFrame({"id": ["x1", "x2"], "name": ["", "a"], "n": [1, None]}).write_parquet(path)
    declared = {**schema([""]), "source": {"type": "local_parquet"}}
    out = ingest(path, "T", declared).collect()
    assert out["n"].to_list() == [1, None] and out["name"].to_list() == [None, "a"]
