"""The signals that keep the Filters form as the user left it when the table is computed again (D-0050): the headless half.

The defect and the browser half: `test_filter_form_survives_rerender.py`. The two signatures (`dialog_schema_signature`; `dialog_rows_signature` with `stored_table_identity`: the
audited steps in full and the keys of the stored files, never the text of a Polars plan, which printed a long list of values truncated and the same for a rewritten file), the
reactive pattern, and the real handler's Effect defined with stand-ins (it does nothing without interactivity).

Why a file of its own: the tests here need no browser. In a browser file the usual headless run leaves them out, and a handler that gained an argument broke them unseen.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_filter_form_signals.py -q

# @deps
# provides: —
# consumes: app/handlers/filter_and_audit_handlers.py, app/modules/t3_audit_engine.py, app/modules/session_manager.py, app/shared/build.py, app/tests/audit_nodes.py
# consumed_by: —
# doc: .claude/design/spaces/HOME.md
# @end_deps
"""
import asyncio
from types import SimpleNamespace
from unittest import mock

import polars as pl
import pytest
from shiny import reactive

import app.handlers.filter_and_audit_handlers as h
from app.shared.build import TIER1_KEY_META, TIER2_KEY_META, tier2_path_for
from app.modules.session_manager import make_audit_step
from app.modules.t3_audit_engine import dialog_rows_signature, dialog_schema_signature, stored_key, stored_table_identity
from app.tests.audit_nodes import audited_lf


# ---- headless: the signatures -------------------------------------------------------------------------------------------------

TYPES = {"sample_id": pl.String, "year": pl.Float64}


class TestSchemaSignature:
    def test_the_same_columns_and_types_are_equal_whatever_the_rows(self):
        assert dialog_schema_signature(TYPES, set()) == dialog_schema_signature(dict(TYPES), set())

    def test_a_column_added_or_removed_changes_it(self):
        assert dialog_schema_signature({**TYPES, "era": pl.String}, set()) != dialog_schema_signature(TYPES, set())
        assert dialog_schema_signature({"sample_id": pl.String}, set()) != dialog_schema_signature(TYPES, set())

    def test_a_type_change_with_the_same_names_changes_it(self):
        assert dialog_schema_signature({"sample_id": pl.String, "year": pl.Int64}, set()) != dialog_schema_signature(TYPES, set())

    def test_the_order_of_the_columns_changes_it(self):
        assert dialog_schema_signature(dict(reversed(list(TYPES.items()))), set()) != dialog_schema_signature(TYPES, set())

    def test_a_discrete_axis_changes_it(self):
        """A number column on a discrete axis is offered other operators: the form must be built again."""
        assert dialog_schema_signature(TYPES, {"year"}) != dialog_schema_signature(TYPES, set())

    def test_a_discrete_axis_on_a_text_column_does_not_change_it(self):
        """Only a number column reads the discrete axis (D-0505, D-0506): two plots on one table that differ only there give one form.
        MUTATION S1 (every discrete column in the signature): this fails."""
        assert dialog_schema_signature(TYPES, {"sample_id"}) == dialog_schema_signature(TYPES, set())
        assert dialog_schema_signature(TYPES, {"sample_id", "year"}) == dialog_schema_signature(TYPES, {"year"})

    def test_no_table_is_a_signature_of_its_own(self):
        assert dialog_schema_signature({}, set()) == ((), ())
        assert dialog_schema_signature({}, set()) != dialog_schema_signature(TYPES, set())


PLACE = "era_places"   # the id of the named place whose stored table sits beside the tier 1 table (the file name carries it, D-1473)


def _step(column, op, value, dtype="String", **extra):
    """An audit step as the app records it (`make_audit_step`)."""
    return make_audit_step("filter_row", {"column": column, "op": op, "value": value, "dtype": dtype, **extra}, reason="r")


def _old_plan_signature(lf, table_key):
    """The signature of the first fix, kept here only to show the defect it had (review of 2026-11-19, finding 1): the text of the
    Polars plan plus the tier-1 key. The tests below assert that it is EQUAL for tables whose rows differ."""
    return (lf.explain(optimized=False), table_key)


