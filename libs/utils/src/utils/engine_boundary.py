"""The places of the code that may use an engine library, and the engine each one belongs to (stage 0 of the engine boundary, D-0455, D-0458).

A recipe names an engine (`python-polars` for the tables, `python-plotnine` for the plots, `utils.engines.ENGINE_TABLE`). Code that
imports Polars, plotnine, matplotlib, pandas or mizani, or that spells an engine's own names as data, is engine-specific. This
file is the one list of those places, so that the engine-specific parts are recorded as such and a new engine knows what must work
differently. Nothing here changes what the app does: it is a record, and a test (`libs/utils/tests/test_engine_boundary.py`) fails when
the code and the record disagree.

How a file says its engine (PROVISIONAL form, an agent's choice, not Eve's): one comment line at the top of the file,
`# engine: python-polars (what in this file belongs to the engine)`; two engines are joined with `+`. The test reads the line and
compares it with this list. The line stays outside the `@deps` block, so that the dependency tool reads the files as before.

Kinds (PROVISIONAL, an agent's classification of each file; the owner has not reviewed them):
- engine-library: part of the library of the engine itself (`libs/transformer/src` for python-polars, `libs/viz_factory/src` for
  python-plotnine) and imports the engine's library. Its own place; it stays.
- table-library: the app's own use of Polars as its table library (reading and writing files, holding a table, a script), or pandas for a
  table of the interface. Allowed for now; whether Polars keeps this role is an open choice of the owner.
- mixed: engine knowledge inside code that should be neutral or that belongs to the app (types, expressions, error classes, drawing).
  Allowed for now, to be moved.
- names-as-data: no import of the engine library; the file holds the engine's own names or grammar as data or as text it writes (action
  names, join kinds, formula text, plotnine layer names). These entries are found by hand and are NOT found by the test: a file of this
  kind that is missing here is not reported. The test only checks that an entry still exists, still mentions its engine and still has
  no import.

For every place that is not the engine's own, the stage that moves it is "not decided" (the owner decides it after the demo).

New code: do not import an engine library in a new file without adding the file here with its engine and kind, and do not spell the
names of an engine in a new place when a list of them exists (`utils.action_names`, `READINGS` and `FOLLOWED_JOINS` of `utils.step_effects`).

Names only: this module imports nothing.

# @deps
# provides: constant:PLACES, constant:LIBRARY_ENGINE, constant:KINDS, class:EnginePlace
# consumed_by: libs/utils/tests/test_engine_boundary.py
# doc: .claude/knowledge/decision_ledger.md (D-0455, D-0458)
# @end_deps
"""
from dataclasses import dataclass
from typing import Dict, Tuple

POLARS = "python-polars"
PLOTNINE = "python-plotnine"

# the import name of a library -> the engine it belongs to. pandas and matplotlib stand under the plot engine because that engine hands
# plotnine a pandas table and draws on matplotlib figures (`viz_factory.py`, `utils.engines.ENGINE_TABLE` packages); mizani is plotnine's own.
# PROVISIONAL: a use of pandas that has nothing to do with a plot (the help grid of the interface) is listed under it too, and said so.
LIBRARY_ENGINE: Dict[str, str] = {
    "polars": POLARS,
    "plotnine": PLOTNINE,
    "matplotlib": PLOTNINE,
    "pandas": PLOTNINE,
    "mizani": PLOTNINE,
}

ENGINE_LIBRARY = "engine-library"
TABLE_LIBRARY = "table-library"
MIXED = "mixed"
NAMES_AS_DATA = "names-as-data"
KINDS = (ENGINE_LIBRARY, TABLE_LIBRARY, MIXED, NAMES_AS_DATA)

ALLOWED_FOR_NOW = "allowed for now"
OWN_PLACE = "the engine's own place"
NOT_DECIDED = "not decided"


@dataclass(frozen=True)
class EnginePlace:
    """One file that may use an engine: its path from the repository root, its engine or engines, its kind and one phrase of why."""
    path: str
    engines: Tuple[str, ...]
    kind: str
    why: str          # the phrase the mark in the file repeats; no brackets
    standing: str     # OWN_PLACE for the engine's library, else ALLOWED_FOR_NOW
    stage: str        # the stage that moves it: NOT_DECIDED for everything that is not the engine's own place, "-" for the engine's own

    @property
    def mark(self) -> str:
        """The line the file carries at its top."""
        return f"# engine: {'+'.join(self.engines)} ({self.why})"


