"""The plan of an audit copy, the plan of a candidate step, the reuse of the plan of the audit as it is, and the plan for the gate of a key drop (`app/modules/plan_composer.py`).

Promises of the old `test_plan_composer.py` that no test held after the recipe format changed, written again for the `from:` form (the world of `from_s5_world.py`: tables T and M, the
join J, the named T2 j2, the named T3 j3, plots on each):
- the plan of an audit copy follows its audit steps and the plan of the original does not move; a filter changes no column;
- a candidate plan is the plan of the recipe with ONE more step; the audit copy given is not changed; a drop that a later filter needs fails in the candidate and the walk says the build
  fails; a drop the gate refuses makes no candidate;
- a candidate that reuses the composition of the audit as it is gives the book of a full recomposition, and reads only the sources the place needs;
- the plan for the gate: a bug of the composer is logged, told and raised, never "cannot tell"; the cases of the recipe or the caller give None and no notice.

Mutation index (each seen failing, see the handoff): MUTATION PC6 the candidate recomposes the recipe without the new step; PC7 `plan_book_for_the_gate` gives None for a bug of the
composer. (A candidate that reuses the composition and takes the place the step changed is stopped by the number of steps of that place, a second guard of the code; the guard of the
definition itself is proved in `test_plan_composer_places.py`, MUTATION PC4a.)

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_plan_composer_audit.py -q
"""
from __future__ import annotations

import copy
from unittest import mock

import pytest

from app.modules import plan_composer
from app.modules.plan_composer import BUG_NOTICE, PlanComposerBug, compose, compose_candidate_plan_book, compose_plan_book, plan_book_for_the_gate
from app.shared.build import ingredient_parts
from app.tests.from_s5_world import FromWorld
from utils import key_drop
from utils.audit_copy import AuditCopyError, add_step, start_audit
from utils.errors import RecipeLoadError
from utils.lineage_records import BUILD_FAILS, Start
from utils.lineage_walk import walk
from utils.plan_book import Plan, PlanFailure
from utils.recipe_graph import RecipeGraphError, build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe, loaded_from_resolved


def with_unread_columns(world: FromWorld) -> None:
    """Two columns that no later step and no plot reads, so that a drop of them is allowed at every place (D-0782 b, D-0927: a drop of a column a later step or a plot reads is
    refused): `extra` in T (it flows through J, j2 and j3) and `note` in M. The world is the one of `from_s5_world.py`, written again with these two columns."""
    lines = world.data_file.read_text().splitlines()
    world.data_file.write_text("\n".join(f"{line}\t{'extra' if i == 0 else 'e' + str(i)}" for i, line in enumerate(lines)) + "\n")
    m_file = world.data_dir / "M.tsv"
    lines = m_file.read_text().splitlines()
    m_file.write_text("\n".join(f"{line}\t{'note' if i == 0 else 'n' + str(i)}" for i, line in enumerate(lines)) + "\n")
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    text = text.replace("      score: {original_name: score, type: Int64, ui_label: Score}\n",
                        "      score: {original_name: score, type: Int64, ui_label: Score}\n      extra: {original_name: extra, type: String, ui_label: Extra}\n", 1)
    text = text.replace("      site: {original_name: site, type: String, ui_label: Site}\n",
                        "      site: {original_name: site, type: String, ui_label: Site}\n      note: {original_name: note, type: String, ui_label: Note}\n", 1)
    assert "extra:" in text and "note:" in text
    recipe.write_text(text)
    clear_data_analysis_recipe_cache()


@pytest.fixture()
def world(tmp_path):
    clear_data_analysis_recipe_cache()
    w = FromWorld(tmp_path / "world")
    with_unread_columns(w)
    yield w
    clear_data_analysis_recipe_cache()


@pytest.fixture()
def original(world):
    return load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml")


def drop(column):
    return {"action": "polars_drop", "columns": [column]}


def end_of(book, graph, nid):
    return book.get(nid, len(graph.node(nid).steps))


def keys_of(graph):
    return [(nid, k) for nid in graph.nodes() for k in range(len(graph.node(nid).steps) + 1)]


def same_book(a, b, graph) -> bool:
    return all(a.has(*key) == b.has(*key) and a.get(*key) == b.get(*key) for key in keys_of(graph))


# ---- an audit copy ---------------------------------------------------------------------------------------------------------------------------------------------------

