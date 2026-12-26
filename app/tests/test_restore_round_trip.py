"""Every kind of audit step comes back exactly: add, save, Restore in a new page, export and import (question 353).

WHY: a session is only worth keeping when it gives back what was saved. A step that comes back changed, or does not come back, changes a result silently.

What is the app's own here: HOME's `define_server`, run headless (`home_harness.Home`), and with it the handlers of the buttons Try and "Add to audit pipeline" (`trial_handlers`), the bin
(`audit_stack`), Reshuffle (`home_theater`), Restore and Import (`session_handlers`) and the export download (`export_handlers`). A click is a value in the input, followed by a call of the effect.
The clicks in the browser are in `test_restore_round_trip_browser.py`.

What is compared: the steps as saved (id, place, kind, values, the plot they are for, reason), the seed pins, every table of every place (rows, order, columns, types) and the table each plot
is drawn from, as HOME hands it to the drawing.

A kind of step added to the app makes `test_every_kind_the_app_has_is_tried` fail: the kinds are read from the app's own lists.

Mutation index (each seen failing, then restored): MUTATION RT1 `audit_session_save.save_audit_session` writes the steps without the last one; MUTATION RT2
`session_handlers._restore_session` puts the steps back without their value's `na` choice.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_restore_round_trip.py -q
"""
import asyncio
import io
import json
import subprocess
import zipfile
from types import SimpleNamespace
from unittest import mock

import polars as pl
import pytest
from shiny import reactive, render, ui
from shiny.types import SilentException

import app.handlers.audit_stack as audit_stack
import app.handlers.export_handlers as export_handlers
import app.handlers.home_theater as home_theater
import app.handlers.session_handlers as session_handlers
from app.modules import audit_try, example_data_use, step_reach
from app.modules.name_budget import name_problem
from app.modules.app_root import app_folder
from app.modules.audit_places import place_nodes
from app.modules.audit_view import PlaceAudit
from app.modules.orchestrator import DataOrchestrator
from app.modules.recipe_copy import CopyOpener
from app.modules.renamed_keys import KNOWN_AUDIT_STEP_TYPES
from app.modules.session_data import session_intake
from app.modules.session_manager import SessionImportLimits, SessionManager, data_source_of, extract_primary_keys, files_now
from app.modules.t3_audit_engine import CLOSED_CHOICES, OP_WORDS, dialog_value, staged_filter_row, value_choices
from app.shared.engines import PlotEngines
from app.shared.gate import validate_data_analysis_recipe
from app.tests.home_harness import Home
from utils import filter_values, recipe_tiers
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

FLAGS = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled", "bundle_import_enabled", "session_zip_import_enabled")
RID = "tiny"                                   # the recipe id `home_harness.Home` opens
REASON = "round trip: æ ø å"

