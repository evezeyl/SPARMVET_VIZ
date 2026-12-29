# engine: python-polars (runs a plan on one row and catches Polars errors)
"""HOME's gate: the verdict on a recipe and the check of its data, shared by HOME and BLUEPRINT (D-1137; design round 2, section 1.1; slice BP-S9).

The verdict (`validate_data_analysis_recipe`) is the strict recipe checker (`utils.recipe_check`, with the coverage HOME requires), then the engine's own
load (`engine_load_problems`); a check that raises refuses the recipe, never accepts it. The data check (`check_data`) reads every table of the recipe through a
`TableReader`, checks its declared fields against the real columns, runs the tier-1 steps on one row, and makes the three checks of the ids (warnings only, D-0581).
The words HOME tells about the result (`data_status_text`, the contact, the refusal text) stay in `app/modules/data_analysis_recipe_validator.py`.

Two things are HOME's and are handed in, because `app/shared` imports nothing of `app.modules` (`app/tests/test_import_boundary.py`, rule 2):
the length of the stored names (`name_check`, `app/modules/name_budget.py`: it knows the file names HOME stores its tables under) and the reader of the tables
(`TableReader`, `app/modules/home_data_check.py`: it knows the session's copies, the example data and the folders of the app). When the build of a table
moves to `app/shared/build.py` (S8b, S8c) the name rule and the reader can move here.

Consumed by: `app/src/bootloader.py` (HOME's load gate, ADR-094, ADR-107), `app/modules/home_data_check.py`, `app/modules/session_import.py`,
`app/modules/data_analysis_recipe_validator.py` (the problem class, the upload report), `assets/scripts/recipe_pictures.py`, the tests of the gate.
If deleted: HOME lists no recipe (no verdict) and no recipe data is checked.

# @deps
# provides: class:DataAnalysisRecipeProblem, const:REQUIRED_COVERAGE, const:SHOWN_ADVICES, class:DataCheck, class:TableReader, type:NameCheck, function:graph_of, function:checker_problems, function:checker_advices, function:validate_data_analysis_recipe, function:engine_load_problems, function:check_data, function:zero_rows_warning, function:count_steps_written, function:unread_steps_problem
# consumes: app/shared/catalogues.py (checker_catalogs), libs/utils/src/utils/recipe_loader.py (load_recipe, check_recipe_file), libs/utils/src/utils/recipe_graph.py (build_graph), libs/utils/src/utils/recipe_tiers.py (named_places), libs/utils/src/utils/id_completion.py (METADATA_ID, declared_id_columns, duplicate_ids_refusal), libs/utils/src/utils/config_loader.py (ConfigManager), libs/utils/src/utils/table_keys.py (load_error_text), libs/transformer/src/transformer/data_wrangler.py (tier_steps)
# consumed_by: app/src/bootloader.py, app/modules/home_data_check.py, app/modules/data_analysis_recipe_validator.py, app/modules/session_import.py, app/handlers/recipe_gate_handlers.py, assets/scripts/recipe_pictures.py, app/tests/test_gate_equality.py
# doc: .claude/rules/rules_data_analysis_recipe_structure.md#11, .claude/knowledge/decision_ledger.md (D-1137, D-0760, D-0763, D-0773, D-1117), .claude/knowledge/architecture_decisions.md#ADR-107
# @end_deps
"""
import io
import logging
from contextlib import redirect_stderr
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Iterator, Optional, Protocol, Union

import polars as pl
from transformer.data_wrangler import DataWrangler
from utils.config_loader import ConfigManager
from utils.fix_text import with_fix
from utils.id_completion import METADATA_ID, declared_id_columns, duplicate_ids_refusal
from utils.recipe_graph import RecipeGraph, RecipeGraphError, build_graph
from utils.recipe_loader import check_recipe_file, load_recipe
from utils.recipe_place import RecipeLines, step_number_of, step_path, with_place
from utils.build_failure import short_engine_text
from utils.recipe_tiers import NAMED_TIERS, named_places
from utils.table_keys import load_error_text

from app.shared.build import date_from_text_refusals
from app.shared.catalogues import checker_catalogs
from app.shared.failure_kind import APP, FILE, fault_owner

