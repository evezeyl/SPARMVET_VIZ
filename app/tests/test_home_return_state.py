"""HOME comes back as it was after a visit to another user space: the headless parts (HOME-RETURN-STATE, Eve 2026-12-02).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_home_return_state.py -q

# @deps
# consumes: app/modules/home_return.py, app/modules/orchestrator_helpers.py (accordion_values, accordion_open), app/handlers/home_theater.py, app/handlers/step_bar_handlers.py, app/handlers/lineage_handlers.py, app/handlers/session_handlers.py, app/handlers/audit_stack.py, app/handlers/trial_handlers.py, app/src/ui.py, app/src/www/return_state.js
# doc: .claude/rules/ui_implementation_contract.md#session-and-panel-state-rules
# @end_deps

The browser test (`test_home_return_state_browser.py`) shows what the user sees. These tests guard the wiring that makes it work and that a browser test cannot see by itself: every output the page
forgets when HOME is left must read the counter of returns (an output the page forgot and the app did not draw again would stay empty), and the reading of an accordion tells "closed" from "no answer".
"""
import re
from pathlib import Path

import pytest
from shiny.types import SilentException

from app.modules import home_return
from app.modules.orchestrator_helpers import accordion_open, accordion_values

ROOT = Path(__file__).resolve().parents[2]
HANDLERS = ["home_theater.py", "step_bar_handlers.py", "lineage_handlers.py", "session_handlers.py", "filter_and_audit_handlers.py", "recipe_guide_handlers.py", "audit_stack.py", "trial_handlers.py"]
HANDLERS.append("export_handlers.py")
HANDLERS.append("data_import_handlers.py")


def _sources() -> str:
    return "\n".join((ROOT / "app" / "handlers" / name).read_text() for name in HANDLERS)


def _body_of(source: str, marker: str) -> str:
    """The text of the output that starts at `marker` up to the next output decorator or the end of the file."""
    start = source.index(marker)
    nxt = re.search(r"\n\s*@output", source[start + len(marker):])
    return source[start:start + len(marker) + (nxt.start() if nxt else len(source))]


@pytest.mark.parametrize("output_id", home_return.RETURN_OUTPUTS)
def test_every_output_the_page_forgets_reads_the_counter_of_returns(output_id):
    source = _sources()
    marker = f'output(id=f"{output_id}{{_bid(p_id)}}")' if output_id.endswith("_") else f"def {output_id}("
    assert marker in source, f"no handler defines {output_id}: remove it from RETURN_OUTPUTS or write it"
    body = _body_of(source, marker)
    assert "_home_visits.get()" in body or "home_visits()" in body, f"{output_id} is forgotten by the page when HOME is left and does not read the counter of returns: it would stay empty"


@pytest.mark.parametrize("marker", ['output(id=f"plot_cell_{_bid(p_id)}")', "def _group_plot_handler(", "def _cmp_baseline_handler("])
def test_every_plot_the_page_forgets_at_a_change_of_mode_reads_the_mode(marker):
    """A plot the page forgot and the app did not draw again would stay empty: its handler reads `home_mode` before it can return."""
    body = _body_of(_sources(), marker)
    first_return = body.index("return ")
    assert "home_mode.get()" in body[:first_return], f"{marker} does not read the mode before it can return"


def test_covers_matches_an_id_and_a_prefix_and_nothing_else():
    assert home_return.covers("data_strip_ui")
    assert home_return.covers("plot_cell_amr_heatmap")
    assert not home_return.covers("plot_cell")            # the prefix needs the underscore and something after it
    assert not home_return.covers("home_data_preview")
    assert not home_return.covers("shown_band_ui")         # it reads its state reactively: its last draw is always current


def test_the_page_gets_the_list_and_the_value_of_home():
    script = home_return.data_script("Home")
    assert '"home": "Home"' in script and '"data_strip_ui"' in script
    assert '"modeOutputs": ["plot_cell_", "plot_group_", "plot_facts_"]' in script
    js = (ROOT / "app" / "src" / "www" / "return_state.js").read_text()
    assert "sidebar_nav" in js and "$values" in js
    ui_source = (ROOT / "app" / "src" / "ui.py").read_text()
    assert "return_state.js" in ui_source and "home_return.data_script" in ui_source


class _Input:
    def __init__(self, value=None, silent=False, boom=False):
        self._value, self._silent, self._boom = value, silent, boom

    def acc(self):
        if self._silent:
            raise SilentException()
        if self._boom:
            raise RuntimeError("x")
        return self._value


@pytest.mark.parametrize("value, expected", [
    (None, []),                      # closed: Shiny gives no value
    ((), []),                        # closed: an empty tuple
    ("a", ["a"]),                    # one open panel as a string
    (("a", "b"), ["a", "b"]),
])
def test_accordion_values_tells_closed_from_no_answer(value, expected):
    assert accordion_values(_Input(value), "acc") == expected


def test_accordion_values_no_answer_is_none():
    assert accordion_values(_Input(silent=True), "acc") is None
    assert accordion_values(_Input(boom=True), "acc") is None
    assert accordion_values(_Input(), "missing") is None             # no such input at all


def test_accordion_open_uses_the_default_only_without_an_answer():
    assert accordion_open(_Input(silent=True), "acc", "p", default=True) is True
    assert accordion_open(_Input(silent=True), "acc", "p", default=False) is False
    assert accordion_open(_Input(None), "acc", "p", default=True) is False       # the user closed it: an answer, not the default
    assert accordion_open(_Input(("p",)), "acc", "p", default=False) is True
    assert accordion_open(_Input(("q",)), "acc", "p", default=True) is False
