# engine: python-polars (the error types of the engine that say a fault of the recipe or its data)
"""
@deps
provides: function:failure_kind, function:of_the_machine, function:fault_owner, constant:RECIPE_FAULT_TYPES, constant:RECIPE, constant:MACHINE, constant:UNKNOWN
consumes: libs/utils/src/utils/build_failure.py (machine_cause), libs/utils/src/utils/errors.py (SPARMVET_Error), libs/utils/src/utils/formula_check.py (FormulaError), libs/utils/src/utils/filter_values.py (FilterValueError), libs/utils/src/utils/plot_text_check.py (FacetTextError), libs/utils/src/utils/signature_params.py (ParameterReadError), libs/utils/src/utils/recipe_graph.py (RecipeGraphError), libs/utils/src/utils/audit_copy.py (AuditCopyError), libs/viz_factory/src/viz_factory/parameters.py (ComponentParameterError), polars
consumed_by: app/modules/opening_build.py (failure_kind: a fault of the recipe or a failure of the machine), app/tests/test_opening_failures.py, app/blueprint/preview_service.py, app/tests/test_blueprint_preview_service.py
doc: .claude/rules/rules_verification_testing.md, .claude/design/studies/blueprint_2026-12/round2/design.md (section 1.5: failure_kind and RECIPE_FAULT_TYPES need viz_factory, so they are in app/shared, D-1137)
@end_deps

Whose fault is a failure: the recipe or its data, or the machine. The pure part (first failing step, plain error texts, `machine_cause`)
is in `utils.build_failure` (BP-S3, D-1136); this part needs the error types of the checkers and of viz_factory, so it is in the app
layer, shared by HOME and BLUEPRINT (D-1137).
"""
from __future__ import annotations

import polars as pl
import yaml

from utils.audit_copy import AuditCopyError
from utils.build_failure import machine_cause
from utils.errors import SPARMVET_Error
from utils.filter_values import FilterValueError
from utils.formula_check import FormulaError
from utils.plot_text_check import FacetTextError
from utils.recipe_graph import RecipeGraphError
from utils.signature_params import ParameterReadError
from viz_factory.parameters import ComponentParameterError

RECIPE, MACHINE, UNKNOWN = "recipe", "machine", "unknown"

# PROVISIONAL (no ledger line states the list; the owner's rule is only that the recipe is refused for a fault of the recipe or its data): the error types the
# engine, the checkers and the plot factory raise about a recipe or its data. Written here and read nowhere else (`failure_kind`). A type that is not in this
# list and is not the machine's is UNKNOWN: the opening says it could not finish and refuses nothing.
RECIPE_FAULT_TYPES = (
    SPARMVET_Error,                 # the engine's own errors: ingestion, transformation, visualization (the one form of a plot that cannot be drawn), recipe, load
    pl.exceptions.PolarsError,      # a step Polars cannot run on this data (column, type, value); a failure of the disk written by Polars is the machine's, see below
    FormulaError, FilterValueError, FacetTextError, ParameterReadError, RecipeGraphError, AuditCopyError, ComponentParameterError,   # the checkers' own errors (all ValueError)
    yaml.YAMLError,                 # a recipe file that is not valid text
)



def failure_kind(error: BaseException) -> str:
    """MACHINE when the machine or the store failed (no memory, no space, no right), else RECIPE when the recipe or its data is at fault, else UNKNOWN.

    The machine is asked first: a disk that is full while a table is written reaches the app as the engine's own transformation error."""
    if machine_cause(error) is not None:
        return MACHINE
    if isinstance(error, RECIPE_FAULT_TYPES):
        return RECIPE
    return UNKNOWN


def of_the_machine(error: BaseException) -> bool:
    """True for a fault of a file or of the machine (no memory, no space, no right, a data file removed after the build), which is not a fault of the app's code."""
    return isinstance(error, OSError) or failure_kind(error) == MACHINE


FILE, APP = "file", "app"


def fault_owner(error: BaseException) -> str:
    """Who is at fault for a table that could not be read (D-1687): FILE (the file itself: its format, content, columns or types; also a file that is not there, which the place of the
    file decides), MACHINE (an error of the operating system, no memory, no space, no right) or APP (any other error: a fault in the app's own code). Only FILE is told as a wrong file."""
    if isinstance(error, FileNotFoundError) and machine_cause(error) is None:
        return FILE
    if of_the_machine(error):
        return MACHINE
    return FILE if isinstance(error, RECIPE_FAULT_TYPES) else APP