def _place(path: str, engines: str, kind: str, why: str) -> EnginePlace:
    own = kind == ENGINE_LIBRARY
    return EnginePlace(path, tuple(engines.split("+")), kind, why, OWN_PLACE if own else ALLOWED_FOR_NOW, "-" if own else NOT_DECIDED)


_T = "libs/transformer/src/transformer/"
_V = "libs/viz_factory/src/viz_factory/"
_U = "libs/utils/src/utils/"
_P = POLARS
_G = PLOTNINE
_PG = f"{POLARS}+{PLOTNINE}"
_GP = f"{PLOTNINE}+{POLARS}"

PLACES: Tuple[EnginePlace, ...] = tuple(_place(*row) for row in (
    # -- the engine libraries: imports of the engine's own library ------------------------------------------------------------------
    (_T + "actions/base.py", _P, ENGINE_LIBRARY, "the action registry and its engine field; every action is a function on a Polars LazyFrame"),
    (_T + "actions/composite.py", _P, ENGINE_LIBRARY, "the step_ actions: several Polars calls kept as one step"),
    (_T + "actions/modified.py", _P, ENGINE_LIBRARY, "the modif_ actions: Polars calls with a documented change"),
    (_T + "actions/polars_aggregations.py", _P, ENGINE_LIBRARY, "the polars_ table aggregations, each one a Polars call"),
    (_T + "actions/polars_calls.py", _P, ENGINE_LIBRARY, "the polars_ actions that wrap one Polars call each"),
    (_T + "actions/polars_rows.py", _P, ENGINE_LIBRARY, "the polars_ actions on rows, each one a Polars call"),
    (_T + "actions/polars_time_joins.py", _P, ENGINE_LIBRARY, "the polars_ rank, time and special join actions, each one a Polars call"),
    (_T + "anchor.py", _P, ENGINE_LIBRARY, "the stored tier tables, written and read as Parquet through Polars"),
    (_T + "data_assembler.py", _P, ENGINE_LIBRARY, "runs the join steps of a collection on Polars LazyFrames"),
    (_T + "data_wrangler.py", _P, ENGINE_LIBRARY, "runs the steps of a tier on a Polars LazyFrame"),
    (_T + "step_rows.py", _P, ENGINE_LIBRARY, "counts with Polars the lines a step would make before it makes them"),
    (_T + "join_diagnosis.py", _P, ENGINE_LIBRARY, "plain words for a join that Polars refuses"),
    (_T + "registry.py", _P, ENGINE_LIBRARY, "the bridge to the action registry; it imports Polars but does not use it"),
    (_V + "kept_colours.py", _G, ENGINE_LIBRARY, "reads the trained scales of a built plot and replaces their palette, so that the audited figure keeps the colours of the original"),
    (_V + "palettes.py", _G, ENGINE_LIBRARY, "asks mizani how many colours a ColorBrewer palette has"),
    (_V + "checked_plot.py", _G, ENGINE_LIBRARY, "the checked call that draws a plotnine plot and explains its failure; uses matplotlib figures"),
    (_V + "coords/core.py", _G, ENGINE_LIBRARY, "the plot components of the coord family, wrapping plotnine"),
    (_V + "facets/core.py", _G, ENGINE_LIBRARY, "the plot components of the facet family, wrapping plotnine"),
    (_V + "font_check.py", _G, ENGINE_LIBRARY, "asks matplotlib which font families are installed"),
    (_V + "group_order.py", _G, ENGINE_LIBRARY, "replaces the private plotnine function that orders the groups of a plot, so that the order is the same in every process"),
    (_V + "own_style.py", _G, ENGINE_LIBRARY, "sets the settings of matplotlib back to its own defaults, so that a style file of the computer does not change a figure"),
    (_V + "own_defaults.py", _G, ENGINE_LIBRARY, "gives every geom, stat and position of plotnine its own copy of the dict and list defaults, so that a draw of one plot cannot change the next"),
    (_V + "rows_not_drawn.py", _G, ENGINE_LIBRARY, "counts the rows of the table that a plotnine plot does not draw, by watching the build of a copy"),
    (_V + "geoms/core.py", _G, ENGINE_LIBRARY, "the plot components of the geom family, wrapping plotnine"),
    (_V + "guides/core.py", _G, ENGINE_LIBRARY, "the plot components of the guide family, wrapping plotnine"),
    (_V + "plotnine_parity.py", _G, ENGINE_LIBRARY, "the plot components, one for each plotnine object that needs no extra package"),
    (_V + "parameters.py", _G, ENGINE_LIBRARY, "reads the parameter list of an exact plot component from plotnine"),
    (_V + "arguments.py", _G, ENGINE_LIBRARY, "reads from plotnine which legends the statistic of a component makes by itself"),
    (_V + "positions/core.py", _G, ENGINE_LIBRARY, "the plot components of the position family, wrapping plotnine"),
    (_V + "axis_limits.py", _G, ENGINE_LIBRARY, "completes the limits of a plotnine scale when one end follows the data"),
    (_V + "false_plot.py", _G, ENGINE_LIBRARY, "refuses a plotnine plot that would show something false; reads its layers between the steps of the build, its scales, its bars and coord_trans"),
    (_V + "plot_size.py", _G, ENGINE_LIBRARY, "counts what a plotnine plot would make before plotnine makes it; reads its statistics, scales and geoms"),
    (_V + "scales/core.py", _G, ENGINE_LIBRARY, "the plot components of the scale family, wrapping plotnine; uses a matplotlib tick locator"),
    (_V + "themes/core.py", _G, ENGINE_LIBRARY, "the theme components and the title and label setters, wrapping plotnine"),
    (_V + "viz_factory.py", _GP, ENGINE_LIBRARY, "draws with plotnine; takes a Polars table and hands plotnine a pandas copy"),
    # -- mixed: engine knowledge inside code that should be neutral or that belongs to the app --------------------------------------
    (_U + "field_suggest.py", _P, MIXED, "suggests the input fields of a table from a sample of its file: Polars dtype names and a Polars read"),
    (_U + "filter_values.py", _P, MIXED, "builds Polars conditions for filters; the HOME table, the plot and the recipe action share it"),
    (_U + "step_values.py", _P, MIXED, "the dtypes a written value of a step is judged against"),
    (_U + "formula_check.py", _P, MIXED, "checks recipe formulas against the Polars expression grammar"),
    (_U + "missing_values.py", _P, MIXED, "the Polars rules for missing and not-a-number values in filters"),
    (_U + "polars_types.py", _P, MIXED, "the Polars dtype names a text file can hold, read from the installed Polars"),
    (_U + "recipe_check.py", _P, MIXED, "the recipe checker; holds a Polars type check and a Polars row-order rule"),
    (_V + "plot_config_resolver.py", _G, MIXED, "the plot settings cascade on plain dicts; it imports no plotnine and imports pandas only inside a function, for column type checks"),
    ("app/modules/held_files_view.py", _P, MIXED, "counts the rows of a held file lazily with a Polars expression, so that only the first rows are read"),
    ("app/modules/metadata_link.py", _P, MIXED, "builds the tables at the join as LazyFrames to compare the linking values with an uploaded metadata file, and catches Polars errors"),
    ("app/modules/orchestrator.py", _P, MIXED, "runs the tiers through the shared parts and the engine entry, types tables as LazyFrame and catches Polars errors"),
    ("app/modules/t3_audit_engine.py", _P, MIXED, "applies audit filters and drops with Polars casts and expressions"),
    (_U + "build_failure.py", _P, MIXED, "catches Polars errors of a computed table and cuts the query plan from their text"),
    ("app/shared/failure_kind.py", _P, MIXED, "names the Polars error types that say a fault of the recipe or its data"),
    ("app/shared/build.py", _GP, MIXED, "reads a source table into a Polars LazyFrame, completes its ids, chooses the engine entry that runs a tier, stores a built table and closes the matplotlib figure of a drawing proof; HOME and BLUEPRINT share it"),
    ("app/shared/gate.py", _P, MIXED, "the gate: runs a plan on one row and catches Polars errors; HOME and BLUEPRINT share it"),
    ("app/blueprint/draft_reader.py", _P, MIXED, "hands the shared data check a Polars LazyFrame of a draft recipe table, read by app/shared/build.py from the draft's example data"),
    ("app/blueprint/screen.py", _P, MIXED, "shows the first rows of a previewed Polars table as HTML, with a type annotation and the head of a DataFrame"),
    ("app/blueprint/join_ids.py", _P, MIXED, "counts the distinct key values of two Polars tables for the join form"),
    ("app/blueprint/preview_service.py", _P, MIXED, "collects the first rows and the row count of a previewed Polars LazyFrame"),
    ("app/modules/export_places.py", _P, MIXED, "types the table of each place as a LazyFrame and writes it as tab-separated text for the export"),
    ("app/shared/opening_build.py", _P, MIXED, "builds the tables as LazyFrames and reads the row count of a stored table"),
    ("app/modules/gallery_examples.py", _GP, MIXED, "builds a gallery example as a LazyFrame and sets the matplotlib backend to draw it"),
    ("app/handlers/home_theater.py", _P, MIXED, "the HOME handlers; holds Polars tables; its error pictures are made by the plot factory"),
    ("assets/scripts/figshare_plot_integration.py", _GP, MIXED, "a script that draws with plotnine and pandas directly, outside the engine registry"),
    # -- table-library: Polars as the app's own table library ------------------------------------------------------------------------
    ("libs/ingestion/src/ingestion/repeated_lines.py", _P, TABLE_LIBRARY, "reads a Parquet file and compares all the columns of its rows with Polars"),
    ("libs/ingestion/src/ingestion/declared.py", _P, TABLE_LIBRARY, "reads the declared types and missing-value texts into Polars"),
    ("libs/ingestion/src/ingestion/excel_handler.py", _P, TABLE_LIBRARY, "reads Excel sheets into Polars tables"),
    ("libs/ingestion/src/ingestion/ingestor.py", _P, TABLE_LIBRARY, "reads data files into Polars tables with the declared types"),
    ("libs/test_lab/src/test_lab/anonymiser.py", _P, TABLE_LIBRARY, "anonymises the IDs of Polars tables"),
    ("libs/test_lab/src/test_lab/reading.py", _P, TABLE_LIBRARY, "trims the cells of a user's file with Polars' own strip, the call HOME's recipes make"),
    ("libs/viz_gallery/src/viz_gallery/example_recipe.py", _P, TABLE_LIBRARY, "builds a gallery example recipe and reads its data with Polars"),
    ("libs/viz_gallery/src/viz_gallery/gallery_manager.py", _P, TABLE_LIBRARY, "checks the gallery examples and reads their data with Polars"),
    (_U + "id_completion.py", _P, TABLE_LIBRARY, "reads the id column of a table and adds the lines for the ids it lacks with Polars frames"),
    (_U + "hashing.py", _P, TABLE_LIBRARY, "reads Parquet metadata; it imports Polars but does not use it"),
    (_U + "table_compare.py", _P, TABLE_LIBRARY, "compares two collected Polars tables: counted whole-row diff, key check and paired view"),
    ("app/src/main.py", _G, MIXED, "chooses the matplotlib backend the app draws with, before anything draws"),
    ("app/src/server.py", _P, TABLE_LIBRARY, "reads the stored tier 1 table with a Polars Parquet scan"),
    ("app/handlers/gallery_handlers.py", _P, TABLE_LIBRARY, "shows a Polars table with the error when an example cannot load"),
    ("app/handlers/test_lab_handlers.py", _P, TABLE_LIBRARY, "reads uploaded files with Polars for the TEST_LAB tools"),
    ("app/modules/audit_run.py", _P, TABLE_LIBRARY, "reads the stored Polars tables of an audit copy with Parquet scans, counts their rows and compares two tables; hands out the lazy table a plot reads"),
    ("app/modules/place_samples.py", _P, TABLE_LIBRARY, "counts the different values of an id column of two Polars lazy tables"),
    ("app/modules/incomplete_removal.py", _P, TABLE_LIBRARY, "counts the rows a condition would still remove at another place, and lists the ids that remain beside a removed one, on Polars lazy tables"),
    ("app/modules/prepare_removal.py", _P, TABLE_LIBRARY, "counts the rows a prepared has-a-value step would remove from the Polars table of a place"),
    ("app/modules/calculated_values.py", _P, TABLE_LIBRARY, "compares the rows of the two tables of a figure and counts the ids a removal took, on Polars lazy tables"),
    ("app/modules/removal_facts.py", _P, TABLE_LIBRARY, "counts, per id, the lines of a counting table before and after a removal, on Polars lazy tables"),
    ("app/modules/help_registry.py", _G, TABLE_LIBRARY, "builds a pandas table for the help grid of the interface; no plot is drawn and plotnine is not used here, so pandas has no plot engine to belong to in this file; not decided"),
    ("assets/scripts/SF_create_data_analysis_recipe.py", _P, TABLE_LIBRARY, "a script that reads one data file with Polars to write a recipe"),
    ("assets/scripts/create_data_analysis_recipe.py", _P, TABLE_LIBRARY, "a script that reads data files with Polars to write a recipe"),
    ("assets/scripts/create_import_test_files.py", _P, TABLE_LIBRARY, "a script that writes the Data Import test files with Polars"),
    ("assets/scripts/declare_missing_values.py", _P, TABLE_LIBRARY, "a script that reads the data with Polars to declare the missing-value texts"),
    ("assets/scripts/figshare_triple_integration.py", _P, TABLE_LIBRARY, "a script that reads and joins downloaded tables with Polars"),
    ("assets/scripts/join_identity.py", _P, TABLE_LIBRARY, "builds the tables of every shipped recipe to compare them before and after a change of how data files are named"),
    ("assets/scripts/golden_baseline.py", _GP, TABLE_LIBRARY, "builds the tables and pictures of every shipped recipe for the baseline; sets the matplotlib backend"),
    ("assets/scripts/migrate_recipe_format.py", _P, TABLE_LIBRARY, "runs Polars on purpose to show that the migrated recipe gives the same table"),
    ("assets/scripts/recipe_pictures.py", _GP, TABLE_LIBRARY, "draws the plots of the recipes through the app path and stores the pictures; sets the matplotlib backend; it imports Polars but does not use it"),
    # -- names-as-data: no import; the file holds the engine's names or grammar as data or as text it writes -----------------------
    (_T + "engine_python_polars.py", _P, NAMES_AS_DATA, "the entry file of the engine python-polars; it names the engine and imports no library"),
    (_T + "actions/min_items.py", _P, NAMES_AS_DATA, "the list of the polars_ actions that need a minimum number of items"),
    (_V + "engine_python_plotnine.py", _G, NAMES_AS_DATA, "the entry file of the engine python-plotnine; it names the engine and imports no library"),
    (_V + "registry.py", _G, NAMES_AS_DATA, "the registry of plot components and their plotnine field, with names of plotnine objects"),
    (_U + "action_names.py", _P, NAMES_AS_DATA, "the names of the Polars actions that code outside the registry spells"),
    (_U + "step_words.py", _P, NAMES_AS_DATA, "the words for each Polars action and its arguments, by action name"),
    (_U + "step_effects.py", _P, NAMES_AS_DATA, "what each Polars action writes or keeps, by action name and join kind"),
    (_U + "join_keys.py", _P, NAMES_AS_DATA, "the join kinds and the row actions of Polars that keep or lose a key"),
    (_U + "recipe_graph.py", _P, NAMES_AS_DATA, "reads the Polars select and drop actions to know the columns of a table"),
    (_U + "remove_from_all.py", _P, NAMES_AS_DATA, "writes the Polars filter action that removes values from a table"),
    (_U + "audit_copy.py", _P, NAMES_AS_DATA, "refuses a drop of a join key; it reads the name of the Polars drop action through utils.action_names and spells it only in text"),
    (_U + "step_migration.py", _P, NAMES_AS_DATA, "the table of old action names and the Polars action that replaces each, held as text; it imports no engine library"),
    (_U + "component_names.py", _G, NAMES_AS_DATA, "reads the shape of the name of a plot component: the prefix and the plotnine name after it"),
    (_V + "old_names.py", _G, NAMES_AS_DATA, "the names the plot components had before the prefixes plotnine_, modif_ and step_, and the sentence that refuses one"),
    (_U + "smooth_weight.py", _G, NAMES_AS_DATA, "the methods of plotnine's smooth statistic and which of them read a mapped weight"),
    (_U + "random_layers.py", _G, NAMES_AS_DATA, "the plotnine geoms, positions and stats that draw random numbers"),
    (_U + "plot_text_check.py", _G, NAMES_AS_DATA, "reads the texts that plotnine evaluates: facet formulas and stat functions"),
    (_U + "t3_translator.py", _P, NAMES_AS_DATA, "writes the Polars filter and drop actions of an audit step"),
    (_U + "table_keys.py", _P, NAMES_AS_DATA, "puts the installed polars version into every key of a stored table"),
    ("libs/viz_gallery/src/viz_gallery/picture_key.py", _G, NAMES_AS_DATA, "puts the installed plotnine version into the key of a gallery picture"),
    ("app/shared/plan_composer.py", _P, NAMES_AS_DATA, "reads the column plan from a Polars LazyFrame with its schema call"),
    ("assets/scripts/viz_rename_table.py", _G, NAMES_AS_DATA, "the table of old plot component names and the plotnine names that replace them"),
    ("assets/scripts/migrate_plot_specs.py", _G, NAMES_AS_DATA, "maps the old plot shorthand to plotnine geom layer names and writes them into recipes"),
    ("libs/utils/src/utils/recipe_factory.py", _G, NAMES_AS_DATA, "writes a plot entry whose default layer is the plotnine geom_bar"),
    ("scripts/audit_package_deps.py", _PG, NAMES_AS_DATA, "names Polars and plotnine as the packages that carry a parity rule"),
))
