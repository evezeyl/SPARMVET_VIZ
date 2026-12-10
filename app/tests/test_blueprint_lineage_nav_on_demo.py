"""
Tests for build_plot_lineage and get_plot_ids_in_group (ADR-074).

Uses the real 1_test_data_ST22_dummy.yaml data analysis recipe as the fixture — this is
the canonical reference data analysis recipe and is always present in the repo.

Run from project root:
    PYTHONPATH=. .venv/bin/python -m pytest app/tests/test_blueprint_lineage_nav_on_demo.py -v
"""
import pytest
from pathlib import Path

from blueprint_arch.data_analysis_recipe_navigator import get_plot_ids_in_group
from utils.recipe_structure import build_plot_lineage

DATA_ANALYSIS_RECIPE = "testing/recipes/1_test_data_ST22_dummy.yaml"

# Known facts from 1_test_data_ST22_dummy.yaml (stable reference values)
KNOWN_GROUP = "Quality Control"
KNOWN_PLOTS_IN_QC = {"qc_reads_horizontal_barplot", "assembly_quality_dotplot"}
KNOWN_PLOT = "qc_reads_horizontal_barplot"
# Ingredients flowing into the QC join (FastP, Quast, Bracken, metadata)
KNOWN_INGREDIENTS = {"FastP", "Quast", "Bracken", "metadata_schema"}
KNOWN_JOIN_SCHEMA = "QC_Reads_Anchor"


# ── get_plot_ids_in_group ──────────────────────────────────────────────────────

class TestGetPlotIdsInGroup:

    def test_returns_list(self):
        result = get_plot_ids_in_group(KNOWN_GROUP, DATA_ANALYSIS_RECIPE)
        assert isinstance(result, list)

    def test_known_group_returns_expected_plots(self):
        result = get_plot_ids_in_group(KNOWN_GROUP, DATA_ANALYSIS_RECIPE)
        assert set(result) == KNOWN_PLOTS_IN_QC

    def test_missing_group_returns_empty(self):
        assert get_plot_ids_in_group("NonExistentGroup_XYZ", DATA_ANALYSIS_RECIPE) == []

    def test_missing_data_analysis_recipe_returns_empty(self):
        assert get_plot_ids_in_group(KNOWN_GROUP, "/tmp/does_not_exist.yaml") == []

    def test_all_groups_return_non_empty(self):
        """Every real group in the data analysis recipe has at least one plot."""
        import yaml
        class _Cap(yaml.SafeLoader): pass
        _Cap.add_constructor("!include", lambda l, n: l.construct_scalar(n))
        tree = yaml.load(Path(DATA_ANALYSIS_RECIPE).read_text(), Loader=_Cap)
        for gid in (tree.get("analysis_groups") or {}):
            ids = get_plot_ids_in_group(gid, DATA_ANALYSIS_RECIPE)
            assert len(ids) > 0, f"Group '{gid}' returned no plots"

    def test_plot_ids_are_strings(self):
        for pid in get_plot_ids_in_group(KNOWN_GROUP, DATA_ANALYSIS_RECIPE):
            assert isinstance(pid, str) and pid


# ── build_plot_lineage ─────────────────────────────────────────────────────────

