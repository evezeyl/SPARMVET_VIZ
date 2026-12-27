"""The catalogues of the registries as plain data: the one place that builds them (DEC03: one checker, one set of catalogues; D-1137).

`checker_catalogs` is what the recipe checker (`utils.recipe_check.check_recipe`) needs: the actions with their form schema, the plot
components, the arguments each accepts, the parameters a recipe may never write (with why and what to write instead), what each is to plotnine (exact, modified, own), the themes, the old action names and the engine
of every action and component. HOME's gate, BLUEPRINT's validate action, the Gallery check, the forms of `utils.recipe_forms` and the
scripts read it. `action_schemas` and `component_schemas` are the two registries of forms on their own (the help grid).

Built here because only the app layer may read two libraries (Clear Lines). Importing the two libraries registers every action and
plot component, so a catalogue is never read before the registries are full.

Consumed by: HOME (`app/shared/gate.py`, `app/modules/data_analysis_recipe_validator.py`, `app/modules/gallery_examples.py`), `app/src/server.py`,
`app/modules/help_registry.py`, `assets/scripts/create_data_analysis_recipe.py`, the tests of the checker.
If deleted: no recipe is checked (HOME lists no recipe).

# @deps
# provides: function:checker_catalogs, function:engine_tables, function:action_schemas, function:component_schemas
# consumes: libs/transformer/src/transformer/actions/base.py (ACTION_SCHEMAS, ACTION_ENGINES), libs/viz_factory/src/viz_factory/registry.py (PLOT_COMPONENTS, COMPONENT_SCHEMAS, COMPONENT_ENGINES, REFUSED_PARAMETERS), libs/viz_factory/src/viz_factory/arguments.py (argument_catalog, list_only_catalog), libs/utils/src/utils/step_migration.py (removed_action_catalog)
# consumed_by: app/shared/gate.py, app/modules/data_analysis_recipe_validator.py, app/modules/gallery_examples.py, app/modules/help_registry.py, app/src/server.py, app/handlers/trial_handlers.py, assets/scripts/create_data_analysis_recipe.py, app/tests/test_shared_catalogues.py
# doc: .claude/knowledge/decision_ledger.md (D-1137, D-0238), .claude/design/studies/blueprint_2026-12/round2/design.md (sections 1.1, 1.5)
# @end_deps
"""
from utils.component_names import is_family
from utils.step_migration import removed_action_catalog


def _registries():
    """Import the two libraries so that every action and plot component is registered; return their registries."""
    import transformer.actions  # noqa: F401  (importing it registers the actions)
    import viz_factory  # noqa: F401  (importing it registers the plot components)
    from transformer.actions import base as actions
    from viz_factory import registry as components
    return actions, components


def action_schemas() -> dict:
    """The form schema (`ui_schema`) of every registered action, by name: a copy of the registry."""
    actions, _ = _registries()
    return dict(actions.ACTION_SCHEMAS)


def component_schemas() -> dict:
    """The form schema of every registered plot component, by name: a copy of the registry."""
    _, components = _registries()
    return dict(components.COMPONENT_SCHEMAS)


def engine_tables() -> dict:
    """The engine of every registered action and plot component, for the checker (`action_engines`, `component_engines`).

    Read from the registries of the libraries: each registering decorator stores the field `engine` (D-0238), so the checker
    refuses a step under another engine's block by what the registry says, not by the prefix of a name.
    """
    actions, components = _registries()
    return {"action_engines": dict(actions.ACTION_ENGINES), "component_engines": dict(components.COMPONENT_ENGINES)}


def checker_catalogs() -> dict:
    """The registries as plain data for `check_recipe`: the actions with their form schema, the plot components, the
    arguments each accepts, what each is to plotnine (exact, modified, own), the forms of the layers, the themes, the old
    action names and the engine of every action and component."""
    from viz_factory.arguments import aesthetic_names, argument_catalog, list_only_catalog
    from viz_factory.old_names import REMOVED_COMPONENTS, old_component_names
    from viz_factory.plot_config_resolver import is_partial_theme
    from viz_factory.arguments import computed_legend_catalog, look_catalog

    _, components_registry = _registries()
    arguments = argument_catalog()
    schemas = component_schemas()
    components = set(components_registry.PLOT_COMPONENTS)
    return {
        "actions": action_schemas(),
        "components": components,
        "aesthetics": aesthetic_names(),                                                              # the boxes of a plot's mapping; the checker does not read it
        "component_arguments": {name: (None if arguments.get(name) is None else set(arguments[name])) for name in components},
        "component_list_only": {name: set(found) for name, found in list_only_catalog().items()},      # where plotnine takes a list and no text (utils.list_params)
        "component_refused": {name: dict(found) for name, found in components_registry.REFUSED_PARAMETERS.items()},
        "component_kinds": {name: schemas[name]["plotnine"] for name in components},
        "component_schemas": {name: schemas[name] for name in components},   # the forms of the layers (utils.recipe_forms, D-1198); the checker does not read it
        "themes": {name for name in components if is_family(name, "theme")},
        "old_action_names": removed_action_catalog(),
        "old_components": dict(old_component_names()),
        "removed_components": dict(REMOVED_COMPONENTS),                                                # (what, what to write instead)
        "partial_themes": {name for name in components if is_family(name, "theme") and is_partial_theme(name)},
        "component_creates": computed_legend_catalog(),                                               # legends a statistic makes itself
        "looks": look_catalog(),                                                                      # what each geom and statistic takes (PS14)
        **engine_tables(),
    }
