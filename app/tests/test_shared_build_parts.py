"""The parts of tier 1, tier 2 and tier 3, the store of a built table, the plain error of a failed build and the draw of a plot live in ONE place,
`app/shared/build.py` (D-1137; design round 2, section 1.2; slices BP-S8b and BP-S8c). HOME's orchestrator keeps its session half (which file, the keys and the
cache, the audit copies) and calls them.

What this tests, and what the design expects:
1. Identity: the orchestrator and the plan of every place call the shared functions themselves (`orchestrator.join_parts is app.shared.build.join_parts`, and
   the others), and no module of HOME (`app/modules`, `app/handlers`, `app/src`) defines one of the moved names again, or stores a table, asks the assembler of
   a join or looks for a failed source table by itself (read with `ast`): a copy back would give two builds that can differ.
2. The shared build works with no orchestrator and no session (BLUEPRINT's case): a `locate` and a folder of its own give the same tier-1 table of a source
   table and of a join, and the same tier-2 table, as HOME's build of the same files, and the stored file carries its key and is served only under that key.
3. The failure explanations with no orchestrator give HOME's words: the table, the tier and the step (D-0176, D-0326), the source table named before the join
   that read it.
4. The store: a table whose inputs changed while it was built (`still_valid` False) is returned and not stored; a name that holds the separator is refused.
5. The tier 3 of a plot and the draw (BP-S8c): `tier3_parts`, `tier3_frames`, `explain_tier3_failure`, `draw_plot`, `draw_plot_proof` are the shared ones, no
   HOME module defines them again; the shared tier 3 with no orchestrator gives HOME's table, stores it under its key in a folder of its own, and says HOME's
   words when a step fails; the draw returns the checked figure of the plot and says the plot engine's error when a plot cannot be drawn.
The design expects all of them to hold; none depends on the structure being replaced (the removed methods of the orchestrator are not read).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_shared_build_parts.py -q

# @deps
# consumes: app/shared/build.py, app/modules/orchestrator.py, app/shared/plan_composer.py, libs/transformer/src/transformer/anchor.py
# doc: .claude/knowledge/decision_ledger.md (D-1137, D-0771, D-0176, D-0326, D-0219)
# @end_deps
"""
import ast
import contextlib
import copy
import io
from pathlib import Path

import polars as pl
import pytest

import app.modules.orchestrator as orchestrator_module
import app.shared.plan_composer as plan_composer_module
import app.shared.opening_build as opening_build_module
import app.handlers.opening_handlers as opening_handlers_module
import app.shared.build as build
from app.shared.build import (TIER1_KEY_META, TIER2_KEY_META, TIER3_KEY_META, ReadMemo, SourceFile, draw_plot, draw_plot_proof, explain_join_failure,
                              explain_table_failure, explain_tier2_failure, explain_tier3_failure, ingredient_parts, join_parts, schemas_of, store_table,
                              tier1_path_for, tier2_parts, tier2_path_for, tier3_frames, tier3_parts, tier3_path_for)
from app.shared.engines import PlotEngines
from app.tests.test_build_failure_names import CAST_SCORE, DATA, DROP_NOPE, KEEP_ALL, World
from app.tests.plot_table_world import DROP_GROUP, KEEP_FROM_3, T2_ID, T3_ID, Tier3World
from utils.errors import DataAnalysisRecipeError, TransformationError
from transformer.anchor import read_anchor_if_key
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
HOME_DIRS = ("app/modules", "app/handlers", "app/src")

# the names that live in app/shared/build.py only (BP-S8b), with the names the orchestrator had for them
MOVED_DEFS = ("ingredient_parts", "join_parts", "tier2_parts", "schemas_of", "_schemas_of", "store_table", "stored_stem", "tier1_path_for", "tier2_path_for",
              "tier3_path_for", "explain_table_failure", "explain_join_failure", "explain_tier2_failure", "_explain_table_failure", "_explain_join_failure",
              "inputs_changed_during_build_notice", "JoinParts", "_read_source",
              "tier3_parts", "tier3_frames", "explain_tier3_failure", "draw_plot", "draw_plot_proof")
