"""The data a pipeline hands to the app (slice W6 of `.claude/design/session_workspace.md`; D-0974, D-0976, D-1007, D-1022, D-0966, D-0968, D-1001, D-1034, D-0764).

What a HOME user of a pipeline deployment needs: the pipeline (for example a Galaxy run) writes ONE file of the same form as a template's example-data file (D-0976, D-1022):
the recipe it is for (`recipe_id`) and, per table, the data file and an optional comment. The deployment names that file in its setting `pipeline_data`; the environment
variable `SPARMVET_PIPELINE_DATA` overrides the setting for one run (D-1007). When HOME opens the recipe the file is for, every listed file is COPIED into the session with
no question (D-0966, D-1001, D-1034), with the origin kind "pipeline" and the path the file lists recorded per table; the listed files are only read (D-0720). There is no
hidden fallback (D-0968): in such a deployment HOME reads every recipe only from the session, never from its `source.path` or from a file named after a table.

All or none (PROVISIONAL reading of the brief's "a listed file that is missing is named and nothing is imported", the builder's): the pipeline file is not there, it is for
another recipe, a listed file is missing or its path is refused, or a table of the recipe has no file in it: nothing is imported, and HOME names every reason where the
theater would be (`recipe_gate_handlers.view_data_status`). A pipeline run is complete or refused.

The copy is the example data's own (`example_data_use.copy_listed`), and so is the search for a session already made on exactly these files (`session_on_listing`): a
new page on the same pipeline run reads that session's copies; a new run with other data is another session (M727).

PROVISIONAL (the builder's, the owner has not seen them): the names `pipeline_data` and `SPARMVET_PIPELINE_DATA`; absolute paths are allowed in the file too (D-1225); all or none; every sentence below.

A relative path INSIDE the file starts at the deployment's `project_root` (D-1048); without one at the folder the app is started from (`server.new_home_orchestrator`).

Pure: no Shiny. Consumed by: app/handlers/pipeline_data_handlers.py (the handoff when HOME opens a recipe), app/handlers/recipe_gate_handlers.py (the refusal in the theater),
app/src/bootloader.py (the setting), app/tests/test_pipeline_data.py.

# @deps
# provides: constant:PIPELINE_DATA_KEY, constant:PIPELINE_DATA_ENV, constant:PIPELINE_REFUSED, class:PipelineSetting, function:resolve_pipeline_data, class:PipelineTaken, function:pipeline_problems, function:take_pipeline_data, function:refusal_text
# consumes: app/modules/example_data_use.py (copy_listed, session_on_listing, follow_example_session), app/modules/orchestrator.py (pipeline_data, pipeline_data_of, set_pipeline_refusal), app/modules/session_register.py (SOURCE_PIPELINE)
# consumed_by: app/handlers/pipeline_data_handlers.py, app/handlers/recipe_gate_handlers.py, app/src/bootloader.py, app/tests/test_pipeline_data.py
# doc: .claude/design/session_workspace.md (W6), .claude/design/session_register.md (section 9p), .claude/knowledge/decision_ledger.md (D-0974, D-0976, D-1007, D-1022)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional

from app.modules import example_data_use as edu
from app.modules import recipe_copy as rc
from app.modules.session_register import SOURCE_PIPELINE

PIPELINE_DATA_KEY = "pipeline_data"                 # the deployment setting (PROVISIONAL name)
PIPELINE_DATA_ENV = "SPARMVET_PIPELINE_DATA"        # overrides the setting for one run (D-1007; PROVISIONAL name)
SETTING_SOURCE = f"the deployment setting {PIPELINE_DATA_KEY}"
ENV_SOURCE = f"the environment variable {PIPELINE_DATA_ENV}"
# how HOME's theater starts the refusal (PROVISIONAL words)
PIPELINE_REFUSED = "the pipeline's data could not be imported, so nothing was imported:"


@dataclass(frozen=True)
class PipelineSetting:
    """The pipeline data file of this run (None: not a pipeline run) and what named it."""
    path: Optional[Path]
    source: str = ""


def resolve_pipeline_data(deployment_config: Mapping, environ: Mapping) -> PipelineSetting:
    """The pipeline data file: `SPARMVET_PIPELINE_DATA` when it is set and not empty, else the deployment's `pipeline_data`, else none (D-1007, option c: the variable overrides
    the setting for one run, as SPARMVET_DATA_ANALYSIS_RECIPE does for the default recipe). Where the file is: a path given by the setting or the variable that is not absolute is
    relative to the folder the app is started from, also when the deployment has `project_root`. The paths written INSIDE the file start elsewhere: at the deployment's
    `project_root`, without one at the start folder (D-1048; `server.new_home_orchestrator`). The type of the setting is checked by the bootloader."""
    value = (environ or {}).get(PIPELINE_DATA_ENV)
    if value and str(value).strip():
        return PipelineSetting(Path(str(value).strip()), ENV_SOURCE)
    value = (deployment_config or {}).get(PIPELINE_DATA_KEY)
    if isinstance(value, str) and value.strip():
        return PipelineSetting(Path(value.strip()), SETTING_SOURCE)
    return PipelineSetting(None)


@dataclass
class PipelineTaken:
    """What the handoff did for a recipe: the copies the view now reads per table (`imported`), the session followed (its id, when one was already made on exactly these
    files), or why nothing was imported (`refused`, plain sentences)."""
    imported: dict = field(default_factory=dict)
    refused: tuple = ()
    followed: Optional[str] = None


def pipeline_problems(file: Optional[Path], listing) -> list[str]:
    """Every reason the pipeline's handoff cannot be complete (PROVISIONAL words): the file is not there, its own problems (unreadable, another recipe, a table the recipe does not
    have), a listed file that is missing or whose path is refused, a table of the recipe it lists no file for. Empty: every table has its file."""
    if listing is None or not listing.found:
        return [f"the pipeline data file '{file}' is not there"]
    problems = list(listing.problems)
    problems += [f"the table '{table}': {entry.problem}" for table, entry in listing.entries.items() if not entry.usable]
    problems += [f"the table '{table}': the pipeline data file lists no file for it" for table in listing.unlisted
                 if table not in listing.entries]
    if not problems and not listing.entries:
        problems.append(f"the pipeline data file '{file}' lists no file")
    return problems


def take_pipeline_data(orchestrator, session_manager, recipe_id: str) -> PipelineTaken:
    """The handoff of the pipeline's data for `recipe_id` into this view, with no question: refused as a whole on any problem (recorded on the view for HOME's theater); else the
    session already made on exactly these files is followed (its own copies), else every listed file is copied into the view's intake folder (origin "pipeline") and HOME's sync
    makes the session. Never raises for a problem of the data; the listed files are only read."""
    file = getattr(orchestrator, "pipeline_data", None)
    if file is None:
        return PipelineTaken()
    listing = orchestrator.pipeline_data_of(recipe_id)
    problems = pipeline_problems(file, listing)
    if problems:
        orchestrator.set_pipeline_refusal(recipe_id, problems)
        return PipelineTaken(refused=tuple(problems))
    try:
        register = edu.session_on_listing(session_manager, recipe_id, listing, rc.template_content_sha256(orchestrator, recipe_id))
    except Exception:      # noqa: BLE001 - more than one session on this data (`DuplicateSessions`): HOME's sync tells it plainly; the files are copied in as for a new session
        register = None
    if register is not None:
        own = edu.follow_example_session(orchestrator, session_manager, recipe_id, register)
        orchestrator.set_pipeline_refusal(recipe_id, ())
        return PipelineTaken(imported=own, followed=register["session_id"])
    try:
        imported = edu.copy_listed(orchestrator, recipe_id, listing.usable_entries, SOURCE_PIPELINE)
    except OSError as exc:
        problems = [f"the listed files could not be copied into the session ({exc}); check that the user data folder can be written"]
        orchestrator.set_pipeline_refusal(recipe_id, problems)
        return PipelineTaken(refused=tuple(problems))
    orchestrator.set_pipeline_refusal(recipe_id, ())
    return PipelineTaken(imported=imported)


def refusal_text(orchestrator, recipe_id: str) -> str:
    """The sentence HOME's theater shows for a refused handoff (PROVISIONAL words), or "" when it was not refused."""
    problems = orchestrator.pipeline_refusal(recipe_id)
    if not problems:
        return ""
    return (f"{PIPELINE_REFUSED} " + "; ".join(problems) + f" (pipeline data file: {orchestrator.pipeline_data}). The pipeline writes this file and the files it lists; "
            "when they are complete, reload the page.")