class TestBuildPlotLineage:

    def test_returns_list(self):
        assert isinstance(build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE), list)

    def test_missing_plot_returns_empty(self):
        assert build_plot_lineage("nonexistent_plot_xyz", DATA_ANALYSIS_RECIPE) == []

    def test_missing_data_analysis_recipe_returns_empty(self):
        assert build_plot_lineage(KNOWN_PLOT, "/tmp/does_not_exist.yaml") == []

    def test_steps_are_1_based_sequential(self):
        steps = build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE)
        assert len(steps) > 0
        for i, step in enumerate(steps, 1):
            assert step["step"] == i, f"Step numbering broken at position {i}"

    def test_each_step_has_required_keys(self):
        for step in build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE):
            for key in ("step", "type", "schema_id", "label", "rel"):
                assert key in step, f"Step {step} missing key '{key}'"

    def test_step_types_are_valid(self):
        valid = {"data_source", "wrangling", "join", "plot_spec"}
        for step in build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE):
            assert step["type"] in valid, f"Unknown step type: {step['type']}"

    def test_last_step_is_plot_spec(self):
        steps = build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE)
        assert steps[-1]["type"] == "plot_spec"
        assert steps[-1]["schema_id"] == KNOWN_PLOT

    def test_plot_spec_label_is_non_empty(self):
        steps = build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE)
        plot_step = steps[-1]
        assert plot_step["label"]  # label populated from data analysis recipe or schema_id

    def test_data_sources_include_known_ingredients(self):
        steps = build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE)
        source_ids = {s["schema_id"] for s in steps if s["type"] == "data_source"}
        assert source_ids == KNOWN_INGREDIENTS

    def test_join_step_present_with_correct_schema_id(self):
        steps = build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE)
        join_steps = [s for s in steps if s["type"] == "join"]
        assert len(join_steps) == 1
        assert join_steps[0]["schema_id"] == KNOWN_JOIN_SCHEMA

    def test_wrangling_step_follows_each_data_source(self):
        """Every data_source step must be followed immediately by a wrangling step."""
        steps = build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE)
        for i, step in enumerate(steps):
            if step["type"] == "data_source":
                assert i + 1 < len(steps), "data_source is last step (no wrangling follows)"
                assert steps[i + 1]["type"] == "wrangling", (
                    f"data_source '{step['schema_id']}' not followed by wrangling"
                )
                assert steps[i + 1]["schema_id"] == step["schema_id"]

    def test_data_source_steps_name_no_data_file(self):
        """W5 (D-0967): a recipe names no data file, so the lineage read from it gives a data source no file (its `rel` is empty); the files of a session
        are recorded where it reads them, not in the recipe."""
        steps = build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE)
        sources = [step for step in steps if step["type"] == "data_source"]
        assert sources and all(step["rel"] == "" for step in sources)

    def test_wrangling_rel_points_to_yaml(self):
        """Wrangling rel paths end in .yaml."""
        for step in build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE):
            if step["type"] == "wrangling" and step["rel"]:
                assert step["rel"].endswith(".yaml"), (
                    f"Wrangling rel path not a YAML file: {step['rel']}"
                )

    def test_the_plot_step_carries_the_ui_label_of_the_plot_entry(self):
        """The entry is the plot (D-0237) and its short name is `ui_label` (D-0253): the lineage names the plot by it."""
        assert build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE)[-1]["label"] == "QC Reads Horizontal Barplot"

    def test_a_plot_whose_whole_entry_is_in_its_own_file_still_finds_its_table(self):
        """`p: !include plots/p.yaml`: the entry (with `target_dataset`) is read from that file; without it the lineage is one step."""
        steps = build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE)
        assert [s["type"] for s in steps].count("data_source") == len(KNOWN_INGREDIENTS) and len(steps) > 3

    def test_the_rel_of_a_wrangling_or_join_step_is_the_file_that_holds_its_tier1(self):
        base = Path(DATA_ANALYSIS_RECIPE).parent
        for step in build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE):
            if step["type"] in ("wrangling", "join") and step["rel"] != step["schema_id"]:
                assert (base / step["rel"]).is_file(), f"{step['schema_id']}: {step['rel']} is not a file"

    def test_ordering_data_before_join_before_plot(self):
        """Pipeline ordering: all data_source steps precede join, join precedes plot_spec."""
        steps = build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE)
        types = [s["type"] for s in steps]
        last_source_idx = max((i for i, t in enumerate(types) if t == "data_source"), default=-1)
        join_idx = next((i for i, t in enumerate(types) if t == "join"), None)
        plot_idx = types.index("plot_spec")

        if join_idx is not None:
            assert last_source_idx < join_idx < plot_idx, (
                f"Ordering violated: sources end at {last_source_idx}, "
                f"join at {join_idx}, plot at {plot_idx}"
            )
        else:
            assert last_source_idx < plot_idx

    def test_second_plot_in_same_group(self):
        """assembly_quality_dotplot is a different plot in QC — lineage must work for it too."""
        plot_id = "assembly_quality_dotplot"
        steps = build_plot_lineage(plot_id, DATA_ANALYSIS_RECIPE)
        assert len(steps) > 0
        assert steps[-1]["schema_id"] == plot_id
        assert steps[-1]["type"] == "plot_spec"


# ── a schema's own tier 2 (issue #77) ──────────────────────────────────────────

class TestSchemaTier2InLineage:
    """`ResFinder` has a tier-2 list, is plotted directly by `amr_heatmap` and is an ingredient of joins. Its tier 2
    runs only where it is plotted directly; the lineage says so on its wrangling node, the same words in both roles."""

    NOTE = "ResFinder / wrangling (tier 1; tier 2 only where ResFinder is plotted directly)"

    def test_the_direct_plot_names_the_tier2(self):
        labels = [s["label"] for s in build_plot_lineage("amr_heatmap", DATA_ANALYSIS_RECIPE) if s["type"] == "wrangling"]
        assert labels == [self.NOTE]

    def test_a_join_plot_names_it_the_same_way(self):
        import yaml
        class _Cap(yaml.SafeLoader): pass
        _Cap.add_constructor("!include", lambda l, n: l.construct_scalar(n))
        groups = yaml.load(Path(DATA_ANALYSIS_RECIPE).read_text(), Loader=_Cap).get("analysis_groups") or {}
        lineages = [build_plot_lineage(p, DATA_ANALYSIS_RECIPE) for g in groups for p in get_plot_ids_in_group(g, DATA_ANALYSIS_RECIPE)]
        res = [s["label"] for steps in lineages for s in steps
               if s["type"] == "wrangling" and s["schema_id"] == "ResFinder" and any(t["type"] == "join" for t in steps)]
        assert res and set(res) == {self.NOTE}

    def test_a_schema_without_tier2_keeps_the_plain_label(self):
        labels = {s["label"] for s in build_plot_lineage(KNOWN_PLOT, DATA_ANALYSIS_RECIPE) if s["type"] == "wrangling"}
        assert "FastP / wrangling" in labels
