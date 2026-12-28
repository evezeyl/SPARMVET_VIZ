"""After an audit step is removed with the bin, the later steps are measured again, and the card, `audit_steps.yaml`, the report and the audit log agree on their rows and names (D-0817, D-0560, D-2064).

The real engine of a trial on the recipe of `home_harness.ViewWorld` (T: s1, s2 in group A, s3, s4 in group B; J joins T and M). Invented ids only.

Mutations seen failing: R1 the bin measures nothing; R2 every step is measured, also those before the removed one; R3 a failed measurement sets the step aside; R4 the card, the facts or the
coverage sentence use the rows of the day the step was added when the measurement failed; R5 no log record; R6 the record holds no ids; R7 a set-aside step is measured again. Also (steps "this plot only"): the reach asked at the shared place; the effect or the names read at the node's own place; a failed measurement not kept waiting, or retried in the same page; the engine's reason replaced by a general one.

# @deps
# consumes: app/handlers/audit_stack.py, app/handlers/metadata_update_handlers.py, app/modules/metadata_update.py, app/modules/audit_steps_table.py, app/tests/home_harness.py
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_removal_remeasure.py -q
"""
import json
from unittest import mock

import pytest
from shiny import reactive
from shiny._namespaces import Root

from app.handlers import audit_stack
from app.modules import audit_log as L
from app.modules import metadata_update as mu
from app.modules.app_root import app_folder
from app.modules.audit_add import coverage_sentences
from app.modules.audit_places import place_step_records, steps_by_place_yaml
from app.modules.audit_steps_table import removed_names_lines, rows_removed_words, step_facts
from app.modules.audit_session_save import SaveRefused
from app.modules.audit_trial import PlaceTrial
from app.tests.home_harness import Home, ViewWorld
from app.tests.live_session import live_session
from app.tests.test_audit_bin_check import AUDIT, Clicks, press
from app.tests.test_audit_steps_table import SAMPLE
from utils.id_completion import METADATA_ID
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

SESSION = "s_20261214T090000_abcdef"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class CountedWorld(ViewWorld):
    """The second tier of J computes a column from the rows (how many rows its group has) instead of filtering."""

    def write_view_recipe(self, extra_source: str = ""):
        super().write_view_recipe(extra_source)
        path = self.data_analysis_recipes_dir / "tiny.yaml"
        old = json.dumps({"action": "modif_filter", "column": "score", "op": "ge", "value": 2, "na": "remove"})
        new = json.dumps({"action": "polars_with_columns", "named_exprs": {"n": "pl.col('score').count().over('group')"}})
        text = path.read_text()
        assert f"steps: [{old}]" in text
        path.write_text(text.replace(f"steps: [{old}]", f"steps: [{new}]"))
        clear_data_analysis_recipe_cache()


def _node(step_id, column, value, place="T1:T", dtype="Int64", op="ne", rows=None, **extra):
    node = {"id": step_id, "node_type": "filter_row", "params": {"column": column, "op": op, "value": value, "dtype": dtype, "na": "remove"}, "reason": "r", "place": place,
            "created_at": "2026-12-14T09:00:00", **extra}
    if rows:
        node["rows_before"], node["rows_after"] = rows
    return node


A = _node("aaaa", "group", "A", dtype="String", rows=(4, 2))       # removes s1, s2
B = _node("bbbb", "score", 1, rows=(2, 2))                         # removes s1: nobody while A stands
C = _node("cccc", "sample_id", "s3", place="T1:M", dtype="String", rows=(5, 4))      # another branch


