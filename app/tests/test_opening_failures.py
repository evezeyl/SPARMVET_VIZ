"""A failure of the machine is not a fault of the recipe (opening-build fixes, finding 4; D-0326, D-0327).

The opening reports as problems only what the recipe or its data is at fault for, and refuses no recipe for it (D-0766). A full disk, a folder that cannot be written, no memory, or a failure the app does not know
is not the recipe's: the opening stops, says so in plain words, refuses nothing (for any session), and the recipe opens when it is tried again after the machine is
right. The list of the error types that are the recipe's is in ONE place: `app.shared.failure_kind.RECIPE_FAULT_TYPES` (PROVISIONAL), the machine's in `MACHINE_ERRNOS`.

What is proved, headless on a real world (`Tier3World`) and, for the handler, on the REAL `Bootloader`:
- `failure_kind` says MACHINE for no memory, for an operating-system error of a disk (no space, no right, read-only), also when it is the cause of the engine's own error, and
  for the text Polars writes ("(os error 28)"); RECIPE for the engine's and the checkers' error types and Polars' errors on a step; UNKNOWN for the rest;
- a read-only store folder, a store folder under a file, a store folder that cannot be made: the opening builds nothing, `stopped` says why, no problem is invented;
- a missing store folder that can be made is made: the recipe opens;
- no memory while a table is built, while a plot is drawn, and a disk full while a table is written (through the real orchestrator: the chain is read): stopped, not refused;
- an error of an unknown type in a table build: stopped, not refused; a plot that cannot be drawn and a step that cannot be built are still found as problems (they no longer refuse the recipe, D-0766);
- the handler: stopped means status "error", the gate does not move and no recipe is rejected (since D-0766 nothing the opening finds rejects a recipe), the page is told; a fresh session after the machine is right opens the recipe;
  the recipe problems found before the stop are told.

Mutation index (each seen failing): MUTATION M1 `failure_kind` returns RECIPE for everything -> the machine and unknown tests fail; MUTATION M2 `check_store` removed ->
the store tests fail; MUTATION M3 the handler reports `stopped` as problems of the recipe (status "problems") -> the handler test fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_opening_failures.py -q
"""
import errno
import os
import stat
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import matplotlib
matplotlib.use("Agg")
import polars as pl
import pytest
from shiny import reactive

import app.handlers.opening_handlers as handlers
from app.handlers.opening_handlers import ProvenDrawings, define_server
from utils import build_failure as utils_build_failure
from app.shared.failure_kind import MACHINE, RECIPE, RECIPE_FAULT_TYPES, UNKNOWN, failure_kind
from utils.table_keys import clear_data_analysis_recipe_cache
from app.shared.engines import PlotEngines
from app.modules.opening_build import opening_signature, run_opening
from app.shared.build import draw_plot_proof
from app.tests.test_opening_handler import FakeProgress, Opening, real_opening, gate  # noqa: F401  (the fixture too)
from app.tests.plot_table_world import KEEP_FROM_2, Tier3World
from utils.errors import IngestionError, TransformationError, VisualizationError

ENGINES = PlotEngines()
NOT_ROOT = pytest.mark.skipif(os.geteuid() == 0, reason="root can write to a read-only folder")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def no_draw(plot_id, table):
    return None


def opening_of(world, **kwargs):
    return run_opening(world.orch, "tiny", world.raw(), world.keys(), kwargs.pop("anchors", world.anchors), draw=kwargs.pop("draw", no_draw), **kwargs)


def real_draw(world):
    return lambda plot_id, table: draw_plot_proof(ENGINES, world.raw(), plot_id, table)


def stored(folder: Path) -> list:
    return sorted(p.name for p in folder.iterdir() if p.suffix == ".parquet") if folder.exists() else []


# ---------------------------------------------------------------------------------------------------------------------
# Whose fault: one function, one list
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("error, kind", [
    (MemoryError(), MACHINE),
    (PermissionError(errno.EACCES, "Permission denied"), MACHINE),
    (OSError(errno.ENOSPC, "No space left on device"), MACHINE),
    (OSError(errno.EROFS, "Read-only file system"), MACHINE),
    (pl.exceptions.ComputeError("parquet: File out of specification: underlying IO error: No space left on device (os error 28)"), MACHINE),
    (pl.exceptions.ComputeError("something about a value that does not fit a cast"), RECIPE),
    (TransformationError("a step failed"), RECIPE),
    (IngestionError("a dataset could not be loaded"), RECIPE),
    (VisualizationError("a plot cannot be drawn"), RECIPE),
    (FileNotFoundError(errno.ENOENT, "No such file or directory"), UNKNOWN),   # a data file the recipe names is the ENGINE's to say (an ingestion error); a bare one is not known
    (KeyError("x"), UNKNOWN),
    (RuntimeError("boom"), UNKNOWN),
])
def test_failure_kind_says_whose_fault_it_is(error, kind):
    assert failure_kind(error) == kind