_LOG = logging.getLogger(__name__)

# HOME's rule of the length of the stored names: (the recipe, the recipe id) -> None, or (the problem, the tip) in plain words (`app.modules.name_budget.name_problem`).
NameCheck = Callable[[dict, str], Optional[tuple[str, str]]]


# What the recipe checker must have looked at before a recipe is accepted (its `coverage`): the form of the file, every
# step against the action registry, every plot layer against the component registry, every step and layer against the engine of its block,
# and the columns of every table (the checks that need the recipe graph, J08).
REQUIRED_COVERAGE = frozenset({"structure", "actions", "components", "engines", "columns"})
# Advices that tell the author what a choice does to the result (a float join key, a join of a table with itself, a position step after an unfixed row order).
# They are for the author: BLUEPRINT shows every advice of the checker, HOME shows none. `checker_advices` (the audit of the shipped recipes) keeps these.
SHOWN_ADVICES = frozenset({"J12", "J13", "ST13", "ST14", "ST15", "ST17", "E06", "S12"})   # E06 (D-1347): the app chose another marker name than the one written

# Sections whose entries (dataset id -> spec) may carry tier1 and tier2 (D-0250).
_SCHEMA_SECTIONS = ("data_schemas", "additional_datasets_schemas")

@dataclass(frozen=True)
class DataAnalysisRecipeProblem:
    """One problem found in a data analysis recipe: which file, where in it, what is wrong, how to fix."""

    data_analysis_recipe: str
    location: str
    problem: str
    tip: Optional[str] = None
    # Set by the DATA check only (D-0763, D-0764, D-1687): "missing_file" (the file is not there) or "wrong_file" (it is there and does not fit the recipe: a fault of
    # the FILE), or "machine_fault" / "app_fault" (the read failed because of the machine or of the app's own code, never the file: said as such, with a suggestion),
    # with the table and the file it is about; None for every problem of the recipe itself. W4b: "missing_file" with no file and `in_session` True: the table has no file in a
    # session that holds its data only in itself (a template with an example-data file, D-0966, D-0968).
    kind: Optional[str] = None
    table: Optional[str] = None
    file: Optional[str] = None
    in_session: bool = False
    # "File <name>, line <n> (<path of keys>)" in the recipe file the user can correct (D-0342), or None: the place was not found there.
    place: Optional[str] = None

    def __str__(self) -> str:
        if self.place:
            return with_place(with_fix(f"{self.data_analysis_recipe}: {self.problem}", self.tip or "", label="Tip"), self.place)
        return with_fix(f"{self.data_analysis_recipe}: {self.location}: {self.problem}", self.tip or "", label="Tip")

    def text(self) -> str:
        """The problem and its tip as one sentence, the way HOME's gate notes show it (`utils.fix_text.with_fix`), then where it is written."""
        said = with_fix(self.problem, self.tip or "")
        return with_place(said, self.place) if self.place else said


def _placed(problems: list, raw: Any, correctable: Optional[Union[str, Path]]) -> list:
    """`problems` with the file and line of each place in `correctable`, the recipe file the user can correct; nothing is read when there is none of either."""
    if not problems or correctable is None:
        return problems
    lines = RecipeLines(correctable)
    return [replace(p, place=lines.suffix(raw, p.location)) for p in problems]


def _tiered_bodies(raw: dict) -> Iterator[tuple[str, object]]:
    """Yield (location, body) for every table and every join of a data analysis recipe: the places whose `tier1` and
    `tier2` (each a mapping with `steps`, D-0250) the engine runs."""
    for section in _SCHEMA_SECTIONS:
        entries = raw.get(section)
        if not isinstance(entries, dict):
            continue
        for ds_id, spec in entries.items():
            yield f"{section}.{ds_id}", spec
    if "metadata_schema" in raw:
        yield "metadata_schema", raw["metadata_schema"]
    assemblies = raw.get("joins")
    if isinstance(assemblies, dict):
        for assembly_id, spec in assemblies.items():
            yield f"joins.{assembly_id}", spec


