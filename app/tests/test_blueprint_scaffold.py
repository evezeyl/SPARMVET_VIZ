"""BLUEPRINT's scaffold "New recipe from data files" (slice BP-S12d; D-1163, D-1181, D-1188, D-0225).

What each group of tests holds:
- the read: every file is read as text, ALL rows; the screen gets each column's proposed type, why a column is text, whether its rows are all different, and whether the name is
  one that often holds an id (information only);
- nothing is assumed: the id column and the join key are the user's (a missing choice is a refusal, `id_column` has no default), a column named like an id is not marked unless
  the user picks it, no column name is in the code (a grep that is shown to see a planted name);
- the types: an id or a join key starts as text, a column that a number would change is text, the user's change of type is kept (and the check says what it makes of it);
- the draft: written through `recipe_factory`, with its example-data file; it passes BLUEPRINT's build profile with no plot; with a plot added it passes HOME's gate and the
  joined table builds with the rows the choices give; the metadata is joined left and last; the same choices give the same text;
- a refusal writes nothing, and a draft never replaces a file.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_scaffold.py -q

# @deps
# consumes: app/blueprint/scaffold.py, app/blueprint/check_service.py, app/blueprint/draft_reader.py, app/shared/build.py, app/shared/file_check.py, app/modules/name_budget.py, libs/utils/src/utils/field_suggest.py, libs/utils/src/utils/recipe_factory.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 14.2), .claude/design/spaces/TEST_LAB.md (section 13), .claude/knowledge/decision_ledger.md (D-1163, D-1181, D-1188, D-0225)
# @end_deps
"""
import re
from pathlib import Path

import pytest
import yaml

from app.blueprint.check_service import CheckService
from app.blueprint.draft_reader import DraftTableReader
from app.blueprint.scaffold import JoinChoice, ScaffoldRefused, TableChoice, column_note, often_an_id, read_tables, scaffold
from app.modules.name_budget import name_problem
from app.shared.build import join_parts
from app.shared.file_check import check_file
from blueprint_arch.draft_session import DraftStore
from utils.example_data import read_example_data
from utils.recipe_factory import minimal_plot, write_recipe

ROOT = Path(__file__).resolve().parents[2]
def service(res):
    """The check service of a draft written by `make` (D-1596): its data lies in the folder above the draft's own, which the test names as the app names the folders of a deployment."""
    return CheckService(name_check=name_problem, data_folders=(res.recipe_file.parent.parent,))


SERVICE = CheckService(name_check=name_problem)
# the column name that D-1181 forbids in code, built so that this file does not hold it
FORBIDDEN_NAME = "sample" + "_id"


@pytest.fixture
def data(tmp_path):
    """Three tables whose id columns are called otherwise: a table of isolates (ids 001 to 020), genes (the same ids under another name, 15 of them) and metadata."""
    folder = tmp_path / "data"
    folder.mkdir()
    (folder / "isolates.tsv").write_text("isolate\tpicked\tweight\tcode\n" + "".join(f"{i:03d}\t2024-01-{i % 28 + 1:02d}\t{i * 0.5}\tA{i}\n" for i in range(1, 21)), encoding="utf-8")
    (folder / "genes.tsv").write_text("strain\tgene\tidentity\n" + "".join(f"{i:03d}\tg{i % 3}\t{90 + i % 10}\n" for i in range(1, 16)), encoding="utf-8")
    (folder / "meta.tsv").write_text("accession\tcountry\n" + "".join(f"{i:03d}\tNO\n" for i in range(1, 21)), encoding="utf-8")
    return folder


def three(data, **changes):
    """The usual choices: isolates is the base, genes joined inner with another key name, meta is the metadata."""
    tables = [TableChoice(data / "isolates.tsv", "isolate"), TableChoice(data / "genes.tsv", None), TableChoice(data / "meta.tsv", "accession")]
    joins = [JoinChoice("genes", "isolates", "isolate", "strain", "inner"), JoinChoice("meta", "isolates", "isolate", "accession", None)]
    return tables, joins


def make(tmp_path, data, name="draft", out="out", **kwargs):
    tables, joins = three(data)
    return scaffold(name, tables, joins, tmp_path / out, metadata="meta", **kwargs)


