"""PROOF that what an add of an audit step reuses changes nothing: after every change of a series, everything the user reads (every audited table and figure table by value and order, the
counts on the cards, the note "incomplete removal", what the log line records, the export's counts, the columns the app knows at every place) is compared between

- "anew": a new orchestrator, empty folders and `computing_everything_anew()`, so nothing is reused from before, and
- "kept": one orchestrator and one audit folder that live through the whole series, as in HOME.

Run on the demo, figshare and cgmlst_hamming (a join; no Gallery example has one), on copies of the recipes and the data so that they can be changed. The series: conditions and a column
drop at one and two places, an Undo in the middle, a metadata update, a data file changed with the same name, size and time, a changed recipe text, a removed audit folder, a step that
cannot be applied, every step removed.

The demo recipe has ten tables and takes about twenty minutes: it runs only with SPARMVET_FULL_REUSE_PROOF=1 (before a merge that changes what an add of a step reuses).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_reuse_proof.py -q
     SPARMVET_FULL_REUSE_PROOF=1 PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_reuse_proof.py -q
"""
import os
import re
import shutil
from contextlib import nullcontext
from pathlib import Path

import pytest
import yaml

from app.modules import audit_run, incomplete_removal
from app.modules.audit_places import effective_place
from app.modules.audit_run import AuditRunError
from app.modules.audit_view import AUDIT_ERRORS, PlaceAudit
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import make_audit_step
from app.modules.steps_effect import TRIAL_FOLDER, StepsEffect, figures_and_every
from app.shared.plan_composer import compose_plan_book
from app.shared.reuse import computing_everything_anew
from utils import recipe_tiers
from utils.entity_words import entity_words
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
# the edit of the recipe text of each recipe: (file, old, new)
RECIPE_EDITS = {
    "1_test_data_ST22_dummy": ("1_test_data_ST22_dummy/wrangling/MLST_Metadata_wrangling_tier2.yaml", "value: [2023, 2025]", "value: [2024, 2025]"),
    "figshare_integration": ("figshare_integration/wrangling/results_per_antibiotic_tier2.yaml", "value: clsi", "value: eucast"),
    "cgmlst_hamming": ("cgmlst_hamming.yaml", "Pairs with a missing name are left out", "Pairs with no name are left out"),
}


class Copy:
    """A copy of one recipe and its data files that a test may change."""

    def __init__(self, root: Path, recipe_id: str):
        self.root, self.recipe_id = root, recipe_id
        self.recipes, data = root / "recipes", root / "data"
        self.recipes.mkdir(parents=True)
        data.mkdir()
        shutil.copy(RECIPES / f"{recipe_id}.yaml", self.recipes)
        if (RECIPES / recipe_id).is_dir():
            shutil.copytree(RECIPES / recipe_id, self.recipes / recipe_id)
        listed = yaml.safe_load((RECIPES / f"{recipe_id}.data.yaml").read_text())
        self.files = {}
        for table, entry in listed["tables"].items():
            source = (RECIPES / entry["path"]).resolve()
            shutil.copy(source, data / source.name)
            entry["path"] = f"../data/{source.name}"
            self.files[table] = data / source.name
        (self.recipes / f"{recipe_id}.data.yaml").write_text(yaml.safe_dump(listed))

    def orchestrator(self) -> DataOrchestrator:
        return DataOrchestrator(self.recipes, allowed_data_folders=(self.root,))

    def change_value(self, table: str) -> None:
        """One digit of one value of the data file of `table`: the same name, size and times."""
        path = self.files[table]
        stat = path.stat()
        lines = path.read_bytes().split(b"\n")
        for number in range(len(lines) // 2, len(lines)):      # a line of the middle: the first lines are the ones the conditions remove
            fields = lines[number].split(b"\t")
            where = [i for i in range(1, len(fields)) if re.fullmatch(rb"\d+\.?\d*", fields[i].rstrip(b"\r"))]
            if not where:
                continue
            field = bytearray(fields[where[-1]])
            last = max(i for i, c in enumerate(field) if chr(c).isdigit())
            field[last] = ord("1" if field[last] != ord("1") else "2")
            fields[where[-1]] = bytes(field)
            lines[number] = b"\t".join(fields)
            break
        else:      # no number in the file: a letter of the second column of a line of the middle (a name, not one of a fixed list of values)
            number = len(lines) // 2
            fields = lines[number].split(b"\t")
            field = bytearray(fields[1])
            last = max(i for i, c in enumerate(field) if chr(c).isalpha())
            field[last] = ord("q" if field[last] != ord("q") else "z")
            fields[1] = bytes(field)
            lines[number] = b"\t".join(fields)
        changed = b"\n".join(lines)
        assert changed != path.read_bytes() and len(changed) == stat.st_size
        path.write_bytes(changed)
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))

    def edit_recipe(self) -> None:
        name, old, new = RECIPE_EDITS[self.recipe_id]
        path = self.recipes / name
        text = path.read_text()
        assert old in text, f"the recipe edit of {self.recipe_id} no longer fits"
        path.write_text(text.replace(old, new, 1))