class Rig:
    def __init__(self, world, monkeypatch, steps, names, subtab="subtab_p_table"):
        manager = mock.MagicMock()      # a session that nothing else wrote to
        manager.folder_away.return_value = None
        manager.deleted.return_value = manager.changed_elsewhere.return_value = False
        manager.not_loaded.return_value = (0, 0)
        manager.read_register.return_value = None
        self.home = home = Home(world, monkeypatch, view="T3", mode="audit", flags=AUDIT, subtab=subtab, home_state={"audit_pipeline": steps, "audit_saves_count": 0},
                                session_manager=manager)
        with reactive.isolate():
            home.effects["_sync_shape_key"]()
            home.home_state.set({**home.home_state.get(), "session_id": live_session(world.root / "user", SESSION)})
        self.log = L.AuditLog(L.log_path(app_folder(world.root / "user", "audit_logs"), SESSION))
        self.log.open_if_new(SESSION, "tiny", "", "", "")
        for node in steps:
            ids = names[node["id"]]
            self.log.append(L.EVENT_ADDED, L.step_added_record(node, what_words="x", place_words="T", initials="AB",
                                                               removed_ids={"column": "sample_id", "ids": ids, "distinct": len(ids), "why": ""}))
        self.before = self.log.read()
        self.clicks, self.saved = Clicks(), []
        monkeypatch.setattr(audit_stack, "save_audit_session", lambda state, manager, notif_log=None: self.saved.append(state) or None)
        self.session, self.flushed = mock.MagicMock(), 0
        self.session.ns = Root
        audit_stack.define_server(self.clicks, home._output, self.session, active_cfg=lambda: home.cfg, active_collection_id=lambda: "T", home_mode=home.mode,
                                  home_state=home.home_state, session_manager=manager, notification_log=reactive.Value([]), bootloader=home.bootloader,
                                  open_recipe=home.open_recipe)

    def bin(self, node, *, measure=True):
        press(self.home, self.clicks, node)
        if measure:
            self.after_the_page_is_drawn()

    def after_the_page_is_drawn(self):
        """What the app does after a flush: the effect that asks for the measurement, then the callbacks it asked for. Returns how many ran."""
        with reactive.isolate():
            self.home.effects["_queue_measurement"]()
        calls = self.session.on_flushed.call_args_list[self.flushed:]
        self.flushed += len(calls)
        for call in calls:
            call.args[0]()
        return len(calls)

    def steps(self):
        with reactive.isolate():
            return {n["id"]: n for n in self.home.home_state.get()["audit_pipeline"]}

    def card(self):
        with reactive.isolate():
            return str(self.home.outputs["audit_nodes_tier3"]())

    def facts(self):
        """What `audit_steps.yaml` and the report are written from."""
        with reactive.isolate():
            graph = self.home.open_recipe["graph"]()
            records = place_step_records(graph, list(self.steps().values()), self.home.open_recipe["raw"]())
        return records, step_facts(records, self.log.read(), SAMPLE)


def test_the_step_that_named_nobody_names_the_entity_after_the_earlier_step_is_removed(tmp_path, monkeypatch):
    rig = Rig(ViewWorld(tmp_path), monkeypatch, [A, B], {"aaaa": ["s1", "s2"], "bbbb": []})
    rig.bin(A)
    assert list(rig.steps()) == ["bbbb"]
    again = rig.steps()["bbbb"][mu.REMEASURED]
    assert (again["rows_before"], again["rows_after"], again["samples_removed_ids"]) == (4, 3, ["s1"])
    assert rig.saved[-1]["audit_pipeline"][0][mu.REMEASURED] == again, "the session is saved with the new measurement"
    card = rig.card()
    assert "1 entity with no row left at this place" in card and "s1</details>" in card.replace("\n", "").replace("  ", "")
    assert "Measured again after a step was removed: it removes 1 of 4 rows here (before the removal it removes no row)." in card
    records, [fact] = rig.facts()
    assert fact["removed_ids"] == ["s1"] and fact["samples_removed"] == 1 and fact["rows_removed"] == 1
    assert removed_names_lines([fact], SAMPLE) == ["Step 1: s1"]
    [entry] = steps_by_place_yaml([{**records[0], "removed_ids": fact["removed_ids"]}])
    assert entry["removed_ids"] == ["s1"] and "samples_removed_ids" not in entry["remeasured"], "the list is written once"
    log = rig.log.read()
    assert log[:len(rig.before)] == rig.before, "older lines are kept"
    assert [r["event"] for r in log[len(rig.before):]] == [L.EVENT_REMOVED, L.EVENT_REAPPLIED]
    last = log[-1]
    assert last["after_removal"] == [{"step_id": "aaaa", "place": "T1:T"}]
    assert [(x["id"], x["rows_before"], x["rows_after"], x["removed_ids"]) for x in last["step_results"]] == [("bbbb", 4, 3, ["s1"])]
    view = L.render_view(log)
    assert "STEPS MEASURED AGAIN  after the removal of aaaa" in view and "1 lost all their rows here: s1" in view
    assert any("1 audit step(s) added after it measured again" in text for _, text in rig.home.notes), rig.home.notes


