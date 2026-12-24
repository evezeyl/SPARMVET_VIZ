"""The table files of an export and the table a plot is drawn from (slice S6, D-1503 to D-1507, D-1516).

Real data, real orchestrator, a temporary folder. The science requirement: the table in the bundle IS the table the plot was drawn from (compared by sha256), for a plot on a table,
on a named T2, on a named T3 and on a place two plots share, each without and with audit steps.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_places.py -q
"""
import hashlib
import json
from pathlib import Path

import pytest

from app.modules import export_places as ep
from app.modules.export_names import place_file_name
from app.modules.orchestrator import DataOrchestrator
from utils.audit_copy import add_step, start_audit
from utils.place_names import place_namer
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe, loaded_from_resolved

FILTER_A = {"action": "modif_filter", "column": "group", "op": "eq", "value": "A", "na": "remove"}
HEAD2 = {"action": "polars_head", "n": 2}
DROP_ID1 = {"action": "modif_filter", "column": "sample_id", "op": "ne", "value": "id1", "na": "remove"}

DATA = "sample_id\tgroup\nid1\tA\nid2\tA\nid3\tB\nid4\tA\nid5\tB\n"


class World:
    def __init__(self, root: Path, *, extra_t3_steps=(HEAD2,)):
        self.root = root
        (root / "data").mkdir()
        (root / "recipes" / "w").mkdir(parents=True)
        (root / "data" / "T.tsv").write_text(DATA)
        (root / "data" / "U.tsv").write_text(DATA)
        steps = json.dumps(list(extra_t3_steps))
        (root / "recipes" / "w.yaml").write_text(f"""id: w
spec_version: 1
info: {{ui_label: W}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  T:
    ui_label: Table T
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: not_in_original_data, meaning: none}}
    input_fields:
      sample_id: {{original_name: sample_id, type: Categorical, ui_label: Sample, is_entity_id: true}}
      group: {{original_name: group, type: Categorical, ui_label: Group}}
    tier1: {{steps: []}}
    tier2:
      t2a:
        ui_label: A only
        why: the group of interest
        from: T
        steps: [{json.dumps(FILTER_A)}]
      t2empty:
        ui_label: Nothing yet
        from: T
        steps: []
    tier3:
      t3a:
        ui_label: First two
        from: t2a
        steps: {steps}
  U:
    ui_label: Table U
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: not_in_original_data, meaning: none}}
    input_fields:
      sample_id: {{original_name: sample_id, type: Categorical, ui_label: Sample, is_entity_id: true}}
      group: {{original_name: group, type: Categorical, ui_label: Group}}
    tier1: {{steps: []}}
analysis_groups:
  g:
    ui_label: G
    plots:
      p_t: {{ui_label: On T, from: T, mapping: {{x: group}}, layers: [{{name: plotnine_geom_bar, params: {{}}}}]}}
      p_a: {{ui_label: On t2a, from: t2a, mapping: {{x: group}}, layers: [{{name: plotnine_geom_bar, params: {{}}}}]}}
      p_3: {{ui_label: On t3a, from: t3a, mapping: {{x: group}}, layers: [{{name: plotnine_geom_bar, params: {{}}}}]}}
      p_3b: {{ui_label: Also on t3a, from: t3a, mapping: {{x: group}}, layers: [{{name: plotnine_geom_bar, params: {{}}}}]}}
      p_e: {{ui_label: On the empty place, from: t2empty, mapping: {{x: group}}, layers: [{{name: plotnine_geom_bar, params: {{}}}}]}}
""")
        (root / "recipes" / "w.data.yaml").write_text("recipe_id: w\ntables:\n  T: {path: ../data/T.tsv}\n  U: {path: ../data/U.tsv}\n")
        self.orch = DataOrchestrator(root / "recipes", example_base=root)
        self.anchors = root / "anchors"
        self.anchors.mkdir()
        self.loaded = load_data_analysis_recipe(self.orch.recipe_file("w"))
        self.keys = self.orch.compute_data_analysis_recipe_keys("w", loaded=self.loaded)
        self.graph = build_graph(self.loaded.raw)

    def audit(self, steps):
        """The audit copy with `steps` ([(place, step)]) and a reader on both sides."""
        audit = start_audit(self.loaded.raw, "abcd1234")
        for place, step in steps:
            add_step(audit, place, step, "a reason")
        audit_loaded = loaded_from_resolved(self.loaded, audit.recipe, None)
        audit_keys = self.orch.compute_data_analysis_recipe_keys("w", loaded=audit_loaded)
        reader = ep.PlaceReader(self.orch, "w", self.anchors, self.keys, None, audit_loaded=audit_loaded, audit_dir=self.root / "audit", audit_keys=audit_keys)
        return build_graph(audit.recipe), reader

    def plain_reader(self):
        return ep.PlaceReader(self.orch, "w", self.anchors, self.keys, None)