MOVED_CONSTANTS = ("TIER1_KEY_META", "TIER2_KEY_META", "TIER3_KEY_META", "STORED_SEPARATOR")
# the calls that are the store and the build of a join and its explanation: only app/shared/build.py makes them
# (BP-S8c: the checked draw and the search for the step of a failed tier are the shared build's too; the plan of every place keeps `step_failure_error` for its own sentence)
ONLY_IN_SHARED = ("write_anchor", "computed_failure", "assembler", "draw_checked", "first_failing_step", "table_failure_error")


def quiet(function, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return function(*args, **kwargs)


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


# -- 1. identity and no copy back -------------------------------------------------------------------

def test_the_orchestrator_and_the_plan_of_every_place_call_the_shared_parts_themselves():
    for name in ("ingredient_parts", "join_parts", "tier2_parts", "schemas_of", "store_table", "explain_table_failure", "explain_join_failure",
                 "explain_tier2_failure", "tier1_path_for", "tier2_path_for"):
        assert getattr(orchestrator_module, name) is getattr(build, name), f"{name}: the orchestrator must use app.shared.build.{name}, not a copy"
    for name in ("tier3_parts", "tier3_frames", "explain_tier3_failure"):
        assert getattr(orchestrator_module, name) is getattr(build, name), f"{name}: the orchestrator must use app.shared.build.{name}, not a copy"
    for name in ("ingredient_parts", "join_parts", "tier2_parts", "schemas_of", "tier3_parts", "tier3_frames"):
        assert getattr(plan_composer_module, name) is getattr(build, name), f"{name}: the plan of every place must use app.shared.build.{name}"
    assert opening_handlers_module.draw_plot_proof is build.draw_plot_proof, "HOME's opening proves its drawings with the shared draw"
    assert not hasattr(opening_build_module, "draw_plot_proof"), "the opening no longer holds a draw of its own"
    for name in ("ingredient_parts", "join_parts", "_explain_table_failure", "_explain_join_failure", "_schemas_of", "_read_source"):
        assert not hasattr(orchestrator_module.DataOrchestrator, name), f"DataOrchestrator.{name}: the part lives in app/shared/build.py only"


def _copies_in(tree: ast.AST, rel: str) -> list:
    found = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name in MOVED_DEFS:
            found.append(f"{rel}:{node.lineno} defines {node.name}")
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in MOVED_CONSTANTS for t in node.targets):
            found.append(f"{rel}:{node.lineno} sets {[t.id for t in node.targets if isinstance(t, ast.Name)]}")
        if isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
            if name in ONLY_IN_SHARED:
                found.append(f"{rel}:{node.lineno} calls {name}")
    return found


def test_no_home_module_defines_the_parts_again_or_stores_or_assembles_by_itself():
    found = []
    for top in HOME_DIRS:
        for path in sorted((ROOT / top).rglob("*.py")):
            found += _copies_in(ast.parse(path.read_text(), filename=str(path)), str(path.relative_to(ROOT)))
    assert not found, "the parts of a tier, the store and the explanations are app/shared/build.py only:\n" + "\n".join(found)


def test_the_no_copy_back_check_can_fail():
    """The check above must see a copy: a planted HOME file that defines `join_parts`, sets a key name, stores and assembles is reported, each one."""
    planted = ("TIER1_KEY_META = 'k'\n\ndef join_parts(e, i):\n    return e.assembler(i)\n\n"
               "def keep(lf, p):\n    return write_anchor(lf, p)\n\ndef tier3_frames(r, lf):\n    return draw_checked(lf)\n")
    found = _copies_in(ast.parse(planted), "planted.py")
    assert any("defines join_parts" in f for f in found) and any("sets" in f for f in found)
    assert any("calls write_anchor" in f for f in found) and any("calls assembler" in f for f in found)
    assert any("defines tier3_frames" in f for f in found) and any("calls draw_checked" in f for f in found), "BP-S8c: the tier 3 and the draw are checked too"


# -- 2. the shared build with no orchestrator ---------------------------------------------------------

def _blueprint_style(world):
    """The recipe of the staged world and a `locate` of its own (the way BLUEPRINT resolves its files from its example-data file): no orchestrator, no session."""
    raw = load_data_analysis_recipe(world.recipes / "tiny.yaml").raw
    files = {"T": SourceFile(world.data_dir / "T.tsv", "T.tsv")}
    return raw, (lambda table, schema: files[table]), ReadMemo()