def test_a_column_computed_from_the_rows_no_longer_names_an_entity_that_is_back(tmp_path, monkeypatch):
    first = _node("aaaa", "score", 2, rows=(4, 3))
    later = _node("bbbb", "n", 2, place="T2:j_t2", op="ge", rows=(3, 2))      # with `first`, s1 is alone in its group
    rig = Rig(CountedWorld(tmp_path), monkeypatch, [first, later], {"aaaa": ["s2"], "bbbb": ["s1"]}, subtab="subtab_p_join")
    rig.bin(first)
    again = rig.steps()["bbbb"][mu.REMEASURED]
    assert (again["rows_before"], again["rows_after"], again["samples_removed_ids"]) == (4, 4, []), again
    assert "No entity lost all its rows at this place." in rig.card()
    assert removed_names_lines(rig.facts()[1], SAMPLE) == ["Step 1: none"]


def test_a_step_on_another_branch_is_not_measured_and_keeps_its_numbers_and_names(tmp_path, monkeypatch):
    tried = _count_tries(monkeypatch)
    rig = Rig(ViewWorld(tmp_path), monkeypatch, [A, C], {"aaaa": ["s1", "s2"], "cccc": ["s3"]})
    rig.bin(A)
    assert tried == [] and rig.steps()["cccc"] == C, "the removal cannot reach it"
    records, [fact] = rig.facts()
    assert fact["rows_removed"] == 1 and fact["removed_ids"] == ["s3"], fact
    assert rig.log.read()[-1]["event"] == L.EVENT_REMOVED


def test_only_the_later_steps_the_removal_reaches_are_measured_and_nothing_runs_when_none_follows(tmp_path, monkeypatch):
    tried = _count_tries(monkeypatch)
    rig = Rig(ViewWorld(tmp_path), monkeypatch, [C, A, B], {"aaaa": ["s1", "s2"], "bbbb": [], "cccc": ["s3"]})
    rig.bin(A)
    assert tried == ["bbbb"] and mu.REMEASURED not in rig.steps()["cccc"]
    rig.card()
    rig.card()
    assert tried == ["bbbb"], "a redraw measures nothing"
    rig.bin(B)
    assert tried == ["bbbb"] and rig.log.read()[-1]["event"] == L.EVENT_REMOVED


def _count_tries(monkeypatch):
    tried = []
    real = PlaceTrial.try_step
    monkeypatch.setattr(PlaceTrial, "try_step", lambda self, recipe, applied, nodes, plans=None: tried.append(nodes[0]["id"]) or real(self, recipe, applied, nodes, plans))
    return tried


def test_before_the_measurement_the_removed_step_is_gone_and_no_old_number_is_shown(tmp_path, monkeypatch):
    tried = _count_tries(monkeypatch)
    rig = Rig(ViewWorld(tmp_path), monkeypatch, [A, B], {"aaaa": ["s1", "s2"], "bbbb": []})
    rig.bin(A, measure=False)
    assert list(rig.steps()) == ["bbbb"] and tried == [], "the step is gone at once, nothing is measured yet"
    saved = rig.saved[-1]["audit_pipeline"]
    assert [n["id"] for n in saved] == ["bbbb"] and saved[0][mu.REMEASURED][mu.NOT_KNOWN], "a session closed now says not known"
    card = rig.card()
    assert "NOT KNOWN yet" in card and "removes no row" not in card and "No entity lost" not in card
    records, [fact] = rig.facts()      # what an export made now would say
    assert fact["rows_removed"] is None and fact["removed_ids"] is None and fact["samples_removed"] is None, fact
    [entry] = steps_by_place_yaml(records)
    assert mu.PENDING not in entry and "rows_before" not in entry["remeasured"], entry
    assert rig.log.read()[-1]["event"] == L.EVENT_REMOVED