def test_the_machine_is_found_under_the_engines_own_error():
    """The engine wraps what Polars raised when it wrote a table into its own error: the chain is read, not only the error on top."""
    def the_engine_wraps_the_disk_error():
        try:
            raise OSError(errno.ENOSPC, "No space left on device")
        except OSError as inner:
            raise TransformationError("The tier 2 of the table 'C' cannot be built") from inner

    with pytest.raises(TransformationError, match="The tier 2 of the table 'C' cannot be built") as raised:
        the_engine_wraps_the_disk_error()
    wrapped = raised.value
    assert isinstance(wrapped, RECIPE_FAULT_TYPES), "on its own that error says the recipe"
    assert failure_kind(wrapped) == MACHINE, "but its cause is the disk"


def test_the_list_of_the_recipe_fault_types_is_one_tuple_and_names_the_engines_and_checkers_errors():
    from utils.errors import SPARMVET_Error
    assert SPARMVET_Error in RECIPE_FAULT_TYPES and pl.exceptions.PolarsError in RECIPE_FAULT_TYPES
    assert errno.ENOSPC in utils_build_failure.MACHINE_ERRNOS and errno.ENOENT not in utils_build_failure.MACHINE_ERRNOS


# ---------------------------------------------------------------------------------------------------------------------
# The store folder
# ---------------------------------------------------------------------------------------------------------------------


@NOT_ROOT
def test_a_read_only_store_folder_stops_the_opening_and_refuses_nothing_and_the_recipe_opens_when_it_is_fixed(tmp_path):
    """MUTATION M2: without `check_store` the first table fails and is blamed on the recipe."""
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    world.anchors.chmod(stat.S_IRUSR | stat.S_IXUSR)
    try:
        result = opening_of(world, draw=real_draw(world))
        assert result.stopped and "not because of the recipe" in result.stopped and "Nothing is refused" in result.stopped and str(world.anchors) in result.stopped
        assert result.problems == [] and not result.ok and stored(world.anchors) == []
    finally:
        world.anchors.chmod(stat.S_IRWXU)
    again = opening_of(world, draw=real_draw(world))
    assert again.ok and again.stopped is None and stored(world.anchors) == ["tiny@C.parquet", "tiny@C__T2_c_t2.parquet", "tiny@C__T3_p_steps_t3.parquet"]


def test_a_store_folder_that_cannot_be_made_stops_the_opening(tmp_path):
    world = Tier3World(tmp_path)
    blocker = tmp_path / "a_file"
    blocker.write_text("not a folder")
    result = opening_of(world, anchors=blocker / "anchors")
    assert result.stopped and "not because of the recipe" in result.stopped and result.problems == []


def test_a_store_folder_that_does_not_exist_yet_is_made_and_the_recipe_opens(tmp_path):
    world = Tier3World(tmp_path)
    folder = tmp_path / "not" / "yet" / "anchors"
    result = opening_of(world, anchors=folder, draw=real_draw(world))
    assert result.ok and folder.is_dir() and stored(folder), "the folder is made, the tables are stored in it"


# ---------------------------------------------------------------------------------------------------------------------
# During the build and the drawing
# ---------------------------------------------------------------------------------------------------------------------


def test_no_memory_while_a_table_is_built_stops_the_opening_and_blames_nobody(tmp_path):
    world = Tier3World(tmp_path)
    with mock.patch.object(type(world.orch), "materialize_tier1", side_effect=MemoryError()):
        result = opening_of(world)
    assert result.stopped and "not because of the recipe" in result.stopped and result.problems == []


def test_no_memory_while_a_plot_is_drawn_is_the_machines_not_a_plot_that_cannot_be_drawn(tmp_path):
    world = Tier3World(tmp_path)

    def draw(plot_id, table):
        raise MemoryError()

    result = opening_of(world, draw=draw)
    assert result.stopped and result.problems == []


