"""Rows and entities beside each headed group of recipe steps (item 579, slice S3; `app/modules/step_counts.py`, the panel wiring of `audit_stack`). No browser.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_step_counts.py -q
"""
import html as html_module
import logging
import re

import polars as pl
import pytest
from shiny import reactive

from app.handlers import audit_stack
from app.modules import plot_issue_reporter, step_counts as step_counts_module
from app.modules.audit_sections import recipe_part
from app.modules.audit_tiers import tier_value
from app.modules.step_counts import GroupCount, count_words, counts_at, step_counts
from app.shared.build import join_parts, schemas_of
from app.tests.home_harness import ViewWorld
from app.tests.test_audit_bin_check import OTHER, setup
from utils import recipe_tiers
from utils.entity_words import EntityWords
from utils.step_texts import Group, step_groups
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

FARMS = EntityWords("farm", "farms")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _tables(*frames):
    asked = []

    def table_at(k):
        asked.append(k)
        frame = frames[k]
        if isinstance(frame, Exception):
            raise frame
        return frame.lazy()
    return table_at, asked


GROUPS = [Group("", "", 0, 1), Group("Keep", "", 1, 2), Group("Join", "", 2, 3)]


def test_the_counts_at_the_edges_of_each_headed_group_rows_grow_too():
    table_at, asked = _tables(None, pl.DataFrame({"id": ["a", "b", "c", None]}), pl.DataFrame({"id": ["a", "b"]}), pl.DataFrame({"id": ["a", "a", "b"]}))
    counted, fault = step_counts(GROUPS, table_at, ["other", "id"])
    assert fault is None and asked == [1, 2, 3], "each edge is read once, in order; the loose step alone is not counted"
    assert counted == {1: GroupCount(4, 2, 3, 2), 2: GroupCount(2, 3, 2, 2)}
    assert count_words(counted[1], FARMS, True) == "4 -> 2 rows, 3 -> 2 farms"
    assert count_words(counted[2], FARMS, True) == "2 -> 3 rows, 2 farms"


def test_a_step_that_fails_is_not_counted_and_nothing_after_it_is():
    table_at, asked = _tables(None, pl.DataFrame({"id": ["a"]}), ValueError("no such column"), pl.DataFrame({"id": ["a"]}))
    counted, fault = step_counts(GROUPS, table_at, ["id"])
    assert isinstance(fault, ValueError) and asked == [1, 2]
    assert [count_words(counted[k], FARMS, True) for k in (1, 2)] == ["not counted", "not counted"]


def test_an_id_column_that_is_not_there_is_said_as_not_known_never_counted_from_another():
    table_at, _ = _tables(None, pl.DataFrame({"id": ["a", "b"]}), pl.DataFrame({"gene": ["x", "y"]}), pl.DataFrame({"gene": ["x"]}))
    counted, _ = step_counts(GROUPS, table_at, ["id"])
    assert count_words(counted[1], FARMS, True) == "2 rows, farms not known"
    assert count_words(counted[2], FARMS, True) == "2 -> 1 rows, farms not known"
    assert count_words(counted[2], FARMS, False) == "2 -> 1 rows", "a recipe with no id column says nothing of them"
    assert count_words(GroupCount(1, 1, None, 1), FARMS, True) == "1 row, 1 farm (before: not known)"


class Headed(ViewWorld):
    """`ViewWorld` with a heading on the tier 1 step of T and on the join step of J."""

    def write_view_recipe(self, extra_source: str = ""):
        super().write_view_recipe(extra_source)
        entry = self.data_analysis_recipes_dir / "tiny.yaml"
        text = entry.read_text()
        for start, heading in (('{"action": "modif_filter", "column": "score", "op": "le"', "Keep low scores"), ('{"action": "polars_join"', "Add the site")):
            assert text.count(start) == 1
            text = text.replace(start, start.replace("{", '{"ui_label": "' + heading + '", ', 1))
        entry.write_text(text)
        clear_data_analysis_recipe_cache()


def _panel(home, place) -> str:
    with reactive.isolate():
        home.home_state.set({**home.home_state.get(), "audit_shown_place": place})
        return str(home.outputs["audit_nodes_tier3"]())


def _counts(html: str) -> list:
    return [html_module.unescape(words.strip()) for words in re.findall(r'class="spv-step-count">([^<]*)<', html)]


def _panel_setup(world, monkeypatch, steps):
    """`setup` of the audit panel, with its `reactive.effect` functions kept by name (the harness keeps only the `reactive.Effect` ones)."""
    effects = {}

    def keep(fn=None, **_kwargs):
        def register(f):
            effects[f.__name__] = f
            return f
        return register if fn is None else register(fn)

    monkeypatch.setattr(reactive, "effect", keep)
    home, clicks, _ = setup(world, monkeypatch, steps)
    home.panel_effects = effects
    return home, clicks


def _open(home, clicks, place):
    """The user opens the box of the place and its recipe part (the page tells the server each time)."""
    for key in (tier_value(place), recipe_part(tier_value(place))):
        clicks.audit_fold = lambda key=key: {"key": key, "open": True}
        with reactive.isolate():
            home.panel_effects["_remember_fold"]()


@pytest.fixture
def headed(tmp_path):
    return Headed(tmp_path)


@pytest.mark.parametrize("steps,join_words", [([], "4 rows, 4 entities"), ([OTHER], "3 rows, 3 entities")])
def test_the_panel_counts_an_opened_place_and_an_audit_step_above_it_is_counted(headed, monkeypatch, steps, join_words):
    home, clicks = _panel_setup(headed, monkeypatch, steps)
    closed = _panel(home, "T1:J")
    assert "Add the site" in closed and not _counts(closed), "a closed place is not counted"
    _open(home, clicks, "T1:J")
    assert _counts(_panel(home, "T1:J")) == [join_words], home.notes
    _panel(home, "T1:T")
    _open(home, clicks, "T1:T")
    assert _counts(_panel(home, "T1:T")) == ["5 -> 4 rows, 5 -> 4 entities"]