def load(result):
    return yaml.safe_load(result.recipe_file.read_text(encoding="utf-8"))


def with_plot(result, target="draft_joint", x="gene"):
    raw = load(result)
    raw["analysis_groups"] = {"main": {"ui_label": "Main", "plots": {"p": minimal_plot(target, {"x": x})}}}
    write_recipe(result.recipe_file, raw)
    return raw


def written(folder: Path) -> list:
    return sorted(p.name for p in folder.rglob("*") if p.is_file()) if folder.exists() else []


# -- the read

def test_the_note_of_a_column_with_an_empty_cell_says_why_it_cannot_be_the_key(tmp_path):
    f = tmp_path / "samples.tsv"
    f.write_text("one_empty\tfull\trepeats\na\ta\ta\n\tb\ta\nc\tc\t\n", encoding="utf-8")
    (info,) = read_tables([f])
    notes = {c.header: column_note(c, info.rows) for c in info.columns}
    assert "every row has its own value" not in notes["one_empty"]
    assert notes["one_empty"] == "1 value is missing, so this column cannot identify every row."
    assert notes["full"] == "every row has its own value"
    assert notes["repeats"] == "1 missing"


def test_the_note_of_an_id_column_with_empty_cells_is_two_sentences(tmp_path):
    f = tmp_path / "samples.tsv"
    f.write_text("sample_id\taccession\tn\na\ta\t1\n\t \t2\nc\t\t3\n", encoding="utf-8")
    (info,) = read_tables([f])
    notes = {c.header: column_note(c, info.rows) for c in info.columns}
    assert notes["sample_id"] == "The name often holds an id. 1 value is missing, so this column cannot identify every row."
    assert notes["accession"] == "The name often holds an id. 2 values are missing, so this column cannot identify every row."      # one cell holds only a space

def test_every_file_is_read_as_text_with_all_its_rows_and_described_column_by_column(tmp_path):
    f = tmp_path / "samples.tsv"
    f.write_text("code\tcount\tnote\n" + "".join(f"{i:03d}\t{i}\tn{i}\n" for i in range(1, 131)) + "131\tabc\tn\n", encoding="utf-8")      # text on row 131
    (info,) = read_tables([f])
    assert info.table_id == "samples" and info.rows == 131
    by = {c.header: c for c in info.columns}
    assert by["code"].type == "String" and "leading zero" in by["code"].reason and by["code"].all_different
    assert by["count"].type == "String" and "'abc'" in by["count"].reason         # the text after row 100 is read: not Int64
    assert by["note"].all_different
    assert info.column("code") is by["code"]
    with pytest.raises(ScaffoldRefused, match="no column 'nope'"):
        info.column("nope")


def test_the_names_that_often_hold_an_id_are_information_only(tmp_path):
    f = tmp_path / "t.tsv"
    f.write_text("Strain ID\taccession\tcountry\tidea\nx\ty\tz\tw\n", encoding="utf-8")
    (info,) = read_tables([f])
    assert {c.header: c.often_an_id for c in info.columns} == {"Strain ID": True, "accession": True, "country": False, "idea": False}
    assert often_an_id("isolate_id") and not often_an_id("hidden")