def test_a_full_disk_while_a_table_is_written_is_found_through_the_engines_own_error(tmp_path):
    """The real orchestrator: Polars raises its error when the file is written, the engine turns it into a transformation error, the chain says 'os error 28'."""
    world = Tier3World(tmp_path)
    full = pl.exceptions.ComputeError("parquet: File out of specification: underlying IO error: No space left on device (os error 28)")
    with mock.patch.object(pl.DataFrame, "write_parquet", side_effect=full):
        result = opening_of(world)
    assert result.stopped and "No space left on device" in result.stopped and result.problems == [], result
    assert stored(world.anchors) == []


def test_an_error_of_a_type_the_app_does_not_know_stops_the_opening_and_refuses_nothing(tmp_path):
    world = Tier3World(tmp_path)
    with mock.patch.object(type(world.orch), "materialize_tier1", side_effect=KeyError("surprise")):
        result = opening_of(world)
    assert result.stopped and "could not finish the opening" in result.stopped and "not refused" in result.stopped and result.problems == []


def test_a_fault_of_the_recipe_or_its_data_is_still_found_as_a_problem_of_the_opening(tmp_path):
    """MUTATION M1 (failure_kind says RECIPE for everything) would pass this one; the two tests above would not."""
    world = Tier3World(tmp_path, tier2=[{"action": "polars_drop", "columns": ["no_such_column"]}])
    result = opening_of(world, draw=real_draw(world))
    assert result.stopped is None and len(result.problems) == 2 and "T2: C second tier" in result.problems[0]
    assert result.problems[1].startswith("Not checked") and "p_steps" in result.problems[1], "what lies below the failed place is told once"

    def draw(plot_id, table):
        raise RuntimeError("the engine says boom")

    result = opening_of(Tier3World(tmp_path / "w2"), draw=draw)
    assert result.stopped is None and result.problems[0].startswith("The plot 'p_steps' cannot be drawn")


def test_the_problems_found_before_the_stop_are_kept(tmp_path):
    world = Tier3World(tmp_path)
    seen = []

    def draw(plot_id, table):
        seen.append(plot_id)
        if plot_id == "p_steps":
            raise RuntimeError("boom")
        raise MemoryError()

    result = opening_of(world, draw=draw)
    assert seen == ["p_steps", "p_plain"]
    assert result.problems and "'p_steps'" in result.problems[0] and result.stopped


# ---------------------------------------------------------------------------------------------------------------------
# The handler: nothing is refused, for any session
# ---------------------------------------------------------------------------------------------------------------------


def test_a_stopped_opening_refuses_nothing_tells_the_page_and_a_later_session_opens_the_recipe(tmp_path, monkeypatch):
    """MUTATION M3: a handler that reads `stopped` as a problem of the recipe tells the user the recipe is at fault for a fault of the disk."""
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    opening = Opening(world, monkeypatch)
    with mock.patch.object(type(world.orch), "materialize_tier1", side_effect=MemoryError()):
        opening.run()
    assert opening.current()["status"] == "error"
    with reactive.isolate():
        assert opening.gate_version.get() == 0, "the gate did not move"
    errors = [text for kind, text in opening.notes if kind == "error"]
    assert len(errors) == 1 and "not because of the recipe" in errors[0] and "Nothing is refused" in errors[0] and "reload the page" in errors[0]
    assert not opening.proven.has(opening_signature("tiny", world.keys())), "an opening that stopped is not remembered as proven"
    later = Opening(world, monkeypatch, proven=ProvenDrawings())
    later.run()
    assert later.current()["status"] == "ready" and later.notes == [("message", handlers.loaded_text("tiny"))], "the machine is right: the same recipe opens"


def test_a_stop_with_a_recipe_problem_found_before_it_tells_both_and_refuses_nothing(tmp_path, monkeypatch):
    world = Tier3World(tmp_path)
    opening = Opening(world, monkeypatch)
    calls = []

    def draw(factory, raw, plot_id, table):
        calls.append(plot_id)
        raise (RuntimeError("boom") if plot_id == "p_steps" else MemoryError())

    monkeypatch.setattr(handlers, "draw_plot_proof", draw)
    opening.run()
    (text,) = [t for kind, t in opening.notes if kind == "error"]
    assert "not because of the recipe" in text and "1 problem(s) of the recipe were found" in text and "'p_steps'" in text