def _shared_tier1(raw, locate, memo, table):
    lf, engine, rules = quiet(ingredient_parts, table, schemas_of(raw)[table], raw, locate, memo)
    return engine.wrangler().run(lf, rules)


def test_the_shared_parts_give_homes_tables_and_store_them_in_a_folder_of_their_own(tmp_path):
    world = World(tmp_path / "w", data=DATA.replace("abc", "5"), t1=[KEEP_ALL, CAST_SCORE], c1=[KEEP_ALL], c2=[KEEP_ALL])
    raw, locate, memo = _blueprint_style(world)
    keys = world.keys()

    # tier 1 of the source table
    table_t = _shared_tier1(raw, locate, memo, "T")
    home_t = quiet(world.orch.materialize_tier1, "tiny", "T", tier1_path_for(world.anchors, "tiny", "T"), keys=keys).collect()
    assert table_t.collect().equals(home_t)

    # tier 1 of the join, stored in a folder of BLUEPRINT's own with the key handed in
    parts = join_parts("tiny", raw, "C", raw["joins"]["C"], {"T": table_t}, schemas_of(raw))
    own = tmp_path / "blueprint_store"
    path = tier1_path_for(own, "tiny", "C")
    stored = store_table(parts.assembler.assemble(parts.steps), path, TIER1_KEY_META, "the-key")
    home_c = quiet(world.orch.materialize_tier1, "tiny", "C", tier1_path_for(world.anchors, "tiny", "C"), keys=keys).collect()
    assert stored.collect().equals(home_c)
    assert path.name == "tiny@C.parquet" and path.parent == own
    assert read_anchor_if_key(path, TIER1_KEY_META, "the-key") is not None
    assert read_anchor_if_key(path, TIER1_KEY_META, "another-key") is None, "a stored table is served only under its key"

    # tier 2
    engine, steps = tier2_parts(raw, "C_t2")
    t2 = store_table(engine.wrangler().run(stored, copy.deepcopy(steps)), tier2_path_for(path, "C_t2"), TIER2_KEY_META, "the-t2-key")
    home_t2 = quiet(world.orch.materialize_tier2, "tiny", "C_t2", tier1_path_for(world.anchors, "tiny", "C"), keys=keys).collect()
    assert t2.collect().equals(home_t2)
    assert sorted(p.name for p in own.iterdir()) == ["tiny@C.parquet", "tiny@C__T2_C_t2.parquet"]


def test_a_table_whose_inputs_changed_while_it_was_built_is_returned_and_not_stored(tmp_path):
    lf = pl.LazyFrame({"a": [1, 2]})
    path = tier1_path_for(tmp_path, "r", "t")
    assert store_table(lf, path, TIER1_KEY_META, "k", still_valid=lambda: False).collect()["a"].to_list() == [1, 2]
    assert not path.exists()


def test_without_a_still_valid_check_the_table_is_always_stored_with_its_key(tmp_path):
    """`still_valid=None` (the default of `store_table`, as BLUEPRINT's shared tier 3 uses it): no staleness check is asked, the table is stored under its key.
    With a check that says True it is the same; the check is asked once, when the file is complete and not yet renamed into place (STALE-KEY-STORE-1)."""
    lf = pl.LazyFrame({"a": [1, 2]})
    none_path = tier3_path_for(tmp_path, "r", "t", "p")
    stored = store_table(lf, none_path, TIER3_KEY_META, "k")
    assert none_path.exists() and stored.collect()["a"].to_list() == [1, 2]
    assert read_anchor_if_key(none_path, TIER3_KEY_META, "k") is not None and read_anchor_if_key(none_path, TIER3_KEY_META, "other") is None

    calls = []
    true_path = tier3_path_for(tmp_path, "r", "t", "q")
    store_table(lf, true_path, TIER3_KEY_META, "k", still_valid=lambda: calls.append(true_path.exists()) or True)
    assert calls == [False], "asked once, before the file is in place"
    assert true_path.exists() and read_anchor_if_key(true_path, TIER3_KEY_META, "k") is not None


def test_a_name_that_holds_the_separator_is_refused_never_changed(tmp_path):
    with pytest.raises(ValueError, match="cannot be used to name a stored table"):
        tier1_path_for(tmp_path, "a@b", "t")
    with pytest.raises(ValueError, match="cannot be used to name a stored table"):
        tier1_path_for(tmp_path, "r", "")


