"""Every caller of the rule on removing a column a join needs gives the rule the plan of the engine (task CLINE-LOST-PROMISES, part B; `libs/utils/src/utils/key_drop.py`, LBFB step 0b).

The rule (`key_drop.DropGate`) follows a column through the steps of the recipe. Where a step is one the recipe alone cannot read (here: a fill of missing values), the names the recipe
declares are not enough and the rule REFUSES the drop ("The app cannot YET follow ...", D-0460); with the plan of the engine (`plan_composer.compose_plan_book`) it can follow the column and
answers by the join (a key is refused, a column no join reads is allowed). So a small invented recipe with such a step gives ANOTHER answer with the plan than without it, and a caller that
forgets the plan changes the answer: each test below is one caller and fails when that caller does not hand the plan on.

The invented recipe `keyed`: table A (sample_id, country, val, note) with a fill of missing values at its tier 1, table B (sample_id, lab), the join J of them on sample_id, plots on A and J.
The drop of `note` at `T1:A` is allowed with the plan (no join reads `note`) and refused without it; the drop of `sample_id` is refused with both, with another sentence.

Callers (the code that hands the plan on) and the test of each:
1. adding a step: `audit_places.audit_copy_for` -> `audit_copy.add_step` (also `PlaceAudit.run_of`, the way the export, the views and the trial reach it);
2. the check of a copy: `table_keys.loaded_from_resolved` keeps the plan for `ResolvedRecipe.integrity_problems` (the engine refuses an unsound copy through it);
3. the audit run: `audit_run.run_audit` composes the plan of the original for the check of the copy;
4. the restore of a session: `session_handlers` -> `session_manager.split_key_drops`;
5. the column box of HOME: `trial_handlers._try_drop` (the trial of a column drop).
Not a test here: the export's own check (`export_handlers`, inside the download function) and `metadata_update_handlers` (they take the plan the same way; named in the handoff).

Mutation index (each seen failing, see the handoff): PL1 `audit_copy_for` calls `add_step` without the plan; PL1b `PlaceAudit.run_of` calls `audit_copy_for` without the plan; PL2 `loaded_from_resolved`
keeps no plan; PL3 `run_audit` hands `integrity_errors` no plan; PL4 the restore hands `split_key_drops` no plan; PL5 `_try_drop` builds `DropGate(raw, None)`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_plan_reaches_every_caller.py -q
"""
import asyncio
import json
from pathlib import Path

import pytest

from app.modules.audit_places import audit_copy_for
from app.modules.audit_run import AuditRunError, run_audit
from app.modules.audit_view import PlaceAudit
from app.modules.orchestrator import DataOrchestrator
from app.modules.plan_composer import compose_plan_book
from app.modules.session_manager import make_audit_step
from app.tests.test_audit_join_key_drops import Screen, _nodes_of, _trial_of_drop, bucket, steps_of
from utils.audit_copy import AuditCopyError, start_audit
from utils.errors import DataAnalysisRecipeError
from utils.plan_book import Plan
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe, loaded_from_resolved

RECIPE_ID = "keyed"
COLUMNS = ["sample_id", "country", "val", "note"]
FILL = {"action": "polars_fill_null", "columns": ["val"], "value": 0.0}
JOIN = {"action": "polars_join", "right_ingredient": "B", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}


def recipe_text() -> str:
    return f"""id: {RECIPE_ID}
info: {{ui_label: Keyed}}
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  A:
    ui_label: Table A
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: A_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}}
      country: {{original_name: country, type: String, ui_label: Country}}
      val: {{original_name: val, type: Float64, ui_label: Val}}
      note: {{original_name: note, type: String, ui_label: Note}}
    tier1: {{steps: [{json.dumps(FILL)}]}}
  B:
    ui_label: Table B
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: B_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}}
      lab: {{original_name: lab, type: String, ui_label: Lab}}
    tier1: {{steps: []}}
joins:
  J:
    ui_label: Join J
    from: [A, B]
    tier1: {{steps: [{json.dumps(JOIN)}]}}
analysis_groups:
  g:
    ui_label: G
    plots:
      p_a:
        ui_label: On A
        from: A
        mapping: {{x: country}}
        layers: [{{name: plotnine_geom_bar, params: {{}}}}]
      p_j:
        ui_label: On J
        from: J
        mapping: {{x: lab}}
        layers: [{{name: plotnine_geom_bar, params: {{}}}}]
"""


