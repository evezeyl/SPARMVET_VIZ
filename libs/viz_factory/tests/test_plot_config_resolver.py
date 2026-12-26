"""Unit tests for plot_config_resolver — five-tier cascade truth table.

Tests assert provenance per key for all five tiers and dedup order for layer
kinds, as specified in .claude/design/plot_config_cascade.md §11.

Run with:
    .venv/bin/python -m pytest libs/viz_factory/tests/test_plot_config_resolver.py -v
"""
from __future__ import annotations

from utils.component_names import is_family
import pytest

from viz_factory.plot_config_resolver import (
    resolve_plot_config,
    compute_optimisation_layer,
    _dedupe_layers,
    _layer_dedup_key,
    normalise_plot_spec,
    serialise_plot_spec,
    unknown_spec_keys,
    _BUILTIN_DEFAULTS,
    layers_have_random,
    recipe_pins_random_state,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _theme_names(layers: list[dict]) -> list[str]:
    return [l["name"] for l in layers if is_family(l.get("name", ""), "theme")]


def _layer_names(layers: list[dict]) -> list[str]:
    return [l["name"] for l in layers]


def _tiers(layers: list[dict], name_prefix: str) -> list[str]:
    return [l.get("_tier", "?") for l in layers if l.get("name", "").startswith(name_prefix)]


# ---------------------------------------------------------------------------
# _layer_dedup_key
# ---------------------------------------------------------------------------

class TestLayerDedupKey:
    def test_geom_returns_none(self):
        assert _layer_dedup_key({"name": "plotnine_geom_bar"}) is None
        assert _layer_dedup_key({"name": "plotnine_geom_point"}) is None
        assert _layer_dedup_key({"name": "plotnine_geom_tile"}) is None

    def test_stat_returns_none(self):
        assert _layer_dedup_key({"name": "plotnine_stat_summary"}) is None
        assert _layer_dedup_key({"name": "plotnine_stat_bin"}) is None

    def test_theme_family(self):
        assert _layer_dedup_key({"name": "modif_theme_bw"}) == ("theme", None)
        assert _layer_dedup_key({"name": "modif_theme_minimal"}) == ("theme", None)
        assert _layer_dedup_key({"name": "modif_theme_void"}) == ("theme", None)

    def test_coord_family(self):
        assert _layer_dedup_key({"name": "plotnine_coord_cartesian"}) == ("coord", None)
        assert _layer_dedup_key({"name": "plotnine_coord_flip"}) == ("coord", None)

    def test_facet_family(self):
        assert _layer_dedup_key({"name": "plotnine_facet_null"}) == ("facet", None)
        assert _layer_dedup_key({"name": "plotnine_facet_wrap"}) == ("facet", None)
        assert _layer_dedup_key({"name": "modif_facet_grid"}) == ("facet", None)

    def test_scale_fill_family(self):
        assert _layer_dedup_key({"name": "plotnine_scale_fill_manual"}) == ("scale_fill", None)
        assert _layer_dedup_key({"name": "plotnine_scale_fill_brewer"}) == ("scale_fill", None)

    def test_scale_color_family(self):
        assert _layer_dedup_key({"name": "plotnine_scale_color_manual"}) == ("scale_color", None)
        assert _layer_dedup_key({"name": "scale_colour_manual"}) == ("scale_color", None)

    def test_scale_x_family(self):
        assert _layer_dedup_key({"name": "plotnine_scale_x_discrete"}) == ("scale_x", None)

    def test_scale_y_family(self):
        assert _layer_dedup_key({"name": "plotnine_scale_y_log10"}) == ("scale_y", None)

    def test_element_text_per_target(self):
        x = {"name": "modif_element_text", "params": {"target": "axis_text_x", "rotation": 45}}
        y = {"name": "modif_element_text", "params": {"target": "axis_text_y", "size": 8}}
        assert _layer_dedup_key(x) is None and _layer_dedup_key(y) is None     # plotnine merges element settings

    def test_element_text_no_target(self):
        layer = {"name": "modif_element_text", "params": {}}
        assert _layer_dedup_key(layer) is None


# ---------------------------------------------------------------------------
# _dedupe_layers
# ---------------------------------------------------------------------------

class TestDedupeLayers:
    def test_geoms_accumulate(self):
        """geom layers are never removed regardless of name collision."""
        layers = [
            {"name": "plotnine_geom_bar", "params": {}},
            {"name": "plotnine_geom_text", "params": {}},
        ]
        result = _dedupe_layers(layers)
        names = _layer_names(result)
        assert "plotnine_geom_bar" in names
        assert "plotnine_geom_text" in names

    def test_same_geom_accumulates(self):
        """Even two identical geom names both survive."""
        layers = [
            {"name": "plotnine_geom_point", "params": {"color": "red"}},
            {"name": "plotnine_geom_point", "params": {"color": "blue"}},
        ]
        result = _dedupe_layers(layers)
        assert len([l for l in result if l["name"] == "plotnine_geom_point"]) == 2

    def test_theme_dedup_keeps_last(self):
        layers = [
            {"name": "modif_theme_bw",      "params": {}, "_tier": "L1"},
            {"name": "modif_theme_minimal", "params": {}, "_tier": "L2"},
        ]
        result = _dedupe_layers(layers)
        themes = _theme_names(result)
        assert themes == ["modif_theme_minimal"]

    def test_coord_dedup_keeps_last(self):
        layers = [
            {"name": "plotnine_coord_cartesian", "params": {}},
            {"name": "plotnine_coord_flip",      "params": {}},
        ]
        result = _dedupe_layers(layers)
        coords = [l["name"] for l in result if is_family(l["name"], "coord")]
        assert coords == ["plotnine_coord_flip"]

    def test_facet_dedup_keeps_last(self):
        layers = [
            {"name": "plotnine_facet_null", "params": {}},
            {"name": "plotnine_facet_wrap", "params": {"facets": "~species"}},
        ]
        result = _dedupe_layers(layers)
        facets = [l["name"] for l in result if is_family(l["name"], "facet")]
        assert facets == ["plotnine_facet_wrap"]

    def test_element_text_of_one_list_all_stay(self):
        """Inside one tier every element_text layer is applied, so no property of a target is lost."""
        layers = [
            {"name": "modif_element_text", "params": {"target": "axis_text_x", "rotation": 45}, "_tier": "L4"},
            {"name": "modif_element_text", "params": {"target": "axis_text_y", "size": 8}, "_tier": "L4"},
            {"name": "modif_element_text", "params": {"target": "axis_text_x", "size": 10}, "_tier": "L4"},
        ]
        assert _dedupe_layers(layers) == layers

    def test_element_texts_of_two_tiers_all_stay_for_plotnine_to_merge(self):
        layers = [
            {"name": "modif_element_text", "params": {"target": "axis_text_x", "rotation": 45}, "_tier": "L2"},
            {"name": "modif_element_text", "params": {"target": "axis_text_y", "size": 8}, "_tier": "L2"},
            {"name": "modif_element_text", "params": {"target": "axis_text_x", "size": 10}, "_tier": "L4"},
        ]
        assert _dedupe_layers(layers) == layers

    def test_empty_list(self):
        assert _dedupe_layers([]) == []

    def test_order_preserved_for_accumulated(self):
        """Non-deduped layers appear in input order."""
        layers = [
            {"name": "plotnine_geom_col", "params": {}},
            {"name": "modif_theme_bw", "params": {}},
            {"name": "plotnine_geom_text", "params": {}},
        ]
        result = _dedupe_layers(layers)
        names = _layer_names(result)
        col_idx = names.index("plotnine_geom_col")
        text_idx = names.index("plotnine_geom_text")
        assert col_idx < text_idx


# ---------------------------------------------------------------------------
# normalise_plot_spec
# ---------------------------------------------------------------------------

class TestNormaliseSpec:
    def test_canonical_mapping_preserved(self):
        spec = {"mapping": {"x": "Year", "fill": "Country"}}
        result = normalise_plot_spec(spec)
        assert result["mapping"]["x"] == "Year"
        assert result["mapping"]["fill"] == "Country"

    def test_explicit_mapping_not_overwritten(self):
        spec = {"mapping": {"x": "Month", "fill": "Country"}}
        result = normalise_plot_spec(spec)
        assert result["mapping"]["x"] == "Month"

    def test_no_geom_injected_by_default(self):
        spec = {"mapping": {"x": "Year"}, "layers": []}
        result = normalise_plot_spec(spec)
        assert result["layers"] == []

    def test_factory_id_raises_visualization_error(self):
        from utils.errors import VisualizationError
        with pytest.raises(VisualizationError, match="factory_id"):
            normalise_plot_spec({"factory_id": "bar_logic", "mapping": {"x": "Year"}})

    def test_flat_aes_raises_visualization_error(self):
        from utils.errors import VisualizationError
        with pytest.raises(VisualizationError, match="flat aesthetic"):
            normalise_plot_spec({"x": "Year", "fill": "Country"})


# ---------------------------------------------------------------------------
# resolve_plot_config — cascade truth table (§11)
# ---------------------------------------------------------------------------

class TestResolvePlotConfigThemeCascade:
    """Truth-table: theme provenance across tiers."""

    def test_no_theme_written_is_plotnines_own_default(self):
        """No L2/L4/L5 theme: no theme layer; the resolved theme names plotnine's own default (D-0258)."""
        result = resolve_plot_config({}, {}, None)
        assert result["theme"] == "plotnine_theme_gray"
        assert result["_provenance"]["theme"] == "plotnine"

    def test_theme_l2_overrides_l1(self):
        result = resolve_plot_config({}, {"theme": "step_theme_dashboard"}, None)
        assert result["theme"] == "step_theme_dashboard"
        assert result["_provenance"]["theme"] == "L2"

    def test_theme_l4_overrides_l2(self):
        result = resolve_plot_config(
            {"theme": "modif_theme_void"},
            {"theme": "step_theme_dashboard"},
            None,
        )
        assert result["theme"] == "modif_theme_void"
        assert result["_provenance"]["theme"] == "L4"

    def test_no_theme_layer_is_injected_when_none_is_written(self):
        result = resolve_plot_config({}, {}, None)
        assert not any(is_family(l["name"], "theme") for l in result["layers"])
        assert any(l["name"] == "plotnine_coord_cartesian" for l in result["layers"]), "the other built-ins are not part of D-0258"


class TestTitleIsNotSeededFromTheSpec:
    """D-0253: the plot content has no `title`; the figure title is the `title` argument of a `labs` layer."""

    def test_a_title_key_of_the_spec_is_refused_as_an_unknown_key(self):
        assert unknown_spec_keys({"from": "d", "title": "T"}) == ["title"]

    def test_the_labs_layer_keeps_its_title_and_the_flat_labels_stay_empty(self):
        spec = {"mapping": {"x": "a"}, "layers": [{"name": "plotnine_geom_bar"}, {"name": "plotnine_labs", "params": {"title": "From labs"}}]}
        result = resolve_plot_config(spec, {}, None)
        assert result["labels"] == {}
        assert [l["params"] for l in result["layers"] if l["name"] == "plotnine_labs"] == [{"title": "From labs"}]


class TestEntryKeysAreIgnoredNotRefused:
    """The plot entry carries app-side keys next to the plot content (D-0237, D-0253); the factory ignores the decided ones
    and still refuses a key that is not on the list. The list is the one of the recipe specification (recipe_spec.yaml)."""

    def test_the_decided_entry_keys_are_not_unknown(self):
        entry = {"plot_engine": "python-plotnine", "ui_label": "L", "description": "d", "comment": "c",
                 "taxonomy": {"family": "Ranking"}, "why": "w", "from": "d", "mapping": {}, "layers": []}
        assert unknown_spec_keys(entry) == []
        assert unknown_spec_keys({"from": "d", "tier3": {"steps": []}}) == ["tier3"], "a plot holds no steps any more (D-1426)"

    def test_a_key_that_is_on_no_list_is_still_unknown(self):
        assert unknown_spec_keys({"from": "d", "theem": "modif_theme_bw"}) == ["theem"]

    def test_the_entry_keys_are_read_from_the_specification_not_from_a_second_list(self):
        from utils.recipe_check import spec
        from utils.recipe_check import plot_keys
        entry_keys, content_keys = plot_keys()
        plot = spec()["elements"]["plot"]
        assert set(entry_keys) | set(content_keys) == set(plot["required"]) | set(plot["optional"])
        assert not set(entry_keys) & set(content_keys)
        assert {"ui_label", "description", "figure_caption", "figure_remarks", "comment", "taxonomy", "plot_engine", "why", "from"} == set(entry_keys)      # figure_*: D-1961 to D-1963
        assert "title" not in entry_keys and "title" not in content_keys

    def test_the_entry_keys_survive_a_round_trip_through_the_normaliser(self):
        entry = {"ui_label": "L", "taxonomy": {"family": "Ranking"}, "from": "d", "mapping": {"x": "a"}, "layers": []}
        assert serialise_plot_spec(normalise_plot_spec(entry))["ui_label"] == "L"
        assert serialise_plot_spec(normalise_plot_spec(entry))["taxonomy"] == {"family": "Ranking"}


class TestResolvePlotConfigPaletteCascade:
    def test_palette_default_none(self):
        result = resolve_plot_config({}, {}, None)
        assert result["palette"] is None
        assert result["_provenance"]["palette"] == "L1"

    def test_palette_l2(self):
        result = resolve_plot_config({}, {"palette": "sparmvet_brand"}, None)
        assert result["palette"] == "sparmvet_brand"
        assert result["_provenance"]["palette"] == "L2"

    def test_palette_l4_overrides_l2(self):
        result = resolve_plot_config(
            {"palette": "viridis"},
            {"palette": "sparmvet_brand"},
            None,
        )
        assert result["palette"] == "viridis"
        assert result["_provenance"]["palette"] == "L4"

class TestResolvePlotConfigRecipeAloneDecidesColours:
    """D-1304: only the recipe decides colours, theme and geom settings; an override holds the seed pin only."""

    OLD_KEYS = ({"fill_palette": "nvi_official"}, {"fill_color": "#ff0000"}, {"theme": "modif_theme_minimal"},
                {"color": "red"}, {"alpha": 0.5}, {"shape": "circle"}, {"size": 3},
                {"fill_color": "#ff0000", "fill_palette": "nvi_official"})

    @pytest.mark.parametrize("override", OLD_KEYS)
    def test_an_old_colour_key_changes_nothing_of_the_resolved_plot(self, override):
        spec, defaults = {"palette": "viridis", "theme": "modif_theme_void"}, {"palette": "sparmvet_brand"}
        plain = resolve_plot_config(spec, defaults, None)
        with_override = resolve_plot_config(spec, defaults, None, seed_pin=override)
        assert with_override == plain
        assert with_override["palette"] == "viridis" and with_override["theme"] == "modif_theme_void"

    def test_no_mutex_flag_and_no_geom_override_key_exist_any_more(self):
        result = resolve_plot_config({}, {}, None, seed_pin={"fill_color": "#ff0000", "alpha": 0.5})
        assert "_l5_mutex_warn" not in result and "_l5_geom_overrides" not in result

    def test_the_seed_pin_still_reaches_the_resolved_plot_next_to_an_old_key(self):
        raw = {"layers": [{"name": "modif_geom_jitter", "params": {"random_state": 1}}]}
        result = resolve_plot_config(raw, {}, None, seed_pin={"random_state": 42, "fill_palette": "x"})
        assert result["_provenance"]["random_state"] == "L5"
        assert [l["params"]["random_state"] for l in result["layers"] if l["name"] == "modif_geom_jitter"] == [42]



class TestResolvePlotConfigL5RandomState:
    """issue #39/ADR-097 decision 2 — random_state as an seed_pin key."""

    def test_named_geom_jitter_layer_gets_random_state(self):
        raw_spec = {"layers": [{"name": "modif_geom_jitter", "params": {}}]}
        result = resolve_plot_config(
            raw_spec, {}, None, seed_pin={"random_state": 42},
        )
        layer = next(l for l in result["layers"] if l["name"] == "modif_geom_jitter")
        assert layer["params"]["random_state"] == 42
        assert result["_provenance"]["random_state"] == "L5"

    def test_overrides_a_recipe_set_seed(self):
        raw_spec = {"layers": [{"name": "modif_position_jitter", "params": {"random_state": 7}}]}
        result = resolve_plot_config(
            raw_spec, {}, None, seed_pin={"random_state": 99},
        )
        layer = next(l for l in result["layers"] if l["name"] == "modif_position_jitter")
        assert layer["params"]["random_state"] == 99

    def test_inline_jitter_position_on_a_geom_gets_random_state(self):
        raw_spec = {"layers": [{"name": "plotnine_geom_point", "params": {"position": "jitter"}}]}
        result = resolve_plot_config(
            raw_spec, {}, None, seed_pin={"random_state": 5},
        )
        layer = next(l for l in result["layers"] if l["name"] == "plotnine_geom_point")
        assert layer["params"]["random_state"] == 5
        assert layer["params"]["position"] == "jitter"   # untouched

    def test_jitterdodge_position_gets_random_state(self):
        raw_spec = {"layers": [{"name": "plotnine_geom_bar", "params": {"position": "jitterdodge"}}]}
        result = resolve_plot_config(
            raw_spec, {}, None, seed_pin={"random_state": 3},
        )
        layer = next(l for l in result["layers"] if l["name"] == "plotnine_geom_bar")
        assert layer["params"]["random_state"] == 3

    def test_no_jitter_layer_is_a_no_op(self):
        """A plot with no jitter at all: the override is accepted, nothing crashes,
        nothing is injected anywhere, since there is no layer to carry a seed."""
        raw_spec = {"layers": [{"name": "plotnine_geom_bar", "params": {}}]}
        result = resolve_plot_config(
            raw_spec, {}, None, seed_pin={"random_state": 1},
        )
        layer = next(l for l in result["layers"] if l["name"] == "plotnine_geom_bar")
        assert "random_state" not in layer["params"]
        assert result["_provenance"]["random_state"] == "L5"

    def test_random_sentinel_string_passes_through_unmodified(self):
        """ADR-097: an override can itself say "random" (force unpinned even if the
        recipe pinned a fixed seed) — the resolver just carries the value, _generator()
        in viz_factory.py is what interprets "random" as no-seed."""
        raw_spec = {"layers": [{"name": "modif_geom_jitter", "params": {"random_state": 7}}]}
        result = resolve_plot_config(
            raw_spec, {}, None, seed_pin={"random_state": "random"},
        )
        layer = next(l for l in result["layers"] if l["name"] == "modif_geom_jitter")
        assert layer["params"]["random_state"] == "random"

    def test_multiple_jitter_layers_in_one_plot_all_get_the_same_seed(self):
        """Confirms ADR-097 decision 2: multiple jittered layers in one plot continue to
        share one seed (unchanged behaviour) — the override applies to every match."""
        raw_spec = {"layers": [
            {"name": "modif_geom_jitter", "params": {}},
            {"name": "modif_position_jitterdodge", "params": {}},
        ]}
        result = resolve_plot_config(
            raw_spec, {}, None, seed_pin={"random_state": 11},
        )
        for name in ("modif_geom_jitter", "modif_position_jitterdodge"):
            layer = next(l for l in result["layers"] if l["name"] == name)
            assert layer["params"]["random_state"] == 11

    def test_no_override_leaves_jitter_layer_untouched(self):
        raw_spec = {"layers": [{"name": "modif_geom_jitter", "params": {"random_state": 7}}]}
        result = resolve_plot_config(raw_spec, {}, None, seed_pin=None)
        layer = next(l for l in result["layers"] if l["name"] == "modif_geom_jitter")
        assert layer["params"]["random_state"] == 7
        assert "random_state" not in result["_provenance"]


class TestLayersHaveJitter:
    """layers_have_random() — the cheap pre-check REPRO-SEED-2 uses before drawing/
    bookkeeping a seed, on the unresolved L4 layers list (no resolve_plot_config call)."""

    def test_named_jitter_layers_detected(self):
        for name in ("modif_geom_jitter", "modif_position_jitter", "modif_position_jitterdodge"):
            assert layers_have_random([{"name": name, "params": {}}])

    def test_inline_position_detected(self):
        assert layers_have_random([{"name": "plotnine_geom_point", "params": {"position": "jitter"}}])
        assert layers_have_random([{"name": "plotnine_geom_bar", "params": {"position": "jitterdodge"}}])

    def test_no_jitter_anywhere(self):
        assert not layers_have_random([{"name": "plotnine_geom_bar", "params": {}}])

    def test_empty_or_none_layers(self):
        assert not layers_have_random([])
        assert not layers_have_random(None)


class TestRecipePinsRandomState:
    """recipe_pins_random_state() (#49/REPRO-RESHUFFLE-1) — whether the Reshuffle
    control should even be offered: hidden when the recipe author already pinned a
    fixed number themselves."""

    def test_no_jitter_layer_is_not_pinned(self):
        assert not recipe_pins_random_state([{"name": "plotnine_geom_bar", "params": {}}])

    def test_jitter_with_no_random_state_param_is_not_pinned(self):
        assert not recipe_pins_random_state([{"name": "modif_position_jitter", "params": {}}])

    def test_jitter_with_random_sentinel_string_is_not_pinned(self):
        assert not recipe_pins_random_state(
            [{"name": "modif_position_jitter", "params": {"random_state": "random"}}]
        )

    def test_jitter_with_a_fixed_number_is_pinned(self):
        assert recipe_pins_random_state(
            [{"name": "modif_position_jitter", "params": {"random_state": 123}}]
        )

    def test_inline_position_jitter_with_a_fixed_number_is_pinned(self):
        assert recipe_pins_random_state(
            [{"name": "plotnine_geom_point", "params": {"position": "jitter", "random_state": 0}}]
        )

    def test_empty_or_none_layers(self):
        assert not recipe_pins_random_state([])
        assert not recipe_pins_random_state(None)


class TestResolvePlotConfigLayerAccumulation:
    def test_geom_layers_accumulate(self):
        """geom_bar and geom_text both survive — no dedup."""
        raw_spec = {
            "mapping": {"x": "Year"},
            "layers": [
                {"name": "plotnine_geom_bar", "params": {}},
                {"name": "plotnine_geom_text", "params": {}},
            ],
        }
        result = resolve_plot_config(raw_spec, {}, None)
        names = _layer_names(result["layers"])
        assert "plotnine_geom_bar" in names
        assert "plotnine_geom_text" in names

    def test_theme_layers_dedup(self):
        """Only one theme_* layer survives — the highest tier."""
        raw_spec = {"theme": "modif_theme_void"}
        plot_defaults = {"theme": "modif_theme_minimal"}
        result = resolve_plot_config(raw_spec, plot_defaults, None)
        themes = _theme_names(result["layers"])
        assert len(themes) == 1
        assert themes[0] == "modif_theme_void"

    def test_coord_layers_dedup(self):
        """Only the last coord layer survives."""
        raw_spec = {"layers": [{"name": "plotnine_coord_flip", "params": {}}]}
        result = resolve_plot_config(raw_spec, {}, None)
        coords = [l["name"] for l in result["layers"] if is_family(l["name"], "coord")]
        assert coords == ["plotnine_coord_flip"]


class TestLegacyErrors:
    """ADR-083: factory_id and flat aesthetics raise VisualizationError (not silently ignored)."""

    def test_factory_id_raises_via_resolver(self):
        from utils.errors import VisualizationError
        with pytest.raises(VisualizationError, match="factory_id"):
            resolve_plot_config({"factory_id": "scatter_logic"}, {}, None)

    def test_flat_aes_raises_via_resolver(self):
        from utils.errors import VisualizationError
        with pytest.raises(VisualizationError, match="flat aesthetic"):
            resolve_plot_config({"x": "Year", "fill": "Country"}, {}, None)


class TestResolvePlotConfigFacetBy:
    def test_facet_by_injects_facet_wrap(self):
        result = resolve_plot_config(
            {"mapping": {"x": "Year"}, "facet_by": "Country"}, {}, None
        )
        assert result["facet_by"] == "Country"
        facet_layers = [l for l in result["layers"] if l["name"] == "plotnine_facet_wrap"]
        assert len(facet_layers) >= 1
        assert "Country" in facet_layers[-1]["params"]["facets"]

    def test_mapping_facet_by_injects_facet_wrap(self):
        # The documented spelling (rules_data_analysis_recipe_structure.md section 8, the Blueprint mapping form).
        result = resolve_plot_config(
            {"mapping": {"x": "Year", "facet_by": "Country"}}, {}, None
        )
        assert result["facet_by"] == "Country"
        facet_layers = [l for l in result["layers"] if l["name"] == "plotnine_facet_wrap"]
        assert len(facet_layers) == 1
        assert facet_layers[0]["params"]["facets"] == "~Country"

    def test_mapping_facet_by_is_not_an_aesthetic(self):
        result = resolve_plot_config(
            {"mapping": {"x": "Year", "facet_by": "Country"}}, {}, None
        )
        assert "facet_by" not in result["mapping"]
        assert result["mapping"] == {"x": "Year"}

    def test_spec_level_facet_by_wins_over_mapping(self):
        result = resolve_plot_config(
            {"mapping": {"x": "Year", "facet_by": "Source"}, "facet_by": "Country"}, {}, None
        )
        assert result["facet_by"] == "Country"
        assert [l["params"]["facets"] for l in result["layers"] if l["name"] == "plotnine_facet_wrap"] == ["~Country"]

    def test_explicit_facet_layer_wins_over_mapping_facet_by(self):
        spec = {
            "mapping": {"x": "Year", "facet_by": "Source"},
            "layers": [{"name": "plotnine_facet_wrap", "params": {"facets": "~Country", "scales": "free_y"}}],
        }
        result = resolve_plot_config(spec, {}, None)
        facets = [l for l in result["layers"] if l["name"] == "plotnine_facet_wrap"]
        assert len(facets) == 1 and facets[0]["params"]["facets"] == "~Country"

    def test_empty_mapping_facet_by_is_ignored(self):
        result = resolve_plot_config({"mapping": {"x": "Year", "facet_by": ""}}, {}, None)
        assert not [l for l in result["layers"] if is_family(l["name"], "facet") and l["name"] != "plotnine_facet_null"]
        assert "facet_by" not in result["mapping"]

    def test_facet_wrap_not_duplicated_if_explicit(self):
        spec = {
            "mapping": {"x": "Year"},
            "facet_by": "Country",
            "layers": [{"name": "plotnine_facet_wrap", "params": {"facets": "~Country", "ncol": 3}}],
        }
        result = resolve_plot_config(spec, {}, None)
        facets = [l for l in result["layers"] if l["name"] == "plotnine_facet_wrap"]
        # dedup keeps only the last facet_wrap
        assert len(facets) == 1


class TestResolvePlotConfigFilters:
    def test_filters_default_empty(self):
        result = resolve_plot_config({}, {}, None)
        assert result["filters"] == []
        assert result["_provenance"]["filters"] == "L1"

    def test_filters_from_spec(self):
        filters = [{"column": "species", "op": "eq", "value": "cat"}]
        result = resolve_plot_config({"filters": filters}, {}, None)
        assert result["filters"] == filters
        assert result["_provenance"]["filters"] == "L4"


class TestResolvePlotConfigUnknownKeys:
    def test_unknown_plot_defaults_key_collected(self):
        result = resolve_plot_config({}, {"palette": "viridis", "unknown_key": "x"}, None)
        assert "unknown_key" in result["_unknown_plot_defaults_keys"]

    def test_known_keys_not_in_unknown_list(self):
        result = resolve_plot_config({}, {"palette": "viridis", "theme": "modif_theme_bw"}, None)
        assert "palette" not in result["_unknown_plot_defaults_keys"]
        assert "theme" not in result["_unknown_plot_defaults_keys"]

    def test_no_unknown_keys_returns_empty_list(self):
        result = resolve_plot_config({}, {"palette": "viridis"}, None)
        assert result["_unknown_plot_defaults_keys"] == []


class TestResolvePlotConfigMapping:
    def test_mapping_from_canonical_spec(self):
        result = resolve_plot_config({"mapping": {"x": "Year", "fill": "Country"}}, {}, None)
        assert result["mapping"]["x"] == "Year"
        assert result["mapping"]["fill"] == "Country"
        assert result["_provenance"]["mapping"] == "L4"

    def test_mapping_l1_when_no_spec(self):
        result = resolve_plot_config({}, {}, None)
        assert result["mapping"] == {}
        assert result["_provenance"]["mapping"] == "L1"


class TestResolvePlotConfigPaletteScope:
    def test_palette_scope_fill(self):
        result = resolve_plot_config({"mapping": {"fill": "Country"}}, {}, None)
        assert "fill" in result["palette_scope"]

    def test_palette_scope_empty_when_no_aesthetics(self):
        result = resolve_plot_config({"mapping": {"x": "Year"}}, {}, None)
        assert result["palette_scope"] == set()

    def test_palette_scope_excludes_fill_when_scale_fill_present(self):
        spec = {
            "mapping": {"fill": "Country"},
            "layers": [{"name": "plotnine_scale_fill_brewer", "params": {}}],
        }
        result = resolve_plot_config(spec, {}, None)
        assert "fill" not in result["palette_scope"]


class TestResolvePlotConfigElementText:
    def test_element_text_empty_when_no_df(self):
        result = resolve_plot_config({"mapping": {"x": "Year"}}, {}, None)
        assert result["element_text"] == {}

    def test_element_text_from_spec_layer(self):
        spec = {
            "mapping": {"x": "Year"},
            "layers": [
                {"name": "modif_element_text", "params": {"target": "axis_text_x", "rotation": 45}},
            ],
        }
        result = resolve_plot_config(spec, {}, None)
        assert "axis_text_x" in result["element_text"]
        assert result["element_text"]["axis_text_x"]["rotation"] == 45


class TestResolvePlotConfigProvenanceCompleteness:
    def test_provenance_has_mandatory_keys(self):
        result = resolve_plot_config({}, {}, None)
        for key in ("mapping", "palette", "facet_by",
                    "labels", "guides", "filters", "theme"):
            assert key in result["_provenance"], f"missing provenance key: {key}"

    def test_default_provenance_all_l1(self):
        result = resolve_plot_config({}, {}, None)
        for key in ("mapping", "palette", "facet_by",
                    "labels", "guides", "filters"):
            assert result["_provenance"][key] == "L1", (
                f"expected L1 for {key}, got {result['_provenance'][key]}"
            )
        assert result["_provenance"]["theme"] == "plotnine", "the theme is not an app default (D-0258)"

    def test_there_is_no_title_in_the_resolved_config(self):
        """The figure title comes only from a labs layer (D-0253): the resolver keeps no title of its own."""
        result = resolve_plot_config({}, {}, None)
        assert "title" not in result and "title" not in result["_provenance"]


# ---------------------------------------------------------------------------
# compute_optimisation_layer — L3 axis text heuristics
# ---------------------------------------------------------------------------

class TestComputeOptimisationLayer:
    def _make_df(self, x_vals=None, y_vals=None):
        """Build a minimal pandas DataFrame for testing."""
        import pandas as pd
        data = {}
        if x_vals is not None:
            data["x_col"] = x_vals
        if y_vals is not None:
            data["y_col"] = y_vals
        return pd.DataFrame(data)

    def test_returns_empty_when_df_none(self):
        result = compute_optimisation_layer({}, {"x": "x_col"}, None)
        assert result == []

    def test_returns_empty_when_no_mapping(self):
        import pandas as pd
        df = pd.DataFrame({"x_col": ["a", "b"]})
        result = compute_optimisation_layer({}, {}, df)
        assert result == []

    def test_x_long_labels_rotation_45(self):
        import pandas as pd
        vals = [f"verylongname_{i}" for i in range(5)]  # max_len > 12
        df = pd.DataFrame({"x_col": vals})
        layers = compute_optimisation_layer({}, {"mapping": {"x": "x_col"}}, df)
        x_layers = [l for l in layers if l["params"].get("target") == "axis_text_x"]
        assert len(x_layers) == 1
        assert x_layers[0]["params"]["rotation"] == 45

    def test_x_medium_labels_rotation_35(self):
        import pandas as pd
        vals = ["medium7x" for _ in range(5)]  # max_len == 8 (> 6, <= 12)
        df = pd.DataFrame({"x_col": vals})
        layers = compute_optimisation_layer({}, {"mapping": {"x": "x_col"}}, df)
        x_layers = [l for l in layers if l["params"].get("target") == "axis_text_x"]
        assert len(x_layers) == 1
        assert x_layers[0]["params"]["rotation"] == 35

    def test_x_many_unique_no_rotation(self):
        import pandas as pd
        # 15 unique values, each short — triggers size adjustment (not rotation)
        vals = [f"ab{i}" for i in range(15)]  # n_unique > 12, max_len <= 6
        df = pd.DataFrame({"x_col": vals})
        layers = compute_optimisation_layer({}, {"mapping": {"x": "x_col"}}, df)
        x_layers = [l for l in layers if l["params"].get("target") == "axis_text_x"]
        assert len(x_layers) == 1
        assert "rotation" not in x_layers[0]["params"]
        assert x_layers[0]["params"]["size"] == 8

    def test_numeric_x_no_adjustment(self):
        import pandas as pd
        df = pd.DataFrame({"x_col": list(range(20))})
        layers = compute_optimisation_layer({}, {"mapping": {"x": "x_col"}}, df)
        x_layers = [l for l in layers if l["params"].get("target") == "axis_text_x"]
        assert x_layers == []

    def test_layer_kind_is_element_text(self):
        import pandas as pd
        vals = [f"verylongname_{i}" for i in range(3)]
        df = pd.DataFrame({"x_col": vals})
        layers = compute_optimisation_layer({}, {"mapping": {"x": "x_col"}}, df)
        for layer in layers:
            assert layer["name"] == "modif_element_text"


class TestL3SuppressedByL4:
    def test_l4_element_text_suppresses_l3_for_same_axis(self):
        """L4 explicit element_text(rotation=0) for x-axis overrides L3 auto-rotation."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not available")

        vals = [f"verylongname_{i}" for i in range(5)]  # would trigger L3 rotation=45
        df = pd.DataFrame({"x_col": vals})

        raw_spec = {
            "mapping": {"x": "x_col"},
            "layers": [
                {"name": "modif_element_text", "params": {"target": "axis_text_x", "rotation": 0}},
            ],
        }
        result = resolve_plot_config(raw_spec, {}, df)

        x_et = [l for l in result["layers"]
                if l["name"] == "modif_element_text" and l["params"].get("target") == "axis_text_x"]
        assert len(x_et) == 1
        assert x_et[0]["params"]["rotation"] == 0   # L4 wins; L3 deduped away

    def test_l3_survives_when_no_l4_element_text(self):
        """When L4 has no element_text, L3 auto-rotation is kept."""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not available")

        vals = [f"verylongname_{i}" for i in range(5)]
        df = pd.DataFrame({"x_col": vals})
        raw_spec = {"mapping": {"x": "x_col"}}
        result = resolve_plot_config(raw_spec, {}, df)

        x_et = [l for l in result["layers"]
                if l["name"] == "modif_element_text" and l["params"].get("target") == "axis_text_x"]
        assert len(x_et) == 1
        assert x_et[0]["params"]["rotation"] == 45