# -- 3. the explanations with no orchestrator give HOME's words --------------------------------------

def _home_error(call):
    with pytest.raises(Exception) as error:
        quiet(call)
    return error.value


def assert_home_adds_the_place(home, shared):
    """HOME's error is the shared explanation, then the file and line of the step (D-0342)."""
    assert str(home).startswith(str(shared)) and "File tiny.yaml, line " in str(home), (str(home), str(shared))


def test_a_failed_source_table_is_explained_by_the_shared_code_as_home_explains_it(tmp_path):
    world = World(tmp_path / "w", t1=[KEEP_ALL, CAST_SCORE])
    raw, locate, memo = _blueprint_style(world)
    home = _home_error(lambda: world.orch.materialize_tier1("tiny", "T", tier1_path_for(world.anchors, "tiny", "T")))
    with pytest.raises(pl.exceptions.PolarsError) as raw_error:
        _shared_tier1(raw, locate, memo, "T").collect()
    shared = quiet(explain_table_failure, raw_error.value, "tiny", raw, "T", schemas_of(raw)["T"], locate, memo)
    assert_home_adds_the_place(home, shared)
    assert shared.tip == home.tip
    assert "T1: T cannot be built" in str(shared) and "step 2 ('polars_cast')" in str(shared)


def test_a_failed_join_names_the_source_table_first_then_its_own_step(tmp_path):
    # the source table fails on its own: the join's explanation names the table, never the join
    world = World(tmp_path / "w1", t1=[CAST_SCORE], c1=[KEEP_ALL])
    raw, locate, memo = _blueprint_style(world)
    lf = _shared_tier1(raw, locate, memo, "T")
    parts = join_parts("tiny", raw, "C", raw["joins"]["C"], {"T": lf}, schemas_of(raw))
    with pytest.raises(pl.exceptions.PolarsError) as raw_error:
        parts.assembler.assemble(parts.steps).collect()
    shared = quiet(explain_join_failure, raw_error.value, "tiny", raw, "C", parts, {"T": lf}, schemas_of(raw), locate, memo)
    assert "T1: T cannot be built" in str(shared) and "join" not in str(shared).split(":")[0]
    # the join's own step fails: the join and its step are named, as HOME names them
    world = World(tmp_path / "w2", c1=[KEEP_ALL, CAST_SCORE])
    raw, locate, memo = _blueprint_style(world)
    lf = _shared_tier1(raw, locate, memo, "T")
    parts = join_parts("tiny", raw, "C", raw["joins"]["C"], {"T": lf}, schemas_of(raw))
    with pytest.raises(pl.exceptions.PolarsError) as raw_error:
        parts.assembler.assemble(parts.steps).collect()
    shared = quiet(explain_join_failure, raw_error.value, "tiny", raw, "C", parts, {"T": lf}, schemas_of(raw), locate, memo)
    home = _home_error(lambda: world.orch.materialize_tier1("tiny", "C", tier1_path_for(world.anchors, "tiny", "C")))
    assert_home_adds_the_place(home, shared)
    assert "T1: C cannot be built" in str(shared) and "step 2 ('polars_cast')" in str(shared)


def test_a_failed_tier2_is_explained_by_the_shared_code_as_home_explains_it(tmp_path):
    world = World(tmp_path / "w", c2=[KEEP_ALL, DROP_NOPE])
    raw, locate, memo = _blueprint_style(world)
    t1 = quiet(world.orch.materialize_tier1, "tiny", "C", tier1_path_for(world.anchors, "tiny", "C"))
    engine, steps = tier2_parts(raw, "C_t2")
    with pytest.raises(pl.exceptions.PolarsError) as raw_error:
        engine.wrangler().run(t1, copy.deepcopy(steps)).collect()
    shared = explain_tier2_failure(raw_error.value, "tiny", "C_t2", engine, steps, t1, raw=raw)
    home = _home_error(lambda: world.orch.materialize_tier2("tiny", "C_t2", tier1_path_for(world.anchors, "tiny", "C")))
    assert_home_adds_the_place(home, shared)
    assert "T2: C two" in str(shared) and "step 2 ('polars_drop')" in str(shared)