def test_a_stop_through_the_real_gate_leaves_the_recipe_available(gate, tmp_path, monkeypatch):
    run, notes = real_opening(gate, tmp_path, monkeypatch)
    with mock.patch("app.modules.opening_build.check_store", side_effect=PermissionError(errno.EACCES, "Permission denied")):
        state, version = run()
    assert state["status"] == "error" and version == 0
    assert "tiny" in gate.boot.available_data_analysis_recipes and not gate.boot.rejected_data_analysis_recipes
    assert any(kind == "error" and "not because of the recipe" in text for kind, text in notes)


# ---------------------------------------------------------------------------------------------------------------------
# Every independent fault is told with its place and table; what lies below a failed place is told once as not checked (review of S5, finding B)
# ---------------------------------------------------------------------------------------------------------------------

BAD_A = {"action": "modif_filter", "column": "no_such_a", "op": "ge", "value": 2, "na": "remove"}
BAD_B = {"action": "modif_filter", "column": "no_such_b", "op": "ge", "value": 2, "na": "remove"}
GOOD_STEP = {"action": "polars_head", "n": 3}


def two_fault_world(tmp_path, *, t2_a, t2_b, t3_a, t3_b):
    """The world of `Tier3World` with two named T2 (c_a, c_b) of C and under each a named T3 (t3_a from c_a, t3_b from c_b); a plot reads each place and one reads the table C."""
    import json
    world = Tier3World(tmp_path)
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    text = path.read_text()
    head = text[:text.index("joins:")]
    j = json.dumps
    path.write_text(head + f"""joins:
  C:
    from: [T]
    tier1: {{steps: []}}
    tier2:
      c_a: {{ui_label: A, from: C, steps: {j([t2_a])}}}
      c_b: {{ui_label: B, from: C, steps: {j([t2_b])}}}
    tier3:
      t3_a: {{ui_label: TA, from: c_a, steps: {j([t3_a])}}}
      t3_b: {{ui_label: TB, from: c_b, steps: {j([t3_b])}}}
analysis_groups:
  g:
    ui_label: G
    plots:
      p_c: {{ui_label: Pc, from: C, mapping: {{x: sample_id}}, layers: [{{name: plotnine_geom_bar, params: {{}}}}]}}
      p_a: {{ui_label: Pa, from: c_a, mapping: {{x: sample_id}}, layers: [{{name: plotnine_geom_bar, params: {{}}}}]}}
      p_ta: {{ui_label: Pta, from: t3_a, mapping: {{x: sample_id}}, layers: [{{name: plotnine_geom_bar, params: {{}}}}]}}
      p_tb: {{ui_label: Ptb, from: t3_b, mapping: {{x: sample_id}}, layers: [{{name: plotnine_geom_bar, params: {{}}}}]}}
""")
    clear_data_analysis_recipe_cache()
    return world


def test_two_independent_faults_are_each_told_with_their_place_and_table_and_what_is_below_is_told_once(tmp_path):
    world = two_fault_world(tmp_path, t2_a=BAD_A, t2_b=GOOD_STEP, t3_a=GOOD_STEP, t3_b=BAD_B)
    result = opening_of(world)
    assert result.stopped is None
    own = [p for p in result.problems if not p.startswith("Not checked")]
    assert len(own) == 2
    first, second = own
    assert "T2: A (table C)" in first and "no_such_a" in first
    assert "T3: TB (table C)" in second and "no_such_b" in second
    below = [p for p in result.problems if p.startswith("Not checked")]
    assert len(below) == 2, "ONE line for each failed place that kept others from being checked"
    from_a = next(p for p in below if "because T2: A (table C)" in p)
    from_b = next(p for p in below if "because T3: TB (table C)" in p)
    assert "T3: TA (table C)" in from_a and "p_a" in from_a and "p_ta" in from_a and "p_tb" not in from_a and "p_c" not in from_a
    assert "p_tb" in from_b and "p_ta" not in from_b and "no_such_b" not in from_a


def test_a_fault_below_a_failed_place_is_not_told_twice(tmp_path):
    world = two_fault_world(tmp_path, t2_a=BAD_A, t2_b=GOOD_STEP, t3_a=BAD_B, t3_b=GOOD_STEP)
    result = opening_of(world)
    assert sum("no_such_b" in p for p in result.problems) == 0, "the fault of t3_a is below the failed c_a: not looked for, not told"
    assert sum("no_such_a" in p for p in result.problems) == 1
    assert sum(p.startswith("Not checked") for p in result.problems) == 1