RECIPE = """id: tiny
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
info: {ui_label: Round trip}
data_schemas:
  S:
    ui_label: S
    source: {type: local_tsv}
    null_values: ['']
    strip: false
    completion: {marker: S_not_in_original_data, meaning: no result for this entity}
    input_fields:
      sample_id: {type: String, is_entity_id: true}
      name: {type: String}
      code: {type: String}
      day: {type: Date, format: '%Y-%m-%d'}
      seen: {type: Datetime, format: '%Y-%m-%d %H:%M:%S'}
      zoned: {type: Datetime, format: '%Y-%m-%d %H:%M:%S', time_zone: Europe/Oslo}
      at: {type: Time, format: '%H:%M:%S'}
      amount: {type: Float64}
      price: {type: Decimal, precision: 20, scale: 6}
      n: {type: Int64}
      ok: {type: Boolean}
      kind: {type: Categorical}
      spare: {type: String}
    tier1:
      steps:
        - {action: polars_with_columns, named_exprs: {lag: "pl.col('seen') - pl.col('day').cast(pl.Datetime('us'))"}}
  R:
    ui_label: R
    source: {type: local_tsv}
    null_values: ['']
    strip: false
    completion: {marker: R_not_in_original_data, meaning: no result for this entity}
    input_fields:
      sample_id: {type: String, is_entity_id: true}
      name: {type: String}
    tier1: {steps: []}
metadata_schema:
  ui_label: Meta
  source: {type: local_tsv}
  null_values: ['']
  strip: false
  completion: {marker: metadata_schema_not_in_original_data, meaning: no metadata for this entity}
  input_fields:
    sample_id: {type: String, is_entity_id: true}
    site: {type: String}
  tier1: {steps: []}
additional_datasets_schemas:
  L:
    ui_label: L
    source: {type: local_tsv}
    null_values: ['']
    strip: false
    input_fields:
      name: {type: String}
      group: {type: String}
    tier1: {steps: []}
joins:
  J:
    ui_label: J
    from: [S, metadata_schema]
    tier1: {steps: [{action: polars_join, right_ingredient: metadata_schema, 'on': [sample_id], how: left, maintain_order: left_right}]}
    tier2:
      j2: {ui_label: J two, from: J, steps: [{action: polars_sort, by: [sample_id], maintain_order: true}]}
  H:
    ui_label: H
    from: [S, metadata_schema]
    tier1: {steps: [{action: polars_join, right_ingredient: metadata_schema, 'on': [sample_id], how: left, maintain_order: left_right}]}
  K:
    ui_label: K
    from: [R, L]
    tier1: {steps: [{action: polars_join, right_ingredient: L, 'on': [name], how: full, coalesce: true, maintain_order: left_right}]}
analysis_groups:
  g:
    ui_label: G
    plots:
      pj:
        ui_label: Jitter
        from: j2
        mapping: {x: site, y: n}
        layers: [{name: modif_geom_jitter, params: {width: 0.4, height: 0.4}}]
      p1:
        ui_label: P1
        from: j2
        mapping: {x: site}
        layers: [{name: plotnine_geom_bar, params: {}}]
      p2:
        ui_label: P2
        from: J
        mapping: {x: kind}
        layers: [{name: plotnine_geom_bar, params: {}}]
      ph:
        ui_label: PH
        from: H
        mapping: {x: site}
        layers: [{name: plotnine_geom_bar, params: {}}]
      pk:
        ui_label: PK
        from: K
        mapping: {x: group}
        layers: [{name: plotnine_geom_bar, params: {}}]
"""
ROWS = [
    ["sample_id", "name", "code", "day", "seen", "zoned", "at", "amount", "price", "n", "ok", "kind", "spare"],
    ["007", "Ærø", "007", "2024-01-31", "2024-01-31 23:59:59", "2024-01-31 23:59:59", "23:59:59", "1.5", "0.10", "1", "true", "a", "u"],
    ["002", "Øst", "7", "2023-12-01", "2023-12-01 00:00:00", "2023-07-01 12:00:00", "00:00:00", "NaN", "0.30", "2", "false", "b", "v"],
    ["003", "Åse", "1e3", "2024-06-15", "2024-06-15 12:30:00", "2024-06-15 12:30:00", "12:30:00", "", "1.00", "9007199254740993", "true", "a", ""],
    ["004", "", "0", "", "", "", "", "0.1", "", "", "", "", "x"],
    ["005", "ærø", "NA", "2025-01-01", "2025-01-03 08:00:00", "2025-01-03 08:00:00", "08:00:00", "-0.0", "12.345678", "5", "false", "c", "y"],
]
META = [["sample_id", "site"], ["007", "Tromsø"], ["002", "Bodø"], ["003", "Ås"], ["005", "Tromsø"]]
LOOKUP = [["name", "group"], ["Ærø", "øy"], ["Øst", "vest"], ["Nord", "ø"]]
OTHER = [["sample_id", "name"], ["007", "Ærø"], ["002", "Øst"], ["003", "Ask"]]
FILES = {"R": ("r.tsv", OTHER), "S": ("s.tsv", ROWS), "metadata_schema": ("m.tsv", META), "L": ("l.tsv", LOOKUP)}


# ---------------------------------------------------------------------------------------------------------------- the steps
def F(column, op, keep_na=None, closed="both", **given):
    return {"column": column, "op": op, "keep_na": keep_na, "closed": closed, "given": given}


def T(shown, *conditions, drop=(), chosen=(), plot=None, add=None):
    """Try at the place shown, then Add at the places offered. `add`: how many of them (None: all)."""
    return ("step", dict(shown=shown, conditions=list(conditions), drop=list(drop), chosen=list(chosen), plot=plot, add=add))


def BIN(index):
    return ("bin", index)


