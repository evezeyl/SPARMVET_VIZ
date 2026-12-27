"""The audit steps of one recipe are never judged with another recipe (D-0712: audit steps stay with their own session).

Between the change of the recipe box and the sync that sets the steps aside, the view still holds the steps of the recipe before. A reader that applied them to the new recipe told the user
that a step of theirs "is refused: The recipe has no table or join ...", which is not true, and the line stayed in "Processing issues". A step that is really refused in its own recipe is
still told, at once and after a return.

The real HOME runs headless (`home_harness.py`). The recipe `other` has the plot id `p_table` too (two recipes may, D-0771), on the table `M`, and no table `T`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_steps_of_another_recipe.py -q
"""
from types import SimpleNamespace
from unittest import mock

import pytest
from shiny import reactive
from shiny.reactive._core import Context

from utils.table_keys import load_data_analysis_recipe
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules import plot_issue_reporter
from app.tests.audit_nodes import audit_state, filter_nodes
from app.tests.home_harness import Home, ViewWorld
from app.tests.listed_data import list_data

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _write_other(world) -> None:
    (world.data_analysis_recipes_dir / "other.yaml").write_text(f"""id: other
info: {{ui_label: Other}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  M:
    source: {{type: local_tsv, path: {world.data_dir / "M.tsv"}}}
    null_values: []
    strip: false
    completion: {{marker: M_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: String, is_entity_id: true}}
      site: {{original_name: site, type: String}}
    tier1: {{steps: []}}
analysis_groups:
  g:
    ui_label: G
    plots:
      p_table:
        ui_label: The same plot id
        from: M
        mapping: {{x: site}}
        layers: [{{name: plotnine_geom_bar, params: {{}}}}]
""")
    list_data(world.data_analysis_recipes_dir / "other.yaml", base=world.data_dir)


class View:
    """HOME in Audit mode on `tiny` with one step at `T1:T`, the real sync run, and the recipe box moved by hand."""

    def __init__(self, tmp_path, monkeypatch, place: str = "T1:T"):
        self.world = ViewWorld(tmp_path)
        _write_other(self.world)
        sessions = mock.MagicMock(created_register=False, metadata_change=None, found_on_disk=[], skipped_registers=[])
        sessions.ensure_register.side_effect = lambda recipe_id, *a, **k: {"session_id": f"s_{recipe_id}"}
        sessions.follow_session_data.return_value = False
        nodes = filter_nodes([{"column": "score", "op": "ge", "value": 3, "dtype": "Int64", "na": "remove"}])
        self.issues = reactive.Value([])
        # HOME writes an entry of "Processing issues" after the flush; here the flush is `read`
        self.after_flush, make = [], plot_issue_reporter.make_issue_reporter
        page = SimpleNamespace(on_flushed=lambda write, once=True: self.after_flush.append(write))
        monkeypatch.setattr(plot_issue_reporter, "make_issue_reporter", lambda _session, issues, log: make(page, issues, log))
        self.home = Home(self.world, monkeypatch, view="T3", mode="audit", flags=AUDIT, subtab="subtab_p_table",
                         home_state=audit_state("p_table", nodes, place=place), session_manager=sessions, issues=self.issues)
        self.sync()

    def choose(self, recipe: str) -> None:
        """The recipe box and the open recipe change; the sync has not run yet."""
        self.home.inputs["data_analysis_recipe_id"] = recipe
        self.home.cfg = load_data_analysis_recipe(self.world.data_analysis_recipes_dir / f"{recipe}.yaml").config

    def sync(self) -> None:
        with reactive.isolate():
            self.home.effects["_sync_session_provenance"]()

    def read(self) -> tuple[int, int]:
        """(rows of the data preview, rows handed to the drawing of `p_table`): the two places that report an audit step that cannot run."""
        with reactive.isolate():
            shown = self.home.outputs["home_data_preview"]().data
        self.home.drawn.pop("p_table", None)
        with reactive.isolate():
            self.home.outputs["plot_group_p_table"]()
        while self.after_flush:
            self.after_flush.pop(0)()
        drawn = self.home.drawn.get("p_table")
        return shown.shape[0], (0 if drawn is None else drawn.height)

    def told(self) -> list[str]:
        with reactive.isolate():
            return [str(i) for i in self.issues.get() if "is refused" in str(i)]

    def forget_what_was_told(self) -> None:
        with reactive.isolate():
            self.issues.set([])


def test_the_steps_of_the_recipe_before_are_not_judged_with_the_recipe_chosen_now(tmp_path, monkeypatch):
    view = View(tmp_path, monkeypatch)
    before = view.read()
    view.choose("other")
    assert view.read() == (5, 5), "the recipe chosen now shows its own table M, whole"
    assert view.told() == []
    view.sync()
    assert view.read() == (5, 5) and view.told() == []
    view.choose("tiny")
    view.read()      # before the sync of the return: the view holds no step of another recipe to judge
    view.sync()
    assert before == (2, 2), "the step removes 2 of the 4 rows of T"
    assert view.read() == before, "the step is back and removes its rows"
    assert view.told() == []


def test_a_step_refused_in_its_own_recipe_is_told_at_once_and_again_after_a_return(tmp_path, monkeypatch):
    view = View(tmp_path, monkeypatch, place="T1:Gone")      # a table the recipe does not have: refused in its own recipe
    view.read()
    assert view.told(), "told at once"
    view.forget_what_was_told()
    view.choose("other")
    view.read()
    view.sync()
    view.read()
    assert view.told() == []
    view.choose("tiny")
    view.sync()
    view.read()
    assert view.told(), "told again after the return"


def test_a_reader_that_answered_nothing_before_the_sync_is_drawn_again_by_the_sync(tmp_path, monkeypatch):
    """Which recipe the steps of the view belong to is a plain value that the sync writes: a reader that asked before the sync hears of the sync through `home_state` only
    (`_steps_are_open`). Without that, the badge of a plot that was drawn between the choice of the recipe and the sync would stay empty."""
    view = View(tmp_path, monkeypatch)
    view.choose("other")
    reader, drawn_again = Context(), []
    with reader():
        view.home.outputs["plot_badge_p_table"]()
    reader.on_invalidate(lambda: drawn_again.append(True))
    assert drawn_again == []
    view.sync()
    assert drawn_again, "the sync does not tell the reader that the steps in the view are now those of the open recipe"