def test_a_recipe_with_no_fault_says_nothing_about_places_not_checked(tmp_path):
    world = two_fault_world(tmp_path, t2_a=GOOD_STEP, t2_b=GOOD_STEP, t3_a=GOOD_STEP, t3_b=GOOD_STEP)
    result = opening_of(world)
    assert result.problems == [] and result.stopped is None


def test_a_failed_table_names_what_is_below_it(tmp_path):
    world = two_fault_world(tmp_path, t2_a=GOOD_STEP, t2_b=GOOD_STEP, t3_a=GOOD_STEP, t3_b=GOOD_STEP)
    from unittest import mock
    real = type(world.orch).materialize_tier1

    def failing(self, recipe_id, ident, *a, **kw):
        raise TransformationError("the join failed")
    with mock.patch.object(type(world.orch), "materialize_tier1", failing):
        result = opening_of(world)
    assert any("T1: C cannot be built" in p and "the join failed" in p for p in result.problems)
    below = [p for p in result.problems if p.startswith("Not checked")]
    assert len(below) == 1 and "T1: C" in below[0] and all(x in below[0] for x in ("T2: A (table C)", "T2: B (table C)", "T3: TA (table C)", "T3: TB (table C)", "p_c"))


def test_a_source_that_cannot_be_read_is_told_once_and_the_table_that_reads_it_is_not_built_again(tmp_path):
    """The source T (an item of the plan, as when a plot reads it) lacks a declared column: T fails, and C (joined from T) is NOT built again: it would repeat "Dataset 'T' could not be
    loaded for 'C'" with the same cause. The one problem names T; what lies below it is told in ONE "Not checked" line. MUTATION: a join that is built although its ingredient failed
    gives a second problem for 'C'."""
    from app.modules.opening_build import TIER1, BuildItem, build_plan
    world = Tier3World(tmp_path)
    world.write_data("sample_id\tgroup\ns1\tA\n")
    clear_data_analysis_recipe_cache()
    keys = world.keys()
    plan = [BuildItem(TIER1, "T", keys.tier1_key_of("T"))] + build_plan(world.raw(), keys)
    result = opening_of(world, plan=plan)
    assert result.stopped is None
    own = [p for p in result.problems if not p.startswith("Not checked")]
    assert len(own) == 1 and "'T'" in own[0] and "for 'C'" not in own[0], own
    below = [p for p in result.problems if p.startswith("Not checked")]
    assert len(below) == 1 and "T1: T" in below[0] and "T1: C" in below[0], below


def test_a_step_of_a_named_t3_that_failed_is_named_once_in_the_problem(tmp_path):
    """The step runner already says "step 1 ('x') failed: why"; the tier 3 wrapper must not say it a second time. MUTATION: the wrapper keeps the runner's prefix: it shows twice."""
    world = two_fault_world(tmp_path, t2_a=GOOD_STEP, t2_b=GOOD_STEP, t3_a=GOOD_STEP, t3_b=BAD_B)
    [problem] = [p for p in opening_of(world).problems if not p.startswith("Not checked")]
    assert "no_such_b" in problem and problem.count("step 1 ('modif_filter') failed") == 1, problem


def _two_sources_world(tmp_path, *, a_column="nonexistent_a", c_column="nonexistent_c", extra=(), joins=(("J", "A, C"), ("J2", "A"))):
    """Sources A and C (each declares a column its file lacks, unless a name is given that exists), joins J (from A and C) and J2 (from A), a plot on each join and one on A."""
    world = Tier3World(tmp_path)
    for name in ("A", "C", *(n for n, _ in extra)):
        (world.data_dir / f"{name}.tsv").write_text("sample_id\tgroup\ns1\tx\ns2\ty\n")
    listed = "recipe_id: tiny\ntables:\n  A: {path: ../data/A.tsv}\n  C: {path: ../data/C.tsv}\n" + "".join(f"  {n}: {{path: ../data/{n}.tsv}}\n" for n, _ in extra)
    (world.data_analysis_recipes_dir / "tiny.data.yaml").write_text(listed)

    def schema(name, column):
        return f"""  {name}:
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: {name}_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}}
      {column}: {{original_name: {column}, type: String, ui_label: Col}}
    tier1: {{steps: []}}
"""
    plot = "        ui_label: {n}\n        from: {t}\n        mapping: {{x: sample_id}}\n        layers:\n          - name: plotnine_geom_bar\n            params: {{}}\n"
    sources = schema("A", a_column) + schema("C", c_column) + "".join(schema(n, col) for n, col in extra)
    join_text = "".join(f"  {n}:\n    from: [{r}]\n    tier1: {{steps: []}}\n" for n, r in joins)
    plots = "".join(f"      p{n.lower()}:\n" + plot.format(n="P" + n, t=n) for n, _ in joins) + "      pa:\n" + plot.format(n="Pa", t="A")
    (world.data_analysis_recipes_dir / "tiny.yaml").write_text(f"""id: tiny
info: {{ui_label: Tiny}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
{sources}joins:
{join_text}analysis_groups:
  g:
    ui_label: G
    plots:
{plots}""")
    clear_data_analysis_recipe_cache()
    return world