def test_the_plan_of_an_audit_copy_follows_its_audit_steps_and_the_originals_does_not_move(world, original):
    base = compose(world.orch, "tiny", original)
    audit = start_audit(original.raw, "1a2b3c4d")
    add_step(audit, "T1:T", drop("extra"), "not needed", plans=base.book)
    graph = build_graph(audit.recipe)
    audited = compose_plan_book(world.orch, "tiny", loaded_from_resolved(original, audit.recipe, base.book), graph)
    n = len(graph.node("T1:T").steps)
    assert n == len(base.graph.node("T1:T").steps) + 1
    assert base.book.get("T1:T", n - 1).has("extra") and not audited.get("T1:T", n).has("extra") and audited.get("T1:T", n - 1) == base.book.get("T1:T", n - 1)
    assert not end_of(audited, graph, "T1:J").has("extra"), "the join that reads T has no `extra` any more"
    assert not end_of(audited, graph, "P:p_steps").has("extra") and end_of(audited, graph, "T1:M") == end_of(base.book, base.graph, "T1:M"), "below it moves, beside it does not"
    assert end_of(base.book, base.graph, "T1:J").has("extra"), "the original's plan did not move"
    again = compose(world.orch, "tiny", original)
    assert same_book(again.book, base.book, base.graph)


def test_a_filter_audit_step_changes_no_column_and_its_plan_is_the_one_before(world, original):
    base = compose(world.orch, "tiny", original)
    audit = start_audit(original.raw, "1a2b3c4d")
    add_step(audit, "T1:T", {"action": "modif_filter", "column": "sample_id", "op": "eq", "value": "s1", "na": "remove"}, "one sample", plans=base.book)
    graph = build_graph(audit.recipe)
    book = compose_plan_book(world.orch, "tiny", loaded_from_resolved(original, audit.recipe, base.book), graph)
    n = len(graph.node("T1:T").steps)
    assert n >= 2 and book.get("T1:T", n).columns == book.get("T1:T", n - 1).columns


def test_a_drop_of_a_join_key_is_refused_with_the_plan_and_the_copy_is_not_changed(world, original):
    base = compose(world.orch, "tiny", original)
    audit = start_audit(original.raw, "1a2b3c4d")
    with pytest.raises(AuditCopyError, match="read as a join key"):
        add_step(audit, "T1:T", drop("sample_id"), "because", plans=base.book)
    assert audit.created == 0 and audit.recipe == original.raw, "a refused call changes nothing"


# ---- a candidate -----------------------------------------------------------------------------------------------------------------------------------------------------

def test_a_candidate_plan_is_the_plan_of_the_recipe_with_one_more_step_and_changes_nothing_given(world, original):
    base = compose(world.orch, "tiny", original)
    audit = start_audit(original.raw, "1a2b3c4d")
    before = copy.deepcopy((audit.recipe, audit.created))
    cand = compose_candidate_plan_book(world.orch, "tiny", original, audit, "T1:M", drop("note"), base.book)
    assert (audit.recipe, audit.created) == before, "the audit copy given is not changed"
    n = len(base.graph.node("T1:M").steps)
    assert cand.get("T1:M", n + 1).names == tuple(x for x in base.book.get("T1:M", n).names if x != "note")
    assert end_of(cand, base.graph, "T1:T") == end_of(base.book, base.graph, "T1:T"), "a table beside is the same"


def test_a_drop_of_a_column_a_later_filter_needs_is_refused_and_its_candidate_plan_shows_that_the_build_would_fail(world, original, monkeypatch):
    """j3 filters on `score`; dropping `score` at T breaks that filter. The gate refuses the drop (D-0782 b, D-0927), so no candidate is made. A candidate made past that rule shows that the
    refusal is right: the engine's plan fails at the filter, and the walk says so (`BUILD_FAILS`) beside its own reading."""
    base = compose(world.orch, "tiny", original)
    audit = start_audit(original.raw, "1a2b3c4d")
    with pytest.raises(AuditCopyError, match="names 'score'"):
        compose_candidate_plan_book(world.orch, "tiny", original, audit, "T1:T", drop("score"), base.book)
    monkeypatch.setattr(key_drop.DropGate, "later_use_problem", lambda self, place, columns: None)
    cand = compose_candidate_plan_book(world.orch, "tiny", original, audit, "T1:T", drop("score"), base.book)
    assert isinstance(cand.get("T2:j2", 1), PlanFailure) and "score" in cand.get("T2:j2", 1).sentence and isinstance(cand.get("T1:J", 1), Plan)
    levels = ("source", "T1", "T2", "T3")
    line = next(x for x in walk(base.graph, base.book, Start("T1:T", "score"), levels=levels, kind="drop", candidates={"T1:T": cand}).lines if x.place == "T1:T")
    broken = [c for c in line.consequences if c.code == BUILD_FAILS]
    assert line.consequences_checked and broken and broken[0].place == "T2:j2" and "score" in broken[0].get("sentence")
    unchecked = next(x for x in walk(base.graph, base.book, Start("T1:T", "score"), levels=levels, kind="drop").lines if x.place == "T1:T")
    assert not unchecked.consequences_checked, "without candidate plans the walk says it did not check"