T1, J1, H1, J2, K1 = "T1:S", "T1:J", "T1:H", "T2:j2", "T1:K"
MADE = "the place made for one plot"
CASES = {
    # by a number
    "number_eq": [T(T1, F("n", "eq", operand=1))],
    "number_gt_keep_missing": [T(T1, F("n", "gt", keep_na=True, operand=1))],
    "number_above_2_53": [T(T1, F("n", "eq", operand=9007199254740993))],
    "number_le_remove_missing": [T(T1, F("amount", "le", keep_na=False, operand=1.0))],
    "number_between_left": [T(T1, F("amount", "between", closed="left", keep_na=True, low=0.0, high=1.5))],
    "number_between_right": [T(T1, F("amount", "between", closed="right", low=0.0, high=1.5))],
    "number_between_none": [T(T1, F("amount", "between", closed="none", low=0.0, high=1.5))],
    "number_ge_lt_ne": [T(T1, F("n", "ge", operand=1)), T(T1, F("n", "lt", operand=100)), T(T1, F("n", "ne", operand=2))],
    # by a date, a date and time (with and without a time zone), a time of day, a duration
    "date_ge": [T(T1, F("day", "ge", operand="2024-01-31"))],
    "date_in": [T(T1, F("day", "in", pick=[0, 1]))],
    "datetime_lt": [T(T1, F("seen", "lt", operand="2024-06-15 12:30:00"))],
    "datetime_time_zone_between": [T(T1, F("zoned", "between", low="2023-07-01 12:00:00", high="2024-01-31 23:59:59"))],
    "datetime_time_zone_in": [T(T1, F("zoned", "in", pick=[0, 1]))],
    "time_gt": [T(T1, F("at", "gt", operand="08:00:00"))],
    "duration_between": [T(T1, F("lag", "between", low="0 s", high="24 h"))],
    "duration_gt_keep_missing": [T(T1, F("lag", "gt", keep_na=True, operand="1 d"))],
    # by yes/no, text, categories, a decimal
    "boolean_eq": [T(T1, F("ok", "eq", operand=True))],
    "boolean_ne_keep_missing": [T(T1, F("ok", "ne", keep_na=True, operand=False))],
    "text_nordic_in": [T(T1, F("name", "in", pick=["Ærø", "Åse"]))],
    "text_looks_like_a_number": [T(T1, F("code", "in", pick=["007", "1e3"]))],
    "text_id_with_leading_zeros": [T(T1, F("sample_id", "in", pick=["007", "003"]))],
    "category_not_in": [T(T1, F("kind", "not_in", keep_na=False, pick=["b"]))],
    "decimal_eq": [T(T1, F("price", "eq", operand="12.345678"))],
    "decimal_between": [T(T1, F("price", "between", low="0.1", high="0.3"))],
    # by "has a value" (no operand): a decimal number column with a NaN and an empty cell, a text column with an empty text, a date
    "has_value_number": [T(T1, F("amount", "has_value"))],
    "has_value_text": [T(T1, F("name", "has_value"))],
    "has_value_date": [T(J1, F("day", "has_value"))],
    # where the step is written
    "two_conditions_one_try": [T(T1, F("n", "ge", operand=1), F("name", "not_in", pick=["Åse"]))],
    "several_places": [T(J1, F("name", "not_in", pick=["Øst"]), chosen=[J1, H1])],
    "several_places_one_written": [T(J1, F("name", "not_in", pick=["Øst"]), chosen=[J1, H1], add=1)],
    "joined_table": [T(J1, F("site", "in", pick=["Tromsø"]))],
    "later_table": [T(J2, F("day", "gt", operand="2023-12-31"))],
    "lineage_not_followed": [T(K1, F("name", "not_in", pick=["Ærø"]))],
    "table_left_empty": [T(J1, F("n", "gt", operand=10**18))],
    "for_one_plot_at_the_first_table": [T(T1, F("n", "ge", operand=2), plot="p1")],
    "for_one_plot_at_a_joined_table": [T(J1, F("site", "in", pick=["Tromsø"]), plot="p2")],
    "for_one_plot_at_a_later_table": [T(J2, F("n", "ge", operand=2), plot="p1")],
    # a column removed
    "drop_column": [T(T1, drop=["spare"])],
    "drop_two_columns_of_a_joined_table": [T(J1, drop=["price", "lag"])],
    "drop_at_several_places": [T(J1, drop=["code"], chosen=[J1, H1])],
    "drop_for_one_plot": [T(J2, drop=["spare"], plot="p1")],
    # a step on the table made for one plot, several steps, one removed
    "on_the_table_made_for_one_plot": [T(T1, F("n", "ge", operand=1), plot="p1"), T(MADE, F("site", "in", pick=["Tromsø"]))],
    "drop_on_the_table_made_for_one_plot": [T(T1, F("n", "ge", operand=1), plot="p1"), T(MADE, drop=["code"])],
    "two_steps_one_removed": [T(T1, F("n", "ge", operand=1)), T(T1, F("name", "not_in", pick=["Åse"])), BIN(0)],
    "table_and_later_table_one_removed": [T(J1, F("n", "ge", operand=1)), T(J2, F("site", "in", pick=["Tromsø"])), BIN(0)],
    "filter_and_drop_drop_removed": [T(T1, F("spare", "in", pick=["u", "v"])), T(T1, drop=["code"]), BIN(1)],
}