class Side:
    """One way of computing: its own folders; `anew` throws everything away before each look and reuses nothing."""

    def __init__(self, copy: Copy, name: str, anew: bool):
        self.copy, self.anew, self.folder = copy, anew, copy.root / name
        self.orch = None

    def ready(self):
        if self.anew:
            shutil.rmtree(self.folder, ignore_errors=True)
            clear_data_analysis_recipe_cache()
            self.orch = None
        if self.orch is None:
            self.orch = self.copy.orchestrator()
            self.audit = PlaceAudit(self.orch, self.folder / "tables", self.folder / "audit_tables")

    def scope(self):
        return computing_everything_anew() if self.anew else nullcontext()

    def plans(self):
        from app.shared import plan_composer
        recipe_id = self.copy.recipe_id
        loaded = load_data_analysis_recipe(self.orch.recipe_file(recipe_id))
        kept = getattr(plan_composer, "kept_plan_book", None)
        return kept(self.orch, recipe_id, loaded) if kept else compose_plan_book(self.orch, recipe_id, loaded)

    def counts(self, applied, tried, plans, screen: bool):
        """`screen`: as the cards of HOME ask (the audited tables of the screen are offered); else as the export asks."""
        offered = {}
        if screen and "built_dir" in figures_and_every.__code__.co_varnames:
            offered = {"built_dir": self.audit.audit_dir}
        told, every, why = figures_and_every(self.orch, self.folder / "tables", self.folder / TRIAL_FOLDER, self.copy.recipe_id, applied, tried, plans, **offered)
        return told, every, _without_folders(why)


def _without_folders(text):
    return re.sub(r"/\S*", "<path>", text or "")


def _frame(lazy):
    frame = lazy.collect()
    return [(n, str(t)) for n, t in frame.schema.items()], frame.rows()