def test_one_removal_is_measured_once(tmp_path, monkeypatch):
    tried = _count_tries(monkeypatch)
    rig = Rig(ViewWorld(tmp_path), monkeypatch, [A, B], {"aaaa": ["s1", "s2"], "bbbb": []})
    rig.bin(A)
    assert rig.after_the_page_is_drawn() == 0 and tried == ["bbbb"]
    assert [r["event"] for r in rig.log.read()].count(L.EVENT_REAPPLIED) == 1
    assert not mu.pending_keys(rig.steps().values())


def test_a_session_opened_again_with_waiting_steps_is_measured(tmp_path, monkeypatch):
    rig = Rig(ViewWorld(tmp_path), monkeypatch, [A, B], {"aaaa": ["s1", "s2"], "bbbb": []})
    rig.bin(A, measure=False)
    saved = rig.saved[-1]["audit_pipeline"]                  # the page is closed here: the queued measurement never runs
    rig.flushed = len(rig.session.on_flushed.call_args_list)
    with reactive.isolate():
        rig.home.home_state.set({**rig.home.home_state.get(), "audit_pipeline": [dict(n) for n in saved]})      # as a Restore puts them
    assert rig.after_the_page_is_drawn() == 1
    again = rig.steps()["bbbb"]
    assert (again[mu.REMEASURED]["rows_before"], again[mu.REMEASURED]["rows_after"], again[mu.REMEASURED]["samples_removed_ids"]) == (4, 3, ["s1"])
    assert mu.PENDING not in again and rig.log.read()[-1]["after_removal"] == [{"step_id": "aaaa", "place": "T1:T"}]


def test_a_measurement_that_cannot_be_saved_leaves_not_known_and_does_not_repeat(tmp_path, monkeypatch):
    tried = _count_tries(monkeypatch)
    rig = Rig(ViewWorld(tmp_path), monkeypatch, [A, B], {"aaaa": ["s1", "s2"], "bbbb": []})
    rig.bin(A, measure=False)
    monkeypatch.setattr(audit_stack, "save_audit_session", lambda state, manager, notif_log=None: SaveRefused("changed elsewhere"))
    assert rig.after_the_page_is_drawn() == 1
    assert rig.steps()["bbbb"][mu.REMEASURED][mu.NOT_KNOWN]
    assert rig.after_the_page_is_drawn() == 0 and tried == ["bbbb"]


def test_two_removals_at_once_still_measure_the_step_that_follows(tmp_path, monkeypatch):
    aside = _node("eeee", "group", "B", dtype="String", set_aside={"reason": "no column", "metadata_version": "m", "at": "x"})
    rig = Rig(ViewWorld(tmp_path), monkeypatch, [aside, A, B], {"eeee": [], "aaaa": ["s1", "s2"], "bbbb": []})
    for node in (aside, A):
        rig.clicks.counts[f"t3_delete_{audit_stack._delete_suffix(node)}"] = 1
    with reactive.isolate():
        rig.home.effects["_handle_delete"]()
    rig.after_the_page_is_drawn()
    assert list(rig.steps()) == ["bbbb"] and rig.steps()["bbbb"][mu.REMEASURED]["samples_removed_ids"] == ["s1"]


@pytest.mark.parametrize("fault", ["the step", "the whole run"])
def test_when_the_measurement_fails_the_numbers_and_names_are_not_known_and_the_step_stays(tmp_path, monkeypatch, fault):
    def broken(*args, **kwargs):
        raise RuntimeError("disk gone")

    rig = Rig(ViewWorld(tmp_path), monkeypatch, [A, B], {"aaaa": ["s1", "s2"], "bbbb": []})
    if fault == "the step":
        monkeypatch.setattr(PlaceTrial, "try_step", broken)
    else:
        monkeypatch.setattr("app.handlers.metadata_update_handlers.PlaceAudit", broken)
    rig.bin(A)
    node = rig.steps()["bbbb"]
    assert node[mu.REMEASURED][mu.NOT_KNOWN] and not node.get(mu.SET_ASIDE), node
    card = rig.card()
    assert "NOT KNOWN" in card and "No entity names can be given" in card and "No entity lost" not in card
    records, [fact] = rig.facts()
    assert fact["rows_removed"] is None and fact["samples_removed"] is None and fact["removed_ids"] is None, fact
    assert rows_removed_words(fact) == "not known"
    assert "no names can be given" in removed_names_lines([fact], SAMPLE)[0]
    [sentence] = coverage_sentences(records)
    assert "rows before" not in sentence, sentence
    assert "rows and ids not known" in L.render_view(rig.log.read())
    assert any("could not be measured" in text for _, text in rig.home.notes)