def test_a_join_with_an_ingredient_that_is_not_a_table_of_the_recipe_is_refused_by_the_shared_check(tmp_path):
    world = World(tmp_path / "w")
    raw, _, _ = _blueprint_style(world)
    spec = copy.deepcopy(raw["joins"]["C"])
    spec["from"] = ["T", "nope"]
    with pytest.raises(Exception, match="names 'nope', which is not a data schema of this recipe"):
        join_parts("tiny", raw, "C", spec, {"T": pl.LazyFrame({"a": [1]})}, schemas_of(raw))


# -- 5. the tier 3 of a plot and the draw (BP-S8c) ------------------------------------------------------

def _shared_plot_table(world, own_folder, plot_id="p_steps"):
    """The table of a plot built by the shared parts alone, as BLUEPRINT builds it: the source table, the join, no tier 2, the plot's own tier 3, stored in a
    folder of its own under the key handed in. Nothing of HOME's session or keys is used."""
    raw = world.raw()
    files = {"T": SourceFile(world.data_file, "T.tsv")}
    locate, memo = (lambda table, schema: files[table]), ReadMemo()
    table_t = _shared_tier1(raw, locate, memo, "T")
    parts = join_parts("tiny", raw, "C", raw["joins"]["C"], {"T": table_t}, schemas_of(raw))
    lf_c = parts.assembler.assemble(parts.steps)
    place, source, engine, steps = tier3_parts("tiny", raw, T3_ID)
    assert source == T2_ID and place["from"] == T2_ID and raw["analysis_groups"]["g"]["plots"][plot_id]["from"] == T3_ID, "the plot reads the named T3, which reads the named T2 of C"
    target = "C"
    lf = lf_c
    for number, lf in tier3_frames(engine.wrangler(), lf_c, steps, "tiny", plot_id, raw=raw):
        pass
    path = tier3_path_for(own_folder, "tiny", target, T3_ID)
    return store_table(lf, path, TIER3_KEY_META, "the-t3-key"), path, engine, steps, lf_c


def test_the_shared_tier3_gives_homes_table_and_stores_it_in_a_folder_of_its_own(tmp_path):
    world = Tier3World(tmp_path / "w")
    stored, path, engine, steps, _ = _shared_plot_table(world, tmp_path / "blueprint_store")
    home = quiet(world.orch.materialize_plot_table, "tiny", "p_steps", world.anchors, keys=world.keys()).collect()
    assert stored.collect().equals(home) and steps == [KEEP_FROM_3, DROP_GROUP] and home.columns == ["sample_id", "score", "T_not_in_original_data"]
    assert path.name == "tiny@C__T3_p_steps_t3.parquet" and path.parent == tmp_path / "blueprint_store"
    assert read_anchor_if_key(path, TIER3_KEY_META, "the-t3-key") is not None
    assert read_anchor_if_key(path, TIER3_KEY_META, "another-key") is None, "a stored table is served only under its key"


def test_the_shared_tier3_touches_no_folder_of_homes(tmp_path):
    world = Tier3World(tmp_path / "w")
    before = sorted(p.name for p in world.anchors.iterdir())
    _shared_plot_table(world, tmp_path / "blueprint_store")
    assert sorted(p.name for p in world.anchors.iterdir()) == before == []


def test_tier3_frames_gives_the_table_after_each_step_and_a_plot_without_steps_gives_none(tmp_path):
    world = Tier3World(tmp_path / "w")
    raw = world.raw()
    _, _, engine, steps = tier3_parts("tiny", raw, T3_ID)
    lf = pl.LazyFrame({"sample_id": ["a", "b", "c"], "group": ["A", "B", "B"], "score": [1, 3, 5]})
    seen = [(number, frame.collect().columns, frame.collect().height) for number, frame in tier3_frames(engine.wrangler(), lf, steps, "tiny", T3_ID, raw=raw)]
    assert seen == [(1, ["sample_id", "group", "score"], 2), (2, ["sample_id", "score"], 2)], "one table after each step, in the order written"
    assert steps == [KEEP_FROM_3, DROP_GROUP] and lf.collect().height == 3, "the input is not changed"
    bare = Tier3World(tmp_path / "w_none", tier3=[]).raw()
    _, _, _, none = tier3_parts("tiny", bare, T3_ID)
    assert none == [] and list(tier3_frames(engine.wrangler(), lf, none, "tiny", T3_ID, raw=bare)) == [], "a named T3 with no steps gives no table of its own"
    assert raw["joins"]["C"]["tier3"][T3_ID]["steps"] == [KEEP_FROM_3, DROP_GROUP], "the recipe in memory is not changed by a run"


