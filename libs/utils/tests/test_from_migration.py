"""The migration of recipes to the `from:` form (FROM-KEYWORD-FORMAT slice S3; DESIGN.md sections 11.1, 11.3 to 11.5).

`utils.from_migration.migrate_recipe` takes the text of a recipe in the form before `from:` and the reviewed mapping, and returns the new text of every file that
changes; nothing is written there. Each test names the rule it holds. The table of old component names is handed in by the caller (utils may not import
viz_factory), so the tests that need the real one are in `app/tests/test_migrate_from_keyword.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_from_migration.py -q
"""
import json
import re
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest
import yaml

from utils.from_migration import migrate_recipe
from utils.recipe_check import check_recipe

OLD_NAMES = {"geom_col": "plotnine_geom_col", "theme_bw": "modif_theme_bw", "labs": "plotnine_labs",
             "coord_lims": "plotnine_coord_cartesian", "step_coord_lims": "plotnine_coord_cartesian"}

HEAD = """\
id: t
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
info:
  ui_label: T
  contact: x
  description: a small recipe for the tests
"""


def table(name: str, extra: str = "") -> str:
    return f"""\
  {name}:
    ui_label: {name}
    description: one row per k
    source:
      type: local_tsv
    null_values: []
    strip: true
    input_fields:
      k:
        original_name: k
        type: String
      v:
        original_name: v
        type: Int64
    tier1:
      steps: []
{extra}"""


def recipe(joins: str, plots: str, tables=("A", "B"), plot_defaults: str = "") -> str:
    return (HEAD + plot_defaults + "data_schemas:\n" + "".join(table(t) for t in tables)
            + "joins:\n" + joins + "analysis_groups:\n  g:\n    ui_label: G\n    description: g\n    plots:\n" + plots)


JOIN = """\
  J:
    ui_label: J
    description: both tables joined
    ingredients:
      - dataset_id: A   # the first table is the base
      - dataset_id: B
    tier1:
      steps: []
"""

JOIN_WITH_T2 = JOIN + """\
    tier2:
      steps:
        # keep the first line per k
        - action: polars_unique
          subset: [k]
          maintain_order: true
"""

PLOT = """\
      p1:
        ui_label: P1
        description: p
        target_dataset: J
        mapping: {x: k, y: v}
        layers:
          - name: geom_col
          - name: labs
            params: {title: t}
        theme: theme_bw
"""

PLOT_T3 = PLOT.replace("        mapping:", """        tier3:
          steps:
            - action: polars_head
              n: 3
            - action: polars_sort
              by: [k]
              maintain_order: true
        mapping:""")

PLOT_P2_T3 = PLOT_T3.replace("p1:", "p2:").replace("P1", "P2")


