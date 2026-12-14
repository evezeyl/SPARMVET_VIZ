"""The audit recipe of an export made in Audit mode runs on its own (D-0622, D-0535): `audit_places.audit_recipe_of`, written by the export as `audit_recipe/<id>_audit.yaml` (D-0977: a copy of the session's flat recipe plus the steps).

Proved on the demo `1_test_data_ST22_dummy` and its real data, with audit steps at tier 1 and tier 2 of ResFinder and at tier 3 of `amr_heatmap` together:
- the recipe, written to a folder of its own and run by a FRESH orchestrator with no session and no audit machinery, gives EVERY table at tier 1 and tier 2 and EVERY plot table the
  same rows and columns as the audit copy HOME shows (a table no step changes is the original's), and the audited tables really differ from the originals;
- it passes the recipe check (profile `audit`, the session's) and the data check with no problem;
- its `id` equals its file name and differs from the original's (`<original id>_audit`, D-0977); its `info` says in plain words that it is the audit recipe of the original, with the date;
- each audit step is visible in the recipe at its place (the end of the tier it was written at) as a PLAIN step with its audit id (`audit_<8 hex>_<k>`) and its reason as its own comment (D-1280); the original's own steps come first;
- the round trip: the audit recipe written as YAML and read again holds the same audit steps at the same places, with the same ids and reasons; the recipes folder refuses the file, at its `info.audit_of` and at each audit id (AU05, D-1290: an audit recipe lives in a session only);
- the recipe it was made from is not changed; with no step it is the original (with the id and the info only).

Mutation index (each seen failing): MUTATION R5 `bake_place_steps` leaves its audit ids on the steps (test_audit_places_export.py: the reproducibility recipe is read as an original and is refused); MUTATION R6 the audit recipe has no audit id on its steps (the round trip finds no audit step); MUTATION R1 `audit_recipe_of` bakes no step (the audited tables are the originals); MUTATION R2 the step carries no comment (the reason is missing);
MUTATION R3 the id stays the original's (the id differs from the file name and from `<id>_audit`); MUTATION R4 `bake_place_steps` takes a deep copy of the loaded recipe instead of the one writer
(`flat_recipe_of`: the loader's `plots` mirror is kept) -> test_the_audit_recipe_is_the_sessions_flat_copy_plus_the_steps. That the export reads the session's copy and never the
template is checked by `test_recipe_file_authority.py::test_only_the_opener_reads_the_template_on_disk` (a mutation that makes the export read the template fails it).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_recipe_runs_alone.py -q
"""
import copy

import polars as pl
import pytest
from app.tests.listed_data import copy_listing
import yaml
from pathlib import Path

from app.modules.audit_places import audit_recipe_of
from utils import recipe_tiers
from utils.table_keys import clear_data_analysis_recipe_cache, tier2_steps
from app.shared.gate import validate_data_analysis_recipe
from app.modules.home_data_check import validate_data_analysis_recipe_data
from app.modules.orchestrator import DataOrchestrator
from app.tests.test_audit_view import RECIPE_ID, ROOT, World

RAW = ROOT / "testing" / "data"


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    yield World(tmp_path_factory.mktemp("audit_recipe_alone"))
    clear_data_analysis_recipe_cache()


def three_tiers(world):
    return [world.node(place="T1:ResFinder", value=world.ids[0], reason="resequenced"), world.node(place="T2:ResFinder", value=world.ids[1], reason="low quality"),
            world.node(place="T3:amr_heatmap", value=world.ids[2], reason="contaminated")]


def tables_and_plots(orch, recipe_id, raw, anchors):
    """Every table at tier 1 and tier 2 and every plot table, as the engine builds them from the recipe alone: {(name, tier): frame}."""
    found = {}
    for table in sorted(_collections(raw)):
        found[(table, "T1")] = orch.materialize_tier1(recipe_id, table, anchors / f"{table}.parquet").collect()
        found[(table, "T2")] = orch.materialize_tier2(recipe_id, table, anchors / f"{table}.parquet").collect() if tier2_steps(raw, table) else found[(table, "T1")]
    for plot in sorted(_plots(raw)):
        found[(plot, "T3")] = orch.materialize_tier3(recipe_id, plot, anchors).collect()
    return found


def _collections(raw):
    from utils.recipe_graph import build_graph
    return build_graph(raw).collections()


def _plots(raw):
    from utils.recipe_graph import build_graph
    return build_graph(raw).plots()