def _stored(folder, t1_key="k1", t2_key=None, rows=("a", "b", "c"), t2_rows=None):
    """A stored Tier 1 table (and a Tier 2 table next to it) with the content keys in the footers, as `write_anchor` writes them."""
    t1 = folder / "t.parquet"
    pl.DataFrame({"era": list(rows)}).write_parquet(t1, metadata={TIER1_KEY_META: t1_key})
    if t2_key is not None:
        pl.DataFrame({"era": list(t2_rows or rows)}).write_parquet(tier2_path_for(t1, PLACE), metadata={TIER2_KEY_META: t2_key})
    return t1


def _identity(t1, tier="T2", unstored=0, view_key="vk"):
    """`T1`: the stored tier 1 table; `T2` and `T3`: the stored table of a named place that sits beside it (`tier2_path_for`; a named T3 reads the same footer chain, D-1473)."""
    if tier == "T1":
        return stored_table_identity("t", "recipe", view_key, t1, unstored)
    return stored_table_identity("t", "recipe", view_key, t1, unstored, tier2_path_for(t1, PLACE), TIER2_KEY_META)


def _rows_after(parquet, nodes):
    return sorted(audited_lf(pl.scan_parquet(parquet), nodes).collect()["sample_id"].to_list())


class TestRowsSignatureOfTheAuditedSteps:
    """The rows of Audit T3 are decided by the audited steps in full. The first signature (the text of the Polars plan) printed a
    long list of values truncated, so two steps that differ in the middle, or in the length, looked equal (finding 1, case a)."""

    @pytest.fixture
    def table(self, tmp_path):
        path = tmp_path / "t.parquet"
        pl.DataFrame({"sample_id": [f"s{i}" for i in range(20)], "year": list(range(20))}).write_parquet(path, metadata={TIER1_KEY_META: "k1"})
        return path

    def _sig(self, table, nodes):
        return dialog_rows_signature(_identity(table), nodes)

    def test_the_same_steps_twice_are_equal(self, table):
        nodes = [_step("sample_id", "not_in", ["s0", "s1", "s2", "s3", "s4", "s5"])]
        copy = [dict(n, params=dict(n["params"])) for n in nodes]
        assert self._sig(table, nodes) == self._sig(table, copy)

    def test_two_steps_that_differ_only_in_a_middle_value_are_not_equal(self, table):
        a = [_step("sample_id", "not_in", ["s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7"])]
        b = [_step("sample_id", "not_in", ["s0", "s1", "s2", "s19", "s4", "s5", "s6", "s7"])]
        assert _rows_after(table, a) != _rows_after(table, b), "the two step lists must leave other rows"
        assert _old_plan_signature(audited_lf(pl.scan_parquet(table), a), "k1") == _old_plan_signature(audited_lf(pl.scan_parquet(table), b), "k1"), \
            "the defect of the plan text was not reproduced (the Polars version prints the whole list?)"
        assert self._sig(table, a) != self._sig(table, b)

    def test_two_steps_that_differ_only_in_the_length_of_the_list_are_not_equal(self, table):
        a = [_step("sample_id", "not_in", [f"s{i}" for i in range(0, 8)])]
        b = [_step("sample_id", "not_in", [f"s{i}" for i in range(0, 4)] + ["s9"] + [f"s{i}" for i in range(4, 8)])]   # one longer; first two and last equal
        assert _rows_after(table, a) != _rows_after(table, b)
        assert _old_plan_signature(audited_lf(pl.scan_parquet(table), a), "k1") == _old_plan_signature(audited_lf(pl.scan_parquet(table), b), "k1")
        assert self._sig(table, a) != self._sig(table, b)

    def test_a_changed_na_choice_or_closed_end_is_not_equal(self, table):
        assert self._sig(table, [_step("year", "gt", 3, "Int64", na="keep")]) != self._sig(table, [_step("year", "gt", 3, "Int64", na="remove")])
        between = lambda closed: [_step("year", "between", [3, 7], "Int64", closed=closed)]
        assert self._sig(table, between("both")) != self._sig(table, between("none"))

    def test_the_same_steps_in_another_order_are_not_equal(self, table):
        """Order can change the result (a drop before a filter of the same column fails, the other order works): unequal is the safe answer."""
        f = _step("sample_id", "not_in", ["s0"])
        d = make_audit_step("drop_column", {"column": "sample_id"}, reason="r")
        assert self._sig(table, [f, d]) != self._sig(table, [d, f])

    def test_a_step_added_or_removed_is_not_equal(self, table):
        one = [_step("sample_id", "not_in", ["s0"])]
        assert self._sig(table, one) != self._sig(table, [])
        assert self._sig(table, one) != self._sig(table, one + [_step("sample_id", "not_in", ["s1"])])

    def test_no_steps_in_raw_result_and_my_view_is_the_same_rows(self, table):
        """T2 and T3 without audited steps are the same table: the form must not be mounted again (the first fix)."""
        assert self._sig(table, []) == self._sig(table, list())

    def test_steps_that_cannot_be_written_as_text_are_never_equal(self, table):
        broken = [{"node_type": "filter_row", "params": {1: "a", "b": 2}}]    # mixed keys: sort_keys fails
        assert self._sig(table, broken) != self._sig(table, broken)