def look(side: Side, nodes: list) -> dict:
    """Everything a user reads with the steps `nodes`."""
    side.ready()
    with side.scope():
        orch, recipe_id = side.orch, side.copy.recipe_id
        raw = load_data_analysis_recipe(orch.recipe_file(recipe_id)).raw
        plans = side.plans()
        seen = {"plans": dict(plans._entries)}
        try:
            run = side.audit.run_of(recipe_id, nodes, plans)
        except AUDIT_ERRORS as error:
            seen["error"] = _without_folders(str(error))
            return seen
        if run is None:
            return seen
        graph = run.context.graph

        def table(node):
            if node.startswith("P:"):
                lazy = run.plot_table(node[2:])
                return lazy if lazy is not None else run.original_plot_lazy(node[2:])
            lazy = run.place_lazy(node)
            return lazy if lazy is not None else run.original_place_lazy(node)

        places = [n for n in graph.nodes() if graph.node(n).kind in recipe_tiers.PLACE_KINDS]
        seen["tables"] = {n: _frame(table(n)) for n in places + [f"P:{p}" for p in run.plots]}
        seen["affected"] = run.affected_plots

        seen["cards"] = side.counts([], nodes, plans, screen=True)
        # anew reuses nothing, so there the export's question is the cards' question and is asked once
        seen["export"] = seen["cards"] if side.anew else side.counts([], nodes, plans, screen=False)

        ids = _id_columns(raw)
        graph = build_graph(raw)      # HOME reads the note with the graph of the recipe, not with the graph of the copy that holds the audit steps
        written = {}
        for n in nodes:
            written.setdefault(str(n["id"]), []).append(effective_place(graph, n))

        def place_table(place):
            lazy = side.audit.place_lazy(recipe_id, place, nodes, plans)
            return lazy if lazy is not None else run.original_place_lazy(place)

        def figure_table(plot_id):
            lazy = side.audit.plot_lazy(recipe_id, plot_id, nodes, plans)
            return lazy if lazy is not None else run.original_plot_lazy(plot_id)

        conditions = incomplete_removal.check_conditions(graph, plans, nodes, lambda gid: written.get(gid, []), figure_table, place_table, ids)
        first = effective_place(graph, nodes[0])
        alike = incomplete_removal.lookalikes_remaining(run.original_place_lazy(first), place_table(first), ids)
        seen["note"] = incomplete_removal.note_of(conditions, alike, str, str, False, entity=entity_words(raw).short())

        # what the log line of the last step records: the step tried on top of the others
        effect = StepsEffect(orch, side.audit, side.folder / TRIAL_FOLDER)
        try:
            result = effect.try_step(recipe_id, nodes[:-1], [nodes[-1]], plans)
            seen["log"] = (result.effects, result.reaches, result.figures, result.every_figure, result.no_value,
                           effect.removed_ids(effective_place(graph, nodes[-1]), ids), _without_folders(result.error))
        finally:
            effect.discard()
        return seen


def _id_columns(raw):
    from app.modules.audit_log_use import entity_id_columns
    return entity_id_columns(raw)


def step(place, column, value=None, *, drop=False, node_id=None):
    params = {"columns": [column], "column": column} if drop else {"column": column, "op": "ne", "value": value, "na": "keep"}
    return make_audit_step("drop_column" if drop else "filter_row", params, reason="a reason", place=place, node_id=node_id)


def choose(side: Side):
    """(two places, the column of the conditions, three of its values, (place, column) of a column that can be dropped) of this recipe."""
    side.ready()
    orch, recipe_id = side.orch, side.copy.recipe_id
    raw = load_data_analysis_recipe(orch.recipe_file(recipe_id)).raw
    graph, ids = build_graph(raw), _id_columns(raw)
    tables = {}
    for node in graph.nodes():
        kind, _, name = node.partition(":")
        if kind == "T1" and name != "metadata_schema":      # the metadata is no place for an audit step
            tables[node] = orch.materialize_tier1(recipe_id, name, side.folder / "tables" / f"choose_{name}.parquet").collect()
    ordered = sorted(tables, key=lambda n: -len(graph.below(n)))      # the places that reach the most figures first
    found = [(n, c) for n in ordered for c in ids if c in tables[n].columns]
    if not found:      # a recipe with no entity id column: the first text column of its tables
        found = [(n, c) for n in ordered for c, t in tables[n].schema.items() if str(t) == "String" and tables[n][c].n_unique() > 3]
    first, column = found[0]
    second = next((n for n, c in found[1:] if c == column and n != first), first)
    values = sorted(tables[first][column].drop_nulls().unique().to_list())[:3]
    plans = side.plans()
    for place in ordered:
        for drop in reversed(tables[place].columns):
            if drop in ids or drop == column or drop.endswith("_not_in_original_data"):
                continue
            effect = StepsEffect(orch, side.audit, side.folder / TRIAL_FOLDER)
            result = effect.try_step(recipe_id, [], [step(place, drop, drop=True)], plans)
            effect.discard()
            if result.error is None:
                return (first, second), column, values, (place, drop)
    raise AssertionError("no column of any place can be dropped")


def compare(kept: Side, anew: Side, nodes: list, what: str) -> dict:
    reference = look(anew, nodes)
    seen = look(kept, nodes)
    assert set(seen) == set(reference), f"{what}: {sorted(seen)} instead of {sorted(reference)}"
    for part in reference:
        if part == "tables":
            assert set(seen[part]) == set(reference[part]), what
            for node, table in reference[part].items():
                assert seen[part][node] == table, f"{what}: the table of {node} differs from a computation anew"
        else:
            assert seen[part] == reference[part], f"{what}: '{part}' differs from a computation anew"
    return reference