def test_a_plot_or_target_the_recipe_does_not_name_and_an_engine_this_app_does_not_have_are_refused_by_the_shared_parts(tmp_path):
    world = Tier3World(tmp_path / "w")
    raw = world.raw()
    with pytest.raises(DataAnalysisRecipeError, match="has no named T3 'nope'"):
        tier3_parts("tiny", raw, "nope")
    broken = copy.deepcopy(raw)
    broken["joins"]["C"]["tier3"][T3_ID]["from"] = "C"
    with pytest.raises(DataAnalysisRecipeError, match="which is not a named T2"):
        tier3_parts("tiny", broken, T3_ID)
    other = Tier3World(tmp_path / "w2", tier3=[KEEP_FROM_3], tier3_engine="no-such-engine")
    with pytest.raises(Exception, match="no library for this engine in this app"):
        tier3_parts("tiny", other.raw(), T3_ID)
    empty = Tier3World(tmp_path / "w3", tier3=[], tier3_engine="no-such-engine")
    with pytest.raises(Exception, match="no library for this engine in this app"):
        tier3_parts("tiny", empty.raw(), T3_ID)     # refused also when there are no steps (D-0050)


def test_a_tier3_step_that_cannot_be_applied_is_named_by_the_shared_frames_as_home_names_it(tmp_path):
    world = World(tmp_path / "w", p3=[KEEP_ALL, DROP_NOPE])
    raw, locate, memo = _blueprint_style(world)
    lf = _shared_tier1(raw, locate, memo, "T")
    parts = join_parts("tiny", raw, "C", raw["joins"]["C"], {"T": lf}, schemas_of(raw))
    lf_c = parts.assembler.assemble(parts.steps)
    _, _, engine, steps = tier3_parts("tiny", raw, "P_t3")
    with pytest.raises(TransformationError) as shared:
        list(tier3_frames(engine.wrangler(), lf_c, steps, "tiny", "P_t3", raw=raw))
    home = _home_error(world.tier3)
    assert shared.value.tip == home.tip
    # the engine's own words carry the plan of the query it was given (a stored file for HOME, a plain frame here): the sentence up to the column is the same
    sentence = "T3: P three (of C) cannot be applied: step 2 ('polars_drop') failed: "
    assert str(shared.value).startswith(sentence) and str(home).startswith(sentence)
    assert "no_such_column" in str(shared.value) and "no_such_column" in str(home)


def test_a_tier3_failure_that_depends_on_a_value_is_explained_by_the_shared_code_as_home_explains_it(tmp_path):
    world = World(tmp_path / "w", p3=[KEEP_ALL, CAST_SCORE])
    raw, locate, memo = _blueprint_style(world)
    lf = _shared_tier1(raw, locate, memo, "T")
    parts = join_parts("tiny", raw, "C", raw["joins"]["C"], {"T": lf}, schemas_of(raw))
    lf_c = parts.assembler.assemble(parts.steps)
    _, _, engine, steps = tier3_parts("tiny", raw, "P_t3")
    runner = engine.wrangler()
    for _, last in tier3_frames(runner, lf_c, steps, "tiny", "P_t3", raw=raw):
        pass                                               # every step is valid on the columns: the failure shows when the table is computed
    with pytest.raises(pl.exceptions.PolarsError) as raw_error:
        last.collect()
    shared = explain_tier3_failure(raw_error.value, "tiny", "P_t3", runner, steps, lf_c, raw=raw)
    home = _home_error(world.tier3)
    assert_home_adds_the_place(home, shared)
    assert shared.tip == home.tip
    assert "T3: P three" in str(shared) and "step 2 ('polars_cast')" in str(shared) and "abc" in str(shared)
    # a failure no prefix of the steps explains: the plot and the engine's sentence, never a step that does not fail
    without_step = explain_tier3_failure(raw_error.value, "tiny", "P_t3", runner, [KEEP_ALL], lf_c, raw=raw)
    assert "T3: P three" in str(without_step) and "step 2" not in str(without_step)