class TestRowsSignatureOfTheStoredTable:
    def test_the_same_table_read_twice_is_equal(self, tmp_path):
        t1 = _stored(tmp_path, "k1", "k2")
        assert dialog_rows_signature(_identity(t1), []) == dialog_rows_signature(_identity(t1), [])
        assert dialog_rows_signature(_identity(t1, "T1"), []) == dialog_rows_signature(_identity(t1, "T1"), [])

    def test_raw_and_result_with_tier_2_steps_are_not_equal(self, tmp_path):
        """The Tier 2 table has its own rows (its own file and key): T1 and T2 are two tables."""
        t1 = _stored(tmp_path, "k1", "k2", rows=("a", "b", "c", "d"), t2_rows=("a", "b"))
        assert dialog_rows_signature(_identity(t1, "T1"), []) != dialog_rows_signature(_identity(t1, "T2"), [])

    def test_raw_and_result_without_tier_2_steps_are_the_same_table(self, tmp_path):
        t1 = _stored(tmp_path, "k1")
        assert dialog_rows_signature(_identity(t1, "T1"), []) == dialog_rows_signature(_identity(t1, "T2"), []) == dialog_rows_signature(_identity(t1, "T3"), [])

    def test_a_changed_tier_2_key_with_the_same_tier_1_key_is_not_equal(self, tmp_path):
        """Case b of the review: a tier-2 step is edited. The Tier 1 key does not hold tier-2 steps, the file keeps its path and its row
        count, and the text of the plan is the same; only the key in the footer of the Tier 2 file tells."""
        t1 = _stored(tmp_path, "k1", "k2", rows=("a", "b", "c"))
        before = dialog_rows_signature(_identity(t1), [])
        plan_before = _old_plan_signature(pl.scan_parquet(tier2_path_for(t1, PLACE)), "k1")
        _stored(tmp_path, "k1", "k2-edited", rows=("a", "b", "c"), t2_rows=("a", "b", "z"))     # same path, same row count, other value
        assert _old_plan_signature(pl.scan_parquet(tier2_path_for(t1, PLACE)), "k1") == plan_before, "the defect of the plan text was not reproduced"
        assert dialog_rows_signature(_identity(t1), []) != before

    def test_the_same_path_rewritten_with_the_same_row_count_under_another_tier_1_key_is_not_equal(self, tmp_path):
        t1 = _stored(tmp_path, "k1", rows=("a", "b", "c"))
        before = dialog_rows_signature(_identity(t1, "T1"), [])
        _stored(tmp_path, "k1-new", rows=("a", "b", "z"))
        assert dialog_rows_signature(_identity(t1, "T1"), []) != before

    def test_a_changed_key_of_the_open_view_is_not_equal(self, tmp_path):
        t1 = _stored(tmp_path, "k1")
        assert dialog_rows_signature(_identity(t1, view_key="a"), []) != dialog_rows_signature(_identity(t1, view_key="b"), [])

    def test_a_table_built_and_returned_without_being_stored_makes_a_new_identity(self, tmp_path):
        """No file carries a key for such a table (STALE-KEY-STORE-1); the count of these builds is part of the identity."""
        t1 = _stored(tmp_path, "k1")
        assert dialog_rows_signature(_identity(t1, unstored=0), []) != dialog_rows_signature(_identity(t1, unstored=1), [])

    def test_a_table_with_no_key_is_never_equal_to_itself(self, tmp_path):
        """A doubt is never equal: a missing file, a file with no key, a plot with no collection, a Tier 1 table read with no identity."""
        keyless = tmp_path / "keyless.parquet"
        pl.DataFrame({"era": ["a"]}).write_parquet(keyless)
        for identity in (stored_table_identity("t", "r", "vk", tmp_path / "missing.parquet", 0),
                         stored_table_identity("t", "r", "vk", keyless, 0),
                         stored_table_identity(None, "r", "vk", keyless, 0), None):
            assert identity is None
            assert dialog_rows_signature(identity, []) != dialog_rows_signature(identity, [])

    def test_a_footer_that_cannot_be_read_is_none_not_an_error(self, tmp_path):
        broken = tmp_path / "broken.parquet"
        broken.write_bytes(b"not a parquet file")
        assert stored_key(broken, TIER1_KEY_META) is None
        assert stored_key(tmp_path / "missing.parquet", TIER1_KEY_META) is None

    def test_in_memory_tables_have_no_identity_so_two_of_them_are_never_equal(self):
        """Case c of the review: `DF ["x"]` is the same plan text for other rows. The signature does not read the plan."""
        a = pl.DataFrame({"x": [1, 2]}).lazy()
        b = pl.DataFrame({"x": [7, 8]}).lazy()
        assert _old_plan_signature(a, "k") == _old_plan_signature(b, "k"), "the defect of the plan text was not reproduced"
        assert dialog_rows_signature(None, []) != dialog_rows_signature(None, [])