FULL = os.environ.get("SPARMVET_FULL_REUSE_PROOF") == "1"


@pytest.mark.parametrize("recipe_id", [
    pytest.param(r, marks=pytest.mark.skipif(r.startswith("1_") and not FULL, reason="about 20 minutes: SPARMVET_FULL_REUSE_PROOF=1")) for r in RECIPE_EDITS])
def test_what_is_reused_gives_what_a_computation_anew_gives(recipe_id, tmp_path, monkeypatch):
    taken, real = [], audit_run.take_built

    def counted(*args):
        done = real(*args)
        if done:
            taken.append(args[1])
        return done

    monkeypatch.setattr(audit_run, "take_built", counted)
    copy = Copy(tmp_path, recipe_id)
    kept, anew = Side(copy, "kept", False), Side(copy, "anew", True)
    (first, second), column, values, (drop_at, droppable) = choose(Side(copy, "choose", False))
    a = step(first, column, values[0])
    b = step(second, column, values[1])
    drop = step(drop_at, droppable, drop=True)
    both = [step(first, column, values[2], node_id="two-places")]
    if second != first:
        both.append(step(second, column, values[2], node_id="two-places"))

    one = compare(kept, anew, [a], "one step")
    assert one.get("tables") and one["cards"][1], "the proof looks at no table or no figure"
    compare(kept, anew, [a], "the same step looked at again")
    compare(kept, anew, [a, b], "a second condition")
    compare(kept, anew, [a, b, drop], "a column drop")
    nodes = [a, b, drop, *both]
    compare(kept, anew, nodes, "a condition at two places")
    nodes = [a, drop, *both]
    compare(kept, anew, nodes, "Undo of a step in the middle")

    if "metadata_schema" in copy.files:
        copy.change_value("metadata_schema")
        compare(kept, anew, nodes, "a metadata update")
    before = compare(kept, anew, nodes, "before a changed data file")
    copy.change_value(next(t for t in copy.files if t == first.partition(":")[2] or first.partition(":")[2] not in copy.files))
    after = compare(kept, anew, nodes, "a data file changed, same name, size and time")
    assert after["tables"] != before["tables"], "the change of the data changed no table: it proves nothing"

    copy.edit_recipe()
    compare(kept, anew, nodes, "a changed recipe text")

    shutil.rmtree(kept.audit.audit_dir)
    compare(kept, anew, nodes, "a removed audit folder")

    refused = [a, drop, step(drop_at, droppable, "x")]
    failed = compare(kept, anew, refused, "a step that cannot be applied")
    assert failed.get("error"), "the step was expected to fail"
    compare(kept, anew, nodes, "after the refused step")
    compare(kept, anew, [a], "back to one step")
    compare(kept, anew, [], "no step")
    assert taken, "no built table was reused: the proof proves nothing about it"


def test_a_built_table_is_taken_by_the_key_written_in_it_never_by_its_name(tmp_path):
    copy = Copy(tmp_path, "cgmlst_hamming")
    orch = copy.orchestrator()
    keys = orch.compute_data_analysis_recipe_keys(copy.recipe_id)
    table = next(iter(copy.files))
    name = f"{copy.recipe_id}@{table}.parquet"
    orch.materialize_tier1(copy.recipe_id, table, tmp_path / "built" / name, keys=keys).collect()
    target = tmp_path / "trial" / name
    meta, key = audit_run.TIER1_KEY_META, keys.tier1_key_of(table)
    assert not audit_run.take_built(tmp_path / "built", target, meta, "another key") and not target.exists()
    assert not audit_run.take_built(None, target, meta, key)
    assert not audit_run.take_built(tmp_path / "no such folder", target, meta, key)
    with computing_everything_anew():
        assert not audit_run.take_built(tmp_path / "built", target, meta, key)
    assert audit_run.take_built(tmp_path / "built", target, meta, key) and target.read_bytes() == (tmp_path / "built" / name).read_bytes()
    assert not audit_run.take_built(tmp_path / "built", target, meta, key), "a file already there is left as it is"
