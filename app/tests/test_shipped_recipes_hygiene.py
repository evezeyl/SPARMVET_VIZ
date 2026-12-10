"""Shipped recipes must not carry keys the engine silently ignores, or schemas that cannot be built.

Found on 2026-11-11 (data-scientist review of 1_test_data_ST22_dummy): `facet_scales`, `labs` and
`coordinate_flip` at the top of a plot spec and `height` / `show_legend` in `plot_defaults` were
ignored without any message, and the data schema `Detailed_summary` could not be built while every
existing check passed. This file makes those three classes fail loudly for every shipped recipe.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_shipped_recipes_hygiene.py -q
"""
from pathlib import Path

from app.tests.example_data_templates import has_example_data
import pytest

from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.orchestrator import DataOrchestrator
from utils.config_loader import ConfigManager
from viz_factory.plot_config_resolver import _VALID_PLOT_DEFAULTS_KEYS, unknown_spec_keys

ROOT = Path(__file__).resolve().parents[2]
RECIPES_DIR = ROOT / "testing" / "recipes"
RECIPE_IDS = sorted(p.stem for p in RECIPES_DIR.glob("*.yaml") if not p.name.endswith(".data.yaml"))      # an example-data file (`<id>.data.yaml`, D-1022) is not a recipe
# A plot entry holds the content of the plot and the app-side keys (ui_label, ui_title, description, comment, taxonomy,
# plot_engine, tier3), both lists from the recipe specification. Any other key is dropped by the engine without a message.


def _raw(recipe_id):
    return ConfigManager(str(RECIPES_DIR / f"{recipe_id}.yaml")).raw_config


def _plot_specs(raw):
    for group in (raw.get("analysis_groups") or {}).values():
        for plot_id, entry in (group.get("plots") or {}).items():
            yield plot_id, entry or {}


@pytest.mark.parametrize("recipe_id", RECIPE_IDS)
def test_plot_defaults_has_only_known_keys(recipe_id):
    unknown = sorted(set(_raw(recipe_id).get("plot_defaults") or {}) - _VALID_PLOT_DEFAULTS_KEYS - {"layers"})
    assert not unknown, f"{recipe_id}: plot_defaults keys the engine ignores (a warning is printed for every plot): {unknown}"


@pytest.mark.parametrize("recipe_id", RECIPE_IDS)
def test_plot_specs_have_no_silently_ignored_keys(recipe_id):
    problems = {}
    for plot_id, spec in _plot_specs(_raw(recipe_id)):
        ignored = sorted(unknown_spec_keys(spec))
        if ignored:
            problems[plot_id] = ignored
    assert not problems, (
        f"{recipe_id}: plot spec keys that are dropped without a message "
        f"(use a layer such as facet_wrap with scales, labs or coord_flip instead): {problems}"
    )


@pytest.mark.parametrize("recipe_id", [r for r in RECIPE_IDS if has_example_data(RECIPES_DIR / f"{r}.yaml")])      # no example data, no data to build (D-1022)
def test_every_data_schema_builds(recipe_id):
    """Execute the tier-1 wrangling of every data schema, not only read its column names."""
    clear_data_analysis_recipe_cache()
    raw = _raw(recipe_id)
    orchestrator = DataOrchestrator(RECIPES_DIR)
    schemas = []
    for section in ("data_schemas", "additional_datasets_schemas"):
        schemas += list((raw.get(section) or {}).items())
    if isinstance(raw.get("metadata_schema"), dict):
        schemas.append(("metadata_schema", raw["metadata_schema"]))
    failures = {}
    for dataset_id, spec in schemas:
        try:
            orchestrator.prepare_ingredient(dataset_id, spec, recipe_id=recipe_id, recipe=raw).collect()
        except Exception as exc:  # noqa: BLE001 - report every schema that fails, with its reason
            failures[dataset_id] = f"{type(exc).__name__}: {str(exc)[:120]}"
    assert not failures, f"{recipe_id}: data schemas that cannot be built: {failures}"