def count_steps_written(node: object) -> int:
    """How many steps are written in a piece of a recipe, wherever they are: the items of a list that are mappings with
    an `action`. It does not know the tiers, on purpose: it is the count the readers of the tiers are held against
    (`engine_load_problems`, `validate_data_analysis_recipe_data`), so a reader that looks in the wrong place cannot
    hide the steps it did not read (D-0050)."""
    if isinstance(node, dict):
        return sum(count_steps_written(value) for value in node.values())
    if isinstance(node, list):
        return sum(1 for item in node if isinstance(item, dict) and "action" in item) + sum(count_steps_written(item) for item in node)
    return 0


def unread_steps_problem(name: str, location: str, written: int, read: int) -> Optional["DataAnalysisRecipeProblem"]:
    """The problem to report when the check read fewer steps than the recipe writes, else None.

    A check that finds steps in the text of the recipe and runs none of them has checked nothing; saying nothing then
    would pass a recipe that was never looked at (the `retest_bad_select_column` recipe passed the load gate for that reason
    when the readers still looked for `wrangling`). It is a fault of the app, never a pass."""
    if written == read:
        return None
    return DataAnalysisRecipeProblem(
        name, location,
        f"the check read {read} of the {written} steps written here, so {written - read} step(s) were not checked",
        "This is a fault of the app, not of the data analysis recipe: report it. A recipe is never accepted on a partial check.")



def graph_of(raw) -> Optional[RecipeGraph]:
    """The recipe graph the checker's column checks need (J08), or None when the recipe cannot be drawn as a graph.

    None is not a silent skip: a recipe the graph refuses (an unknown ingredient, a plot with no table, a cycle, a repeated id) also
    carries an error of the checker itself (J04, PS02, X1, S01, J05 ...), and a recipe checked without the columns is never accepted
    (`REQUIRED_COVERAGE`)."""
    if not isinstance(raw, dict):
        return None
    try:
        return build_graph(raw)
    except RecipeGraphError:
        return None


def _check_file(path: Path, profile: str, home_gate: bool = False):
    """`check_recipe_file` with the recipe graph, so that the column checks run in the app as they do in the tests."""
    raw, _ = load_recipe(path)
    return raw, check_recipe_file(path, profile, catalogs=checker_catalogs(), graph=graph_of(raw), home_gate=home_gate)


# The exceptions that a recipe of a wrong shape can make the check raise (a value of the wrong kind where it reads text, a mapping or a list).
# Any other exception is not a fact about the recipe.
_SHAPE_EXCEPTIONS = (TypeError, KeyError, AttributeError, ValueError, IndexError)


def _check_failed_problem(path: Path, exc: BaseException) -> DataAnalysisRecipeProblem:
    """The one problem for a recipe that the check itself failed on: the recipe is refused, never accepted on an exception.

    The same form as `uploaded_recipe_report` ("[CHECK] ..."); it names the recipe and gives the exception. Only an exception that a
    recipe of a wrong shape can cause says that the shape of the recipe is the cause; any other (an import that failed, a file the
    check could not read) says that the check could not run, which is a fault of the app or of its installation."""
    if isinstance(exc, _SHAPE_EXCEPTIONS):
        return DataAnalysisRecipeProblem(
            path.name, "check",
            f"[CHECK] the recipe {path.name} could not be checked: the check itself failed on the shape of this recipe ({type(exc).__name__}: {exc}); the recipe is not accepted",
            "Look for a value of the wrong kind (a list where text is expected, a mapping where a list is expected). If the recipe looks right, this is a fault of the app: report it.")
    return DataAnalysisRecipeProblem(
        path.name, "check",
        f"[CHECK] the recipe {path.name} could not be checked: the check could not run ({type(exc).__name__}: {exc}); the recipe is not accepted",
        "This is a fault of the app or of its installation, not of the recipe: report it.")