@pytest.fixture(autouse=True)
def _fresh():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def folder_of(table):
    return table


def write(world, reader, audit_graph=None):
    members: dict = {}
    done = ep.write_table_files(world.graph, reader, folder_of, lambda name, data: members.__setitem__(name, data), audit_graph=audit_graph)
    return members, done


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# -- names -------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_file_names_have_no_data_word():
    assert place_file_name("T1", "T") == "T1.tsv"
    assert place_file_name("T2", "T", "t2a") == "T2_t2a.tsv"
    assert place_file_name("T3", "T", "t3a", audited=True) == "T3_t3a_audited.tsv"
    assert place_file_name("T2", "T", "t2a", error=True) == "T2_t2a_ERROR.txt"
    assert place_file_name("T3", "T", "t3a", audited=True, error=True) == "T3_t3a_audited_ERROR.txt"
    with pytest.raises(ValueError):
        place_file_name("T2", "T")                       # a named place needs its id
    with pytest.raises(ValueError):
        place_file_name("T4", "T")


# -- which places have a file ---------------------------------------------------------------------------------------------------------------------------------------------
def test_every_table_has_a_t1_file_and_a_named_place_only_with_steps(world):
    members, _ = write(world, world.plain_reader())
    assert set(members) == {"T/T1.tsv", "U/T1.tsv", "T/T2_t2a.tsv", "T/T3_t3a.tsv"}      # t2empty has no steps: no file; no per-plot T3 file; no `_data`


def test_a_plot_on_a_place_with_no_steps_is_told_the_file_of_the_place_it_equals(world):
    original, audited = ep.table_file_of_plot(world.graph, "p_e")
    assert original.node == "T1:T" and original.member() == "T1.tsv" and audited is None


def test_the_file_of_each_plot(world):
    files = {p: ep.table_file_of_plot(world.graph, p)[0].member() for p in ("p_t", "p_a", "p_3", "p_3b")}
    assert files == {"p_t": "T1.tsv", "p_a": "T2_t2a.tsv", "p_3": "T3_t3a.tsv", "p_3b": "T3_t3a.tsv"}
    assert ep.plot_table_of(world.graph, "p_3") == "T"


def test_a_table_no_plot_reads_still_has_its_t1_file(world):
    assert "U" in ep.tables_of_recipe(world.graph) and "U/T1.tsv" in write(world, world.plain_reader())[0]


# -- the table in the bundle is the table the plot is drawn from -----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("plot", ["p_t", "p_a", "p_3", "p_3b", "p_e"])
def test_the_table_file_of_a_plot_equals_the_table_the_plot_reads(world, plot):
    reader = world.plain_reader()
    members, _ = write(world, reader)
    original, _ = ep.table_file_of_plot(world.graph, plot)
    drawn = ep.table_text(reader.plot(plot).collect())
    assert sha(members[f"{original.table}/{original.member()}"]) == ep.sha256_of_text(drawn)


AUDIT_CASES = {
    "at_the_table": [("T1:T", DROP_ID1)],
    "at_a_named_t2": [("T2:t2a", DROP_ID1)],
    "at_a_named_t3": [("T3:t3a", DROP_ID1)],
}


@pytest.mark.parametrize("case", sorted(AUDIT_CASES))
@pytest.mark.parametrize("plot", ["p_t", "p_a", "p_3", "p_3b", "p_e"])
def test_the_audited_file_of_a_plot_equals_the_table_the_audited_plot_reads(world, case, plot):
    audit_graph, reader = world.audit(AUDIT_CASES[case])
    members, done = write(world, reader, audit_graph)
    original, audited = ep.table_file_of_plot(world.graph, plot, audit_graph)
    drawn_original = ep.table_text(reader.plot(plot).collect())
    assert sha(members[f"{original.table}/{original.member()}"]) == ep.sha256_of_text(drawn_original)       # the original file is still the original table
    drawn = ep.table_text(reader.plot(plot, audited=True).collect())
    if audited is None:
        assert drawn == drawn_original                                                                       # no step reaches the plot: the audited table is the original
    else:
        assert sha(members[f"{audited.table}/{audited.member(audited=True)}"]) == ep.sha256_of_text(drawn)
        assert "id1" not in drawn and drawn != drawn_original                                                 # the step took effect: id1 is gone from the audited table


def test_an_audit_step_changes_the_audited_file_and_not_the_original(world):
    audit_graph, reader = world.audit([("T2:t2a", DROP_ID1)])
    members, _ = write(world, reader, audit_graph)
    assert "id1" in members["T/T2_t2a.tsv"].decode() and "id1" not in members["T/T2_t2a_audited.tsv"].decode()
    assert "T/T1_audited.tsv" not in members                     # the table T is above the step: not changed
    assert "T/T3_t3a_audited.tsv" in members                     # the named T3 reads the changed named T2