def home_audited(world, nodes):
    """What HOME shows in Audit mode for every table and plot: the audit copy's table when a step changes it, else the original's."""
    originals = tables_and_plots(world.orch, RECIPE_ID, world.loaded.raw, world.anchors)
    audit = world.audit()
    shown = {}
    for (name, tier), frame in originals.items():
        if tier == "T3":
            lazy = audit.plot_lazy(RECIPE_ID, name, nodes, world.plans)
        else:
            lazy = audit.table_lazy(RECIPE_ID, name, tier, nodes, world.plans)
            if lazy is None and tier == "T2" and not tier2_steps(world.loaded.raw, name):
                lazy = audit.table_lazy(RECIPE_ID, name, "T1", nodes, world.plans)
        shown[(name, tier)] = frame if lazy is None else lazy.collect()
    return originals, shown


def _list_the_demo_data(folder: Path, recipe_id: str) -> None:
    """W5 (D-0967): the audit recipe names no data file; to run it alone its files are listed next to it (here the demo's example data)."""
    copy_listing(Path(__file__).resolve().parents[2] / "testing" / "recipes" / f"{RECIPE_ID}.data.yaml", folder / f"{recipe_id}.data.yaml", recipe_id)


def test_the_audit_recipe_run_alone_gives_every_audited_table_and_plot_table(world, tmp_path):
    nodes = three_tiers(world)
    originals, shown = home_audited(world, nodes)
    folder = tmp_path / "audit_recipe"
    folder.mkdir()
    recipe = audit_recipe_of(world.loaded.raw, nodes, RECIPE_ID, "2026-11-24", world.plans)
    (folder / f"{recipe['id']}.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
    _list_the_demo_data(folder, recipe["id"])
    clear_data_analysis_recipe_cache()
    alone = tables_and_plots(DataOrchestrator(folder), recipe["id"], recipe, tmp_path / "alone")
    assert alone.keys() == shown.keys() and len(alone) > 40, len(alone)
    for key, frame in shown.items():
        assert alone[key].columns == frame.columns and alone[key].equals(frame), key
    changed = [key for key in shown if not shown[key].equals(originals[key])]
    assert {("ResFinder", "T1"), ("ResFinder", "T2"), ("amr_heatmap", "T3")} <= set(changed) and len(changed) < len(shown), "the steps change what they reach and no more"
    clear_data_analysis_recipe_cache()


def test_the_audit_recipe_passes_the_recipe_check_and_the_data_check_and_its_id_is_its_file_name(world, tmp_path):
    recipe = audit_recipe_of(world.loaded.raw, three_tiers(world), RECIPE_ID, "2026-11-24", world.plans)
    path = tmp_path / f"{recipe['id']}.yaml"
    path.write_text(yaml.safe_dump(recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
    assert recipe["id"] == f"{RECIPE_ID}_audit" and recipe["id"] == path.stem and recipe["id"] != RECIPE_ID
    assert validate_data_analysis_recipe(path, "audit", name_check=None) == [], "inside a session (profile audit) the audit recipe passes"
    assert {p.location for p in validate_data_analysis_recipe(path, name_check=None)} >= {"info.audit_of"}, "in the recipes folder (profile run) it is refused (AU05, D-1290)"
    _list_the_demo_data(tmp_path, recipe["id"])
    assert validate_data_analysis_recipe_data(path) == []
    clear_data_analysis_recipe_cache()


def test_the_info_says_it_is_the_audit_recipe_of_the_original_with_the_date(world):
    recipe = audit_recipe_of(world.loaded.raw, three_tiers(world), RECIPE_ID, "2026-11-24", world.plans)
    text = recipe["info"]["description"]
    assert f"audit recipe of '{RECIPE_ID}'" in text and "2026-11-24" in text and "reason" in text
    assert recipe["info"]["ui_label"] == f"{world.loaded.raw['info']['ui_label']} (audited)"
    assert recipe["info"]["description"].endswith(world.loaded.raw["info"]["description"]), "the original's description is kept after it"


def test_each_audit_step_is_visible_at_its_place_with_its_reason_and_the_original_steps_come_first(world):
    nodes = three_tiers(world)
    before = copy.deepcopy(world.loaded.raw)
    recipe = audit_recipe_of(world.loaded.raw, nodes, RECIPE_ID, "2026-11-24", world.plans)
    assert world.loaded.raw == before, "the recipe it was made from is not changed"
    table = recipe["data_schemas"]["ResFinder"]
    original = before["data_schemas"]["ResFinder"]
    t1_last, t2_last = table["tier1"]["steps"][-1], table["tier2"]["steps"][-1]
    assert table["tier1"]["steps"][:-1] == original["tier1"]["steps"] and table["tier2"]["steps"][:-1] == original["tier2"]["steps"]
    plot = next(e for g in recipe["analysis_groups"].values() for p, e in g["plots"].items() if p == "amr_heatmap")
    t3_last = plot["tier3"]["steps"][-1]
    for step, node, words, holder in ((t1_last, nodes[0], "resequenced", table), (t2_last, nodes[1], "low quality", table), (t3_last, nodes[2], "contaminated", plot)):
        # D-1280: the step is a plain step with its audit id; its comment is the reason; the node id (of audit_steps.yaml) is named in the comment of its table or plot
        assert recipe_tiers.is_audit_step(step) and step["comment"] == node["reason"] and words in step["comment"], step
        assert node["id"] in holder["comment"] and step["id"] in holder["comment"], "the table or plot names the audit step and its step of audit_steps.yaml"
        assert step["action"] == "modif_filter"
    assert plot["tier3"]["steps"][0]["action"] == "polars_fill_null", "the recipe's own tier-3 step of the plot comes first"


def test_with_no_audit_step_the_audit_recipe_is_the_original_with_only_the_id_and_the_info_changed(world):
    recipe = audit_recipe_of(world.loaded.raw, [], RECIPE_ID, "2026-11-24", world.plans)
    rest = {k: v for k, v in recipe.items() if k not in ("id", "info")}
    assert rest == {k: v for k, v in world.loaded.raw.items() if k not in ("id", "info", "plots")}


def test_the_audit_recipe_is_the_sessions_flat_copy_plus_the_steps(world, tmp_path):
    """D-0977: the audit recipe is a COPY of the session's flat recipe with the audit steps added, written by the one writer of a flat recipe: nothing is resolved again. Built from the
    recipe the view runs (the run file of the session's copy), the audit recipe holds every key and every step of the flat file in its order, and the only additions are the audit steps
    (each the last step of its tier, with its audit id and its reason as its comment) and the id and info."""
    from app.modules.flat_recipe import recipe_text
    from app.modules.recipe_copy import import_template, run_on, fresh_record
    from utils.table_keys import load_data_analysis_recipe
    copy_ = import_template(world.loaded.path)
    run = run_on(tmp_path / "copies", copy_, fresh_record(copy_, "2026-12-03T10:00:00"))
    flat = yaml.safe_load(run.path.read_text(encoding="utf-8"))
    assert "!include" not in run.path.read_text(encoding="utf-8")
    nodes = three_tiers(world)
    recipe = audit_recipe_of(load_data_analysis_recipe(run.path).raw, nodes, RECIPE_ID, "2026-12-03", world.plans)
    assert recipe["id"] == f"{RECIPE_ID}_audit"
    assert list(recipe) == list(flat), "the keys of the flat copy, in its order"                     # MUTATION R4 fails here
    def without_audit_steps(obj):
        if isinstance(obj, dict):
            return {k: without_audit_steps(v) for k, v in obj.items() if not (k == "comment" and str(v).startswith("Written by the export"))}
        if isinstance(obj, list):
            return [without_audit_steps(s) for s in obj if not recipe_tiers.is_audit_step(s)]
        return obj
    rest = without_audit_steps({k: v for k, v in recipe.items() if k not in ("id", "info")})
    assert rest == {k: v for k, v in flat.items() if k not in ("id", "info")}
    assert yaml.safe_load(recipe_text(recipe)) == recipe, "the one writer writes it back unchanged"
    clear_data_analysis_recipe_cache()


def test_the_audit_recipe_written_and_read_again_holds_the_same_audit_steps_at_the_same_places_and_is_refused_in_the_recipes_folder(world, tmp_path):
    """D-1280 round trip: ids of the form `audit_<8 hex>_<k>`, each used once, the reason as the step's own comment; the checker accepts them in the profile `audit` (a session) and refuses them in the recipes folder and in BLUEPRINT (AU05, D-1290)."""
    import re
    from app.shared.gate import validate_data_analysis_recipe
    from utils.audit_copy import all_audit_steps
    from utils.table_keys import load_data_analysis_recipe
    nodes = three_tiers(world)
    recipe = audit_recipe_of(world.loaded.raw, nodes, RECIPE_ID, "2026-12-12", world.plans)
    path = tmp_path / f"{recipe['id']}.yaml"
    path.write_text(yaml.safe_dump(recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
    back = load_data_analysis_recipe(path).raw
    written = [(f.place, f.step_id, f.step["comment"]) for f in all_audit_steps(recipe)]
    read = [(f.place, f.step_id, f.step["comment"]) for f in all_audit_steps(back)]
    assert read == written and [p for p, _, _ in written] == ["T1:ResFinder", "T2:ResFinder", "T3:amr_heatmap"]
    assert [reason for _, _, reason in written] == ["resequenced", "low quality", "contaminated"]
    ids = [i for _, i, _ in written]
    assert len(set(ids)) == 3 and all(re.fullmatch(r"audit_[0-9a-f]{8}_[1-3]", i) for i in ids), ids
    assert [recipe_tiers.is_audit_step(step) for step in recipe_tiers.step_list(recipe["data_schemas"]["ResFinder"], "tier1")][-1] is True
    assert validate_data_analysis_recipe(path, "audit", name_check=None) == []
    refused = validate_data_analysis_recipe(path, name_check=None)
    assert any("AU05" in str(p) and ids[0] in str(p) for p in refused) and any(p.location == "info.audit_of" for p in refused), refused
    no_info = copy.deepcopy(recipe)
    del no_info["info"]["audit_of"]
    other = tmp_path / "other"
    other.mkdir()
    (other / f"{recipe['id']}.yaml").write_text(yaml.safe_dump(no_info, sort_keys=False, allow_unicode=True), encoding="utf-8")
    refused = validate_data_analysis_recipe(other / f"{recipe['id']}.yaml", name_check=None)
    assert any("AU05" in str(p) and ids[0] in str(p) for p in refused), "an audit id on a step is refused without the key, too"
    assert not any(p.location == "info.audit_of" for p in refused)
    clear_data_analysis_recipe_cache()


def test_an_audit_recipe_with_no_audit_step_holds_no_audit_id_and_a_step_with_no_audit_id_is_the_recipes_own(world):
    """Edge: no steps; and the mark is the id: a plain step the author wrote at the end of a tier stays the author's after the round trip."""
    empty = audit_recipe_of(world.loaded.raw, [], RECIPE_ID, "2026-12-12", world.plans)
    assert recipe_tiers.audit_step_places(empty) == []
    with_step = audit_recipe_of(world.loaded.raw, three_tiers(world), RECIPE_ID, "2026-12-12", world.plans)
    own = recipe_tiers.author_steps(with_step["data_schemas"]["ResFinder"], "tier1")
    assert own == world.loaded.raw["data_schemas"]["ResFinder"]["tier1"]["steps"], "the recipe's own steps are what they were, apart from the audit steps"


def test_the_audit_recipe_with_notes_and_dates_in_its_comments_runs_alone_without_audit_steps_yaml(world, tmp_path):
    """D-1291: the recipe works on its own. The folder holds the recipe and its example-data file and NO `audit_steps.yaml`; the comments carry reason, note and date (text for people, never
    read back), and the tables and plots equal the ones HOME shows."""
    nodes = [{**n, "place_note": "a note; with a semicolon", "verified_at": "2026-12-13T10:20:30+01:00"} for n in three_tiers(world)]
    _, shown = home_audited(world, nodes)
    folder = tmp_path / "audit_recipe"
    folder.mkdir()
    recipe = audit_recipe_of(world.loaded.raw, nodes, RECIPE_ID, "2026-12-13", world.plans)
    steps = [step for step in recipe_tiers_all(recipe) if recipe_tiers.is_audit_step(step)]
    assert len(steps) == 3 and all(s["comment"].endswith("; 2026-12-13") and "; Note at this place: a note; with a semicolon; " in s["comment"] for s in steps), steps
    (folder / f"{recipe['id']}.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
    _list_the_demo_data(folder, recipe["id"])
    assert not list(folder.rglob("audit_steps.yaml"))
    clear_data_analysis_recipe_cache()
    alone = tables_and_plots(DataOrchestrator(folder), recipe["id"], recipe, tmp_path / "alone")
    for key, frame in shown.items():
        assert alone[key].equals(frame), key
    clear_data_analysis_recipe_cache()


def recipe_tiers_all(recipe):
    """Every step of every tier of every table and plot of a recipe."""
    for body in recipe["data_schemas"].values():
        for tier in ("tier1", "tier2"):
            yield from (body.get(tier) or {}).get("steps", [])
    for group in recipe["analysis_groups"].values():
        for plot in group["plots"].values():
            yield from (plot.get("tier3") or {}).get("steps", [])