def checker_problems(path: Path, profile: str = "run", home_gate: bool = False, *, correctable: Optional[Path] = None) -> list[DataAnalysisRecipeProblem]:
    """The errors of the strict recipe checker (format 1) for the file, as problems of this module.

    An advice of the checker is not a problem here: it does not stop a recipe. When the checker could not look at the
    actions or the plot components, that is a problem of its own: a recipe is never accepted on a partial check."""
    try:
        raw, result = _check_file(path, profile, home_gate)
    except Exception as exc:
        return [_check_failed_problem(path, exc)]
    problems = [DataAnalysisRecipeProblem(path.name, p.path or "recipe", f"[{p.code}] {p.message}", p.fix or None)
                for p in result.errors]
    missing = REQUIRED_COVERAGE - result.coverage
    if missing and not problems:
        problems.append(DataAnalysisRecipeProblem(
            path.name, "check", "the recipe check did not cover: " + ", ".join(sorted(missing)),
            "This is a fault of the app, not of the data analysis recipe: report it."))
    return _placed(problems, raw, correctable)


def checker_advices(path: Path, profile: str = "run") -> list[DataAnalysisRecipeProblem]:
    """The advices of the strict recipe checker for the file, as problems of this module; they never stop a recipe.

    An advice says what a choice of the recipe means (a float join key, a join of a table with itself on the same key).
    It never refuses a recipe. HOME does not show advices: they are told to the recipe's author in BLUEPRINT."""
    path = Path(path)
    if not path.is_file():
        return []
    try:
        _, result = _check_file(path, profile)
    except Exception as exc:
        return [_check_failed_problem(path, exc)]
    return [DataAnalysisRecipeProblem(path.name, p.path or "recipe", f"[{p.code}] {p.message}", p.fix or None)
            for p in result.advices if p.code in SHOWN_ADVICES]


def validate_data_analysis_recipe(path: Union[str, Path], profile: str = "run", home_gate: bool = False, *,
                                  name_check: Optional[NameCheck], correctable: Optional[Path] = None) -> list[DataAnalysisRecipeProblem]:
    """Return all problems of the data analysis recipe at path (empty list when it is valid).

    First the strict checker of recipe format 1 (`check_recipe`: form, keys, steps against the action registry, plot
    layers against the component registry); a recipe it refuses is not handed to the engine. Then the engine's own
    load (`engine_load_problems`), which finds what only loading shows.

    `home_gate=True` adds the rules of HOME's gate only (S11, D-0773); `Bootloader._gate_one` is the one caller that sets it.
    `name_check` is HOME's rule of the length of the stored names (`engine_load_problems`). It is required: a caller that wants no judgement of
    the names passes `name_check=None`, written at the call (D-1117, D-1120).

    `correctable` is the recipe file the user can correct (`path` itself, or the template when `path` is a session's copy of it): each problem then says its file
    and line there (D-0342). Without it no line is said."""
    path = Path(path)
    if not path.is_file():
        return [DataAnalysisRecipeProblem(path.name, "file", f"data analysis recipe file not found: {path}")]
    try:
        return (checker_problems(path, profile, home_gate, correctable=correctable)
                or engine_load_problems(path, name_check=name_check, correctable=correctable))
    except Exception as exc:  # the one guard of the gate: a check that raises refuses the recipe, never accepts it
        return [_check_failed_problem(path, exc)]


