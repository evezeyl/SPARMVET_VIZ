"""The parts of tier 1 and tier 2, the store of a built table and the plain error of a failed build live in ONE place, `app/shared/build.py` (D-1137; design
round 2, section 1.2; slice BP-S8b). HOME's orchestrator keeps its session half (which file, the keys and the cache, the audit copies) and calls them.

What this tests, and what the design expects:
1. Identity: the orchestrator and the plan of every place call the shared functions themselves (`orchestrator.join_parts is app.shared.build.join_parts`, and
   the others), and no module of HOME (`app/modules`, `app/handlers`, `app/src`) defines one of the moved names again, or stores a table, asks the assembler of
   a join or looks for a failed source table by itself (read with `ast`): a copy back would give two builds that can differ.
2. The shared build works with no orchestrator and no session (BLUEPRINT's case): a `locate` and a folder of its own give the same tier-1 table of a source
   table and of a join, and the same tier-2 table, as HOME's build of the same files, and the stored file carries its key and is served only under that key.
3. The failure explanations with no orchestrator give HOME's words: the table, the tier and the step (D-0176, D-0326), the source table named before the join
   that read it.
4. The store: a table whose inputs changed while it was built (`still_valid` False) is returned and not stored; a name that holds the separator is refused.
The design expects all of them to hold; none depends on the structure being replaced (the removed methods of the orchestrator are not read).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_shared_build_parts.py -q

# @deps
# consumes: app/shared/build.py, app/modules/orchestrator.py, app/modules/plan_composer.py, libs/transformer/src/transformer/anchor.py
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
import app.modules.plan_composer as plan_composer_module
import app.shared.build as build
from app.shared.build import (TIER1_KEY_META, TIER2_KEY_META, ReadMemo, SourceFile, explain_join_failure, explain_table_failure, explain_tier2_failure,
                              ingredient_parts, join_parts, schemas_of, store_table, tier1_path_for, tier2_parts, tier2_path_for)
from app.tests.test_build_failure_names import CAST_SCORE, DATA, DROP_NOPE, KEEP_ALL, World
from transformer.anchor import read_anchor_if_key
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
HOME_DIRS = ("app/modules", "app/handlers", "app/src")

# the names that live in app/shared/build.py only (BP-S8b), with the names the orchestrator had for them
MOVED_DEFS = ("ingredient_parts", "join_parts", "tier2_parts", "schemas_of", "_schemas_of", "store_table", "stored_stem", "tier1_path_for", "tier2_path_for",
              "tier3_path_for", "explain_table_failure", "explain_join_failure", "explain_tier2_failure", "_explain_table_failure", "_explain_join_failure",
              "inputs_changed_during_build_notice", "JoinParts", "_read_source")
MOVED_CONSTANTS = ("TIER1_KEY_META", "TIER2_KEY_META", "TIER3_KEY_META", "STORED_SEPARATOR")
# the calls that are the store and the build of a join and its explanation: only app/shared/build.py makes them
ONLY_IN_SHARED = ("write_anchor", "computed_failure", "assembler")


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
                 "explain_tier2_failure", "tier1_path_for", "tier2_path_for", "tier3_path_for"):
        assert getattr(orchestrator_module, name) is getattr(build, name), f"{name}: the orchestrator must use app.shared.build.{name}, not a copy"
    for name in ("ingredient_parts", "join_parts", "tier2_parts", "schemas_of"):
        assert getattr(plan_composer_module, name) is getattr(build, name), f"{name}: the plan of every place must use app.shared.build.{name}"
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
               "def keep(lf, p):\n    return write_anchor(lf, p)\n")
    found = _copies_in(ast.parse(planted), "planted.py")
    assert any("defines join_parts" in f for f in found) and any("sets" in f for f in found)
    assert any("calls write_anchor" in f for f in found) and any("calls assembler" in f for f in found)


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
    engine, steps = tier2_parts(raw, "C")
    t2 = store_table(engine.wrangler().run(stored, copy.deepcopy(steps)), tier2_path_for(path), TIER2_KEY_META, "the-t2-key")
    home_t2 = quiet(world.orch.materialize_tier2, "tiny", "C", tier1_path_for(world.anchors, "tiny", "C"), keys=keys).collect()
    assert t2.collect().equals(home_t2)
    assert sorted(p.name for p in own.iterdir()) == ["tiny@C.parquet", "tiny@C__T2.parquet"]


def test_a_table_whose_inputs_changed_while_it_was_built_is_returned_and_not_stored(tmp_path):
    lf = pl.LazyFrame({"a": [1, 2]})
    path = tier1_path_for(tmp_path, "r", "t")
    assert store_table(lf, path, TIER1_KEY_META, "k", still_valid=lambda: False).collect()["a"].to_list() == [1, 2]
    assert not path.exists()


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


def test_a_failed_source_table_is_explained_by_the_shared_code_as_home_explains_it(tmp_path):
    world = World(tmp_path / "w", t1=[KEEP_ALL, CAST_SCORE])
    raw, locate, memo = _blueprint_style(world)
    home = _home_error(lambda: world.orch.materialize_tier1("tiny", "T", tier1_path_for(world.anchors, "tiny", "T")))
    with pytest.raises(pl.exceptions.PolarsError) as raw_error:
        _shared_tier1(raw, locate, memo, "T").collect()
    shared = quiet(explain_table_failure, raw_error.value, "tiny", raw, "T", schemas_of(raw)["T"], locate, memo)
    assert str(shared) == str(home) and shared.tip == home.tip
    assert "The tier 1 of the table 'T'" in str(shared) and "step 2 ('polars_cast')" in str(shared)


def test_a_failed_join_names_the_source_table_first_then_its_own_step(tmp_path):
    # the source table fails on its own: the join's explanation names the table, never the join
    world = World(tmp_path / "w1", t1=[CAST_SCORE], c1=[KEEP_ALL])
    raw, locate, memo = _blueprint_style(world)
    lf = _shared_tier1(raw, locate, memo, "T")
    parts = join_parts("tiny", raw, "C", raw["joins"]["C"], {"T": lf}, schemas_of(raw))
    with pytest.raises(pl.exceptions.PolarsError) as raw_error:
        parts.assembler.assemble(parts.steps).collect()
    shared = quiet(explain_join_failure, raw_error.value, "tiny", raw, "C", parts, {"T": lf}, schemas_of(raw), locate, memo)
    assert "The tier 1 of the table 'T'" in str(shared) and "join" not in str(shared).split(":")[0]
    # the join's own step fails: the join and its step are named, as HOME names them
    world = World(tmp_path / "w2", c1=[KEEP_ALL, CAST_SCORE])
    raw, locate, memo = _blueprint_style(world)
    lf = _shared_tier1(raw, locate, memo, "T")
    parts = join_parts("tiny", raw, "C", raw["joins"]["C"], {"T": lf}, schemas_of(raw))
    with pytest.raises(pl.exceptions.PolarsError) as raw_error:
        parts.assembler.assemble(parts.steps).collect()
    shared = quiet(explain_join_failure, raw_error.value, "tiny", raw, "C", parts, {"T": lf}, schemas_of(raw), locate, memo)
    home = _home_error(lambda: world.orch.materialize_tier1("tiny", "C", tier1_path_for(world.anchors, "tiny", "C")))
    assert str(shared) == str(home) and "The tier 1 of the join 'C'" in str(shared) and "step 2 ('polars_cast')" in str(shared)


def test_a_failed_tier2_is_explained_by_the_shared_code_as_home_explains_it(tmp_path):
    world = World(tmp_path / "w", c2=[KEEP_ALL, DROP_NOPE])
    raw, locate, memo = _blueprint_style(world)
    t1 = quiet(world.orch.materialize_tier1, "tiny", "C", tier1_path_for(world.anchors, "tiny", "C"))
    engine, steps = tier2_parts(raw, "C")
    with pytest.raises(pl.exceptions.PolarsError) as raw_error:
        engine.wrangler().run(t1, copy.deepcopy(steps)).collect()
    shared = explain_tier2_failure(raw_error.value, "tiny", "C", engine, steps, t1)
    home = _home_error(lambda: world.orch.materialize_tier2("tiny", "C", tier1_path_for(world.anchors, "tiny", "C")))
    assert str(shared) == str(home) and "The tier 2 of the table 'C'" in str(shared) and "step 2 ('polars_drop')" in str(shared)


def test_a_join_with_an_ingredient_that_is_not_a_table_of_the_recipe_is_refused_by_the_shared_check(tmp_path):
    world = World(tmp_path / "w")
    raw, _, _ = _blueprint_style(world)
    spec = copy.deepcopy(raw["joins"]["C"])
    spec["ingredients"] = [{"dataset_id": "T"}, {"dataset_id": "nope"}]
    with pytest.raises(Exception, match="names 'nope', which is not a data schema of this recipe"):
        join_parts("tiny", raw, "C", spec, {"T": pl.LazyFrame({"a": [1]})}, schemas_of(raw))
