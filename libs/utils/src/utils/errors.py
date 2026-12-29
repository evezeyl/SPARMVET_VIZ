# libs/utils/src/utils/errors.py
# @deps
# provides: class:FailedAt, class:SPARMVET_Error, class:IngestionError, class:NotUtf8Error, class:TransformationError, class:VisualizationError, class:DataAnalysisRecipeError
# consumes: libs/utils/src/utils/pipeline_error.py (PipelineError — type hint + optional carried instance, ADR-079/ADR-094)
# consumed_by: libs/transformer/src/transformer/data_wrangler.py, libs/transformer/src/transformer/data_assembler.py, libs/viz_factory/src/viz_factory/viz_factory.py, libs/ingestion/src/ingestion/ingestor.py, app/modules/data_import_check.py (NotUtf8Error), app/handlers/home_theater.py (reads .pipeline_error)
# doc: .claude/knowledge/architecture_decisions.md#ADR-079, .claude/knowledge/architecture_decisions.md#ADR-094
# @end_deps
"""
Found 2026-11-08 (ADR-094, PIPELINE-ERROR-WIRE-2): every raise site in the 4 library files
above already built a rich PipelineError (problem, fix, who, category, evidence) and then
discarded it in favour of a plain SPARMVET_Error subclass carrying only message+tip -- ADR-079's
own "to_pipeline_error() adapter, opt-in" migration path was never implemented, so nothing
catching these exceptions could ever reach the richer fields. Fixed here by having
SPARMVET_Error optionally carry the original PipelineError instance directly (no information
lost, no new exception type, no change to any existing constructor call that doesn't pass it) --
a Shiny-layer catch point reads `getattr(exc, "pipeline_error", None)` instead of
`isinstance(exc, PipelineError)`, which can never be true for these library exceptions.
"""
from dataclasses import dataclass
from typing import Optional

from utils.pipeline_error import PipelineError


@dataclass(frozen=True)
class FailedAt:
    """Where a build failed: the table, join or place (`name`), its tier (1, 2 or 3) and the number of the step (1-based; None when no single step could be named).
    Carried by a plain error as `failed_at`, so that a reader can mark the step or find its line without reading the sentence (BLUEPRINT's preview, BP-S13; D-0342)."""
    name: str
    tier: int
    step: Optional[int]


class SPARMVET_Error(Exception):
    """Base exception class for all SPARMVET_VIZ errors."""

    def __init__(self, message: str, context: str = "General", tip: str = "Check project logs for details.",
                 pipeline_error: Optional[PipelineError] = None):
        self.message = message
        self.context = context
        self.tip = tip
        self.pipeline_error = pipeline_error
        super().__init__(self.message)


class IngestionError(SPARMVET_Error):
    """Raised when file ingestion or file system operations fail."""

    def __init__(self, message: str, tip: str = "Verify file path existence and read permissions.",
                 pipeline_error: Optional[PipelineError] = None):
        super().__init__(message, context="Ingestion", tip=tip, pipeline_error=pipeline_error)


class NotUtf8Error(IngestionError):
    """A text file that is not UTF-8 (TL3, D-1190): an IngestionError that carries what `utils.text_encoding.detect` found (`finding`), so that a caller can tell this refusal from
    the others by its type, never by its words (the Data Import panel adds its hint to this one only)."""

    def __init__(self, message: str, tip: str, finding):
        super().__init__(message, tip=tip)
        self.finding = finding


class OldLineEndsError(IngestionError):
    """A text file whose lines end with a carriage return only (D-1882): an IngestionError that a caller can tell by its type (TEST_LAB, where offered, is named as the way out)."""


class TransformationError(SPARMVET_Error):
    """Raised when data wrangling or Polars transformations fail."""

    def __init__(self, message: str, tip: str = "Verify column presence and transformation parameters in YAML.",
                 pipeline_error: Optional[PipelineError] = None):
        super().__init__(message, context="Transformation", tip=tip, pipeline_error=pipeline_error)


class VisualizationError(SPARMVET_Error):
    """Raised when VizFactory fails to map data to plot Geoms."""

    def __init__(self, message: str, tip: str = "Verify mapping keys (x, y, fill) exist in the data schema.",
                 pipeline_error: Optional[PipelineError] = None):
        super().__init__(message, context="Visualization", tip=tip, pipeline_error=pipeline_error)


class DataAnalysisRecipeError(SPARMVET_Error):
    """Raised when YAML data analysis recipe structure is malformed or missing required keys."""

    def __init__(self, message: str, tip: str = "Check YAML indentation and ensure the required keys of a recipe (id, spec_version, data_engine, plot_engine, info, data_schemas, analysis_groups) are present.",
                 pipeline_error: Optional[PipelineError] = None):
        super().__init__(message, context="DataAnalysisRecipe", tip=tip, pipeline_error=pipeline_error)


class RecipeLoadError(DataAnalysisRecipeError, ValueError):
    """A recipe file that cannot be loaded (broken YAML, missing include, contradictory file).

    It is the project's recipe error (so a screen shows it as the recipe's problem) and also a ValueError, so the
    callers that already catch ValueError around a recipe load keep working."""