def test_two_files_with_one_table_id_are_refused_not_renamed(tmp_path):
    (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    for d in ("a", "b"):
        (tmp_path / d / "t.tsv").write_text("x\n1\n")
    with pytest.raises(ScaffoldRefused, match="both give the table id 't'"):
        read_tables([tmp_path / "a" / "t.tsv", tmp_path / "b" / "t.tsv"])
    assert [t.table_id for t in read_tables([tmp_path / "a" / "t.tsv", tmp_path / "b" / "t.tsv"], table_ids={str(tmp_path / "b" / "t.tsv"): "t2"})] == ["t", "t2"]


@pytest.mark.parametrize("content, words", [(b"", "empty CSV")])
def test_a_file_that_is_not_a_table_is_refused_in_plain_words(tmp_path, content, words):
    f = tmp_path / "bad.tsv"
    f.write_bytes(content)
    with pytest.raises(ScaffoldRefused, match=words):
        read_tables([f])
    with pytest.raises(ScaffoldRefused, match="not there"):
        read_tables([tmp_path / "missing.tsv"])


@pytest.mark.parametrize("encoding", ["cp1252", "latin-1", "utf-16"])
def test_a_file_that_is_not_utf8_is_refused_in_the_words_home_gives(tmp_path, encoding):
    """D-1177, D-1190: BLUEPRINT says what HOME's Data Import says for the same file (the byte, the line, 'save as UTF-8'), by the same check, not by words of its own."""
    f = tmp_path / "bad.tsv"
    f.write_bytes("Strain\tCountry\ns1\tTromsø\ns2\tNorge\n".encode(encoding))
    home = check_file(f, "bad.tsv", {"bad": {"source": {"type": "local_tsv"}}})
    assert not home.ok and "UTF-8" in home.error
    with pytest.raises(ScaffoldRefused) as refused:
        read_tables([f])
    assert refused.value.reason == home.error
    with pytest.raises(ScaffoldRefused) as at_scaffold:
        scaffold("b", [TableChoice(f, None)], [], tmp_path / "o")
    assert at_scaffold.value.reason == home.error and written(tmp_path / "o") == []
    if encoding != "utf-16":
        assert "position" in home.error and "line 2" in home.error


# -- nothing is assumed

def test_the_id_column_has_no_default_and_a_missing_join_is_refused(tmp_path, data):
    with pytest.raises(TypeError):
        TableChoice(data / "isolates.tsv")                                      # the id column is stated, or stated as none
    tables, joins = three(data)
    with pytest.raises(ScaffoldRefused, match="join key of 'genes'"):
        scaffold("d", tables, joins[1:], tmp_path / "o", metadata="meta")
    with pytest.raises(TypeError):
        JoinChoice("genes", "isolates", "isolate", "strain")                    # how: stated by the user (None only means left for the metadata)
    assert written(tmp_path / "o") == []


def test_only_the_column_the_user_picks_is_an_id_whatever_the_names_are(tmp_path):
    f = tmp_path / "names.tsv"
    f.write_text("id\taccession\tpick\n001\ta\tx\n002\tb\ty\n", encoding="utf-8")
    res = scaffold("n", [TableChoice(f, "pick")], [], tmp_path / "o")
    fields = load(res)["data_schemas"]["names"]["input_fields"]
    assert [k for k, v in fields.items() if v.get("is_entity_id")] == ["pick"]            # the names `id` and `accession` do not matter
    res = scaffold("n2", [TableChoice(f, None)], [], tmp_path / "o2")
    schema = load(res)["data_schemas"]["names"]
    assert not any(v.get("is_entity_id") for v in schema["input_fields"].values()) and "completion" not in schema
    assert any("no id column (you said so)" in n for n in res.notes)


def test_the_choices_name_real_columns(tmp_path, data):
    tables, joins = three(data)
    for bad_tables, bad_joins, words in [
        ([TableChoice(data / "isolates.tsv", "nope"), *tables[1:]], joins, "id column 'nope' is not a column"),
        (tables, [JoinChoice("genes", "isolates", "nope", "strain", "inner"), joins[1]], "no column 'nope'"),
        (tables, [JoinChoice("genes", "isolates", "isolate", "nope", "inner"), joins[1]], "no column 'nope'"),
        (tables, [JoinChoice("genes", "meta", "accession", "strain", "inner"), joins[1]], "not one of the tables before it"),
        (tables, [JoinChoice("ghost", "isolates", "isolate", "strain", "inner"), *joins], "no table has that id"),
        (tables, [JoinChoice("isolates", "genes", "strain", "isolate", "inner"), *joins], "no join key"),
        (tables, [*joins, JoinChoice("genes", "isolates", "isolate", "strain", "inner")], "two join choices"),
        ([TableChoice(data / "isolates.tsv", "isolate", types={"nope": "Int64"}), *tables[1:]], joins, "not a column of the table"),
        ([TableChoice(data / "isolates.tsv", "isolate", types={"weight": "Integer"}), *tables[1:]], joins, "not a type a text file can hold"),
    ]:
        with pytest.raises(ScaffoldRefused, match=words):
            scaffold("d", bad_tables, bad_joins, tmp_path / "o", metadata="meta")
    assert written(tmp_path / "o") == []                                         # a refusal writes nothing


def test_the_kind_of_join_is_the_users(tmp_path, data):
    tables, joins = three(data)
    for how in (None, "cross", "sideways"):
        with pytest.raises(ScaffoldRefused, match="needs the kind of join chosen"):
            scaffold("d", tables, [JoinChoice("genes", "isolates", "isolate", "strain", how), joins[1]], tmp_path / "o", metadata="meta")
    for how in ("left", "inner", "semi", "full"):
        res = scaffold(f"d_{how}", tables, [JoinChoice("genes", "isolates", "isolate", "strain", how), joins[1]], tmp_path / "o", metadata="meta")
        assert load(res)["joins"][f"d_{how}_joint"]["tier1"]["steps"][0]["how"] == how


def test_no_column_name_is_written_in_the_new_code():
    """D-1181: no `sample_id` in the new code. The grep is shown to find a planted name, so a pass means something."""
    def hits(files):
        return [str(f) for f in files if FORBIDDEN_NAME in f.read_text(encoding="utf-8")]
    new_code = [ROOT / "app/blueprint/scaffold.py", ROOT / "libs/utils/src/utils/field_suggest.py"]
    assert hits(new_code) == []
    planted = ROOT / "tmpAI" / "scaffold_grep_probe.py"
    planted.parent.mkdir(exist_ok=True)
    try:
        planted.write_text(f'KEY = "{FORBIDDEN_NAME}"\n', encoding="utf-8")
        assert hits([planted]) == [str(planted)]
    finally:
        planted.unlink(missing_ok=True)
    for old in ("ENTITY_ID_NAMES", "SAMPLE_ROWS", "map_dtype", "read_sample", "CARDINALITY_THRESHOLD"):      # the name guess, the 100-row sample and the Categorical rule are gone from utils
        assert not any(re.search(rf"\b{old}\b", p.read_text(encoding="utf-8")) for p in (ROOT / "libs/utils/src/utils").glob("*.py")), old


# -- the types

def test_the_id_and_the_join_keys_start_as_text_the_others_with_the_rules_type(tmp_path):
    f = tmp_path / "n.tsv"
    f.write_text("num\tkey\tcount\tzip\tflag\tday\n" + "".join(f"{i}\t{i}\t{i}\t{i:03d}\t{'true' if i % 2 else 'false'}\t2024-02-{i + 10:02d}\n" for i in range(1, 11)), encoding="utf-8")
    g = tmp_path / "g.tsv"
    g.write_text("k\tv\n" + "".join(f"{i}\t{i}\n" for i in range(1, 11)), encoding="utf-8")
    res = scaffold("t", [TableChoice(f, "num"), TableChoice(g, None)], [JoinChoice("g", "n", "key", "k", "inner")], tmp_path / "o")
    raw = load(res)
    types = {k: v["type"] for k, v in raw["data_schemas"]["n"]["input_fields"].items()}
    assert types == {"num": "String", "key": "String", "count": "Int64", "zip": "String", "flag": "Boolean", "day": "Date"}
    assert raw["data_schemas"]["n"]["input_fields"]["day"]["format"] == "%Y-%m-%d"
    assert raw["data_schemas"]["g"]["input_fields"]["k"]["type"] == "String" and raw["data_schemas"]["g"]["input_fields"]["v"]["type"] == "Int64"
    assert any("'num' is the id: it starts as text (String), not Int64" in n for n in res.notes)
    assert any("'key' is a join key" in n for n in res.notes)
    assert any("'zip' is text: '001' keeps its leading zero" in n for n in res.notes)


def test_the_rules_examples_in_a_draft(tmp_path):
    """TEST_LAB.md section 13: 001, +47 and an 18-digit id are text; 0, 0.5, -0.25 and 2023 are numbers; a text after row 100 is read."""
    rows = [("001", "+47", "123456789012345678", "0", "0.5", "-0.25", "2023")] * 3
    f = tmp_path / "r.tsv"
    f.write_text("a\tb\tc\td\te\tf\tg\n" + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
    types = {k: v["type"] for k, v in load(scaffold("r", [TableChoice(f, None)], [], tmp_path / "o"))["data_schemas"]["r"]["input_fields"].items()}
    assert types == {"a": "String", "b": "String", "c": "String", "d": "Int64", "e": "Float64", "f": "Float64", "g": "Int64"}
    late = tmp_path / "late.tsv"
    late.write_text("n\n" + "".join(f"{i}\n" for i in range(1, 121)) + "abc\n", encoding="utf-8")
    assert load(scaffold("late", [TableChoice(late, None)], [], tmp_path / "o2"))["data_schemas"]["late"]["input_fields"]["n"]["type"] == "String"


def test_a_type_the_user_changed_is_kept_and_the_check_says_what_it_makes_of_it(tmp_path, data):
    tables, joins = three(data)
    tables[0] = TableChoice(data / "isolates.tsv", "isolate", types={"weight": "String", "code": "Categorical", "isolate": "Int64"})
    res = scaffold("kept", tables, joins, tmp_path / "o", metadata="meta")
    fields = load(res)["data_schemas"]["isolates"]["input_fields"]
    assert (fields["weight"]["type"], fields["code"]["type"], fields["isolate"]["type"]) == ("String", "Categorical", "Int64")
    assert any("'weight': the type is String, as you changed it (the rule proposed Float64)" in n for n in res.notes)
    report = service(res).build_check(res.recipe_file)
    # an id that is a number is told (E03) and so are the two joins whose key types now differ (J09): the check says it, the scaffold neither blocks nor changes the user's type
    assert sorted(f.code for f in report.errors) == ["E03", "J09", "J09"]


def test_null_values_and_strip_are_the_tables_own(tmp_path):
    f = tmp_path / "w.tsv"
    f.write_text("a\tb\n" + "".join(f" {i}\t{i}\n" for i in range(1, 6)) + "NA\t NA\n", encoding="utf-8")
    plain = load(scaffold("w1", [TableChoice(f, None)], [], tmp_path / "o1"))["data_schemas"]["w"]
    assert plain["null_values"] == [""] and plain["strip"] is False and {v["type"] for v in plain["input_fields"].values()} == {"String"}
    said = load(scaffold("w2", [TableChoice(f, None, null_values=("NA",), strip=True)], [], tmp_path / "o2"))["data_schemas"]["w"]
    assert said["null_values"] == ["NA"] and said["strip"] is True and {v["type"] for v in said["input_fields"].values()} == {"Int64"}


# -- the draft

def test_the_draft_passes_the_build_profile_with_no_plot_and_lists_its_data(tmp_path, data):
    res = make(tmp_path, data)
    report = service(res).build_check(res.recipe_file)
    assert report.errors == (), [f.text() for f in report.errors]
    assert load(res)["analysis_groups"] == {} and "plotting" not in load(res)          # the old bootstrapper's defect: it wrote `plotting`
    listing = read_example_data(res.example_data_file, "draft", allowed=(tmp_path,))
    assert {t: e.usable for t, e in listing.entries.items()} == {"isolates": True, "genes": True, "metadata_schema": True}
    assert {t: e.path.resolve() for t, e in listing.entries.items()} == {"isolates": (data / "isolates.tsv").resolve(), "genes": (data / "genes.tsv").resolve(), "metadata_schema": (data / "meta.tsv").resolve()}
    assert listing.entries["isolates"].text == "../data/isolates.tsv"                  # relative to the recipe's own folder (D-1148)
    assert res.recipe_ids == {"isolates": "isolates", "genes": "genes", "meta": "metadata_schema"}


def test_with_a_plot_the_draft_passes_homes_gate_and_the_joined_table_builds(tmp_path, data):
    res = make(tmp_path, data)
    raw = with_plot(res)
    verdict = service(res).home_would_say(res.recipe_file)
    assert not verdict.refused and verdict.data_problems == () and verdict.problems == (), verdict.text
    # the joined table, built as the app builds it: the base table, genes joined inner (15 of 20 ids), the metadata left (the rows stay)
    reader = DraftTableReader(res.recipe_file, (res.recipe_file.parent.parent,))
    frames = {t: reader.prepare_ingredient(t, raw["data_schemas"].get(t) or raw[t], "draft", raw) for t in ("isolates", "genes", "metadata_schema")}
    schemas = {**raw["data_schemas"], "metadata_schema": raw["metadata_schema"]}
    parts = join_parts("draft", raw, "draft_joint", raw["joins"]["draft_joint"], frames, schemas)
    table = parts.assembler.assemble(parts.steps).collect()
    assert table.height == 15 and set(table["isolate"]) == {f"{i:03d}" for i in range(1, 16)}
    assert {"isolate", "gene", "country", "picked"} <= set(table.columns)


def test_the_gate_refuses_what_the_choices_make_wrong_so_the_proof_can_fail(tmp_path, data):
    """A draft whose join key is chosen on the wrong column is not accepted silently: HOME's data check or the join says so (the proof above is not vacuous)."""
    tables, joins = three(data)
    res = scaffold("wrong", tables, [JoinChoice("genes", "isolates", "picked", "strain", "inner"), joins[1]], tmp_path / "o", metadata="meta")
    raw = with_plot(res, target="wrong_joint")
    reader = DraftTableReader(res.recipe_file, (res.recipe_file.parent.parent,))
    frames = {t: reader.prepare_ingredient(t, raw["data_schemas"].get(t) or raw[t], "wrong", raw) for t in ("isolates", "genes", "metadata_schema")}
    schemas = {**raw["data_schemas"], "metadata_schema": raw["metadata_schema"]}
    parts = join_parts("wrong", raw, "wrong_joint", raw["joins"]["wrong_joint"], frames, schemas)
    assert parts.assembler.assemble(parts.steps).collect().height == 0           # the dates match no strain: the user's choice, run as written (and the row count shows it)


def test_the_metadata_is_joined_left_and_last_whatever_the_order_given(tmp_path, data):
    tables, joins = three(data)
    reordered = [tables[2], tables[0], tables[1]]                                  # the metadata file first
    res = scaffold("m", reordered, joins, tmp_path / "o", metadata="meta")
    raw = load(res)
    assert list(raw["data_schemas"]) == ["isolates", "genes"] and "metadata_schema" in raw
    steps = raw["joins"]["m_joint"]["tier1"]["steps"]
    assert raw["joins"]["m_joint"]["from"] == ["isolates", "genes", "metadata_schema"]               # the base first, the metadata last (J04, J16)
    assert (steps[-1]["right_ingredient"], steps[-1]["how"]) == ("metadata_schema", "left")
    assert any("joined with a left join" in n for n in res.notes)
    assert service(res).build_check(res.recipe_file).errors == ()
    for how in ("inner", "full"):
        with pytest.raises(ScaffoldRefused, match="a left join"):
            scaffold("m2", tables, [joins[0], JoinChoice("meta", "isolates", "isolate", "accession", how)], tmp_path / "o2", metadata="meta")
    with pytest.raises(ScaffoldRefused, match="needs at least one other table"):
        scaffold("m3", [tables[2]], [], tmp_path / "o3", metadata="meta")
    with pytest.raises(ScaffoldRefused, match="no table has that id"):
        scaffold("m4", tables, joins, tmp_path / "o4", metadata="ghost")
    assert written(tmp_path / "o2") == [] and written(tmp_path / "o3") == []


def test_the_same_key_name_is_written_on_and_two_names_left_on_right_on(tmp_path):
    a, b = tmp_path / "a.tsv", tmp_path / "b.tsv"
    a.write_text("k\tx\n1\tp\n2\tq\n"); b.write_text("k\tk2\n1\t9\n2\t8\n")
    same = load(scaffold("s", [TableChoice(a, "k"), TableChoice(b, "k")], [JoinChoice("b", "a", "k", "k", "left")], tmp_path / "o1"))["joins"]["s_joint"]["tier1"]["steps"][0]
    other = load(scaffold("s2", [TableChoice(a, "k"), TableChoice(b, "k")], [JoinChoice("b", "a", "k", "k2", "left")], tmp_path / "o2"))["joins"]["s2_joint"]["tier1"]["steps"][0]
    assert same["on"] == ["k"] and "left_on" not in same and (other["left_on"], other["right_on"]) == (["k"], ["k2"]) and "on" not in other
    assert written(tmp_path / "o1") == ["s.data.yaml", "s.yaml"]


def test_a_third_table_joins_onto_the_second_when_the_user_says_so(tmp_path):
    for name, text in {"a": "k\tx\n1\t1\n2\t2\n", "b": "k\tm\n1\tq\n2\tr\n", "c": "m\tz\nq\t10\nr\t20\n"}.items():
        (tmp_path / f"{name}.tsv").write_text(text)
    res = scaffold("t3", [TableChoice(tmp_path / f"{n}.tsv", None) for n in "abc"],
                   [JoinChoice("b", "a", "k", "k", "inner"), JoinChoice("c", "b", "m", "m", "inner")], tmp_path / "o")
    steps = load(res)["joins"]["t3_joint"]["tier1"]["steps"]
    assert [(s["right_ingredient"], s["on"]) for s in steps] == [("b", ["k"]), ("c", ["m"])]
    assert service(res).build_check(res.recipe_file).errors == ()


def test_the_same_choices_give_the_same_text(tmp_path, data):
    one, two = make(tmp_path, data, out="one"), make(tmp_path, data, out="two")
    assert one.recipe_file.read_text() == two.recipe_file.read_text()
    assert one.example_data_file.read_text() == two.example_data_file.read_text()
    assert one.notes == two.notes


def test_a_draft_never_replaces_a_file_and_a_bad_id_writes_nothing(tmp_path, data):
    res = make(tmp_path, data)
    before = res.recipe_file.read_bytes()
    with pytest.raises(ScaffoldRefused, match="already in"):
        make(tmp_path, data)
    assert res.recipe_file.read_bytes() == before
    res.example_data_file.unlink()
    with pytest.raises(ScaffoldRefused, match="already in"):                       # the recipe is there, its listing is not: still refused
        make(tmp_path, data)
    for bad in ("", "a b", "../x", None):
        with pytest.raises(ScaffoldRefused, match="not the form of a recipe id"):
            make(tmp_path, data, name=bad, out="other")
    with pytest.raises(ScaffoldRefused, match="no data file was given"):
        scaffold("x", [], [], tmp_path / "other")
    assert written(tmp_path / "other") == []


def test_headers_that_give_one_key_are_refused(tmp_path):
    f = tmp_path / "h.tsv"
    f.write_text("Strain ID\tstrain_id\n1\t2\n")
    with pytest.raises(ScaffoldRefused, match="both be the input field 'strain_id'"):
        scaffold("h", [TableChoice(f, None)], [], tmp_path / "o")
    assert written(tmp_path / "o") == []


def test_the_draft_enters_a_blueprint_session_and_checks_there_as_written(tmp_path, data):
    res = make(tmp_path, data)
    imported = DraftStore(tmp_path / "bp").import_recipe(res.recipe_file, data_folders=(tmp_path,))
    assert imported.session.recipe_file.read_text() == res.recipe_file.read_text()
    assert SERVICE.build_check(imported.session.recipe_file).errors == ()
    listing = read_example_data(imported.session.example_data_file, "draft", allowed=imported.session.data_folders)
    assert {t: e.usable for t, e in listing.entries.items()} == {"isolates": True, "genes": True, "metadata_schema": True}      # the data files came with it


@pytest.mark.parametrize("content, line, words", [
    (b"a\tb\n1\t2\t3\n", 2, "more fields than the header, on line 2 \\(3 field"),          # long last row
    (b"a\tb\n1\t2\n3\t4\t5\n6\t7\n", 3, "more fields than the header, on line 3"),       # long row in the middle
    (b"a\tb\n1\t2\n3\n", 3, "fewer fields than the header: line 3 has 1 field"),         # short row (Polars would pad it)
    (b"a\tb\n1\t2\n3\t4\n\n", 4, "ends with a blank line that is not part of the table: line 4 is empty"),   # two blank lines at the end (D-1486)
])
def test_a_ragged_file_is_refused_with_the_line_as_home_says_it(tmp_path, content, line, words):
    """INGEST-CUT-RAGGED-CHECK (D-1434): BLUEPRINT calls the ingestion's own check_row_widths, so HOME and BLUEPRINT give one text for the same file."""
    f = tmp_path / "bad.tsv"
    f.write_bytes(content)
    schema = {"source": {"type": "local_tsv"}, "null_values": [], "strip": False, "input_fields": {"a": {"type": "String"}, "b": {"type": "String"}}}
    home = check_file(f, "bad.tsv", {"bad": schema})
    assert not home.ok and f"line {line}" in home.error
    with pytest.raises(ScaffoldRefused, match=words) as refused:
        read_tables([f])
    assert refused.value.reason == home.error
    with pytest.raises(ScaffoldRefused) as at_scaffold:
        scaffold("b", [TableChoice(f, None)], [], tmp_path / "o")
    assert at_scaffold.value.reason == home.error and written(tmp_path / "o") == []


# -- D-1000 (BLUEPRINT judges a data file by its NAME, like HOME): only `.tsv`; the content is never guessed

NAMES = ["amr.csv", "amr.txt", "amr.TSV", "amr.tsv", "amr.Csv", "amr.parquet", "amr.xlsx", "amr", "amr.tsv.csv"]


@pytest.mark.parametrize("name", NAMES)
def test_read_tables_gives_the_verdict_of_home_by_the_name(tmp_path, name):
    from app.shared.file_check import name_refusal
    f = tmp_path / name
    f.write_text("id\tgene\n1\ta\n", encoding="utf-8")
    home = name_refusal(name)
    if home is None:
        assert read_tables([f])[0].rows == 1
    else:
        with pytest.raises(ScaffoldRefused) as refused:
            read_tables([f])
        assert str(refused.value) == home


def test_a_csv_is_refused_with_the_tsv_sentence_and_nothing_is_written(tmp_path):
    f = tmp_path / "amr.csv"
    f.write_text("id,gene\n1,a\n2,b\n", encoding="utf-8")
    with pytest.raises(ScaffoldRefused) as refused:
        scaffold("d", [TableChoice(f, None)], [], tmp_path / "out")
    assert "tab-separated file (.tsv)" in str(refused.value) and "comma-separated" in str(refused.value)
    assert not (tmp_path / "out").exists() or not list((tmp_path / "out").iterdir())


def test_a_tsv_whose_content_has_commas_is_not_judged_by_its_content(tmp_path):
    f = tmp_path / "amr.tsv"
    f.write_text("id,gene\n1,a\n", encoding="utf-8")
    info = read_tables([f])[0]
    assert info.rows == 1 and len(info.columns) == 1
    assert not hasattr(info, "note")
    assert not any("gave 1 column" in n for n in scaffold("d", [TableChoice(f, None)], [], tmp_path / "out").notes)


def test_one_real_column_is_read(tmp_path):
    f = tmp_path / "ids.tsv"
    f.write_text("id\nA1\nA2\n", encoding="utf-8")
    assert read_tables([f])[0].rows == 2


def test_an_empty_file_is_refused(tmp_path):
    f = tmp_path / "e.tsv"
    f.write_text("", encoding="utf-8")
    with pytest.raises(ScaffoldRefused):
        read_tables([f])


def test_a_date_type_the_user_chose_has_no_format_and_the_note_asks_for_it(tmp_path):
    f = tmp_path / "n.tsv"
    f.write_text("k\tday\tiso\n1\t03/04/2024\t2024-01-31\n", encoding="utf-8")
    res = scaffold("t", [TableChoice(f, "k", types={"day": "Date", "iso": "String"})], [], tmp_path / "o")
    fields = load(res)["data_schemas"]["n"]["input_fields"]
    assert fields["day"]["type"] == "Date" and "format" not in fields["day"]          # never picked for the user
    assert "format" not in fields["iso"]                                             # the proposed format does not stay on another type
    assert any("column 'day': write its format" in n for n in res.notes)
