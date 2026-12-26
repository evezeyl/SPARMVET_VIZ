"""
@deps
provides: constant:RETURN_OUTPUTS, constant:MODE_OUTPUTS, function:covers, function:script_tags
consumes: none
consumed_by: app/src/ui.py, app/tests/test_home_return_state.py
doc: .claude/rules/ui_implementation_contract.md#session-and-panel-state-rules, .claude/rules/ui_implementation_contract.md#14
@end_deps

The outputs of HOME that mount a control and draw it from a choice the app reads isolated (ui_implementation_contract.md section 14, R4): the data choice, the tabs, the Compare switch, the
column chooser, the step bar, the lineage panel, the session groups, the boxes of the right panel of Audit mode, the export panel, the entry, places and cards of an audit step, the buttons Try. Pure logic, no Shiny (HOME-RETURN-STATE, Eve 2026-12-02).

WHY THIS LIST EXISTS. When the user goes to another user space HOME's page is taken away, and when she returns it is put up again. The browser keeps the last value of every output and gives it
back to an output that is mounted again. For an output like these the last value is the last DRAW, which can be older than what the user did since (the draw reads the choice isolated, so a
click does not draw it again). A control made from that old value reports it to the app as if the user had chosen it, and HOME came back on the old choice. So, when the user leaves HOME, the
page (`app/src/www/return_state.js`) forgets the last value of these outputs, and each of them reads the counter of the returns of HOME (`_home_visits` in `home_theater.py`), so that the
app draws it again, from the choice as it is now, when HOME is back. An output of this list that does not read the counter would stay empty after a return: `app/tests/test_home_return_state.py`
checks that every id here is used by a handler that reads the counter.
"""
import json
from typing import Tuple

# An id; an id that ends with an underscore is a prefix (one output for each plot: `plot_cell_<plot id>`).
RETURN_OUTPUTS: Tuple[str, ...] = (
    # a box of text or a button: drawn twice at a return, what was typed or pressed between the draws was lost
    "system_tools_ui",
    "trial_places_ui",
    "trial_panel_ui",
    "step_try_ui",
    "step_bar_drop_actions_ui",
    "home_plots_area_ui",
    "plot_cell_",
    "data_strip_ui",
    "source_table_ui",
    "tables_list_ui",
    "compare_switch_ui",
    "trial_left_switch_ui",
    "home_col_selector_ui",
    "step_bar_ui",
    "step_reach_ui",
    "lineage_panel_ui",
    "session_management_ui",
    "recipe_guide_panel_ui",
    "filter_form_ui",
    "filter_op_ui",
    "filter_value_ui",
    "filter_na_ui",
    "data_import_assignment_ui",
    "audit_nodes_tier3",
    "trial_entry_ui",
)

# The plots, forgotten by the page at a change of mode too: the plot is mounted again, and the browser would first show its copy of the last draw, the figure of the OTHER mode under the new
# one's name. Each of them reads the mode, so the app draws it again. Prefixes, as above.
MODE_OUTPUTS: Tuple[str, ...] = (
    "plot_cell_",
    "plot_group_",
    "plot_facts_",         # the lines under a plot: that of the other mode must not stand under the figure of this one
)


def covers(output_id: str) -> bool:
    """True when `output_id` is one of the outputs the page forgets when HOME is left (an exact id, or a prefix that ends with an underscore)."""
    return any(output_id == p or (p.endswith("_") and output_id.startswith(p)) for p in RETURN_OUTPUTS)


def data_script(home_value: str) -> str:
    """The inline script that hands the list and the value of the nav that means HOME to `return_state.js`."""
    return f"window.__spvReturn = {json.dumps({'outputs': list(RETURN_OUTPUTS), 'modeOutputs': list(MODE_OUTPUTS), 'home': home_value})};"
