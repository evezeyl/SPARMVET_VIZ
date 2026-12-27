"""
@deps
provides: function:plot_render_recipe
consumes: libs/utils/src/utils/engines.py (plot_engine_slot)
consumed_by: app/shared/build.py (draw_plot, draw_plot_proof: the one draw, BP-S8c), app/handlers/home_theater.py (the plot and the comparison pane), app/tests/test_plot_engine_reaches_the_factory.py, app/tests/test_plot_own_engine_over_recipe.py, libs/utils/tests/test_plot_render_recipe.py
doc: .claude/knowledge/decision_ledger.md (D-0237, D-0239, D-1136), .claude/design/studies/blueprint_2026-12/round2/design.md (BP-S4)
@end_deps

The recipe dictionary handed to the plot engine to draw one plot (BP-S4, D-1136: moved from app/shared/opening_build.py).

No Shiny and no other library of the repository. Pure function: HOME's plot, its comparison pane and the shared draw (`app/shared/build.py`, the opening's proof of drawing) all call it.
"""
from __future__ import annotations

import copy

from utils.engines import plot_engine_slot


def plot_render_recipe(raw: dict, plot_id: str, spec: dict) -> dict:
    """The recipe HOME hands the plot engine to draw `plot_id`: the plot entry, the recipe's `plot_defaults` and its plot engine. The one place that makes
    it: HOME's plot, the comparison pane and the opening's proof of drawing all call this."""
    return {"plots": {plot_id: copy.deepcopy(spec)}, "plot_defaults": raw.get("plot_defaults", {}), **plot_engine_slot(raw)}