def test_a_candidate_for_a_drop_the_gate_refuses_is_not_made(world, original):
    base = compose(world.orch, "tiny", original)
    with pytest.raises(AuditCopyError, match="read as a join key"):
        compose_candidate_plan_book(world.orch, "tiny", original, start_audit(original.raw, "1a2b3c4d"), "T1:T", drop("sample_id"), base.book)


# ---- a candidate that reuses the composition of the audit as it is ----------------------------------------------------------------------------------------------------

def candidate_graph(audit, place, step, plans):
    trial = audit.__class__(copy.deepcopy(audit.original), copy.deepcopy(audit.recipe), audit.audit_id, audit.created)
    add_step(trial, place, copy.deepcopy(step), "candidate", plans=plans)
    return build_graph(trial.recipe)


@pytest.mark.parametrize("place, column", [("T1:T", "extra"), ("T1:M", "note"), ("T1:J", "extra"), ("T2:j2", "note"), ("T3:j3", "extra")])
def test_a_candidate_that_reuses_the_composition_gives_the_book_of_a_full_recomposition(world, original, place, column):
    base = compose(world.orch, "tiny", original)
    audit = start_audit(original.raw, "1a2b3c4d")
    fresh = compose_candidate_plan_book(world.orch, "tiny", original, audit, place, drop(column), base.book)
    cheap = compose_candidate_plan_book(world.orch, "tiny", original, audit, place, drop(column), base.book, base=base)
    graph = candidate_graph(audit, place, drop(column), base.book)
    assert same_book(cheap, fresh, graph)
    assert not end_of(cheap, graph, place).has(column), "the place the step is written at has the plan WITH the step, not the plan taken from the base"


def test_the_reuse_reads_only_the_sources_the_place_needs(world, original):
    base = compose(world.orch, "tiny", original)
    audit = start_audit(original.raw, "1a2b3c4d")

    def reads(place, column, **kwargs):
        with mock.patch.object(plan_composer, "ingredient_parts", side_effect=ingredient_parts) as read:
            compose_candidate_plan_book(world.orch, "tiny", original, audit, place, drop(column), base.book, **kwargs)
        return sorted(call.args[0] for call in read.call_args_list)
    assert reads("T2:j2", "note", base=base) == [], "a named T2: no source is read again"
    assert reads("T1:M", "note", base=base) == ["M"], "a tier 1 of a source: that source only"
    assert reads("T1:M", "note") == ["M", "T"], "without the base everything is read again"


# ---- the plan for the gate -------------------------------------------------------------------------------------------------------------------------------------------

def test_a_composer_bug_is_logged_notified_and_raised_never_none(caplog):
    told = []

    def failing():
        raise PlanComposerBug("no plan for T1:X after 2 step(s)")
    with caplog.at_level("ERROR"), pytest.raises(PlanComposerBug):
        plan_book_for_the_gate(failing, told.append)
    assert told == [BUG_NOTICE] and "error of the app, not of your recipe" in told[0]
    assert any("no plan for T1:X" in (r.exc_text or "") for r in caplog.records), "the cause is in the log"


def test_the_cases_that_stay_none_are_those_of_the_recipe_or_the_caller():
    told = []
    for error in (RuntimeError("No data analysis recipe is open"), RecipeLoadError("cannot be read"), RecipeGraphError([]), OSError("file")):
        def compose_it(error=error):
            raise error
        assert plan_book_for_the_gate(compose_it, told.append) is None
    assert told == [], "no notice for the cases the rule already explains with 'The app cannot YET follow'"
    assert plan_book_for_the_gate(lambda: "book", told.append) == "book"


def test_an_error_that_is_none_of_those_is_not_hidden():
    """A fault the gate does not know (here a ValueError) goes up: it is not turned into `None` ("cannot tell")."""
    def odd():
        raise ValueError("not a case of the recipe or the caller")
    with pytest.raises(ValueError, match="not a case"):
        plan_book_for_the_gate(odd, lambda text: None)