def test_the_counts_of_a_named_place_are_those_of_its_own_stretches_on_the_table_it_reads(tmp_path):
    """A tier 2 place with two headed steps on the join: the counts equal a plain recount of the table it reads."""
    world = Headed(tmp_path)
    entry = world.data_analysis_recipes_dir / "tiny.yaml"
    text = entry.read_text()
    start = 'steps: [{"action": "modif_filter", "column": "score", "op": "ge", "value": 2'
    assert text.count(start) == 1
    entry.write_text(text.replace(start, 'steps: [{"ui_label": "From two", "action": "modif_filter", "column": "score", "op": "ge", "value": 2'))
    clear_data_analysis_recipe_cache()
    raw = load_data_analysis_recipe(entry).raw
    read = pl.DataFrame({"sample_id": ["s1", "s2", "s3", "s4"], "group": ["A", "A", "B", "B"], "score": [1, 2, 3, 4], "site": ["x", "x", "y", "y"]})
    counted, fault = counts_at("T2:j_t2", step_groups(raw["joins"]["J"]["tier2"]["j_t2"]["steps"]), raw, "tiny", world.orch, {"T1:J": read.lazy()}.__getitem__, ["sample_id"])
    assert fault is None and counted == {0: GroupCount(4, 3, 4, 3)}


def test_a_join_that_grows_is_counted_each_step_run_once_and_a_failed_step_ends_the_counting(tmp_path):
    """The join meets two lines for one sample: rows grow, the samples do not. The next group starts from the joined table; the steps are never assembled twice."""
    world = Headed(tmp_path)
    raw = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml").raw
    join = raw["joins"]["J"]["tier1"]["steps"][0]
    keep = {"ui_label": "Keep low", "action": "modif_filter", "column": "score", "op": "le", "value": 1, "na": "remove"}
    broken = {"ui_label": "No such column", "action": "modif_filter", "column": "nothing", "op": "le", "value": 1, "na": "remove"}
    raw["joins"]["J"]["tier1"]["steps"] = [join, keep, broken]
    assert recipe_tiers.join_from(raw["joins"]["J"]) == ["T", "M"]
    tables = {"T1:T": pl.DataFrame({"sample_id": ["s1", "s2"], "group": ["A", "B"], "score": [1, 2]}).lazy(),
              "T1:M": pl.DataFrame({"sample_id": ["s1", "s1", "s2"], "site": ["x", "y", "y"]}).lazy()}
    engine = join_parts("tiny", raw, "J", raw["joins"]["J"], {name[3:]: table for name, table in tables.items()}, schemas_of(raw)).engine
    ran, assemble = [], engine.assembler.assemble
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(engine.assembler, "assemble", lambda self, steps: ran.append(len(steps)) or assemble(self, steps))
        counted, fault = counts_at("T1:J", step_groups(raw["joins"]["J"]["tier1"]["steps"]), raw, "tiny", world.orch, tables.__getitem__, ["sample_id"])
    assert counted[0] == GroupCount(2, 3, 2, 2)
    assert counted[1] == GroupCount(3, 2, 2, 1)
    assert counted[2] == GroupCount(2, None, 1, None) and fault is not None and count_words(counted[2], FARMS, True) == "not counted"
    assert ran == [1, 1, 1], "a step was assembled again"


NOTE = "The counts are of the recipe steps, before the audit steps of this place."


def test_a_place_with_an_audit_step_says_its_counts_are_before_it_and_one_without_does_not(headed, monkeypatch):
    home, clicks = _panel_setup(headed, monkeypatch, [OTHER])      # the audit step is at T1:T
    _panel(home, "T1:J")
    for place in ("T1:J", "T1:T"):
        _open(home, clicks, place)
    panel = _panel(home, "T1:J")      # the boxes of the path: the join first, then the table it reads
    assert len(_counts(panel)) == 2 and panel.count(NOTE) == 1
    assert panel.index(NOTE) > panel.index(_counts(panel)[0]), "the note is in the box of the table, not of the join"


@pytest.mark.parametrize("fault", [pl.exceptions.ComputeError("the step cannot be run"), pl.exceptions.ColumnNotFoundError("nothing")])
def test_a_count_not_given_for_a_recipe_or_data_fault_is_told_in_one_line_and_logged_once(headed, monkeypatch, caplog, fault):
    told = []
    monkeypatch.setattr(plot_issue_reporter, "make_issue_reporter", lambda *_: (lambda entry, message, kind="error": told.append((message, kind))))
    monkeypatch.setattr(step_counts_module, "counts_at", lambda place, groups, *_: ({}, fault))
    home, clicks = _panel_setup(headed, monkeypatch, [])
    _panel(home, "T1:T")
    _open(home, clicks, "T1:T")
    with caplog.at_level(logging.ERROR, logger="app.modules.reader_fault"):
        for _draw in range(3):
            assert _counts(_panel(home, "T1:T")) == ["not counted"]
    logged = [r for r in caplog.records if "audit_stack.step_counts" in r.getMessage()]
    assert len(logged) == 1, logged
    lines = {m for m, _ in told}
    assert len(lines) == 1 and all(kind == "warning" for _, kind in told), told
    line = lines.pop()
    assert "Recipe steps of" in line and type(fault).__name__ in line and "Fault in the app" not in line, line