# ---------------------------------------------------------------------------------------------------------------- one page of the app
class Inputs:
    """`input` of a page: what was set is read; anything else raises `SilentException`, as an input the browser never sent does."""

    def __init__(self):
        self.values = {}

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)

        def read():
            if name in self.values:
                return self.values[name]
            raise SilentException()
        return read

    __getitem__ = __getattr__


class Page:
    """One page of the app on the user folder `user_root`: its own orchestrator, session manager and HOME state."""

    def __init__(self, recipes, user_root, *, real_figures=False):
        clear_data_analysis_recipe_cache()
        user_root.mkdir(parents=True, exist_ok=True)
        self.root = user_root
        self.sm = SessionManager(user_root / "user")
        self.orch = DataOrchestrator(recipes, example_base=recipes)
        self.orch.copy_opener = CopyOpener(self.sm)
        self.orch.intake_dir = self.sm.new_intake_dir()
        self.input = Inputs()
        self.kw = {}
        mp = self.patch = pytest.MonkeyPatch()
        self._capture(mp, home_theater, "define_trial_server", "trial")
        self._capture(mp, home_theater, "define_session_server", "session",
                      session=SimpleNamespace(on_flushed=lambda fn, once=True: fn()))
        if real_figures:
            real = home_theater.define_server
            mp.setattr(home_theater, "define_server", lambda *a, **kw: real(*a, **{**kw, "viz_factory": PlotEngines()}))
        for name in ("modal_show", "modal_remove"):
            mp.setattr(ui, name, lambda *a, **k: None)
        world = SimpleNamespace(data_analysis_recipes_dir=recipes, root=user_root, orch=self.orch)
        # the placeholders of `session_handlers`, which HOME registers, read this module value
        boot = SimpleNamespace(is_enabled=lambda flag: flag in FLAGS, available_data_analysis_recipes={RID: recipes / "tiny.yaml"},
                               get_session_import_limits=SessionImportLimits.default, session_import_limits=SessionImportLimits.default(),
                               get_location=lambda key: user_root / "user", get_app_folder=lambda key: app_folder(user_root / "user", key),
                               get_contact=lambda: None, get_default_data_analysis_recipe=lambda: RID, rejected_data_analysis_recipes={})
        mp.setattr(session_handlers, "bootloader", boot)
        self.boot = boot
        self.home = Home(world, mp, view="T3", mode="audit", flags=FLAGS, subtab="subtab_p1", home_state={}, session_manager=self.sm, input_=self.input)
        self.home.bootloader.get_contact.return_value = None
        self.downloads = {}
        mp.setattr(render, "download", lambda *a, **k: (lambda fn: self.downloads.setdefault(fn.__name__, fn)))
        audit_stack.define_server(self.input, self.home._output, SimpleNamespace(), active_cfg=lambda: self.home.cfg, active_collection_id=lambda: "J", home_mode=self.home.mode,
                                  home_state=self.home.home_state, session_manager=self.sm, notification_log=reactive.Value([]), bootloader=None, open_recipe=self.home.open_recipe)

    def _capture(self, mp, module, name, key, session=None):
        real = getattr(module, name)

        def wrapped(input, output, sess, **kw):
            self.kw[key] = kw
            return real(input, output, session or sess, **kw)
        mp.setattr(module, name, wrapped)

    def close(self):
        self.patch.undo()

    # -- reading
    def state(self):
        with reactive.isolate():
            return dict(self.home.home_state.get())

    def effect(self, name):
        with reactive.isolate():
            self.home.effects[name]()

    def settle(self):
        """What HOME's own effects do after the steps changed: the shape of the audit is read again."""
        self.effect("_sync_shape_key")

    def raw(self):
        return load_data_analysis_recipe(self.orch.recipe_file(RID)).raw

    def graph(self):
        with reactive.isolate():
            return self.home.open_recipe["graph"]()

    def place_tables(self, only=None) -> dict:
        """Every place table (or the one of `only`), read by the audit copy HOME and the export read."""
        out = {}
        self.settle()
        with reactive.isolate():
            graph = self.graph()
            nodes = place_nodes(self.state().get("audit_pipeline") or [])
            plans = self.kw["trial"]["recipe_plans"]()
        tables = self.root / f"read_{len(list(self.root.glob('read_*')))}"
        audit = PlaceAudit(self.orch, tables / "tables", tables / "audit_tables")
        run = audit.run_of(RID, nodes, plans) if nodes else None
        for node in graph.nodes():
            n = graph.node(node)
            if n.kind not in recipe_tiers.PLACE_KINDS or (only is not None and node != only):
                continue
            frame = run.place_lazy(node) if run is not None else None
            if frame is None:
                frame = run.original_place_lazy(node) if run is not None else self._original(node, n, tables / "tables")
            out[node] = frame.collect()
        return out

    def snapshot(self) -> dict:
        """Every place table, and the table each plot is drawn from (as HOME hands it to the drawing)."""
        out = self.place_tables()
        for plot in self.graph().plots():
            out[f"plot {plot}"] = self.home.plot(plot)
        return out

    def _original(self, node, n, folder):
        from app.shared.build import tier1_path_for
        folder.mkdir(parents=True, exist_ok=True)
        t1 = tier1_path_for(folder, RID, n.table)
        if n.kind == "T1":
            return self.orch.materialize_tier1(RID, n.name, t1)
        self.orch.materialize_tier1(RID, n.table, t1).collect()
        return self.orch.materialize_tier2(RID, n.name, t1) if n.kind == "T2" else self.orch.materialize_tier3(RID, n.name, folder)

    # -- the clicks
    def open_session(self):
        """HOME on the example data of the recipe: the data is taken and the session exists (the handlers of `example_data_handlers` do this in the app)."""
        taken = example_data_use.take_example_data(self.orch, RID)
        assert taken.imported and not taken.not_imported, taken
        register = self.sm.ensure_register(RID, files_now(self.orch, RID), copy=self.orch.recipe_run(RID), source=data_source_of(self.orch, RID),
                                           intake=session_intake(self.orch.session_files(RID)) or None)
        self.sm.follow_session_data(self.orch, RID, register)
        self.orch.set_recipe_run(RID, self.sm.run_of_session(register))
        keys = self.orch.compute_data_analysis_recipe_keys(RID)
        with reactive.isolate():
            self.home.home_state.set({"audit_pipeline": [], "plot_overrides": {}, "session_id": register["session_id"], "data_files": files_now(self.orch, RID),
                                      "data_analysis_recipe_sha256": keys.data_analysis_recipe_sha256, "primary_keys": extract_primary_keys(self.raw())})
        self.settle()
        return self

    def _click(self, key):
        self.input.values[key] = self.home.inputs[key] = int(self.home.inputs.get(key, 0)) + 1

    def _rows(self, conditions, place):
        """The staged rows of the Filters panel: what "+ Add" writes, made by the same two functions of the app."""
        with reactive.isolate():
            columns_at = self.kw["trial"]["columns_at"]
            schema_names = [name for name, _ in columns_at(place) or ()]
        rows = []
        lf = self.place_tables(place)[place].lazy()
        self.home.show(place)
        with reactive.isolate():
            view = self.kw["trial"]["current_view_key"]()                # the Filters panel stamps a row with the table it was built on
        for c in conditions:
            assert c["column"] in schema_names, (c["column"], schema_names)
            dtype = lf.collect_schema()[c["column"]]
            given = dict(c["given"])
            if "pick" in given:
                labels = list(value_choices(lf, c["column"]))
                given["picked"] = [x if isinstance(x, str) else labels[x] for x in given.pop("pick")]
            op, value, closed = dialog_value(lf, c["column"], dtype, False, c["op"], closed=c["closed"], **given)
            rows.append(staged_filter_row(c["column"], op, value, str(dtype), c["keep_na"], closed=closed, view=view))
        return rows

    def step(self, shown, conditions, drop, chosen, plot, add):
        if shown == MADE:
            made = [node for node in self.graph().nodes() if "audit_for" in node]
            assert len(made) == 1, self.graph().nodes()
            shown = made[0]
        self.home.show(shown)
        self.home.inputs.update(lineage_chosen=chosen, step_reach=step_reach.ONE_PREFIX + plot if plot else step_reach.ALL)
        notes_before = len(self.home.notes)
        if conditions:
            rows = self._rows(conditions, shown)
            with reactive.isolate():
                self.home.filters_pending.set(rows)
            self.effect("_try_step")
        else:
            with reactive.isolate():
                names = [name for name, _ in self.kw["trial"]["columns_at"](shown)]
            assert set(drop) <= set(names), (drop, names)
            self.home.inputs["preview_col_selector"] = [n for n in names if n not in drop]
            self.effect("_try_step_drop")
        trial = self.kw["trial"]["trial_state"]
        added = 0
        while True:
            with reactive.isolate():
                record = trial.get()
            if record is None or (add is not None and added == add):
                break
            assert not record.result.error, record.result.error
            self.home.inputs[f"trial_reason_{record.serial}"] = REASON
            self._click(f"place_add_{record.serial}_0")
            before = len(self.state()["audit_pipeline"])
            self.effect("_add")
            assert len(self.state()["audit_pipeline"]) > before, self.home.notes[notes_before:]
            self.settle()
            added += 1
        assert added, f"nothing was added: {self.home.notes[notes_before:]}"
        stored = [(n["params"]["column"], n["params"].get("op"), n["params"].get("closed")) for n in self.state()["audit_pipeline"]]
        for c in conditions:            # the ends the user chose are the ends the step holds
            assert c["op"] != "between" or (c["column"], "between", c["closed"]) in stored, stored
        if record is not None:                  # written at some places only: Discard, then "Leave them out", as the user does
            self._click("trial_discard")
            self.effect("_discard")
            self.effect("_leave_yes")
            with reactive.isolate():
                assert trial.get() is None

    def bin(self, index):
        steps = self.state()["audit_pipeline"]
        self._click(f"t3_delete_{audit_stack._delete_suffix(steps[index])}")
        self.effect("_handle_delete")
        assert len(self.state()["audit_pipeline"]) == len(steps) - 1, self.home.notes
        self.settle()

    def restore(self, session_id):
        key = f"session_restore_{session_id}"
        self.input.values[key] = 1
        self.effect("_handle_session_actions")
        assert self.state().get("session_id") == session_id, self.home.notes
        assert not [m for kind, m in self.home.notes if kind in ("error", "warning")], self.home.notes
        self.settle()
        return self

    def session_zip(self) -> bytes:
        return self.sm.export_session_zip(self.state()["session_id"])

    def import_zip(self, path, *, bundle=False):
        key = "import_bundle_upload" if bundle else "session_import_upload"
        self.input.values[key] = [{"datapath": str(path), "name": path.name}]
        self.effect("_handle_bundle_import" if bundle else "_handle_session_import")
        assert any("✅" in m for _, m in self.home.notes), self.home.notes

    def bundle(self) -> bytes:
        """The download of the Export panel, the real generator, with a real plot engine."""
        mp = self.patch
        mp.setattr(export_handlers, "bootloader", self.boot, raising=False)
        real_run = subprocess.run

        def run_without_quarto(command, *a, **k):
            if "quarto" in str(command[0]):                       # the report is not rendered here (slow); the export says so and goes on
                raise FileNotFoundError("quarto is not run by this test")
            return real_run(command, *a, **k)
        mp.setattr(subprocess, "run", run_without_quarto)
        kwargs = {**self.home.readers["export"], "bootloader": self.boot, "viz_factory": PlotEngines(), "current_app_features": reactive.Value("qa"), "view_keys": None}
        export_handlers.define_export_server(self.input, self.home._output, mock.MagicMock(), **kwargs)

        async def run():
            with reactive.isolate():
                return b"".join([chunk async for chunk in self.downloads["export_bundle_download"]()])
        return asyncio.run(run())