def test_a_set_aside_step_is_left_as_it_is_and_takes_no_part():
    aside = _node("aaaa", "group", "A", dtype="String", set_aside={"reason": "no column", "metadata_version": "m2", "at": "x"}, metadata_sha256="h")
    later = _node("bbbb", "score", 1, metadata_sha256="h")
    seen = []
    result = mu.reapply([aside, later], lambda applied, node: seen.append([n["id"] for n in applied]) or (4, 3, None), version="m2", metadata_sha256="other", now="now", measure={("aaaa", "T1:T"), ("bbbb", "T1:T")})
    assert result.nodes[0] is aside and seen == [[]] and [o.node_id for o in result.outcomes] == ["bbbb"]
    assert result.nodes[1]["metadata_sha256"] == "h", "a removal does not say the step was measured on another metadata"


# ---------------------------------------------------------------------------------------------------------------------
# Steps "this plot only" (`for_plot`): the engine reports their effect at the place the audit made for the plot
# ---------------------------------------------------------------------------------------------------------------------


class TwoReadersWorld(ViewWorld):
    """`p_steps_t3` (a named place of tier 3) is read by two plots, so that a step for one of them gets a place of its own."""

    def write_view_recipe(self, extra_source: str = ""):
        super().write_view_recipe(extra_source)
        path = self.data_analysis_recipes_dir / "tiny.yaml"
        path.write_text(path.read_text() + "      p_steps_too:\n        ui_label: Also with steps\n        from: p_steps_t3\n        mapping: {x: group}\n"
                                            "        layers: [{name: plotnine_geom_bar, params: {}}]\n")
        clear_data_analysis_recipe_cache()


def _for_plot(step_id, plot, column, value, place, **extra):
    return _node(step_id, column, value, place=place, for_plot=plot, **extra)


def _drop(step_id, plot, column, place):
    return {"id": step_id, "node_type": "drop_column", "params": {"column": column}, "reason": "r", "place": place, "for_plot": plot, "created_at": "2026-12-14T09:00:00"}


def test_the_second_step_of_one_plot_is_measured_when_its_first_is_removed_and_the_other_plots_step_is_not(tmp_path, monkeypatch):
    first = _for_plot("aaaa", "p_join", "score", 2, "T2:j_t2", rows=(3, 2))          # removes s2
    second = _for_plot("bbbb", "p_join", "group", "A", "T2:j_t2", dtype="String", rows=(2, 2))
    other = _for_plot("cccc", "p_jitter", "score", 3, "T2:j_t2", rows=(3, 2))
    tried = _count_tries(monkeypatch)
    rig = Rig(ViewWorld(tmp_path), monkeypatch, [first, other, second], {"aaaa": ["s2"], "bbbb": [], "cccc": ["s3"]})
    rig.bin(first)
    assert tried == ["bbbb"], "the step of the same plot, not the other plot's"
    again = rig.steps()["bbbb"][mu.REMEASURED]
    assert (again["rows_before"], again["rows_after"], again["samples_removed_ids"]) == (3, 2, ["s2"]), again
    assert rig.steps()["cccc"] == other