def engine_load_problems(path: Union[str, Path], *, name_check: Optional[NameCheck], correctable: Optional[Path] = None) -> list[DataAnalysisRecipeProblem]:
    """What only the engine's own load shows: a missing include, a step list the engine cannot resolve, an id that
    differs from the file name, and, when `name_check` is given, a name too long for the path budget. The second half of
    `validate_data_analysis_recipe`; it never ends the program.

    `name_check` is HOME's rule of the stored names (`app.modules.name_budget.name_problem`, D-1117): it needs the file names HOME stores its
    tables under, which `app/shared` may not import (`test_import_boundary.py`, rule 2), so HOME's callers hand it in. It is a required keyword, so no caller
    skips the rule by forgetting it; `name_check=None` is a decision, written at the call (`app/tests/test_gate_equality.py`)."""
    path = Path(path)
    name = path.name
    if not path.is_file():
        return [DataAnalysisRecipeProblem(name, "file", f"data analysis recipe file not found: {path}")]
    # ConfigManager ends the program (SystemExit) and prints a FATAL block to stderr on a
    # contradictory data analysis recipe (ADR-077). A validator used from the app must not do that:
    # catch it and keep the FATAL line as the problem text.
    captured = io.StringIO()
    try:
        with redirect_stderr(captured):
            raw = ConfigManager(str(path)).raw_config
    except (Exception, SystemExit) as exc:
        return [DataAnalysisRecipeProblem(name, "load", load_error_text(captured.getvalue(), exc))]
    if not isinstance(raw, dict):
        return [DataAnalysisRecipeProblem(name, "load", "data analysis recipe root is not a mapping")]

    problems: list[DataAnalysisRecipeProblem] = []
    # The file name is the data analysis recipe id (selector, cache, sessions, export). The id: key of the
    # file is the root-key marker of a data analysis recipe and is shown in the audit panel, so it must say the same.
    file_id = raw.get("id")
    if file_id is not None and str(file_id) != path.stem:
        problems.append(DataAnalysisRecipeProblem(
            name, "id", f"id '{file_id}' differs from the file name '{path.stem}'.",
            f"Set 'id: {path.stem}', or rename the file to '{file_id}.yaml'; the file name without .yaml is the data analysis recipe id."))
    # D-1117: a name too long for the path budget is refused here, in HOME's gate (here, not in the checker: it depends on the system, not on the recipe format)
    too_long = name_check(raw, path.stem) if name_check is not None else None
    if too_long is not None:
        problems.append(DataAnalysisRecipeProblem(name, "names", too_long[0], too_long[1]))
    read = 0
    block_problems = False
    for location, body in _tiered_bodies(raw):
        try:
            read += len(DataWrangler.tier_steps(body, "tier1"))
        except Exception as exc:
            block_problems = True
            problems.append(DataAnalysisRecipeProblem(name, f"{location}.tier1", str(exc), getattr(exc, "tip", None)))
        # The named places written inside the table (D-1452): each is read as the build reads it (`app.shared.build`: the place's data_engine and steps only).
        for tier in NAMED_TIERS:
            for place_id, place in named_places(body, tier).items():
                held = {tier: {key: place[key] for key in ("data_engine", "steps") if key in place}}
                try:
                    read += len(DataWrangler.tier_steps(held, tier))
                except Exception as exc:
                    block_problems = True
                    problems.append(DataAnalysisRecipeProblem(name, f"{location}.{tier}.{place_id}", str(exc), getattr(exc, "tip", None)))
    # A plot holds no steps (D-1426): it reads the place its `from:` names, so a step list written in a plot entry is read by nothing and the count below refuses it.
    plot_written = 0
    for group in (raw.get("analysis_groups") or {}).values() if isinstance(raw.get("analysis_groups"), dict) else []:
        plots = group.get("plots") if isinstance(group, dict) else None
        for plot_id, entry in (plots or {}).items() if isinstance(plots, dict) else []:
            if isinstance(entry, dict):
                plot_written += count_steps_written(entry)
    if not block_problems:
        # Written: everything in the recipe except `analysis_groups` and `plots` (ConfigManager keeps a flat copy of the plot entries
        # under `plots`: counting it would count every plot step twice) plus the whole of each plot entry, so that a step list the
        # engine does not read in a plot (anywhere but `tier3.steps`) is written and never read, and the count refuses it.
        written = count_steps_written({key: value for key, value in raw.items() if key not in ("analysis_groups", "plots")}) + plot_written
        unread = unread_steps_problem(name, "recipe", written, read)
        if unread is not None:
            problems.append(unread)
    return _placed(problems, raw, correctable)


@dataclass(frozen=True)
class DataCheck:
    """What the check of the data found: `problems` (a recipe with one is refused by HOME's gate) and `ids`, the three checks of the ids (`utils.id_completion`),
    which are WARNINGS ONLY: they never make a problem and never refuse or hide a recipe (D-0581). `ids` is None when no table takes part in the completion or
    when the checks could not be made (`ids_error` then says why; the reading problems of the tables are in `problems`)."""
    problems: list
    ids: Optional[object] = None
    ids_error: Optional[str] = None
    warnings: list = field(default_factory=list)   # plain sentences, never a refusal: a table with no rows (D-0745), lines that are there more than once (D-0747)
    incomplete: bool = False      # one of the checks behind the warnings could not be made (its warning says why): the result is never kept for a later ask