def steps_of(state: dict) -> list:
    """Every step whole, as text: who verified it and when, what was seen (the row counts) and the type of each value (1 is not 1.0, true is not 1) must come back too."""
    return [json.dumps(n, sort_keys=True, ensure_ascii=False) for n in state.get("audit_pipeline") or []]


def assert_same(before: dict, after: dict):
    assert sorted(after) == sorted(before)
    for name, frame in before.items():
        assert after[name].schema == frame.schema, name                  # columns, their order and their types
        assert after[name].equals(frame), f"{name}: the rows are not the same\n{frame}\n{after[name]}"       # every value, in the same order


@pytest.fixture(scope="module")
def recipes(tmp_path_factory):
    folder = tmp_path_factory.mktemp("round_trip_recipe")
    (folder / "tiny.yaml").write_text(RECIPE, encoding="utf-8")
    listed = ["recipe_id: tiny", "tables:"]
    for table, (name, rows) in FILES.items():
        (folder / name).write_text("".join("\t".join(row) + "\n" for row in rows), encoding="utf-8")
        listed += [f"  {table}:", f"    path: {name}"]
    (folder / "tiny.data.yaml").write_text("\n".join(listed) + "\n", encoding="utf-8")
    return folder


@pytest.fixture(scope="module")
def untouched_tables():
    """The tables before any step, read by the first case and used by all: every case starts from the same recipe and data."""
    return {}