# ---- headless: the real handler's Effect, defined with stand-ins -------------------------------------------------------------

class _AnyInput:
    """Every input is a function that returns nothing: the handler only needs them to exist at definition time."""
    def __getattr__(self, name):
        return lambda *a, **k: None


def _define_handler(interactivity: bool, tier: str, nodes: list, mode: str = "audit"):
    """Define the real `define_filter_audit_server` with stand-ins and run its Effects once. Returns what the form's Effect asked for."""
    seen = {"tables": 0, "identity": [], "signature": []}

    def make_lf(spec, tier=None):
        seen["tables"] += 1
        return pl.DataFrame({"era": ["a", "b"]}).lazy()

    def identity(spec, tier_now):
        seen["identity"].append((spec, tier_now))
        return ("a stored table",)

    real_signature = h.dialog_rows_signature

    def record(identity_in, nodes_in):
        seen["signature"].append((identity_in, list(nodes_in)))
        return real_signature(identity_in, nodes_in)

    async def main():
        stub = SimpleNamespace(is_enabled=lambda flag: interactivity if flag == "interactivity_enabled" else True)
        with mock.patch.object(h, "bootloader", stub), mock.patch.object(h, "dialog_rows_signature", record):
            h.define_filter_audit_server(
                _AnyInput(), lambda fn: fn, None,
                applied_filters=reactive.Value([]), _pending_filters=reactive.Value([]),
                home_state=reactive.Value({"audit_pipeline": nodes}), in_audit=lambda: mode == "audit",
                data_view=reactive.Value(tier), view_source_table=lambda: None, current_view_key=lambda: None,
                active_home_subtab=reactive.Value("subtab_p"), safe_input=lambda inp, key, default=None: default,
                _resolve_active_spec=lambda p: {"target_dataset": "t", "plot": p}, _resolve_active_lf=make_lf,
                _spec_discrete_axes=lambda spec: ([], []), _table_identity=identity, chosen_recipe=reactive.Value("a_recipe"))
            await reactive.flush()
    asyncio.run(main())
    return seen


