"""Every plot component has a one-line summary and every wrapped plotnine object has help (BP-S11b, D-1154)."""
import pytest

import viz_factory  # noqa: F401  (registers every component and writes the summaries)
from viz_factory.registry import COMPONENT_SCHEMAS, PLOT_COMPONENTS
from viz_factory.summaries import SUMMARIES, engine_help_of_component


def test_every_registered_component_has_a_one_line_summary():
    for name in PLOT_COMPONENTS:
        summary = COMPONENT_SCHEMAS[name].get("summary", "")
        assert summary.strip(), f"{name} has no summary"
        assert "\n" not in summary and len(summary) <= 140, f"{name}: a summary is one short line"


def test_no_summary_is_written_for_a_component_that_does_not_exist():
    assert set(SUMMARIES) == set(PLOT_COMPONENTS)


@pytest.mark.parametrize("name", sorted(PLOT_COMPONENTS))
def test_the_engine_help_of_every_wrapped_component_resolves(name):
    help_of = engine_help_of_component(name)
    if COMPONENT_SCHEMAS[name].get("wraps"):
        assert help_of["engine_help"].strip(), f"{name} wraps a plotnine object but its help is empty"
    assert help_of["summary"] and help_of["description"]


def test_the_engine_help_of_every_component_resolves():
    """One test over the whole registry: a component that wraps a plotnine object has its help; the few that wrap none say so (`wraps` is empty)."""
    assert len(PLOT_COMPONENTS) >= 261
    no_wrap = sorted(name for name in PLOT_COMPONENTS if not COMPONENT_SCHEMAS[name].get("wraps"))
    empty = [name for name in PLOT_COMPONENTS if name not in no_wrap and not engine_help_of_component(name)["engine_help"].strip()]
    assert empty == [], f"no engine help for: {empty}"
    assert no_wrap == ["modif_stat_identity", "step_facet_labeller", "step_facet_margins", "step_facet_scales", "step_facet_space"]
    assert all(engine_help_of_component(name)["engine_help"] == "" for name in no_wrap)