# The session zip is imported on "another computer" for these cases only (the zip carries the saved file as it is, so every case need not): a filter on a list with a time zone,
# one on a duration with both ends, one that keeps missing values, a column drop at several places, a drop for one plot (a place the audit makes) and a removal by the bin.
IMPORTED = ("datetime_time_zone_in", "duration_between", "boolean_ne_keep_missing", "drop_at_several_places", "drop_for_one_plot", "two_steps_one_removed", "has_value_number")


@pytest.fixture
def pages(recipes, tmp_path):
    opened = []

    def new(name, **kw):
        if opened:
            opened[-1].close()                 # one page at a time: the stand-ins of a page are undone before the next one is made
        page = Page(recipes, tmp_path / name, **kw)
        opened.append(page)
        return page
    yield new
    if opened:
        opened[-1].close()
    clear_data_analysis_recipe_cache()


def test_the_recipe_of_this_test_is_a_recipe_home_accepts(recipes):
    assert validate_data_analysis_recipe(recipes / "tiny.yaml", name_check=name_problem) == []


@pytest.mark.parametrize("name", list(CASES))
def test_a_step_comes_back_exactly_after_restore_and_after_export_and_import(name, pages, tmp_path, untouched_tables):
    live = pages("live").open_session()
    if not untouched_tables:
        untouched_tables.update(live.snapshot())
    untouched = untouched_tables
    for kind, what in CASES[name]:
        live.step(**what) if kind == "step" else live.bin(what)
    saved, tables = steps_of(live.state()), live.snapshot()
    session_id = live.state()["session_id"]
    assert saved, "the case adds a step"
    changed = [k for k in tables if k not in untouched or tables[k].schema != untouched[k].schema or not tables[k].equals(untouched[k])]
    assert changed, "a step that changes no table proves nothing"
    zipped = live.session_zip() if name in IMPORTED else None

    again = pages("live").open_session().restore(session_id)          # as in the app: a new session on the data, then Restore on the card of the saved one
    assert steps_of(again.state()) == saved
    assert_same(tables, again.snapshot())
    if zipped is None:
        return

    (tmp_path / "session.zip").write_bytes(zipped)
    elsewhere = pages("other_computer").open_session()
    elsewhere.import_zip(tmp_path / "session.zip")
    elsewhere.restore(session_id)
    assert steps_of(elsewhere.state()) == saved
    assert_same(tables, elsewhere.snapshot())