def zero_rows_warning(table: str) -> str:
    """The plain warning for a table with no rows (D-0745, her answer Q-004; PROVISIONAL words): accepted, never refused."""
    return (f"The table '{table}' has no rows. An empty table is either empty on purpose or a wrong format that the checks did not catch: "
            "look at the file before you trust a figure drawn from it.")


class TableReader(Protocol):
    """What the data check needs from the one that reads the tables of a recipe: one table as its view reads it, and the ids.

    HOME's reader is `app.modules.home_data_check.HomeTableReader` (the session's copies, the example data); a test hands in a small one."""

    def prepare_ingredient(self, table_id: str, schema: dict, recipe_id: str, recipe: dict) -> pl.LazyFrame:
        """The table as the build reads it (the ingestion with the declared types, the completion of the ids, tier 1); raises its own plain error."""

    def duplicate_ids_of(self, table_id: str, schema: dict, recipe_id: str) -> list:
        """The entity ids that appear on more than one line of the table, as `utils.id_completion.duplicate_ids` gives them."""

    def repeated_lines_of(self, table_id: str, schema: dict, recipe_id: str) -> Optional[str]:
        """The warning for a table whose file holds lines more than once, the same in every column, or None (`app.shared.build.repeated_lines_of`, D-0747)."""

    def empty_cells_of(self, table_id: str, schema: dict, recipe_id: str) -> Optional[str]:
        """The warning for empty cells the recipe does not call "no value", or None (`app.shared.build.empty_cells_of`, D-1855)."""

    def id_report(self, recipe_id: str, recipe: dict):
        """The three checks of the ids (`utils.id_completion.IdReport`), or None when no table takes part."""

    def reads_only_session(self, recipe_id: str) -> bool:
        """True when the view reads this recipe only from its session: a table with no file there has none (D-0968)."""

    def explain_failure(self, exc: BaseException, table_id: str, schema: dict, recipe_id: str, recipe: dict) -> Exception:
        """The plain error for a table whose tier-1 steps gave the engine's error `exc`: the step and what is wrong (`app.shared.build.explain_table_failure`)."""

    def file_problem_kind(self, recipe_id: str, table_id: str, schema: dict) -> tuple[str, Optional[str]]:
        """("missing_file" | "wrong_file", the file) for a table that could not be read: decided by looking at the place, not at the type of the error (D-0763, D-0764)."""


def fault_kind_of(exc: BaseException) -> Optional[str]:
    """None when the error is a fault of the file (it is then told as a missing or a wrong file, by the place of the file); "machine_fault" or "app_fault" otherwise (D-1687):
    the data check never calls a fault of the machine or of the app a wrong file."""
    owner = fault_owner(exc)
    return None if owner == FILE else ("app_fault" if owner == APP else "machine_fault")


def _failed_step(exc: BaseException, reader: TableReader, ds_id: str, spec: dict, recipe_id: str, raw: dict,
                 lines: Optional[RecipeLines]) -> tuple[str, Optional[str], Optional[str]]:
    """(what to say, the tip, the place) for a table whose read or tier-1 steps failed: the engine's own error is told by its step and without its query plan
    (the technical text goes to the log), and the failed step is located in the recipe file the user can correct."""
    error = exc
    if isinstance(exc, pl.exceptions.PolarsError):
        _LOG.info("data check of the table %s: %s", ds_id, exc)
        try:
            error = reader.explain_failure(exc, ds_id, spec, recipe_id, raw)
        except Exception:      # noqa: BLE001 - the explanation of a failure never replaces it
            error = exc
    step = step_number_of(error)
    place = lines.suffix(raw, step_path(raw, ds_id, 1, step)) if lines is not None and step else None
    said = short_engine_text(error) if isinstance(error, pl.exceptions.PolarsError) else str(error)
    tip = getattr(error, "tip", None)
    if error is not exc and said and said[-1] not in ".!?":      # HOME writes the tip straight after it
        said += "."
    return said, tip, place