@pytest.mark.parametrize("world_class, later, before_after, names", [
    (ViewWorld, _for_plot("bbbb", "p_join", "score", 3, "T2:j_t2"), (3, 2), ["s3"]),
    (ViewWorld, _for_plot("bbbb", "p_table", "score", 1, "T1:T"), (4, 3), ["s1"]),
    (TwoReadersWorld, _for_plot("bbbb", "p_steps", "score", 3, "T3:p_steps_t3"), (2, 1), ["s3"]),
    (ViewWorld, _drop("bbbb", "p_join", "site", "T2:j_t2"), (3, 3), None),
], ids=["tier 2", "tier 1", "tier 3", "column drop"])
def test_a_step_for_one_plot_is_measured_after_a_removal_at_the_place_made_for_the_plot(tmp_path, monkeypatch, world_class, later, before_after, names):
    shared = _node("aaaa", "group", "A", dtype="String", rows=(4, 2))
    rig = Rig(world_class(tmp_path), monkeypatch, [shared, later], {"aaaa": ["s1", "s2"], "bbbb": []})
    rig.bin(shared)
    again = rig.steps()["bbbb"][mu.REMEASURED]
    assert mu.NOT_KNOWN not in again, again
    assert (again["rows_before"], again["rows_after"], again.get("samples_removed_ids")) == (*before_after, names), again


def _new_metadata(rig):
    """What a metadata update in Data Import leaves in HOME's state, then the effect that applies the steps again."""
    with reactive.isolate():
        rig.home.home_state.set({**rig.home.home_state.get(), "data_files": {METADATA_ID: {"sha256": "new"}}})
        rig.home.effects["_apply_steps_again_on_new_metadata"]()


@pytest.mark.parametrize("world_class, step, before_after", [
    (ViewWorld, _for_plot("bbbb", "p_join", "score", 3, "T2:j_t2"), (3, 2)),
    (ViewWorld, _for_plot("bbbb", "p_table", "score", 1, "T1:T"), (4, 3)),
    (TwoReadersWorld, _for_plot("bbbb", "p_steps", "score", 3, "T3:p_steps_t3"), (2, 1)),
    (ViewWorld, _drop("bbbb", "p_join", "site", "T2:j_t2"), (3, 3)),
], ids=["tier 2", "tier 1", "tier 3", "column drop"])
def test_a_metadata_update_keeps_a_step_for_one_plot_applied_and_measures_it(tmp_path, monkeypatch, world_class, step, before_after):
    rig = Rig(world_class(tmp_path), monkeypatch, [{**step, "metadata_sha256": "old"}], {"bbbb": []})
    _new_metadata(rig)
    node = rig.steps()["bbbb"]
    assert mu.SET_ASIDE not in node, node[mu.SET_ASIDE]
    assert (node[mu.REMEASURED]["rows_before"], node[mu.REMEASURED]["rows_after"]) == before_after and node["metadata_sha256"] == "new", node


def test_a_step_for_one_plot_that_cannot_run_after_a_metadata_update_is_set_aside_with_the_true_reason(tmp_path, monkeypatch):
    step = _for_plot("bbbb", "p_join", "no_such_column", 3, "T2:j_t2", metadata_sha256="old")
    rig = Rig(ViewWorld(tmp_path), monkeypatch, [step], {"bbbb": []})
    _new_metadata(rig)
    reason = rig.steps()["bbbb"][mu.SET_ASIDE]["reason"]
    assert "no_such_column" in reason and "could not measure" not in reason, reason


def test_a_failed_measurement_is_tried_again_when_the_session_is_opened_again_and_not_before(tmp_path, monkeypatch):
    real = PlaceTrial.try_step
    tries = []

    def broken(*args, **kwargs):
        tries.append(1)
        raise RuntimeError("disk gone")

    monkeypatch.setattr(PlaceTrial, "try_step", broken)
    rig = Rig(ViewWorld(tmp_path), monkeypatch, [A, B], {"aaaa": ["s1", "s2"], "bbbb": []})
    rig.bin(A)
    assert rig.after_the_page_is_drawn() == 0 and len(tries) == 1, "not tried over and over in the same page"
    assert "It is measured again when the session is opened again" in rig.card()
    saved = json.loads(json.dumps(rig.saved[-1]["audit_pipeline"]))      # what a Restore reads back
    monkeypatch.setattr(PlaceTrial, "try_step", real)
    with reactive.isolate():
        rig.home.home_state.set({**rig.home.home_state.get(), "audit_pipeline": saved})
    assert rig.after_the_page_is_drawn() == 1
    again = rig.steps()["bbbb"]
    assert (again[mu.REMEASURED]["rows_before"], again[mu.REMEASURED]["rows_after"]) == (4, 3) and mu.PENDING not in again, again