class Keyed:
    """The invented recipe with its two data files in a folder of its own, its orchestrator and the plan book of the engine."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        data, recipes = self.root / "data", self.root / "recipes"
        data.mkdir(parents=True)
        recipes.mkdir()
        (data / "A.tsv").write_text("sample_id\tcountry\tval\tnote\ns1\tNO\t1.5\tn1\ns2\tSE\t2.5\tn2\ns3\tNO\t3.5\tn3\n")
        (data / "B.tsv").write_text("sample_id\tlab\ns1\tx\ns2\ty\ns3\ty\n")
        (recipes / f"{RECIPE_ID}.data.yaml").write_text(f"recipe_id: {RECIPE_ID}\ntables:\n  A: {{path: ../data/A.tsv}}\n  B: {{path: ../data/B.tsv}}\n")
        (recipes / f"{RECIPE_ID}.yaml").write_text(recipe_text())
        clear_data_analysis_recipe_cache()
        self.anchors, self.audit_dir = self.root / "anchors", self.root / "audit_anchors"
        self.orch = DataOrchestrator(recipes, example_base=self.root)
        self.loaded = load_data_analysis_recipe(recipes / f"{RECIPE_ID}.yaml")
        self.raw = self.loaded.raw
        self.plans = compose_plan_book(self.orch, RECIPE_ID, self.loaded)


@pytest.fixture()
def world(tmp_path):
    clear_data_analysis_recipe_cache()
    yield Keyed(tmp_path)
    clear_data_analysis_recipe_cache()


def drop(column: str, place: str = "T1:A", node_id: str = "step_d") -> dict:
    return make_audit_step("drop_column", {"column": column}, reason="not needed", node_id=node_id, place=place, started_from="subtab_p_a")


# ---------------------------------------------------------------------------------------------------------------------
# The world is what the tests below rest on: the plan changes the answer
# ---------------------------------------------------------------------------------------------------------------------

def test_the_premise_the_plan_knows_the_columns_where_the_recipe_alone_cannot_and_the_rule_answers_differently(world):
    from utils import key_drop
    assert isinstance(world.plans.get("T1:A", 1), Plan) and world.plans.get("T1:A", 1).names == ("sample_id", "country", "val", "note", "A_not_in_original_data")
    with_plan, blind = key_drop.DropGate(world.raw, world.plans), key_drop.DropGate(world.raw)
    assert with_plan.problem("T1:A", ["note"]) is None, "no join reads `note`: allowed"
    assert "cannot YET follow" in blind.problem("T1:A", ["note"]), "the recipe alone cannot read the fill of missing values: refused"
    assert "read as a join key" in with_plan.problem("T1:A", ["sample_id"]) and "cannot YET follow" in blind.problem("T1:A", ["sample_id"]), "a key: refused with both, another sentence"


# ---------------------------------------------------------------------------------------------------------------------
# 1. Adding a step
# ---------------------------------------------------------------------------------------------------------------------

def test_caller_1_the_writer_of_the_copy_hands_add_step_the_plan(world):
    copy = audit_copy_for(world.raw, [drop("note")], world.plans)
    assert [s["action"] for s in copy.recipe["data_schemas"]["A"]["tier1"]["steps"]] == ["polars_fill_null", "polars_drop"], "the drop is written"
    with pytest.raises(AuditCopyError, match="cannot YET follow"):
        audit_copy_for(world.raw, [drop("note")])
    with pytest.raises(AuditCopyError, match="read as a join key"):
        audit_copy_for(world.raw, [drop("sample_id")], world.plans)


def test_caller_1_the_audit_of_a_recipe_hands_the_writer_of_the_copy_the_plan_it_was_given(world):
    audit = PlaceAudit(world.orch, world.anchors, world.audit_dir)
    run = audit.run_of(RECIPE_ID, [drop("note")], world.plans)
    assert run is not None and run.places["T1:A"].source == "built", "with the plan the drop is written and the run builds the table without `note`"
    assert "note" not in run.place_lazy("T1:A").collect().columns
    with pytest.raises(AuditCopyError, match="cannot YET follow"):
        PlaceAudit(world.orch, world.anchors, world.root / "audit_two").run_of(RECIPE_ID, [drop("note")], None)
    assert not (world.root / "audit_two").exists(), "refused before anything was built"


def by_hand(world, column: str) -> dict:
    """A copy written by hand (no `add_step`) with a drop of `column` at the tier 1 of A: what the check of a copy and the audit run meet."""
    copy = start_audit(world.raw, "1a2b3c4d")
    copy.recipe["data_schemas"]["A"]["tier1"]["steps"].append({"id": "audit_1a2b3c4d_1", "action": "polars_drop", "columns": [column], "comment": "by hand"})
    return copy.recipe


# ---------------------------------------------------------------------------------------------------------------------
# 2. The check of a copy (the engine's own check, `ResolvedRecipe.integrity_problems`)
# ---------------------------------------------------------------------------------------------------------------------

def test_caller_2_a_copy_keeps_the_plan_it_was_made_with_for_the_check_the_engine_asks_of_every_copy(world):
    path = world.anchors / "keyed@A.parquet"
    sound = loaded_from_resolved(world.loaded, by_hand(world, "note"), world.plans)
    assert "note" not in world.orch.materialize_tier1(RECIPE_ID, "A", path, loaded=sound).collect().columns, "with the plan the copy is sound and is built"
    with pytest.raises(DataAnalysisRecipeError, match="cannot YET follow"):
        world.orch.materialize_tier1(RECIPE_ID, "A", world.anchors / "blind.parquet", loaded=loaded_from_resolved(world.loaded, by_hand(world, "note")))
    with pytest.raises(DataAnalysisRecipeError, match="read as a join key"):
        world.orch.materialize_tier1(RECIPE_ID, "A", world.anchors / "key.parquet", loaded=loaded_from_resolved(world.loaded, by_hand(world, "sample_id"), world.plans))
    assert not (world.anchors / "blind.parquet").exists() and not (world.anchors / "key.parquet").exists(), "a refused copy is not built"


# ---------------------------------------------------------------------------------------------------------------------
# 3. The audit run
# ---------------------------------------------------------------------------------------------------------------------

def test_caller_3_the_audit_run_composes_the_plan_and_hands_it_to_the_check_of_the_copy(world):
    done = run_audit(world.orch, RECIPE_ID, by_hand(world, "note"), world.anchors, world.audit_dir)
    assert done.places["T1:A"].source == "built" and "note" not in done.place_lazy("T1:A").collect().columns, "the run knows the plan: the drop of `note` is sound"
    with pytest.raises(AuditRunError, match="read as a join key"):
        run_audit(world.orch, RECIPE_ID, by_hand(world, "sample_id"), world.anchors, world.root / "audit_two")
    assert not (world.root / "audit_two").exists(), "refused before anything was built"


# ---------------------------------------------------------------------------------------------------------------------
# 4. The restore of a session
# ---------------------------------------------------------------------------------------------------------------------

def restored(world, tmp_path, monkeypatch, column: str, plans):
    screen = Screen(tmp_path / "restore", monkeypatch, raw=world.raw, plans=plans)
    screen.write(bucket(a=[drop(column, node_id="k1")]))
    asyncio.run(screen.restore())
    return screen


def test_caller_4_the_restore_hands_the_rule_the_plan_of_the_open_recipe(world, tmp_path, monkeypatch):
    screen = restored(world, tmp_path, monkeypatch, "note", world.plans)
    assert steps_of(screen.state()) == {"T1:A": [("drop_column", "note")]}, "with the plan the drop of a column no join reads is restored"
    assert screen.texts("were not restored") == []
    key = restored(world, tmp_path / "two", monkeypatch, "sample_id", world.plans)
    assert steps_of(key.state()) == {} and len(key.texts("read as a join key")) == 1, "the join key is not restored, and the user is told why"
    blind = restored(world, tmp_path / "three", monkeypatch, "note", None)
    assert steps_of(blind.state()) == {} and len(blind.texts("cannot YET follow")) == 1, "the control: with no plan the same step is refused"


# ---------------------------------------------------------------------------------------------------------------------
# 5. The column box of HOME (the trial of a column drop)
# ---------------------------------------------------------------------------------------------------------------------

def test_caller_5_the_trial_of_a_column_drop_hands_the_rule_the_plan_of_the_open_recipe(world, monkeypatch):
    kept = [c for c in COLUMNS if c != "note"]
    tried = _trial_of_drop(monkeypatch, world.raw, kept, columns=COLUMNS, shown="T1:A", plans=world.plans)
    assert _nodes_of(tried) == [("note", "T1:A")] and tried.notes[-1].startswith("The drop is tried"), "with the plan the drop of `note` is tried"
    key = _trial_of_drop(monkeypatch, world.raw, [c for c in COLUMNS if c != "sample_id"], columns=COLUMNS, shown="T1:A", plans=world.plans)
    assert _nodes_of(key) == [] and "key of a later join" in key.notes[-1] and key.notes[-1].endswith("Nothing was tried.")
    blind = _trial_of_drop(monkeypatch, world.raw, kept, columns=COLUMNS, shown="T1:A", plans=None)
    assert _nodes_of(blind) == [] and "cannot YET be followed" in blind.notes[-1], "the control: with no plan the same drop is refused"