def test_an_audit_step_at_the_table_audits_the_places_below(world):
    audit_graph, reader = world.audit([("T1:T", DROP_ID1)])
    members, _ = write(world, reader, audit_graph)
    assert {"T/T1_audited.tsv", "T/T2_t2a_audited.tsv", "T/T3_t3a_audited.tsv"} <= set(members)
    assert "U/T1_audited.tsv" not in members


def test_a_place_the_audit_makes_has_an_audited_file_and_no_original(world):
    audit = start_audit(world.loaded.raw, "abcd1234")
    from utils.audit_copy import add_step_for_plot
    add_step_for_plot(audit, "p_a", DROP_ID1, "why")
    audit_loaded = loaded_from_resolved(world.loaded, audit.recipe, None)
    reader = ep.PlaceReader(world.orch, "w", world.anchors, world.keys, None, audit_loaded=audit_loaded, audit_dir=world.root / "audit",
                            audit_keys=world.orch.compute_data_analysis_recipe_keys("w", loaded=audit_loaded))
    audit_graph = build_graph(audit.recipe)
    members, _ = write(world, reader, audit_graph)
    assert not any("audit_for_p_a" in name and not name.endswith("_audited.tsv") for name in members)
    original, audited = ep.table_file_of_plot(world.graph, "p_a", audit_graph)
    assert original.member() == "T2_t2a.tsv" and audited is not None and audited.place_id == "audit_for_p_a"
    drawn = ep.table_text(reader.plot("p_a", audited=True).collect())
    assert sha(members[f"T/{audited.member(audited=True)}"]) == ep.sha256_of_text(drawn)


def test_readme_and_report_say_in_one_plain_line_where_a_made_place_comes_from(world):
    audit = start_audit(world.loaded.raw, "abcd1234")
    from utils.audit_copy import add_step_for_plot
    add_step_for_plot(audit, "p_a", DROP_ID1, "why")
    audit_loaded = loaded_from_resolved(world.loaded, audit.recipe, None)
    reader = ep.PlaceReader(world.orch, "w", world.anchors, world.keys, None, audit_loaded=audit_loaded, audit_dir=world.root / "audit",
                            audit_keys=world.orch.compute_data_analysis_recipe_keys("w", loaded=audit_loaded))
    audit_graph = build_graph(audit.recipe)
    members: dict = {}
    written = ep.write_table_files(world.graph, reader, folder_of, lambda n, d: members.__setitem__(n, d), audit_graph=audit_graph)
    index = ep.ExportIndex(world.graph, written, folder_of, audit_graph, name_of=place_namer(world.loaded.raw, audit_graph))
    made = [w for w in written if w.place.place_id == "audit_for_p_a"][0]
    line = ep.made_from_sentence(index, made.place)
    assert "made by the audit for the plot 'p_a'" in line and "comes from T2: A only" in line and "no original table" in line
    assert any(line in l for l in ep.readme_table_lines(index, {}, lambda p: p + ".png"))
    assert any(line in l for l in ep.report_technical_pointer_lines(index))
    other = [w for w in written if w.place.place_id == "t2a" and not w.audited][0]
    assert ep.made_from_sentence(index, other.place) == "", "only a place the audit made says it"


def test_a_step_for_one_plot_of_a_shared_named_t3_makes_the_node_and_the_export_writes_the_original_and_the_audited_table(world):
    """D-1612, D-1614: p_3 and p_3b read the named T3 t3a. A step for p_3 alone goes to the node "steps for this plot"; the export holds the original and the `_audited` file, the plot
    drawn from the node equals the audited file, and p_3b is unchanged. MUTATIONS: P1 `audited_nodes` knows no PS (the audited file is missing); P2 the plot reads the original."""
    from utils.audit_copy import add_step_for_plot
    audit = start_audit(world.loaded.raw, "abcd1234")
    place, _ = add_step_for_plot(audit, "p_3", DROP_ID1, "why")
    assert place == "PS:audit_for_p_3"
    audit_loaded = loaded_from_resolved(world.loaded, audit.recipe, None)
    reader = ep.PlaceReader(world.orch, "w", world.anchors, world.keys, None, audit_loaded=audit_loaded, audit_dir=world.root / "audit",
                            audit_keys=world.orch.compute_data_analysis_recipe_keys("w", loaded=audit_loaded))
    audit_graph = build_graph(audit.recipe)
    assert audit_graph.plot_from("p_3") == "PS:audit_for_p_3" and audit_graph.plot_from("p_3b") == "T3:t3a"
    members, _written = write(world, reader, audit_graph)
    assert "T/T3_t3a.tsv" in members and "T/PS_audit_for_p_3_audited.tsv" in members and "T/PS_audit_for_p_3.tsv" not in members
    assert "T/T3_t3a_audited.tsv" not in members, "the shared T3 itself is not changed"
    original, audited = ep.table_file_of_plot(world.graph, "p_3", audit_graph)
    assert original.member() == "T3_t3a.tsv" and audited is not None and audited.member(audited=True) == "PS_audit_for_p_3_audited.tsv"
    drawn = ep.table_text(reader.plot("p_3", audited=True).collect())
    assert sha(members["T/PS_audit_for_p_3_audited.tsv"]) == ep.sha256_of_text(drawn)
    assert "id1" not in members["T/PS_audit_for_p_3_audited.tsv"].decode()
    other = ep.table_text(reader.plot("p_3b", audited=False).collect())
    assert sha(members["T/T3_t3a.tsv"]) == ep.sha256_of_text(other), "the plot beside it is unchanged"