def run(tmp_path: Path, text: str, mapping=None, old=OLD_NAMES, replacements=None, name: str = "t.yaml"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    out = migrate_recipe(path, mapping, old, replacements)
    return out, out.files.get(path, text), path


def loaded(text: str) -> dict:
    return yaml.safe_load(text)


class TestJoinsAndPlots:
    """11.1: a joined table reads `from:`; a plot reads `from:` and holds no `target_dataset`."""

    def test_ingredients_become_from_in_the_same_order_and_the_comment_stays(self, tmp_path):
        out, text, _ = run(tmp_path, recipe(JOIN, PLOT))
        assert out.refused is None
        assert loaded(text)["joins"]["J"]["from"] == ["A", "B"]
        assert "ingredients" not in text
        assert "# the first table is the base" in text or "# the first table" in text    # the comment is not lost

    def test_the_order_of_the_ingredients_is_kept_when_reversed(self, tmp_path):
        _, text, _ = run(tmp_path, recipe(JOIN.replace("A   #", "B   #").replace("dataset_id: B\n", "dataset_id: A\n", 1), PLOT))
        assert loaded(text)["joins"]["J"]["from"][0] == "B"

    def test_a_plot_of_a_table_with_no_tier_two_reads_the_table(self, tmp_path):
        _, text, _ = run(tmp_path, recipe(JOIN, PLOT))
        plot = loaded(text)["analysis_groups"]["g"]["plots"]["p1"]
        assert plot["from"] == "J" and "target_dataset" not in plot and "tier3" not in plot

    def test_the_result_passes_the_checker(self, tmp_path):
        _, text, _ = run(tmp_path, recipe(JOIN, PLOT))
        assert check_recipe(loaded(text)).problems == []

    def test_a_table_that_is_not_a_table_of_the_recipe_is_refused(self, tmp_path):
        out, text, path = run(tmp_path, recipe(JOIN, PLOT.replace("target_dataset: J", "target_dataset: Nope")))
        assert out.refused and "Nope" in out.refused and out.files == {}


class TestNamedPlaces:
    """11.3: the tier 2 of a table and the tier 3 of a plot become named places; the names come from the mapping and are never guessed."""

    MAPPING_T2 = {"places": {"unique_per_k": {"kind": "named_t2", "table": "J", "ui_label": "One line per k", "from": "J",
                                              "take": {"tier2_of": "J"}}}}

    def test_a_tier_two_without_a_name_is_refused_with_the_reason(self, tmp_path):
        out, _, _ = run(tmp_path, recipe(JOIN_WITH_T2, PLOT))
        assert out.refused and "needs a name" in out.refused and out.files == {}
        assert out.unnamed and "J" in out.unnamed[0]

    def test_a_tier_two_becomes_a_named_t2_written_inside_its_table_with_its_comment(self, tmp_path):
        out, text, _ = run(tmp_path, recipe(JOIN_WITH_T2, PLOT), self.MAPPING_T2)
        assert out.refused is None
        t2 = loaded(text)["joins"]["J"]["tier2"]
        assert list(t2) == ["unique_per_k"]
        assert t2["unique_per_k"]["ui_label"] == "One line per k" and t2["unique_per_k"]["from"] == "J"
        assert t2["unique_per_k"]["steps"][0]["action"] == "polars_unique"
        assert "# keep the first line per k" in text

    def test_a_plot_with_no_steps_reads_the_named_t2_of_its_table(self, tmp_path):
        _, text, _ = run(tmp_path, recipe(JOIN_WITH_T2, PLOT), self.MAPPING_T2)
        assert loaded(text)["analysis_groups"]["g"]["plots"]["p1"]["from"] == "unique_per_k"

    def test_the_result_with_a_named_t2_passes_the_checker(self, tmp_path):
        _, text, _ = run(tmp_path, recipe(JOIN_WITH_T2, PLOT), self.MAPPING_T2)
        assert check_recipe(loaded(text)).problems == []

    def test_a_tier_two_with_no_steps_is_not_written(self, tmp_path):
        text_in = recipe(JOIN + "    tier2:\n      steps: []\n", PLOT)
        _, text, _ = run(tmp_path, text_in)
        assert "tier2" not in loaded(text)["joins"]["J"]               # D-1419: a tier with no steps is not written

    MAPPING_T3 = {"places": {"top_k": {"kind": "named_t2", "table": "J", "ui_label": "Top three by k", "from": "J", "take": {"plot": "p1"}}},
                  "plots": {"p1": {"from": "top_k"}}}

    def test_the_own_steps_of_a_plot_go_into_a_named_t2_when_the_table_has_no_tier_two(self, tmp_path):
        out, text, _ = run(tmp_path, recipe(JOIN, PLOT_T3), self.MAPPING_T3)
        assert out.refused is None
        data = loaded(text)
        assert [s["action"] for s in data["joins"]["J"]["tier2"]["top_k"]["steps"]] == ["polars_head", "polars_sort"]
        plot = data["analysis_groups"]["g"]["plots"]["p1"]
        assert plot["from"] == "top_k" and "tier3" not in plot and "target_dataset" not in plot
        assert check_recipe(data).problems == []

    def test_the_own_steps_of_a_plot_with_no_name_in_the_mapping_are_refused(self, tmp_path):
        out, _, _ = run(tmp_path, recipe(JOIN, PLOT_T3))
        assert out.refused and "p1" in out.refused and out.unnamed

    def test_the_own_steps_go_into_a_named_t3_when_the_table_has_a_tier_two(self, tmp_path):
        mapping = {"places": {**self.MAPPING_T2["places"],
                              "top_k": {"kind": "named_t3", "table": "J", "ui_label": "Top three", "from": "unique_per_k", "take": {"plot": "p1"}}},
                   "plots": {"p1": {"from": "top_k"}}}
        out, text, _ = run(tmp_path, recipe(JOIN_WITH_T2, PLOT_T3), mapping)
        assert out.refused is None
        data = loaded(text)
        assert data["joins"]["J"]["tier3"]["top_k"]["from"] == "unique_per_k"
        assert check_recipe(data).problems == []

    def test_a_mapping_that_misses_a_step_of_a_plot_is_refused(self, tmp_path):
        mapping = {"places": {"top_k": {"kind": "named_t2", "table": "J", "ui_label": "x", "from": "J", "take": {"plot": "p1", "steps": [1]}}},
                   "plots": {"p1": {"from": "top_k"}}}
        out, _, _ = run(tmp_path, recipe(JOIN, PLOT_T3), mapping)
        assert out.refused                                              # step 2 has no place: nothing is dropped silently

    def test_the_shared_steps_of_two_plots_are_written_once_only_when_they_are_the_same(self, tmp_path):
        two = PLOT_T3 + PLOT_P2_T3
        mapping = {"places": {
            "shared_head": {"kind": "named_t2", "table": "J", "ui_label": "Head", "from": "J", "take": {"plot": "p1", "steps": [1]}, "same_as": {"plot": "p2", "steps": [1]}},
            "p1_sorted": {"kind": "named_t3", "table": "J", "ui_label": "P1 sorted", "from": "shared_head", "take": {"plot": "p1", "steps": [2]}},
            "p2_sorted": {"kind": "named_t3", "table": "J", "ui_label": "P2 sorted", "from": "shared_head", "take": {"plot": "p2", "steps": [2]}}},
            "plots": {"p1": {"from": "p1_sorted"}, "p2": {"from": "p2_sorted"}}}
        out, text, _ = run(tmp_path, recipe(JOIN, two), mapping)
        assert out.refused is None
        data = loaded(text)
        assert data["joins"]["J"]["tier2"]["shared_head"]["steps"][0]["action"] == "polars_head"
        assert set(data["joins"]["J"]["tier3"]) == {"p1_sorted", "p2_sorted"}
        assert check_recipe(data).problems == []
        different = two.replace("n: 3", "n: 3", 1).replace("p2:", "p2:", 1)
        different = different.replace("              n: 3\n", "              n: 4\n").replace("              n: 4\n", "              n: 3\n", 1)
        out2, _, _ = run(tmp_path, recipe(JOIN, different), mapping, name="t2.yaml")
        assert out2.refused and "not the same" in out2.refused           # D-1469: written once only when the steps are equal

    def test_every_repeat_is_listed_and_a_repeat_the_mapping_does_not_name_stays_two(self, tmp_path):
        two = PLOT_T3 + PLOT_P2_T3
        mapping = {"places": {
            "p1_steps": {"kind": "named_t2", "table": "J", "ui_label": "P1 steps", "from": "J", "take": {"plot": "p1"}},
            "p2_steps": {"kind": "named_t2", "table": "J", "ui_label": "P2 steps", "from": "J", "take": {"plot": "p2"}}},
            "plots": {"p1": {"from": "p1_steps"}, "p2": {"from": "p2_steps"}}}
        out, text, _ = run(tmp_path, recipe(JOIN, two), mapping)
        assert out.refused is None
        assert any("same step" in r for r in out.repeats)
        assert set(loaded(text)["joins"]["J"]["tier2"]) == {"p1_steps", "p2_steps"}     # not merged: the mapping did not name it


class TestIncludes:
    """The tier and plot files that a recipe includes are rewritten with the recipe; a file that two places share is not guessed."""

    def test_an_included_tier_two_file_gets_its_header_and_the_recipe_includes_the_whole_entry(self, tmp_path):
        (tmp_path / "t2.yaml").write_text("# the first line of the file\nsteps:\n  # keep one\n  - action: polars_unique\n    subset: [k]\n    maintain_order: true\n", encoding="utf-8")
        join = JOIN + "    tier2: !include 't2.yaml'\n"
        mapping = TestNamedPlaces.MAPPING_T2
        out, text, path = run(tmp_path, recipe(join, PLOT), mapping)
        assert out.refused is None
        new_file = out.files[tmp_path / "t2.yaml"]
        entry = loaded(new_file)
        assert entry["ui_label"] == "One line per k" and entry["from"] == "J" and entry["steps"][0]["action"] == "polars_unique"
        assert "# the first line of the file" in new_file and "# keep one" in new_file
        assert "!include 't2.yaml'" in text and "!include !include" not in text
        for fp, new in out.files.items():
            fp.write_text(new, encoding="utf-8")
        assert loaded_with_includes(tmp_path, text)["joins"]["J"]["tier2"]["unique_per_k"]["from"] == "J"

    def test_a_tier_file_shared_by_two_tables_is_refused(self, tmp_path):
        (tmp_path / "t2.yaml").write_text("steps:\n  - action: polars_unique\n    subset: [k]\n", encoding="utf-8")
        j2 = JOIN.replace("  J:", "  K:") + "    tier2: !include 't2.yaml'\n"
        join = JOIN + "    tier2: !include 't2.yaml'\n" + j2
        mapping = {"places": {"one": {"kind": "named_t2", "table": "J", "ui_label": "one", "from": "J", "take": {"tier2_of": "J"}},
                              "two": {"kind": "named_t2", "table": "K", "ui_label": "two", "from": "K", "take": {"tier2_of": "K"}}}}
        out, _, _ = run(tmp_path, recipe(join, PLOT), mapping)
        assert out.refused and "t2.yaml" in out.refused and out.files == {}


def loaded_with_includes(folder: Path, text: str) -> dict:
    class Loader(yaml.SafeLoader):
        pass
    Loader.add_constructor("!include", lambda ld, node: yaml.safe_load((folder / ld.construct_scalar(node)).read_text(encoding="utf-8")))
    return yaml.load(text, Loader)


class TestMergeOfJoins:
    """11.3 and D-1462, D-1522: two joins with the same first level and tables are merged only when the mapping names them."""

    TWO_JOINS = JOIN + JOIN.replace("  J:", "  K:") + ""
    MAP = {"join_merges": [{"tables": ["J", "K"], "into": "JK", "ui_label": "Both", "description": "d", "why": "same first level"}]}

    def plots(self):
        return PLOT + PLOT.replace("p1:", "p2:").replace("target_dataset: J", "target_dataset: K")

    def test_the_repeat_is_listed_and_without_the_mapping_the_two_tables_stay(self, tmp_path):
        out, text, _ = run(tmp_path, recipe(self.TWO_JOINS, self.plots()))
        assert out.refused is None and set(loaded(text)["joins"]) == {"J", "K"}
        assert any("J" in r and "K" in r for r in out.repeats)

    def test_the_mapping_merges_the_two_into_one_with_the_given_name_and_the_plots_follow(self, tmp_path):
        out, text, _ = run(tmp_path, recipe(self.TWO_JOINS, self.plots()), self.MAP)
        assert out.refused is None
        data = loaded(text)
        assert set(data["joins"]) == {"JK"} and data["joins"]["JK"]["from"] == ["A", "B"] and data["joins"]["JK"]["ui_label"] == "Both"
        assert data["joins"]["JK"]["why"] == "same first level"
        assert {p["from"] for p in data["analysis_groups"]["g"]["plots"].values()} == {"JK"}
        assert check_recipe(data).problems == []

    def test_a_merge_of_two_tables_with_a_different_first_level_is_refused(self, tmp_path):
        other = self.TWO_JOINS.replace("  K:\n    ui_label: J\n    ingredients:", "  K:\n    ui_label: J\n    ingredients:", 1)
        other = other[:other.rindex("      steps: []")] + "      steps:\n        - action: polars_head\n          n: 2\n"
        out, _, _ = run(tmp_path, recipe(other, self.plots()), self.MAP)
        assert out.refused and "tier1" in out.refused

    def test_a_merge_of_two_tables_that_read_different_tables_is_refused(self, tmp_path):
        other = self.TWO_JOINS.replace("      - dataset_id: B\n    tier1:\n      steps: []\n", "      - dataset_id: A\n    tier1:\n      steps: []\n", 2)
        other = JOIN + JOIN.replace("  J:", "  K:").replace("dataset_id: B", "dataset_id: A")
        out, _, _ = run(tmp_path, recipe(other, self.plots()), self.MAP)
        assert out.refused


class TestComponents:
    """11.1: the old name of a component is replaced by its new name, from the one table handed in; the typed values keep plotnine's own names (D-0214)."""

    def test_layer_names_and_the_plot_theme_are_renamed(self, tmp_path):
        _, text, _ = run(tmp_path, recipe(JOIN, PLOT))
        plot = loaded(text)["analysis_groups"]["g"]["plots"]["p1"]
        assert [layer["name"] for layer in plot["layers"]] == ["plotnine_geom_col", "plotnine_labs"]
        assert plot["theme"] == "modif_theme_bw"

    @pytest.mark.parametrize("old,new", sorted(OLD_NAMES.items()))
    def test_every_old_name_of_the_table_is_replaced(self, tmp_path, old, new):
        plot = PLOT.replace("geom_col", old)
        _, text, _ = run(tmp_path, recipe(JOIN, plot))
        names = [layer["name"] for layer in loaded(text)["analysis_groups"]["g"]["plots"]["p1"]["layers"]]
        assert new in names and old not in names or old == new

    def test_plot_defaults_are_renamed(self, tmp_path):
        defaults = "plot_defaults:\n  theme: theme_bw\n"
        _, text, _ = run(tmp_path, recipe(JOIN, PLOT, plot_defaults=defaults))
        assert loaded(text)["plot_defaults"]["theme"] == "modif_theme_bw"

    def test_a_typed_value_keeps_its_name_and_its_arguments(self, tmp_path):
        plot = PLOT.replace("        theme: theme_bw\n", "        theme: theme_bw\n        extra:\n          name: element_text\n          params: {size: 9}\n")
        _, text, _ = run(tmp_path, recipe(JOIN, plot))
        assert loaded(text)["analysis_groups"]["g"]["plots"]["p1"]["extra"] == {"name": "element_text", "params": {"size": 9}}

    def test_a_name_that_is_not_in_the_table_is_left_alone(self, tmp_path):
        _, text, _ = run(tmp_path, recipe(JOIN, PLOT.replace("geom_col", "plotnine_geom_col")))
        assert "plotnine_geom_col" in text and "plotnine_plotnine" not in text

    def test_a_replacement_with_other_defaults_writes_the_explicit_arguments(self, tmp_path):
        plot = PLOT.replace("          - name: geom_col\n", "          - name: geom_col\n            params:\n              width: 0.5\n")
        replacements = {"geom_col": {"alpha": 1}}
        _, text, _ = run(tmp_path, recipe(JOIN, plot), replacements=replacements)
        layer = loaded(text)["analysis_groups"]["g"]["plots"]["p1"]["layers"][0]
        assert layer["name"] == "plotnine_geom_col" and layer["params"] == {"width": 0.5, "alpha": 1}      # what the old default did stays, what the user wrote wins

    def test_a_replacement_into_params_written_in_flow_style_is_refused_not_guessed(self, tmp_path):
        plot = PLOT.replace("          - name: geom_col\n", "          - name: geom_col\n            params: {width: 0.5}\n")
        out, _, _ = run(tmp_path, recipe(JOIN, plot), replacements={"geom_col": {"alpha": 1}})
        assert out.refused and "params" in out.refused and out.files == {}

    def test_a_replacement_adds_the_arguments_when_there_were_none(self, tmp_path):
        _, text, _ = run(tmp_path, recipe(JOIN, PLOT), replacements={"geom_col": {"alpha": 1}})
        assert loaded(text)["analysis_groups"]["g"]["plots"]["p1"]["layers"][0]["params"] == {"alpha": 1}


class TestSafety:
    def test_a_second_run_changes_nothing(self, tmp_path):
        mapping = TestNamedPlaces.MAPPING_T2
        out, text, path = run(tmp_path, recipe(JOIN_WITH_T2, PLOT), mapping)
        path.write_text(text, encoding="utf-8")
        again = migrate_recipe(path, mapping, OLD_NAMES)
        assert again.refused is None and again.files == {}

    def test_a_second_run_with_includes_changes_nothing(self, tmp_path):
        (tmp_path / "t2.yaml").write_text("steps:\n  - action: polars_unique\n    subset: [k]\n", encoding="utf-8")
        mapping = TestNamedPlaces.MAPPING_T2
        out, text, path = run(tmp_path, recipe(JOIN + "    tier2: !include 't2.yaml'\n", PLOT), mapping)
        path.write_text(text, encoding="utf-8")
        for p, t in out.files.items():
            p.write_text(t, encoding="utf-8")
        assert migrate_recipe(path, mapping, OLD_NAMES).files == {}

    def test_a_recipe_that_cannot_be_parsed_is_refused_and_nothing_is_written(self, tmp_path):
        out, _, _ = run(tmp_path, "id: t\nx: [unclosed\n")
        assert out.refused and out.files == {}

    def test_a_recipe_already_in_the_new_form_is_left_alone(self, tmp_path):
        _, text, path = run(tmp_path, recipe(JOIN, PLOT))
        path.write_text(text, encoding="utf-8")
        assert migrate_recipe(path, None, OLD_NAMES).files == {}

    def test_the_meaning_of_the_plots_is_not_changed_by_the_names_only_rewrite(self, tmp_path):
        before = loaded(recipe(JOIN, PLOT))["analysis_groups"]["g"]["plots"]["p1"]["mapping"]
        _, text, _ = run(tmp_path, recipe(JOIN, PLOT))
        assert loaded(text)["analysis_groups"]["g"]["plots"]["p1"]["mapping"] == before


# -- a recipe the tool has never seen (the reviewer's cases; Eve runs it on her own private recipe) ---------------------------

from utils import from_migration as fm
from utils import text_encoding as te


class TestUnknownRecipes:
    def test_a_join_written_in_flow_style_is_refused_not_broken(self, tmp_path):
        flow = "  J: {ui_label: J, ingredients: [{dataset_id: A}, {dataset_id: B}], tier1: {steps: []}}\n"
        out, _, _ = run(tmp_path, recipe(flow, PLOT))
        assert out.refused and "flow style" in out.refused and out.files == {}

    def test_a_table_with_a_tier_two_written_in_flow_style_is_refused(self, tmp_path):
        text = recipe(JOIN, PLOT).replace("  A:\n    ui_label: A\n", "  A:\n    ui_label: A\n    tier2: {steps: [{action: polars_head, n: 1}]}\n", 1)
        out, _, _ = run(tmp_path, text)
        assert out.refused is not None and out.files == {}

    def test_a_plot_with_own_steps_written_in_flow_style_is_refused(self, tmp_path):
        plot = "      p1: {ui_label: P1, target_dataset: J, tier3: {steps: [{action: polars_head, n: 1}]}, layers: []}\n"
        out, _, _ = run(tmp_path, recipe(JOIN, plot))
        assert out.refused and "flow style" in out.refused

    def test_a_new_text_that_does_not_parse_is_never_returned(self, tmp_path, monkeypatch):
        monkeypatch.setattr(fm.Migration, "write_joins", lambda self: self.main.edits.append((0, 0, "  broken: [unclosed\n")))
        out, _, _ = run(tmp_path, recipe(JOIN, PLOT))
        assert out.refused and "does not parse" in out.refused and out.files == {}

    def test_a_new_text_that_differs_from_the_plan_is_refused(self, tmp_path, monkeypatch):
        monkeypatch.setattr(fm.Migration, "write_plots", lambda self: None)                  # the plot would keep target_dataset
        out, _, _ = run(tmp_path, recipe(JOIN, PLOT))
        assert out.refused and "plot p1" in out.refused and out.files == {}

    def test_a_dropped_plot_is_noticed(self, tmp_path):
        path = tmp_path / "t.yaml"
        path.write_text(recipe(JOIN, PLOT + PLOT.replace("p1:", "p2:")), encoding="utf-8")
        rec = fm.Recipe(path)
        mig = fm.Migration(rec, None, OLD_NAMES, {}, fm.Outcome())
        mig.run()
        old = {p: d.text for p, d in rec.docs.items()}
        new = {p: d.result() for p, d in rec.docs.items()}
        fm.verify(rec, mig, old, new)                                                        # the real result passes
        dropped = new[path][:new[path].index("      p2:")]
        with pytest.raises(fm.NotPlaced, match="dropped"):
            fm.verify(rec, mig, old, {path: dropped})

    def test_a_dropped_step_in_a_place_is_noticed(self, tmp_path, monkeypatch):
        mapping = TestNamedPlaces.MAPPING_T3
        original = fm.Migration.source_lines

        def one_step_less(self, place, col):
            lines, include = original(self, place, col)
            return [line for line in lines if "polars_sort" not in line and "by: [k]" not in line and "maintain_order" not in line], include
        monkeypatch.setattr(fm.Migration, "source_lines", one_step_less)
        out, _, _ = run(tmp_path, recipe(JOIN, PLOT_T3), mapping)
        assert out.refused and "steps" in out.refused

    def test_a_place_with_the_name_of_a_table_is_refused(self, tmp_path):
        mapping = {"places": {"J": {"kind": "named_t2", "table": "J", "ui_label": "x", "from": "J", "take": {"tier2_of": "J"}}}}
        out, _, _ = run(tmp_path, recipe(JOIN_WITH_T2, PLOT), mapping)
        assert out.refused and "name of a table" in out.refused

    @pytest.mark.parametrize("change,word", [
        ({"kind": "named_t3", "from": "J"}, "a named T3 reads a named T2"),   # a named T3 that reads a table skips the named T2
        ({"from": "A"}, "named T2 reads its own table"),                  # a named T2 that reads another table
    ])
    def test_a_from_that_breaks_the_rules_of_the_levels_is_refused(self, tmp_path, change, word):
        entry = {"kind": "named_t2", "table": "J", "ui_label": "x", "from": "J", "take": {"tier2_of": "J"}}
        out, _, _ = run(tmp_path, recipe(JOIN_WITH_T2, PLOT), {"places": {"unique_per_k": {**entry, **change}}})
        assert out.refused and word in out.refused

    def test_a_named_t3_that_reads_a_t2_of_another_table_is_refused(self, tmp_path):
        mapping = {"places": {
            "t2a": {"kind": "named_t2", "table": "J", "ui_label": "a", "from": "J", "take": {"tier2_of": "J"}},
            "t2b": {"kind": "named_t2", "table": "K", "ui_label": "b", "from": "K", "take": {"plot": "p1"}},
            "t3": {"kind": "named_t3", "table": "J", "ui_label": "c", "from": "t2b", "take": {"plot": "p1"}}}}
        out, _, _ = run(tmp_path, recipe(JOIN_WITH_T2 + JOIN.replace("  J:", "  K:"), PLOT_T3), mapping)
        assert out.refused and "a named T3 reads a named T2 of its own table" in out.refused

    def test_own_steps_in_a_named_t2_when_the_table_has_a_tier_two_are_refused(self, tmp_path):
        mapping = {"places": {
            "t2a": {"kind": "named_t2", "table": "J", "ui_label": "a", "from": "J", "take": {"tier2_of": "J"}},
            "t2b": {"kind": "named_t2", "table": "J", "ui_label": "b", "from": "J", "take": {"plot": "p1"}}}, "plots": {"p1": {"from": "t2b"}}}
        out, _, _ = run(tmp_path, recipe(JOIN_WITH_T2, PLOT_T3), mapping)
        assert out.refused and "not a named T2" in out.refused

    def test_windows_line_ends_stay_in_every_file(self, tmp_path):
        (tmp_path / "t2.yaml").write_bytes(b"steps:\r\n  - action: polars_unique\r\n    subset: [k]\r\n")
        text = recipe(JOIN + "    tier2: !include 't2.yaml'\n", PLOT).replace("\n", "\r\n")
        path = tmp_path / "t.yaml"
        path.write_bytes(text.encode("utf-8"))
        out = migrate_recipe(path, TestNamedPlaces.MAPPING_T2, OLD_NAMES)
        assert out.refused is None and set(out.files) == {path, tmp_path / "t2.yaml"}
        for new in out.files.values():
            assert "\r\n" in new and not __import__("re").search(r"(?<!\r)\n", new)

    def test_mixed_line_ends_are_refused(self, tmp_path):
        path = tmp_path / "t.yaml"
        path.write_bytes(recipe(JOIN, PLOT).replace("\n", "\r\n", 3).encode("utf-8"))
        out = migrate_recipe(path, None, OLD_NAMES)
        assert out.refused and "line ends" in out.refused

    def test_a_comment_on_the_tier_two_line_is_never_lost_silently(self, tmp_path):
        text = recipe(JOIN_WITH_T2.replace("    tier2:\n", "    tier2:   # KEEP-ME-TIER2\n"), PLOT)
        out, new, _ = run(tmp_path, text, TestNamedPlaces.MAPPING_T2)
        assert out.refused and "KEEP-ME-TIER2" in out.refused and "line 51" in out.refused and out.files == {}

    def test_a_comment_between_tier3_and_steps_is_never_lost_silently(self, tmp_path):
        plot = PLOT_T3.replace("        tier3:\n          steps:", "        tier3:\n          # KEEP-ME-T3\n          steps:")
        out, new, _ = run(tmp_path, recipe(JOIN, plot), TestNamedPlaces.MAPPING_T3)
        assert out.refused and "KEEP-ME-T3" in out.refused and "line" in out.refused and out.files == {}

    def test_a_comment_that_the_edit_would_drop_is_named_with_its_line(self, tmp_path, monkeypatch):
        text = recipe(JOIN_WITH_T2.replace("    tier2:\n", "    tier2:   # KEEP-ME-TIER2\n"), PLOT)
        original = fm.Migration.place_text
        monkeypatch.setattr(fm.Migration, "place_text", lambda self, place, col: [l for l in original(self, place, col) if "KEEP" not in l])
        out, _, _ = run(tmp_path, text, TestNamedPlaces.MAPPING_T2)
        assert out.refused and "comment would be lost" in out.refused and "KEEP-ME-TIER2" in out.refused and "line" in out.refused


def snapshot(folder: Path) -> dict:
    """Every file under a folder with its bytes, its rights and its time of change: "byte for byte as before"."""
    return {str(p.relative_to(folder)): (p.read_bytes(), p.stat().st_mode, p.stat().st_mtime_ns) for p in sorted(folder.rglob("*")) if p.is_file()}


class Crash(BaseException):
    """The machine stops here: nothing after it runs (not an OSError, which the writer handles)."""


# Where a run can stop, for a recipe with one included file (2 files): each rename (`os.replace`) is the 1st, 2nd, ... of the run, and each folder fsync comes
# right after a rename. ("replace", 1): before the first copy is in place; ("fsync", 2): both copies made, no manifest yet; ("fsync", 3): the manifest is in
# place, no file written; ("fsync", 4): between the two files; ("fsync", 5): after the last file, the manifest still there.
STOPS = [("replace", 1), ("fsync", 1), ("replace", 2), ("fsync", 2), ("replace", 3), ("fsync", 3), ("replace", 4), ("fsync", 4), ("replace", 5), ("fsync", 5)]


def stop_at(monkeypatch, what: str, n: int) -> None:
    calls = {"n": 0}
    real = os.replace if what == "replace" else fm._fsync_folder

    def stopping(*args):
        calls["n"] += 1
        if what == "fsync":
            real(*args)
        if calls["n"] == n:
            raise Crash(f"the machine stopped at {what} {n}")
        if what == "replace":
            return real(*args)
    if what == "replace":
        monkeypatch.setattr(os, "replace", stopping)
    else:
        monkeypatch.setattr(fm, "_fsync_folder", stopping)


class TestWriting:
    """Every text is checked first; the files are written through temporary files and a manifest; an interrupted run is finished by the next."""

    def setup(self, tmp_path):
        (tmp_path / "t2.yaml").write_text("steps:\n  - action: polars_unique\n    subset: [k]\n", encoding="utf-8")
        path = tmp_path / "t.yaml"
        path.write_text(recipe(JOIN + "    tier2: !include 't2.yaml'\n", PLOT), encoding="utf-8")
        out = migrate_recipe(path, TestNamedPlaces.MAPPING_T2, OLD_NAMES)
        assert out.refused is None
        return path, out

    def test_the_included_files_come_first_and_the_recipe_last(self, tmp_path):
        path, out = self.setup(tmp_path)
        assert out.order == [tmp_path / "t2.yaml", path]

    def test_the_files_are_written_and_the_originals_kept_beside_them(self, tmp_path):
        path, out = self.setup(tmp_path)
        before = {p: p.read_text(encoding="utf-8") for p in out.order}
        fm.write_outcome(path, out.files, out.order)
        for p in out.order:
            assert p.read_text(encoding="utf-8") == out.files[p]
            assert p.with_name(p.name + fm.BACKUP_SUFFIX).read_text(encoding="utf-8") == before[p]
        assert not list(tmp_path.glob("*.tmp")) and not fm.pending_file(path).exists()

    def test_no_backup_when_not_asked(self, tmp_path):
        path, out = self.setup(tmp_path)
        fm.write_outcome(path, out.files, out.order, backup=False)
        assert not list(tmp_path.glob("*" + fm.BACKUP_SUFFIX + "*"))

    @pytest.mark.parametrize("stop", STOPS)
    def test_an_interrupted_write_is_finished_by_the_next_run(self, tmp_path, monkeypatch, stop):
        path, out = self.setup(tmp_path)
        originals = {p: p.read_bytes() for p in out.order}
        stop_at(monkeypatch, *stop)
        with pytest.raises(Crash):
            fm.write_outcome(path, out.files, out.order, originals=out.originals)
        monkeypatch.undo()
        for p in out.order:                                              # wherever it stopped: no file and no copy is half written
            assert p.read_bytes() in (out.files[p].encode("utf-8"), originals[p])
            copy = fm.backup_path(p)
            assert not copy.exists() or copy.read_bytes() == originals[p]
        if fm.pending_file(path).exists():                               # the manifest is in place: the same command finishes the first run
            assert len(fm.finish_pending(path)) == len(out.order)
        else:                                                             # stopped before the manifest: no file changed, a plain rerun writes
            assert all(p.read_bytes() == originals[p] for p in out.order)
            fm.write_outcome(path, out.files, out.order, originals=out.originals)
        for p in out.order:
            assert p.read_text(encoding="utf-8") == out.files[p]
            assert fm.backup_path(p).read_bytes() == originals[p]        # every copy is complete
        assert not fm.pending_file(path).exists() and not list(tmp_path.glob("*.tmp"))
        assert migrate_recipe(path, TestNamedPlaces.MAPPING_T2, OLD_NAMES).files == {}      # and the second run changes nothing

    def test_a_write_over_a_pending_one_is_refused(self, tmp_path):
        path, out = self.setup(tmp_path)
        fm.pending_file(path).write_text("{}", encoding="utf-8")
        with pytest.raises(fm.NotPlaced, match="interrupted"):
            fm.write_outcome(path, out.files, out.order)


import os


class TestStarterMapping:
    RECIPE = """\
id: r
data_schemas:
  S1:
    ui_label: S1
    source: {type: local_tsv}
    input_fields:
      a: {original_name: a, type: String}
    tier1:
      steps: []
analysis_groups:
  g:
    ui_label: G
    plots:
""" + "".join(f"""      p{i}:
        ui_label: P{i}
        target_dataset: S1
        tier3:
          steps:
            - action: polars_sort
              by: [a]
        layers:
          - name: geom_bar
""" for i in (1, 2, 3))

    def test_three_plots_with_the_same_steps_share_one_place_and_the_starter_migrates(self, tmp_path):
        path = tmp_path / "r.yaml"
        path.write_text(self.RECIPE, encoding="utf-8")
        text, _ = fm.starter_mapping(path, "k::r")
        mapping = yaml.safe_load(text.replace("why: ''", "why: 'x'"))["recipes"]["k::r"]
        assert len(mapping["places"]) == 1 and len(next(iter(mapping["places"].values()))["same_as"]) == 2
        out = fm.migrate_recipe(path, mapping)
        assert out.refused is None, out.refused
        assert text.count("PROPOSAL") >= 1

    def test_an_empty_why_in_a_mapping_is_refused_naming_the_place(self, tmp_path):
        path = tmp_path / "r.yaml"
        path.write_text(self.RECIPE, encoding="utf-8")
        text, _ = fm.starter_mapping(path, "k::r")
        out = fm.migrate_recipe(path, yaml.safe_load(text)["recipes"]["k::r"])
        assert out.refused and "why" in out.refused and "shared_" in out.refused


class TestSecondReview:
    """Points 1, 4 and 5 of the second review: an earlier backup, file rights, an id that YAML reads as a number."""

    def setup(self, tmp_path):
        return TestWriting().setup(tmp_path)

    def test_an_earlier_backup_refuses_the_whole_write_and_is_never_replaced_or_renamed(self, tmp_path):
        path, out = self.setup(tmp_path)
        old = path.with_name(path.name + fm.BACKUP_SUFFIX)
        old.write_text("an older original\n", encoding="utf-8")
        before = {p: p.read_text(encoding="utf-8") for p in out.order}
        with pytest.raises(fm.NotPlaced, match="exists already"):
            fm.write_outcome(path, out.files, out.order)
        assert old.read_text(encoding="utf-8") == "an older original\n"
        assert {p: p.read_text(encoding="utf-8") for p in out.order} == before               # nothing written, across the included file too
        assert not list(tmp_path.glob("*.tmp")) and not list(tmp_path.glob("*.pending"))
        assert not list(tmp_path.glob("*.before-from.*"))                                      # no numbered copy: one name only

    def test_an_earlier_backup_of_an_included_file_refuses_too(self, tmp_path):
        path, out = self.setup(tmp_path)
        (tmp_path / ("t2.yaml" + fm.BACKUP_SUFFIX)).write_text("old\n", encoding="utf-8")
        assert "t2.yaml.before-from exists" in fm.write_problem(out.files)

    def test_the_rights_of_the_original_stay_on_the_new_file_and_the_copy(self, tmp_path):
        path, out = self.setup(tmp_path)
        os.chmod(path, 0o600)
        os.chmod(tmp_path / "t2.yaml", 0o640)
        fm.write_outcome(path, out.files, out.order)
        assert (path.stat().st_mode & 0o777) == 0o600 and (tmp_path / "t2.yaml").stat().st_mode & 0o777 == 0o640
        assert (path.with_name(path.name + fm.BACKUP_SUFFIX).stat().st_mode & 0o777) == 0o600

    def test_a_read_only_file_is_refused_plainly_and_nothing_is_written(self, tmp_path):
        path, out = self.setup(tmp_path)
        before = {p: p.read_text(encoding="utf-8") for p in out.order}
        os.chmod(tmp_path / "t2.yaml", 0o444)
        try:
            if os.access(tmp_path / "t2.yaml", os.W_OK):
                pytest.skip("this account ignores file rights")
            with pytest.raises(fm.NotPlaced, match="read-only"):
                fm.write_outcome(path, out.files, out.order)
            assert {p: p.read_text(encoding="utf-8") for p in out.order} == before and not list(tmp_path.glob("*.tmp"))
        finally:
            os.chmod(tmp_path / "t2.yaml", 0o644)

    def test_a_disk_error_before_the_manifest_leaves_the_folder_as_it_was_and_no_blocker(self, tmp_path, monkeypatch):
        path, out = self.setup(tmp_path)
        before = snapshot(tmp_path)
        real = os.replace
        monkeypatch.setattr(os, "replace", lambda a, b: (_ for _ in ()).throw(OSError(28, "No space left on device")))
        with pytest.raises(fm.NotPlaced, match="No space left on device"):
            fm.write_outcome(path, out.files, out.order)
        assert snapshot(tmp_path) == before                                                    # byte for byte, no copy, no temporary file, no manifest
        monkeypatch.setattr(os, "replace", real)
        fm.write_outcome(path, out.files, out.order)
        assert path.read_text(encoding="utf-8") == out.files[path]

    NUMERIC = TestStarterMapping.RECIPE.replace("p1:", "'1':").replace("p2:", "'2':").replace("p3:", "'3':")
    UNQUOTED = NUMERIC.replace("'", "")

    def test_the_starter_for_a_numeric_plot_id_reads_back_as_the_same_ids(self, tmp_path):
        path = tmp_path / "r.yaml"
        path.write_text(self.NUMERIC, encoding="utf-8")
        text, _ = fm.starter_mapping(path, "k::r")
        mapping = yaml.safe_load(text.replace("why: ''", "why: 'x'"))["recipes"]["k::r"]
        assert set(mapping["plots"]) == {"1", "2", "3"}
        out = fm.migrate_recipe(path, mapping)
        assert out.refused is None, out.refused
        assert "'1':" in out.files[path] and "from: " in out.files[path]

    def test_a_plot_id_that_yaml_reads_as_a_number_is_refused_with_the_right_message(self, tmp_path):
        path = tmp_path / "r.yaml"
        path.write_text(self.UNQUOTED, encoding="utf-8")
        out = fm.migrate_recipe(path, None)
        assert out.refused and "plot id 1" in out.refused and "quotes" in out.refused
        with pytest.raises(fm.NotPlaced, match="plot id 1"):
            fm.starter_mapping(path, "k::r")

    def test_a_number_written_without_quotes_in_the_mapping_is_refused_with_the_fix(self, tmp_path):
        path = tmp_path / "r.yaml"
        path.write_text(self.NUMERIC, encoding="utf-8")
        text, _ = fm.starter_mapping(path, "k::r")
        bad = yaml.safe_load(text.replace("why: ''", "why: 'x'").replace('"1":', "1:"))["recipes"]["k::r"]
        out = fm.migrate_recipe(path, bad)
        assert out.refused and "quotes" in out.refused and "1" in out.refused


class TestMappingShape:
    """Point 2: a mistyped id or key in the mapping is refused naming it, never ignored."""

    def test_a_plot_the_recipe_does_not_hold_is_refused(self, tmp_path):
        path = tmp_path / "r.yaml"
        path.write_text(recipe(JOIN, PLOT), encoding="utf-8")
        out = fm.migrate_recipe(path, {"plots": {"nope": {"from": "A"}}})
        assert out.refused and "nope" in out.refused

    def test_an_unknown_key_a_missing_field_and_an_unknown_table_are_refused(self, tmp_path):
        path = tmp_path / "r.yaml"
        path.write_text(recipe(JOIN, PLOT), encoding="utf-8")
        assert "placs" in fm.migrate_recipe(path, {"placs": {}}).refused
        assert "`kind` is missing" in fm.migrate_recipe(path, {"places": {"x": {"table": "J"}}}).refused
        bad = {"places": {"x": {"kind": "named_t2", "table": "J", "ui_label": "u", "from": "J", "take": {"tier2_of": "Typo"}}}}
        assert "Typo" in fm.migrate_recipe(path, bad).refused

    def test_an_entry_that_is_not_a_mapping_is_refused(self, tmp_path):
        path = tmp_path / "r.yaml"
        path.write_text(recipe(JOIN, PLOT), encoding="utf-8")
        assert "not a mapping" in fm.migrate_recipe(path, ["a list"]).refused


class TestNoTextIsLost:
    """Every text a recipe maker wrote (description, why, comment, ui_label, info, labels, meaning, # comments), in the main file and in an included file, on a table,
    a join and a tier that is moved, is in the new text, or is listed as not carried over, or the recipe is refused: never dropped silently."""

    def uniq(self, text: str) -> str:
        return text

    def recipe_text(self) -> str:
        join = lambda name: f"""\
  {name}:
    ui_label: UQ-label-join-{name}
    description: UQ-description-join-{name}
    why: UQ-why-shared
    # UQ-hash-join-{name}
    ingredients:
      - dataset_id: A   # UQ-hash-ingredient-{name}
      - dataset_id: B
    labels:
      k{name}: UQ-labels-{name}
    completion:
      marker: m
      meaning: UQ-meaning-shared
    tier1:
      steps: []
    tier2: !include t2_{name}.yaml
"""
        text = HEAD.replace("a small recipe for the tests", "UQ-info-description") + "data_schemas:\n"
        text += "".join(table(t).replace("one row per k", f"UQ-description-source-{t}").replace(f"ui_label: {t}", f"ui_label: UQ-label-source-{t}") for t in ("A", "B"))
        text += "joins:\n" + join("J") + join("K")
        text += """\
analysis_groups:
  g:
    ui_label: UQ-label-group
    description: UQ-description-group
    plots:
      p1:
        ui_label: UQ-label-plot-p1
        description: UQ-description-plot-p1
        # UQ-hash-plot-p1
        target_dataset: J
        mapping: {x: k, y: v}
        layers:
          - name: geom_col
      p2:
        ui_label: UQ-label-plot-p2
        target_dataset: K
        tier3:
          steps:
            - action: polars_head
              n: 3
              comment: UQ-comment-step-p2
        mapping: {x: k, y: v}
        layers:
          - name: geom_col
"""
        return text

    def setup(self, tmp_path):
        for name in ("J", "K"):
            (tmp_path / f"t2_{name}.yaml").write_text(
                f"# UQ-hash-tier-{name}\nsteps:\n  - action: polars_unique\n    subset: [k]\n    comment: UQ-comment-step-{name}\n", encoding="utf-8")
        path = tmp_path / "t.yaml"
        path.write_text(self.recipe_text(), encoding="utf-8")
        return path

    PLACES = {"places": {
        "j_prepared": {"kind": "named_t2", "table": "J", "ui_label": "J prepared", "from": "J", "take": {"tier2_of": "J"}},
        "k_prepared": {"kind": "named_t2", "table": "K", "ui_label": "K prepared", "from": "K", "take": {"tier2_of": "K"}},
        "k_head": {"kind": "named_t3", "table": "K", "ui_label": "K head", "from": "k_prepared", "take": {"plot": "p2"}},
    }, "plots": {"p2": {"from": "k_head"}}}

    def every_text(self, path: Path):
        found = []
        for p in sorted(path.parent.glob("*.yaml")):
            found += re.findall(r"UQ-[A-Za-z0-9-]+", p.read_text(encoding="utf-8"))
        return set(found)

    def test_when_nothing_is_merged_every_text_is_in_the_new_files(self, tmp_path):
        path = self.setup(tmp_path)
        before = self.every_text(path)
        assert len(before) >= 20
        out = migrate_recipe(path, self.PLACES, OLD_NAMES)
        assert out.refused is None, out.refused
        assert out.not_carried == []
        for target, text in out.files.items():
            target.write_text(text, encoding="utf-8")
        assert self.every_text(path) == before

    def test_when_two_joins_are_merged_what_is_dropped_is_listed_by_name_and_nothing_else_is(self, tmp_path):
        path = self.setup(tmp_path)
        before = self.every_text(path)
        places = {"places": {
            "j_prepared": {"kind": "named_t2", "table": "JK", "ui_label": "J prepared", "from": "JK", "take": {"tier2_of": "J"}},
            "k_prepared": {"kind": "named_t2", "table": "JK", "ui_label": "K prepared", "from": "JK", "take": {"tier2_of": "K"}},
            "k_head": {"kind": "named_t3", "table": "JK", "ui_label": "K head", "from": "k_prepared", "take": {"plot": "p2"}}},
            "plots": {"p2": {"from": "k_head"}},
            "join_merges": [{"tables": ["J", "K"], "into": "JK", "ui_label": "UQ-merged-label", "description": "UQ-merged-description"}]}
        out = migrate_recipe(path, places, OLD_NAMES)
        assert out.refused is None, out.refused
        for target, text in out.files.items():
            target.write_text(text, encoding="utf-8")
        gone = before - self.every_text(path)
        assert gone, "the merge replaces the label and description of both tables: they must be gone and listed"
        for text in gone:
            assert any(text in line for line in out.not_carried), f"{text} was dropped without being listed"
        assert any("UQ-hash-join-K" in line for line in out.not_carried)                                  # a comment of the merged-away table is named too
        assert not any("UQ-comment-step" in line or "UQ-hash-tier" in line for line in out.not_carried)    # the texts of the tiers are carried

    def test_a_text_that_the_edit_drops_is_refused_naming_the_file_line_and_text(self, tmp_path, monkeypatch):
        path = self.setup(tmp_path)
        real = fm.Doc.result
        monkeypatch.setattr(fm.Doc, "result", lambda self: real(self).replace("description: UQ-description-group", "") if self.edits else real(self))
        out = migrate_recipe(path, self.PLACES, OLD_NAMES)
        assert out.refused and "UQ-description-group" in out.refused and "line" in out.refused


class TestThirdReviewInterrupted:
    """B1 and B2 of the third review: after an interrupted run a file changed since is never overwritten, and a copy is complete or absent. Every file is
    checked by content (sha256); after every refusal the folder is byte for byte as before."""

    def interrupted(self, tmp_path, monkeypatch, stop=("fsync", 4)):
        """A run stopped between the two files (default): the included file is written, the recipe still holds its original."""
        path, out = TestWriting().setup(tmp_path)
        originals = {p: p.read_bytes() for p in out.order}
        stop_at(monkeypatch, *stop)
        with pytest.raises(Crash):
            fm.write_outcome(path, out.files, out.order, originals=out.originals)
        monkeypatch.undo()
        return path, out, originals

    @pytest.mark.parametrize("stop", [("fsync", 3), ("fsync", 4), ("fsync", 5)])
    def test_a_restored_and_edited_file_is_never_overwritten_and_the_refusal_names_it(self, tmp_path, monkeypatch, stop):
        path, out, originals = self.interrupted(tmp_path, monkeypatch, stop)
        assert fm.pending_file(path).exists()
        for p in out.order:                                               # "Going back": every copy restored by hand, then one line added
            shutil.copyfile(fm.backup_path(p), p)
        path.write_bytes(originals[path] + b"# my own line\n")
        before = snapshot(tmp_path)
        problem = fm.pending_problem(path)
        assert problem and path.name in problem and "changed after the interrupted run" in problem
        with pytest.raises(fm.NotPlaced, match=re.escape(path.name)):
            fm.finish_pending(path)
        assert snapshot(tmp_path) == before                               # nothing written: the line is kept, nothing else touched either
        assert b"# my own line" in path.read_bytes()

    def test_an_edited_included_file_refuses_everything_even_the_file_that_could_be_written(self, tmp_path, monkeypatch):
        path, out, originals = self.interrupted(tmp_path, monkeypatch, ("fsync", 3))     # the manifest is in place, no file written yet
        t2 = tmp_path / "t2.yaml"
        t2.write_bytes(originals[t2] + b"# hand edit\n")
        before = snapshot(tmp_path)
        with pytest.raises(fm.NotPlaced, match="t2.yaml"):
            fm.finish_pending(path)
        assert snapshot(tmp_path) == before and path.read_bytes() == originals[path]      # the recipe, which was still its original, is not written either

    def test_a_restored_file_that_is_the_original_again_is_written(self, tmp_path, monkeypatch):
        path, out, originals = self.interrupted(tmp_path, monkeypatch)
        t2 = tmp_path / "t2.yaml"
        shutil.copyfile(fm.backup_path(t2), t2)                           # restored, not edited: it is the original again
        assert fm.pending_problem(path) is None
        fm.finish_pending(path)
        assert all(p.read_text(encoding="utf-8") == out.files[p] for p in out.order)

    def test_a_missing_file_refuses(self, tmp_path, monkeypatch):
        path, out, _ = self.interrupted(tmp_path, monkeypatch)
        (tmp_path / "t2.yaml").unlink()
        before = snapshot(tmp_path)
        with pytest.raises(fm.NotPlaced, match="t2.yaml is missing"):
            fm.finish_pending(path)
        assert snapshot(tmp_path) == before

    @pytest.mark.parametrize("damage", ["not json {", '{"targets": ["a.yaml"], "backups": {}}', ""])
    def test_a_damaged_or_old_manifest_refuses_and_writes_nothing(self, tmp_path, monkeypatch, damage):
        path, out, _ = self.interrupted(tmp_path, monkeypatch)
        fm.pending_file(path).write_text(damage, encoding="utf-8")
        before = snapshot(tmp_path)
        with pytest.raises(fm.NotPlaced, match="cannot be read"):
            fm.finish_pending(path)
        assert snapshot(tmp_path) == before

    @staticmethod
    def as_version_2(path):
        """The manifest as the earlier version of the script wrote it: version 2, one recipe, no `recipes`, no `meta`."""
        plan = json.loads(fm.pending_file(path).read_text(encoding="utf-8"))
        plan["version"] = 2
        plan.pop("recipes"), plan.pop("meta")
        fm.pending_file(path).write_text(json.dumps(plan), encoding="utf-8")

    def test_n4_a_manifest_of_an_earlier_version_gives_one_line_with_the_exact_step_and_the_step_works(self, tmp_path, monkeypatch):
        path, out, originals = self.interrupted(tmp_path, monkeypatch)       # t2.yaml is new, the recipe still holds its original
        self.as_version_2(path)
        before = snapshot(tmp_path)
        plan, problem = fm.read_manifest(path)
        assert plan is None and "\n" not in problem and "earlier version of this script" in problem and "nothing was written" in problem
        assert f"cp -p {tmp_path / 't2.yaml.before-from'} {tmp_path / 't2.yaml'}" in problem and f"rm {fm.pending_file(path)}" in problem
        assert "cp -p" in problem and str(tmp_path / "r.yaml.before-from") not in problem            # the recipe was never written: nothing to put back
        with pytest.raises(fm.NotPlaced, match="earlier version"):
            fm.finish_pending(path)
        assert snapshot(tmp_path) == before
        step = problem.split("type: ")[1].split("  and then")[0]             # the step as printed, run as printed
        subprocess.run(step, shell=True, check=True)
        assert {p.name: p.read_bytes() for p in out.order} == {p.name: originals[p] for p in out.order} and not fm.pending_file(path).exists()

    def test_n4_an_earlier_manifest_with_a_file_changed_since_says_look_by_hand_and_gives_no_command(self, tmp_path, monkeypatch):
        path, out, originals = self.interrupted(tmp_path, monkeypatch)
        self.as_version_2(path)
        (tmp_path / "t2.yaml").write_bytes(originals[tmp_path / "t2.yaml"] + b"# my own line\n")        # neither the original nor the new text
        problem = fm.read_manifest(path)[1]
        assert "Look by hand at t2.yaml" in problem and "cp -p" not in problem and "earlier version" in problem

    def test_n4_a_manifest_that_is_not_of_an_earlier_version_keeps_the_damaged_line(self, tmp_path, monkeypatch):
        path, out, _ = self.interrupted(tmp_path, monkeypatch)
        plan = json.loads(fm.pending_file(path).read_text(encoding="utf-8"))
        plan["version"], plan["targets"] = 99, []                              # an unknown version, and an empty one: not guessed
        fm.pending_file(path).write_text(json.dumps(plan), encoding="utf-8")
        problem = fm.read_manifest(path)[1]
        assert "cannot be read (damaged" in problem and "cp -p" not in problem

    def test_a_manifest_whose_new_text_was_changed_refuses(self, tmp_path, monkeypatch):
        path, out, _ = self.interrupted(tmp_path, monkeypatch, ("fsync", 3))
        plan = json.loads(fm.pending_file(path).read_text(encoding="utf-8"))
        plan["targets"][1]["new_text"] = plan["targets"][1]["new_text"].replace("from:", "from_:")
        fm.pending_file(path).write_text(json.dumps(plan), encoding="utf-8")
        before = snapshot(tmp_path)
        with pytest.raises(fm.NotPlaced, match="damaged"):
            fm.finish_pending(path)
        assert snapshot(tmp_path) == before
    def test_a_backup_cut_in_half_is_never_trusted(self, tmp_path, monkeypatch):
        path, out, originals = self.interrupted(tmp_path, monkeypatch, ("fsync", 3))     # both copies made, no file written
        copy = fm.backup_path(path)
        copy.write_bytes(originals[path][: len(originals[path]) // 2])                  # a copy cut short (the disk, a kill inside a plain copy)
        before = snapshot(tmp_path)
        with pytest.raises(fm.NotPlaced, match=re.escape(copy.name) + ".*never trusted"):
            fm.finish_pending(path)
        assert snapshot(tmp_path) == before and path.read_bytes() == originals[path]     # the original is not replaced: it is the only full copy

    def test_a_backup_is_made_under_a_temporary_name_checked_and_keeps_the_date_of_the_original(self, tmp_path, monkeypatch):
        path, out = TestWriting().setup(tmp_path)
        os.utime(path, (1_000_000_000, 1_000_000_000))
        renamed = []
        real = os.replace
        monkeypatch.setattr(os, "replace", lambda a, b: (renamed.append((Path(a).name, Path(b).name)), real(a, b))[1])
        fm.write_outcome(path, out.files, out.order, originals=out.originals)
        step = ("t.yaml.before-from" + fm.TEMP_SUFFIX, "t.yaml.before-from")
        assert step in renamed                                                                         # never written in place
        assert renamed.index(step) < renamed.index(("t.yaml" + fm.TEMP_SUFFIX, "t.yaml"))              # the copy is in place before the file is replaced
        assert int(fm.backup_path(path).stat().st_mtime) == 1_000_000_000                             # the copy keeps the date of the ORIGINAL

    def test_a_copy_that_does_not_read_back_equal_stops_before_the_original_is_replaced(self, tmp_path, monkeypatch):
        path, out = TestWriting().setup(tmp_path)
        before = snapshot(tmp_path)
        real = fm.sha_of
        monkeypatch.setattr(fm, "sha_of", lambda p: "0" * 64 if str(p).endswith(fm.BACKUP_SUFFIX + fm.TEMP_SUFFIX) else real(p))
        with pytest.raises(fm.NotPlaced, match="does not hold what was written"):
            fm.write_outcome(path, out.files, out.order)
        assert snapshot(tmp_path) == before                               # no copy, no manifest, no file changed

    def test_an_existing_copy_that_is_the_original_is_kept_and_used(self, tmp_path):
        path, out = TestWriting().setup(tmp_path)
        shutil.copy2(path, fm.backup_path(path))
        assert fm.write_problem(out.files, originals=out.originals) is None
        fm.write_outcome(path, out.files, out.order, originals=out.originals)
        assert path.read_text(encoding="utf-8") == out.files[path]

    def test_a_file_changed_after_the_plan_is_refused_before_any_write(self, tmp_path):
        path, out = TestWriting().setup(tmp_path)
        (tmp_path / "t2.yaml").write_text("steps: []\n# changed meanwhile\n", encoding="utf-8")
        before = snapshot(tmp_path)
        assert "t2.yaml changed after the plan" in fm.write_problem(out.files, originals=out.originals)              # the dry run says it too
        for backup in (True, False):                                      # also without a copy, where nothing else would notice
            with pytest.raises(fm.NotPlaced, match="t2.yaml changed after the plan"):
                fm.write_outcome(path, out.files, out.order, backup=backup, originals=out.originals)
            assert snapshot(tmp_path) == before

    def test_a_disk_error_while_finishing_says_how_many_are_written_and_the_next_run_finishes(self, tmp_path, monkeypatch):
        path, out, _ = self.interrupted(tmp_path, monkeypatch, ("fsync", 3))
        real = fm._write_flushed
        monkeypatch.setattr(fm, "_write_flushed", lambda p, d: (_ for _ in ()).throw(OSError(28, "No space left on device")) if p.name.startswith("t.yaml")
                            else real(p, d))
        with pytest.raises(fm.NotPlaced, match="1 of 2 file"):
            fm.finish_pending(path)
        assert fm.pending_file(path).exists() and not list(tmp_path.glob("*" + fm.TEMP_SUFFIX))
        monkeypatch.undo()
        fm.finish_pending(path)
        assert all(p.read_text(encoding="utf-8") == out.files[p] for p in out.order)

    def test_nothing_pending_is_nothing_to_do(self, tmp_path):
        path, _ = TestWriting().setup(tmp_path)
        assert fm.pending_problem(path) is None and fm.finish_pending(path) == []




class TestThirdReviewIdsAndTexts:
    """M3 and M4 of the third review: an id YAML reads as a number or a word gives one plain line; two plots with the same steps and different texts each
    get their own place (D-1615)."""

    @pytest.mark.parametrize("word", ["2024", "on", "yes", "1.5", "null"])
    def test_a_table_id_that_yaml_reads_as_a_number_or_a_word_is_one_plain_line(self, tmp_path, word):
        text = recipe(JOIN, PLOT).replace("  A:\n", f"  {word}:\n", 1).replace("dataset_id: A ", f"dataset_id: {word} ")
        out, _, _ = run(tmp_path, text)
        assert out.refused and f"the table id {word}" in out.refused and "letter" in out.refused and out.files == {}

    @pytest.mark.parametrize("word", ["2024", "off"])
    def test_a_join_id_that_yaml_reads_as_a_number_or_a_word_is_one_plain_line(self, tmp_path, word):
        text = recipe(JOIN, PLOT.replace("target_dataset: J", f"target_dataset: {word}")).replace("  J:\n", f"  {word}:\n", 1)
        out, _, _ = run(tmp_path, text)
        assert out.refused and f"the join id {word}" in out.refused and out.files == {}

    def test_a_quoted_number_id_is_migrated_and_written_back_in_quotes(self, tmp_path):
        text = recipe(JOIN, PLOT.replace("target_dataset: J", "target_dataset: '2024'")).replace("  J:\n", "  '2024':\n", 1)
        out, new, _ = run(tmp_path, text)
        assert out.refused is None, out.refused
        assert loaded(new)["analysis_groups"]["g"]["plots"]["p1"]["from"] == "2024"           # read back as the text '2024', not the number

    def test_a_place_named_like_a_word_is_written_in_quotes(self, tmp_path):
        mapping = {"places": {"on": {"kind": "named_t2", "table": "J", "ui_label": "u", "from": "J", "take": {"tier2_of": "J"}}}}
        out, new, _ = run(tmp_path, recipe(JOIN_WITH_T2, PLOT), mapping)
        assert out.refused is None, out.refused
        data = loaded(new)
        assert "on" in data["joins"]["J"]["tier2"] and data["analysis_groups"]["g"]["plots"]["p1"]["from"] == "on"

    TWO = PLOT_T3 + PLOT_P2_T3.replace("              n: 3\n", "              n: 3\n              comment: p2 own reason\n")

    def test_the_starter_gives_two_plots_with_the_same_steps_and_other_texts_each_its_own_place(self, tmp_path):
        path = tmp_path / "t.yaml"
        path.write_text(recipe(JOIN, self.TWO), encoding="utf-8")
        text, _ = fm.starter_mapping(path, "k::t")
        mapping = yaml.safe_load(text)["recipes"]["k::t"]
        assert len(mapping["places"]) == 2 and not any(p.get("same_as") for p in mapping["places"].values())
        assert mapping["plots"]["p1"]["from"] != mapping["plots"]["p2"]["from"]
        out = fm.migrate_recipe(path, mapping, OLD_NAMES)
        assert out.refused is None, out.refused
        assert "p2 own reason" in out.files[path]                         # its own text, in its own place
        assert any("same step" in r for r in out.repeats)                 # the repeat is stated (D-1615)

    def test_a_hash_comment_that_differs_also_gives_two_places(self, tmp_path):
        path = tmp_path / "t.yaml"
        path.write_text(recipe(JOIN, PLOT_T3 + PLOT_P2_T3.replace("            - action: polars_head", "            # why p2 needs the head\n"
                                                                   "            - action: polars_head")), encoding="utf-8")
        mapping = yaml.safe_load(fm.starter_mapping(path, "k::t")[0])["recipes"]["k::t"]
        assert len(mapping["places"]) == 2
        out = fm.migrate_recipe(path, mapping, OLD_NAMES)
        assert out.refused is None and "# why p2 needs the head" in out.files[path]

    def test_the_same_steps_and_the_same_texts_still_share_one_place(self, tmp_path):
        path = tmp_path / "t.yaml"
        path.write_text(recipe(JOIN, PLOT_T3 + PLOT_P2_T3), encoding="utf-8")
        mapping = yaml.safe_load(fm.starter_mapping(path, "k::t")[0].replace("why: ''", "why: 'x'"))["recipes"]["k::t"]
        assert len(mapping["places"]) == 1

    def test_a_hand_mapping_that_shares_a_place_across_different_texts_is_refused_with_the_way_out(self, tmp_path):
        mapping = {"places": {"shared": {"kind": "named_t2", "table": "J", "ui_label": "s", "from": "J", "why": "w", "take": {"plot": "p1"},
                                         "same_as": {"plot": "p2", "steps": [1, 2]}}},
                   "plots": {"p1": {"from": "shared"}, "p2": {"from": "shared"}}}
        out, _, _ = run(tmp_path, recipe(JOIN, self.TWO), mapping)
        assert out.refused and "texts" in out.refused and "own place" in out.refused and "a text would be lost" not in out.refused



class TestOneRunOneManifest:
    """M-2: a run over several recipes is ONE unit: one manifest; interrupted anywhere, the next run finishes ALL recipes, and no recipe stays old while a
    file it includes is new."""

    # 4 files (two included files, two recipes): 4 copies + 1 manifest + 4 files = 9 renames; one folder fsync after each, one more after the manifest goes
    STOPS = [("replace", n) for n in range(1, 10)] + [("fsync", n) for n in range(1, 11)]

    def two(self, tmp_path):
        items, outs = [], {}
        for name in ("r1", "r2"):
            (tmp_path / f"{name}_t2.yaml").write_text("steps:\n  - action: polars_unique\n    subset: [k]\n", encoding="utf-8")
            path = tmp_path / f"{name}.yaml"
            path.write_text(recipe(JOIN + f"    tier2: !include '{name}_t2.yaml'\n", PLOT), encoding="utf-8")
            out = migrate_recipe(path, TestNamedPlaces.MAPPING_T2, OLD_NAMES)
            assert out.refused is None
            items.append((path, out.files, out.order, out.originals))
            outs[path] = out
        return items, outs

    def test_one_manifest_holds_every_file_of_every_recipe(self, tmp_path, monkeypatch):
        items, outs = self.two(tmp_path)
        stop_at(monkeypatch, "fsync", 5)                                 # the first file is written; the manifest is still there
        with pytest.raises(Crash):
            fm.write_run(items)
        monkeypatch.undo()
        manifests = list(tmp_path.glob("*" + fm.PENDING_SUFFIX))
        assert len(manifests) == 1
        plan = json.loads(manifests[0].read_text(encoding="utf-8"))
        assert sorted(Path(t["path"]).name for t in plan["targets"]) == ["r1.yaml", "r1_t2.yaml", "r2.yaml", "r2_t2.yaml"]
        assert sorted(Path(r).name for r in plan["recipes"]) == ["r1.yaml", "r2.yaml"]

    @pytest.mark.parametrize("stop", STOPS)
    def test_interrupted_anywhere_the_same_command_finishes_all_recipes(self, tmp_path, monkeypatch, stop):
        items, outs = self.two(tmp_path)
        files = {p: t for _, f, _, _ in items for p, t in f.items()}
        originals = {p: p.read_bytes() for p in files}
        stop_at(monkeypatch, *stop)
        with pytest.raises(Crash):
            fm.write_run(items)
        monkeypatch.undo()
        r1, r2 = (tmp_path / "r1.yaml"), (tmp_path / "r2.yaml")
        for recipe_path, include in ((r1, tmp_path / "r1_t2.yaml"), (r2, tmp_path / "r2_t2.yaml")):
            if include.read_bytes() != originals[include] and recipe_path.read_bytes() == originals[recipe_path]:
                assert list(tmp_path.glob("*" + fm.PENDING_SUFFIX)), "a recipe is old while its include is new, and nothing can finish it"
        manifests = list(tmp_path.glob("*" + fm.PENDING_SUFFIX))
        assert len(manifests) <= 1
        if manifests:
            holder = Path(str(manifests[0])[:-len(fm.PENDING_SUFFIX)])
            assert fm.pending_problem(holder) is None
            assert len(fm.finish_pending(holder)) == 4
        elif all(p.read_text(encoding="utf-8") == text for p, text in files.items()):      # stopped after the last step: the run was complete
            assert stop == ("fsync", 10)
        else:                                                             # stopped before the manifest: nothing changed, the same command writes all
            assert all(p.read_bytes() == originals[p] for p in files)
            assert len(fm.write_run(items)) == 4
        for p, text in files.items():
            assert p.read_text(encoding="utf-8") == text and fm.backup_path(p).read_bytes() == originals[p]
        assert not list(tmp_path.glob("*" + fm.PENDING_SUFFIX)) and not list(tmp_path.glob("*.tmp"))

    def test_a_file_that_two_recipes_include_is_written_once(self, tmp_path):
        items, _ = self.two(tmp_path)
        shared = tmp_path / "r1_t2.yaml"
        r2 = tmp_path / "r2.yaml"
        r2.write_text(r2.read_text(encoding="utf-8").replace("r2_t2.yaml", "r1_t2.yaml"), encoding="utf-8")
        out2 = migrate_recipe(r2, TestNamedPlaces.MAPPING_T2, OLD_NAMES)
        assert out2.refused is None
        items = [items[0], (r2, out2.files, out2.order, out2.originals)]
        assert len(fm.write_run(items)) == 3 and shared.read_text(encoding="utf-8") == items[0][1][shared]

    def test_two_different_texts_for_one_file_are_refused_and_nothing_is_written(self, tmp_path):
        items, _ = self.two(tmp_path)
        shared = tmp_path / "r1_t2.yaml"
        other = dict(items[1][1])
        other[shared] = "steps: []\n"
        before = snapshot(tmp_path)
        with pytest.raises(fm.NotPlaced, match="two different new texts"):
            fm.write_run([items[0], (items[1][0], other, [shared] + items[1][2], items[1][3])])
        assert snapshot(tmp_path) == before

    def test_a_pending_run_refuses_a_second_write_for_any_recipe_of_it(self, tmp_path, monkeypatch):
        items, _ = self.two(tmp_path)
        stop_at(monkeypatch, "fsync", 5)
        with pytest.raises(Crash):
            fm.write_run(items)
        monkeypatch.undo()
        with pytest.raises(fm.NotPlaced, match="interrupted"):
            fm.write_run(items[:1])


class TestNotUtf8:
    """L-2: a recipe or fragment that is not UTF-8 gives one plain line that names the file, never a traceback."""

    def test_a_recipe_that_is_not_utf8_is_refused_with_its_name(self, tmp_path):
        path = tmp_path / "lat.yaml"
        path.write_bytes(recipe(JOIN, PLOT).replace("P1", "caf\u00e9").encode("latin-1"))
        out = migrate_recipe(path, None, OLD_NAMES)
        assert out.refused and "lat.yaml" in out.refused and "UTF-8" in out.refused and "Traceback" not in out.refused and out.files == {}

    def test_an_included_fragment_that_is_not_utf8_is_refused_with_its_name(self, tmp_path):
        (tmp_path / "frag.yaml").write_bytes("steps:\n  - action: polars_unique\n    subset: [k]  # caf\u00e9\n".encode("latin-1"))
        path = tmp_path / "t.yaml"
        path.write_text(recipe(JOIN + "    tier2: !include 'frag.yaml'\n", PLOT), encoding="utf-8")
        out = migrate_recipe(path, TestNamedPlaces.MAPPING_T2, OLD_NAMES)
        assert out.refused and "frag.yaml" in out.refused and "UTF-8" in out.refused and out.files == {}

    def test_a_search_by_bytes_reads_a_byte_order_mark_and_another_encoding(self):
        assert te.text_by_bytes(b"\xef\xbb\xbfid: r\n").startswith("id: r")
        assert te.text_by_bytes("id: r\n# caf\u00e9\n".encode("latin-1")).startswith("id: r")
        assert te.text_by_bytes("id: r\n".encode("utf-16")).startswith("id: r")