def test_a_results_bundle_imported_elsewhere_gives_the_same_steps_and_tables(pages, tmp_path):
    live = pages("live").open_session()
    for _kind, what in CASES["datetime_time_zone_in"] + CASES["drop_for_one_plot"]:          # one bundle with a filter and a drop for one plot
        live.step(**what)
    saved, tables, session_id = steps_of(live.state()), live.snapshot(), live.state()["session_id"]
    data = live.bundle()
    assert "EXPORT_NOT_CREATED.txt" not in zipfile.ZipFile(io.BytesIO(data)).namelist(), live.home.notes
    (tmp_path / "bundle.zip").write_bytes(data)

    elsewhere = pages("other_computer").open_session()
    elsewhere.import_zip(tmp_path / "bundle.zip", bundle=True)
    elsewhere.restore(session_id)
    assert steps_of(elsewhere.state()) == saved
    assert_same(tables, elsewhere.snapshot())


def picture(view, plot="pj") -> bytes:
    """The figure of the plot as HOME draws it now, as the bytes of a PNG."""
    with reactive.isolate():
        figure = view.home.outputs[f"plot_group_{plot}"]()
    out = io.BytesIO()
    figure.save(out, format="png", width=4, height=3, dpi=60, verbose=False)
    return out.getvalue()