def _unreadable_texts(result):
    return [p for p in result.problems if p.startswith("Dataset ")]


def test_two_broken_sources_read_by_two_joins_are_each_told_once_with_their_own_reason(tmp_path):
    """A (read by J and J2) and C (read by J) are both unreadable. Each is told ONCE with its OWN reason (the missing column of each); J, J2 and the plots only fail because of them and are
    in the 'Not checked' lines. Before: A was told three times (for J, for J2, for A itself) and the reason of C nowhere. MUTATION: the old way (each join tells the first source that failed)."""
    world = _two_sources_world(tmp_path)
    result = opening_of(world)
    assert result.stopped is None
    told = _unreadable_texts(result)
    assert len(told) == 2, result.problems
    a_text = [t for t in told if t.startswith("Dataset 'A'")]
    c_text = [t for t in told if t.startswith("Dataset 'C'")]
    assert len(a_text) == 1 and "nonexistent_a" in a_text[0] and "nonexistent_c" not in a_text[0], told
    assert len(c_text) == 1 and "nonexistent_c" in c_text[0], told
    assert not any("for 'J" in p for p in result.problems), result.problems
    below = " ".join(p for p in result.problems if p.startswith("Not checked"))
    assert "T1: J," in below and "T1: J2" in below, result.problems


def test_one_broken_source_among_two_is_told_once_and_the_join_that_does_not_read_it_is_built(tmp_path):
    """Only A is unreadable: J and J2 read it and are not built; C is fine (the join J names only A as the cause). No second problem."""
    world = _two_sources_world(tmp_path, c_column="group")
    result = opening_of(world)
    told = _unreadable_texts(result)
    assert len(told) == 1 and told[0].startswith("Dataset 'A'") and "nonexistent_a" in told[0], result.problems


def test_a_source_read_by_a_join_that_failed_first_is_still_told_when_a_later_join_reads_it(tmp_path):
    """J reads A and B, J2 reads A and C; A and C are both broken. J fails first on A; J2 is not built (A failed), but C is still read and told with its OWN reason, once.
    Before: only A was told, C nowhere. MUTATION: a join that reads a failed table is skipped without reading its other sources."""
    world = _two_sources_world(tmp_path, extra=(("B", "group"),), joins=(("J", "A, B"), ("J2", "A, C")))
    result = opening_of(world)
    assert result.stopped is None
    told = _unreadable_texts(result)
    assert len(told) == 2, result.problems
    assert sum("nonexistent_a" in t for t in told) == 1 and sum("nonexistent_c" in t for t in told) == 1, told
    assert all(t.count("could not be loaded") == 1 for t in told), told      # the reason is not wrapped twice
    below = " ".join(p for p in result.problems if p.startswith("Not checked"))
    assert "T1: J," in below and "T1: J2" in below, result.problems


def test_three_sources_with_two_failing_each_told_once_and_each_file_read_once(tmp_path, monkeypatch):
    """A and C fail, B is fine; J reads A and B, J2 reads A and C, J3 reads B and C. Two reasons, each once; the good source B is read, not told."""
    from app.shared import build
    reads = []
    original = build.read_table
    monkeypatch.setattr(build, "read_table", lambda file, *a, **k: (reads.append(file.path.name), original(file, *a, **k))[1])
    world = _two_sources_world(tmp_path, extra=(("B", "group"),), joins=(("J", "A, B"), ("J2", "A, C"), ("J3", "B, C")))
    result = opening_of(world)
    assert sorted(reads) == ["A.tsv", "B.tsv", "C.tsv"], reads      # no file is read twice
    told = _unreadable_texts(result)
    assert len(told) == 2 and not any("Dataset 'B'" in t for t in told), result.problems
    assert sum("nonexistent_a" in t for t in told) == 1 and sum("nonexistent_c" in t for t in told) == 1, told