def test_the_results_of_the_report_list_the_place_the_audit_made_for_one_plot(world):
    """The place "steps for this plot" has one file, the audited one; the Results list of the report names it, its plot, and where it comes from (it was missing)."""
    from utils.audit_copy import add_step_for_plot
    audit = start_audit(world.loaded.raw, "abcd1234")
    add_step_for_plot(audit, "p_3", DROP_ID1, "why")
    audit_loaded = loaded_from_resolved(world.loaded, audit.recipe, None)
    reader = ep.PlaceReader(world.orch, "w", world.anchors, world.keys, None, audit_loaded=audit_loaded, audit_dir=world.root / "audit",
                            audit_keys=world.orch.compute_data_analysis_recipe_keys("w", loaded=audit_loaded))
    audit_graph = build_graph(audit.recipe)
    _members, written = write(world, reader, audit_graph)
    index = ep.ExportIndex(world.graph, written, folder_of, audit_graph, name_of=place_namer(world.loaded.raw, audit_graph))
    text = "\n".join(ep.report_table_result_lines(index))
    assert "PS_audit_for_p_3_audited.tsv" in text and "Read by: p_3*" in text and "was made by the audit for the plot 'p_3'" in text
    assert "p_3b" not in text.split("PS_audit_for_p_3_audited.tsv")[1], "the plot beside it does not read the place"


# -- the report lines: every name and label goes through the text functions ---------------------------------------------------------------------------------------------
def test_every_label_and_file_name_in_the_report_lines_goes_through_the_text_functions(world):
    """`report_plot_data_lines`, `report_table_result_lines` and `report_technical_pointer_lines` take the escaping function and the code-span function of the report. Here they
    are replaced by markers: with every marked piece taken out, no label, table id or file name of the export may be left in the text (a raw one would be read by Quarto)."""
    import re
    members, written = write(world, world.plain_reader())
    index = ep.ExportIndex(world.graph, written, folder_of, None, name_of=place_namer(world.loaded.raw, world.graph))
    esc, code = (lambda t: f"E<{t}>"), (lambda t: f"C<{t}>")
    lines = ep.report_technical_pointer_lines(index, esc, code) + ep.report_table_result_lines(index, esc, code)
    for plot in world.graph.plots():
        lines += ep.report_plot_data_lines(index, plot, esc, code)
    assert any("E<" in l for l in lines) and any("C<" in l for l in lines)
    raw = "\n".join(re.sub(r"[EC]<[^>]*>", "", l) for l in lines)
    names = {w.place.ui_label for w in written} | {w.place.table for w in written} | {Path(w.member).name for w in written} | set(world.graph.plots())
    assert [n for n in names if n and len(n) > 2 and n in raw] == []      # a name of one or two letters is in every word


# -- a table that fails -----------------------------------------------------------------------------------------------------------------------------------------------
def test_a_table_that_cannot_be_built_gets_an_error_file_and_the_others_are_written(tmp_path):
    bad = World(tmp_path, extra_t3_steps=[{"action": "polars_sort", "by": ["nope"]}])
    told: list = []
    members: dict = {}
    done = ep.write_table_files(bad.graph, bad.plain_reader(), folder_of, lambda n, d: members.__setitem__(n, d), on_error=lambda what, exc: told.append(what))
    assert "T/T3_t3a_ERROR.txt" in members and "T/T3_t3a.tsv" not in members
    assert "T/T1.tsv" in members and "T/T2_t2a.tsv" in members and told
    assert [w.error is not None for w in done if w.place.node == "T3:t3a"] == [True]


def test_the_export_takes_no_mode_so_the_files_cannot_depend_on_the_view():
    """D-1622 (280.5): no branch on the mode in the choice of the files. The function that writes the export takes no `in_audit`."""
    import inspect
    from app.handlers.export_handlers import define_export_server
    assert "in_audit" not in inspect.signature(define_export_server).parameters
    assert "audit_graph" in inspect.signature(ep.write_table_files).parameters