def test_a_reshuffled_plot_is_drawn_as_the_same_picture_after_restore_and_import(pages, tmp_path):
    live = pages("live", real_figures=True).open_session()
    live.step(**T(J2, F("n", "ge", operand=1))[1])
    first = picture(live)
    assert picture(live) == first, "the same figure twice gives the same bytes"
    live.input.values["plot_reshuffle_click_pj"] = [RID, live.state()["session_id"]]     # the click carries the recipe and session its button was drawn for
    live.effect("_handle_reshuffle")
    pins = live.state()["plot_overrides"]
    assert pins["subtab_pj"]["random_state"] is not None, live.home.notes
    shuffled = picture(live)
    assert shuffled != first, "control: another seed gives another picture"
    session_id = live.state()["session_id"]
    (tmp_path / "session.zip").write_bytes(live.session_zip())

    again = pages("live", real_figures=True).open_session().restore(session_id)
    assert again.state()["plot_overrides"] == pins
    assert picture(again) == shuffled

    elsewhere = pages("other_computer", real_figures=True).open_session()
    elsewhere.import_zip(tmp_path / "session.zip")
    elsewhere.restore(session_id)
    assert elsewhere.state()["plot_overrides"] == pins
    assert picture(elsewhere) == shuffled


# ---------------------------------------------------------------------------------------------------------------- nothing is left out
def _conditions():
    return [c for ops in CASES.values() for kind, what in ops if kind == "step" for c in what["conditions"]]


def test_every_kind_the_app_has_is_tried():
    """The lists are the app's own. A kind, an operator, a family of values or a reach that is added there and is not tried above fails here."""
    steps = [what for ops in CASES.values() for kind, what in ops if kind == "step"]
    made = {"filter_row": any(s["conditions"] for s in steps), "drop_column": any(s["drop"] for s in steps)}
    # no control of the app creates an exclusion of named rows; `random_seed` is the pin of Reshuffle, tried by the picture test
    other = {"exclusion_row": "no control makes it", "random_seed": "test_a_reshuffled_plot_is_drawn_as_the_same_picture_after_restore_and_import"}
    assert set(KNOWN_AUDIT_STEP_TYPES) == {k for k, v in made.items() if v} | set(other)
    assert {v for k, v in vars(audit_try).items() if k.startswith("KIND_")} == {"filter", "drop"}
    imported = [what for name in IMPORTED for kind, what in CASES[name] if kind == "step"]
    assert any(s["conditions"] for s in imported) and any(s["drop"] for s in imported) and any(s["plot"] for s in imported), "every kind is imported somewhere else at least once"
    assert set(OP_WORDS) == {c["op"] for c in _conditions()}
    assert set(CLOSED_CHOICES) == {c["closed"] for c in _conditions() if c["op"] == "between"}, "every choice of the ends of 'between' is stored with the step, so each is tried"
    family = {"sample_id": "text", "name": "text", "code": "text", "spare": "text", "site": "text", "kind": "category", "day": "date", "seen": "datetime", "zoned": "datetime",
              "at": "time", "lag": "duration", "amount": "float", "price": "float", "n": "int", "ok": "bool"}
    assert set(filter_values._WORDS) == {family[c["column"]] for c in _conditions()}
    assert {s["plot"] is None for s in steps} == {True, False}


def test_the_types_named_above_are_the_types_of_the_tables(pages):
    """The list of families in the test above is only true when the columns have those types."""
    page = pages("live").open_session()
    schema = dict(page.snapshot()["T2:j2"].schema)
    family = {name: filter_values.kind_of(dtype) for name, dtype in schema.items()}
    assert {family[c] for c in ("day", "seen", "zoned", "at", "lag", "price", "n", "ok", "kind", "name")} == set(filter_values._WORDS)
    assert schema["zoned"] == pl.Datetime("us", "Europe/Oslo") and schema["price"] == pl.Decimal(20, 6)