class TestTheFormsEffectInTheRealHandler:
    def test_without_interactivity_the_effect_builds_no_table_and_asks_for_no_identity(self):
        """The Filters panel does not exist then (`sidebar_filters` shows a static message): the Effect does nothing."""
        seen = _define_handler(False, "T3", [_step("era", "in", ["a"])])
        assert seen["tables"] == 0 and seen["identity"] == [] and seen["signature"] == []

    def test_with_interactivity_the_effect_builds_the_table_once_and_asks_for_the_identity_of_the_open_plot_and_view(self):
        seen = _define_handler(True, "T2", [])
        assert seen["tables"] >= 1
        assert seen["identity"] == [({"target_dataset": "t", "plot": "p"}, "T2")]

    def test_the_audited_steps_are_part_of_the_signature_on_audit_t3_only(self):
        """The dialog applies the audited steps on T3 in Audit mode only, like `_active_frame`: the signature reads the same steps."""
        step = _step("era", "in", ["a"])
        assert _define_handler(True, "T3", [step])["signature"][-1] == (("a stored table",), [step])
        assert _define_handler(True, "T2", [step])["signature"][-1] == (("a stored table",), [])
        assert _define_handler(True, "T1", [step])["signature"][-1] == (("a stored table",), [])
        assert _define_handler(True, "SRC", [step])["signature"][-1] == (("a stored table",), [])
        assert _define_handler(True, "T3", [step], mode="exploration")["signature"][-1] == (("a stored table",), []), "Exploration: no audited step on T3"


# ---- headless: the reactive pattern -------------------------------------------------------------------------------------------

def _renders(pattern: str, recompute_with: list) -> int:
    """How many times an output that stands for the form renders when the table is recomputed with `recompute_with` (a list of
    `(types, rows_key)`). The handler is a closure and cannot be imported: the two patterns are built here with the real
    `reactive` objects and the real signatures, as `test_dialog_mirror_window.py` does."""
    async def main():
        runs = []
        trigger = reactive.Value(0)
        tables = [({"sample_id": pl.String, "year": pl.Float64}, "k1")]

        @reactive.Calc
        def table():
            trigger.get()
            return tables[-1]

        signal = reactive.Value(None)

        @reactive.Effect
        def signal_effect():
            types, _key = table()
            new = dialog_schema_signature(types, set())
            with reactive.isolate():
                if signal.get() != new:
                    signal.set(new)

        @reactive.Effect
        def form():
            if pattern == "reads the table":
                table()
            else:
                signal.get()
                with reactive.isolate():
                    table()
            runs.append(1)

        await reactive.flush()
        runs.clear()
        for item in recompute_with:
            tables.append(item)
            trigger.set(len(tables))
            await reactive.flush()
        return len(runs)
    return asyncio.run(main())


SAME = ({"sample_id": pl.String, "year": pl.Float64}, "k1")
OTHER_ROWS = ({"sample_id": pl.String, "year": pl.Float64}, "k2")
NEW_COLUMN = ({"sample_id": pl.String, "year": pl.Float64, "era": pl.String}, "k1")
LESS_COLUMN = ({"sample_id": pl.String}, "k1")


def test_a_form_that_reads_the_table_renders_on_every_recompute_even_when_nothing_changed():
    assert _renders("reads the table", [SAME, OTHER_ROWS]) == 2, "the defect was not reproduced"


def test_a_form_on_the_signal_does_not_render_when_the_columns_and_types_are_the_same():
    assert _renders("signal", [SAME, OTHER_ROWS, SAME]) == 0


def test_a_form_on_the_signal_renders_once_when_a_column_is_added_and_once_when_it_goes():
    assert _renders("signal", [NEW_COLUMN]) == 1
    assert _renders("signal", [NEW_COLUMN, LESS_COLUMN]) == 2