def test_the_shared_draw_returns_the_checked_figure_and_says_the_plot_engines_error_when_a_plot_cannot_be_drawn(tmp_path):
    import matplotlib.figure
    world = Tier3World(tmp_path / "w")
    raw, engines = world.raw(), PlotEngines()
    table = quiet(world.orch.materialize_plot_table, "tiny", "p_plain", world.anchors, keys=world.keys())
    figure = quiet(draw_plot, engines, raw, "p_plain", table)
    try:
        assert isinstance(figure, matplotlib.figure.Figure) and figure.axes, "the caller gets the figure and owns it"
    finally:
        import matplotlib.pyplot as plt
        plt.close(figure)
    assert quiet(draw_plot_proof, engines, raw, "p_plain", table) is None, "the proof draws once and keeps nothing"
    broken = copy.deepcopy(raw)
    broken["analysis_groups"]["g"]["plots"]["p_plain"]["mapping"] = {"x": "no_such_column"}
    for call in (draw_plot, draw_plot_proof):
        with pytest.raises(Exception) as error:
            quiet(call, engines, broken, "p_plain", table)
        assert "p_plain" in str(error.value) and "no_such_column" in str(error.value), f"{call.__name__}: the plot and the column are named"


def test_the_proof_closes_its_figure_once_more_than_the_draw_does(tmp_path, monkeypatch):
    """The proof gives the figure back to matplotlib at once (D-0335). The plot engine closes its own figure when it has drawn it; the proof closes the figure it was
    given as well, so that the picture is gone before the next plot (kept as HOME's opening had it). `plt.close` is watched: the proof closes once more than
    `draw_plot` does, and the last close is of the figure `draw_plot` returns."""
    import matplotlib.pyplot as plt
    world = Tier3World(tmp_path / "w")
    table = quiet(world.orch.materialize_plot_table, "tiny", "p_plain", world.anchors, keys=world.keys())
    closed = []
    real_close = plt.close
    monkeypatch.setattr(plt, "close", lambda figure=None: (closed.append(figure), real_close(figure))[1])
    figure = quiet(draw_plot, PlotEngines(), world.raw(), "p_plain", table)
    by_the_draw = len(closed)
    closed.clear()
    quiet(draw_plot_proof, PlotEngines(), world.raw(), "p_plain", table)
    assert len(closed) == by_the_draw + 1, "the proof closes the figure itself, after the draw"
    assert hasattr(closed[-1], "axes") and closed[-1] is not None
    real_close(figure)


def test_the_shared_draw_hands_the_plot_engine_the_recipe_with_the_plot_defaults_and_the_plot_engine(tmp_path):
    """The draw is HOME's: the plot engine is given `utils.plot_render_recipe` (the plot entry, the `plot_defaults` of the recipe, the plot engine), the plot id and
    the table; it is not given the whole recipe or the bare entry."""
    from utils.plot_render_recipe import plot_render_recipe
    world = Tier3World(tmp_path / "w")
    raw = copy.deepcopy(world.raw())
    raw["plot_defaults"] = {"theme": "modif_theme_bw"}
    table = quiet(world.orch.materialize_plot_table, "tiny", "p_plain", world.anchors, keys=world.keys())
    seen = []

    class Spy(PlotEngines):
        def render(self, df, recipe, plot_id, **kwargs):
            seen.append((recipe, plot_id, df))
            return super().render(df, recipe, plot_id, **kwargs)

    quiet(draw_plot_proof, Spy(), raw, "p_plain", table)
    (recipe, plot_id, given), = seen
    assert plot_id == "p_plain" and given is table
    assert recipe == plot_render_recipe(raw, "p_plain", raw["analysis_groups"]["g"]["plots"]["p_plain"])
    assert recipe["plot_defaults"] == {"theme": "modif_theme_bw"} and recipe["plot_engine"] == "python-plotnine" and list(recipe["plots"]) == ["p_plain"]


def test_a_refused_step_of_tier3_says_its_way_out_once_when_the_message_already_holds_it():
    class _Refuses:
        def run(self, lf, steps):
            raise TransformationError("refused. Round first", tip="Round first")

    with pytest.raises(TransformationError) as error:
        list(tier3_frames(_Refuses(), pl.LazyFrame({"a": [1]}), [{"action": "polars_cast"}], "R", "P", raw={}))
    assert str(error.value).count("Round first") == 1