def check_data(path: Union[str, Path], reader: TableReader, with_ids: bool = True, *, correctable: Optional[Path] = None) -> DataCheck:
    """Read every dataset of the data analysis recipe through `reader` and check its declared fields against the real columns, then make the three checks of the ids.

    `reader` reads a table as the view that asks reads it (which file, the session's copies, the example data: HOME's `home_data_check.HomeTableReader`, D-0968, D-0970).

    Unlike validate_data_analysis_recipe this reads the data files (issue #18). For each data schema it
    builds the dataset the way the app does (input contract, tier-1 wrangling) and reports:
      - a dataset that cannot be loaded (missing file, missing input column, value that does not
        fit its type), with the engine's message and tip;
      - a wrangling step that cannot run on the declared types.
    Every table is read through the completion of the ids (`TableReader.prepare_ingredient`), so a table that takes part sees the lines the completion
    adds. The checks of the ids (`TableReader.id_report`) are made at the end and are returned in `ids`: warnings only, never a problem.
    `correctable`: the recipe file the user can correct, where a failed step is located (D-0342); without it no line is said.
    """
    path = Path(path)
    name = path.name
    captured = io.StringIO()
    try:
        with redirect_stderr(captured):
            raw = ConfigManager(str(path)).raw_config
    except (Exception, SystemExit) as exc:
        return DataCheck([DataAnalysisRecipeProblem(name, "load", load_error_text(captured.getvalue(), exc))])

    schemas: list[tuple[str, str, dict]] = []
    for section in _SCHEMA_SECTIONS:
        entries = raw.get(section)
        if isinstance(entries, dict):
            schemas += [(f"{section}.{ds_id}", ds_id, spec) for ds_id, spec in entries.items() if isinstance(spec, dict)]
    if isinstance(raw.get("metadata_schema"), dict):
        schemas.append(("metadata_schema", "metadata_schema", raw["metadata_schema"]))

    problems: list[DataAnalysisRecipeProblem] = []
    warnings: list[str] = []
    incomplete = False
    tables: dict = {}
    lines = RecipeLines(correctable) if correctable is not None else None
    for location, ds_id, spec in schemas:
        try:
            frame = reader.prepare_ingredient(ds_id, spec, recipe_id=path.stem, recipe=raw)
            columns = frame.collect_schema().names()
            tables[ds_id] = frame
        except Exception as exc:
            fault = fault_kind_of(exc)
            if fault is not None:
                problems.append(DataAnalysisRecipeProblem(name, location, f"dataset cannot be loaded: {type(exc).__name__}: {exc}", None, kind=fault, table=ds_id))
                continue
            kind, file = reader.file_problem_kind(path.stem, ds_id, spec)
            said, tip, place = _failed_step(exc, reader, ds_id, spec, path.stem, raw, lines)
            problems.append(DataAnalysisRecipeProblem(name, location, f"dataset cannot be loaded: {said}", tip,
                                                      kind=kind, table=ds_id, file=file, place=place,
                                                      in_session=kind == "missing_file" and file is None and reader.reads_only_session(path.stem)))
            continue
        metadata_refused = False
        if ds_id == METADATA_ID:
            # D-0775, D-0828: a metadata file must not repeat an entity id (a left join onto a data table would multiply its rows); the FILE is refused,
            # never the recipe (D-0763), and nothing is changed in it.
            try:
                repeated = reader.duplicate_ids_of(ds_id, spec, path.stem)
            except Exception as exc:  # noqa: BLE001 - the table was read a moment ago; what stops this check is said, never skipped
                repeated = []
                fault = fault_kind_of(exc)
                problems.append(DataAnalysisRecipeProblem(name, location, f"the ids of the metadata could not be checked for repeats: {exc}", getattr(exc, "tip", None),
                                                          kind=fault or "wrong_file", table=ds_id, file=None if fault else reader.file_problem_kind(path.stem, ds_id, spec)[1]))
            if repeated:
                metadata_refused = True
                text, way_out = duplicate_ids_refusal(declared_id_columns(spec)[0], repeated)
                problems.append(DataAnalysisRecipeProblem(name, location, text, way_out, kind="wrong_file", table=ds_id,
                                                          file=reader.file_problem_kind(path.stem, ds_id, spec)[1]))
        # D-0747: lines that are there more than once are named, never removed and never a refusal. A metadata file refused for a repeated id says that alone.
        if not metadata_refused:
            try:
                said = reader.repeated_lines_of(ds_id, spec, path.stem)
            except Exception as exc:  # noqa: BLE001 - the table was read a moment ago; what stops this check is said, never skipped
                said = f"The table '{ds_id}' could not be checked for lines that are there more than once: {type(exc).__name__}: {exc}"
                incomplete = True
            if said:
                warnings.append(said)
        # D-1855: empty cells that stayed empty texts are named. A warning, never a refusal.
        try:
            said = reader.empty_cells_of(ds_id, spec, path.stem)
        except Exception as exc:  # noqa: BLE001 - the table was read a moment ago; what stops this check is said, never skipped
            said = f"The table '{ds_id}' could not be checked for empty cells: {type(exc).__name__}: {exc}"
            incomplete = True
        if said:
            warnings.append(said)
        # The steps this check runs are the tier-1 steps the engine reads (the same reader as `prepare_ingredient`): every step
        # written in the table, apart from its named places (tier 2 and tier 3, run when a plot reads them, D-1452), must have been among them (D-0050).
        written = count_steps_written({key: value for key, value in spec.items() if key not in ("tier2", "tier3")})
        unread = unread_steps_problem(name, location, written, len(DataWrangler.tier_steps(spec, "tier1")))
        if unread is not None:
            problems.append(unread)
            continue
        # WHY: collect_schema() only plans the query. A step whose input type does not fit (a text step on a
        # column declared categorical) fails when the plan runs, so run it on one row (issue #71). Every Polars error
        # of that run is a problem of the recipe or of its data and is reported (D-0050): a step that fails on the
        # values (a text cast to a number) would otherwise pass this check and fail when the recipe is built.
        try:
            if frame.head(1).collect().height == 0:
                warnings.append(zero_rows_warning(ds_id))
        except (pl.exceptions.SchemaError, pl.exceptions.ColumnNotFoundError) as exc:
            said, _, place = _failed_step(exc, reader, ds_id, spec, path.stem, raw, lines)
            problems.append(DataAnalysisRecipeProblem(
                name, location, f"wrangling cannot run on this dataset: {said}", place=place, tip=
                "Suggestion: compare the declared type of the column with what the wrangling step expects (a text step needs a String column, not a Categorical one).",
                kind=fault_kind_of(exc) or "wrong_file", table=ds_id, file=reader.file_problem_kind(path.stem, ds_id, spec)[1]))
        except pl.exceptions.PolarsError as exc:
            said, _, place = _failed_step(exc, reader, ds_id, spec, path.stem, raw, lines)
            problems.append(DataAnalysisRecipeProblem(
                name, location, f"wrangling cannot run on this dataset: {said}", place=place, tip=
                "Suggestion: look at the wrangling step that the message names and at the values of the column it reads, then change the step or correct the data.",
                kind=fault_kind_of(exc) or "wrong_file", table=ds_id, file=reader.file_problem_kind(path.stem, ds_id, spec)[1]))
    # Item 418: a join or a named place can read a date from text in a column whose type no declaration says; only planning its steps shows it.
    for location, exc in date_from_text_refusals(path.stem, raw, tables):
        tip = getattr(exc, "tip", None)
        place = lines.suffix(raw, location) if lines is not None else None
        advice = getattr(reader, "copy_advice", "")      # HOME's reader runs its own copy of the recipe; BLUEPRINT's reads the draft itself
        problems.append(DataAnalysisRecipeProblem(name, location, f"the recipe cannot be built: {exc}", f"{tip} {advice}" if tip and advice else tip,
                                                  place=place))
    # The checks of the ids (D-0581, D-0590): warnings only. A table that could not be read is already a problem above; the checks need every table that takes part.
    ids, ids_error = None, None
    try:
        ids = reader.id_report(path.stem, raw) if with_ids else None
    except Exception as exc:   # the checks never refuse a recipe: what stops them is said (a table that cannot be read is also a problem above)
        ids_error = f"the checks of the ids could not be made: {exc}"
    return DataCheck(problems, ids, ids_error, warnings, incomplete)
