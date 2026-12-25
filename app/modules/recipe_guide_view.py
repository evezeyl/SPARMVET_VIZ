"""What HOME and the export say about the guide of the recipe a view runs (D-1634 to D-1663).

What a HOME user needs: one page with the author's text, the notices the app owes her about that text, and the places and steps read from the recipe itself, so that she can compare the two. The notices
are told and never stop anything (D-1656, D-1661): the recipe has no guide; the guide cannot be read; it is not the session's own (D-1662); it names another version or none (D-1657, D-1663); its first
sentence or a heading is missing (D-1660, D-1661).

The text goes to the page only through `app/shared/safe_markdown.py`: nothing in it runs, HTML is shown as text, no picture is loaded (D-1662, D-1668). The export writes the guide as the file it is,
byte for byte, and no line is added to it (D-1660); the report and README.txt only name the file.

Every sentence here is PROVISIONAL. No Shiny.

# @deps
# provides: class:GuideView, class:RecipeShown, function:recipe_shown, function:without_machine_paths, constant:WHY_A_GUIDE, constant:NO_GUIDE_PANEL, constant:READ_GUIDE_LINK, constant:AUDIT_TEXT_NOTE, function:guide_view, function:guide_failed, function:readme_lines, function:report_guide_lines, function:page_view, function:status_line, constant:NO_GUIDE, constant:RECIPE_NOT_OPEN
# consumes: app/modules/recipe_copy.py (guide_for, fresh_template, template_file), app/modules/recipe_open.py (RECIPE_CANNOT_OPEN), libs/utils/src/utils/recipe_guide.py (guide_name, guide_version, version_of, version_is_number, version_notice, form_notices, outline_of)
# consumed_by: app/handlers/recipe_guide_handlers.py, app/handlers/export_handlers.py, app/tests/test_recipe_guide_view.py, app/tests/test_recipe_guide_export.py, app/tests/test_recipe_text_page.py
# doc: .claude/design/spaces/HOME.md (the guide of the recipe), .claude/design/export_specification.md
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Tuple

from app.modules import recipe_copy
from app.modules.recipe_open import RECIPE_CANNOT_OPEN
from utils import recipe_guide

NO_GUIDE = "The author of this recipe wrote no guide, so there is no text that explains it."
_OUTLINE_FAILED = "The places and steps of the recipe cannot be listed here ({why})."


@dataclass(frozen=True)
class GuideView:
    """The guide page of one recipe. `file_name`: the name of the guide of this recipe, there or not. `text`: the author's text ("" when there is none to show). `data`: the bytes of the guide, for the
    export. `missing`: the recipe has no guide. `notices`: the sentences to tell, in order. `outline`: the places and steps read from the recipe; `outline_problem`: why they cannot be listed."""
    recipe_id: str
    file_name: str
    text: str = ""
    data: bytes = b""
    missing: bool = False
    notices: Tuple[str, ...] = ()
    outline: Tuple[recipe_guide.PlaceOutline, ...] = ()
    outline_problem: str = ""


def guide_view(orchestrator, recipe_id: str, run, raw: Any) -> GuideView:
    """The guide page of the recipe `raw` (resolved) that the view runs (`run`: its `RecipeRun`, None in a context with no sessions). Reads only; never raises for a fault of the guide."""
    shown = recipe_copy.guide_for(orchestrator, recipe_id, run)
    guide = shown.guide
    notices = [shown.note] if shown.note else []
    if guide is None:
        notices.append(NO_GUIDE)
    elif guide.problem:
        notices.append(guide.problem)
    else:
        version = recipe_guide.version_notice(recipe_guide.guide_version(guide.text), recipe_guide.version_of(raw), recipe_guide.version_is_number(raw))
        notices += ([version] if version else []) + recipe_guide.form_notices(guide.text)
    outline: Tuple[recipe_guide.PlaceOutline, ...] = ()
    failed = ""
    try:
        outline = tuple(recipe_guide.outline_of(raw))
    except Exception as error:      # noqa: BLE001 - a recipe that cannot be drawn as a graph has its own error in the theater; the author's text is still shown
        failed = _OUTLINE_FAILED.format(why=error)
    return GuideView(recipe_id, recipe_guide.guide_name(recipe_id), guide.text if guide else "", guide.data if guide else b"", guide is None, tuple(notices), outline, failed)


def guide_failed(recipe_id: str, error: BaseException) -> GuideView:
    """The page for a guide whose reading failed with an error nobody foresaw (not the machine's): no text, one plain sentence with the kind of error. The export writes no guide and says this (PROVISIONAL words)."""
    return GuideView(recipe_id, recipe_guide.guide_name(recipe_id),
                     notices=(f"The guide of the recipe could not be read for this export ({type(error).__name__}), so the bundle holds no guide. The rest of the export is complete.",))


def readme_lines(view: GuideView) -> list[str]:
    """The lines of README.txt about the guide, under "Contents:"."""
    if not view.data:
        return [f"  (no guide in this bundle: {' '.join(view.notices)})"]
    return [f"  {view.file_name} — the guide of the recipe, as its author wrote it; it describes the recipe, not the audit steps (those are in audit_steps.yaml)",
            *[f"      {line}" for line in view.notices]]


def report_guide_lines(view: GuideView, plain: Callable[[Any], str], code: Callable[[Any], str]) -> list[str]:
    """The paragraph of the report that points to the guide. `plain` and `code` make a text harmless for Quarto (`qmd_text`): the notices hold words of the guide (its version line)."""
    told = [plain(line) for line in view.notices]
    if not view.data:
        return [" ".join(told), ""]
    return [" ".join([f"The guide of the recipe, as its author wrote it, is the file {code(view.file_name)} of this bundle. It describes the recipe, not the audit steps.", *told]), ""]


# -- the page of HOME ------------------------------------------------------------------------------------------------------

RECIPE_NOT_OPEN = "The guide cannot be shown while this recipe cannot be opened. The reason is in the middle of the page."
RECIPE_TEXT_NOT_OPEN = "The recipe cannot be shown while it cannot be opened. The reason is in the middle of the page."
_LACK = "Without a guide, you have no overall explanation by the author: what the recipe is for, what it does not show, or where your own filter belongs. "
_ASK = "Do not rely on a figure before you know these: ask whoever wrote the recipe."
WHY_A_GUIDE = _LACK + "Reasons written at single steps are shown below, when there are any. " + _ASK      # item 631, PROVISIONAL words
# the right panel of Audit mode has no reasons of single steps under it, so it does not point to them (PROVISIONAL words)
NO_GUIDE_PANEL = "This recipe has no guide. " + _LACK + _ASK
READ_GUIDE_LINK = "Read the recipe guide"
HELD_TEXT_NOTE = "Read only. This is the recipe this session runs: its own copy, taken on {day}. An edit of the recipe file after that day is not in it."
READ_TEXT_NOTE = "Read only. This is the recipe as the app read it for this view."
FLAT_TEXT_NOTE = "The files the recipe includes are written in their places, and the comment lines of the files are not kept."
AUDIT_TEXT_NOTE = "The steps you add in Audit mode are not in this text. They are listed in the Pipeline Audit panel, and an export writes them in the file audit_steps.yaml."
HIDDEN_FOLDER = "(a folder of this computer)"
HIDDEN_NOTE = f"A folder of this computer that was written in the text is shown as {HIDDEN_FOLDER}."


def _copy_in_use(orchestrator, recipe_id: str):
    """(run, copy) of the recipe chosen in HOME. Before a session exists (the question about the example data stands, W4b) it is the template, read and nothing opened (run None), so
    that the user can read about the recipe first; after that it is the copy the view runs."""
    run = None if orchestrator.example_offer(recipe_id) else orchestrator.recipe_run(recipe_id)
    copy = recipe_copy.FlatCopy(run.recipe_id, run.text) if run is not None else recipe_copy.fresh_template(recipe_copy.template_file(orchestrator, recipe_id), recipe_id)
    return run, copy


def page_view(orchestrator, recipe_id: str) -> GuideView:
    """The guide page of the recipe chosen in HOME (`_copy_in_use`)."""
    try:
        run, copy = _copy_in_use(orchestrator, recipe_id)
        return guide_view(orchestrator, recipe_id, run, copy.raw)
    except RECIPE_CANNOT_OPEN:      # the button opens this page from an effect: an error here would end the user's session
        return GuideView(recipe_id, recipe_guide.guide_name(recipe_id), notices=(RECIPE_NOT_OPEN,))


# -- the recipe itself, to read (items 638, 639) ----------------------------------------------------------------------------


@dataclass(frozen=True)
class RecipeShown:
    """The text of the recipe the view runs, to read, and the sentences that say what that text is. `text` is "" when the recipe cannot be opened."""
    recipe_id: str
    text: str = ""
    notices: Tuple[str, ...] = ()


def without_machine_paths(text: str, roots: Tuple[str, ...] | None = None) -> str:
    """`text` with the home folder and the folder the app runs in replaced by words. A recipe names no data file (S05), so a path can only be in a text its author wrote; a folder one
    step below the top (`/app` of a container) says nothing private and is left."""
    for root in sorted(roots if roots is not None else (str(Path.home()), str(Path.cwd())), key=len, reverse=True):
        if len(Path(root).parts) >= 3:
            text = text.replace(root, HIDDEN_FOLDER)
    return text


def recipe_shown(orchestrator, recipe_id: str) -> RecipeShown:
    """The text of the recipe chosen in HOME (`_copy_in_use`: the copy the open session runs, never a newer file beside it). Reads only."""
    try:
        run, copy = _copy_in_use(orchestrator, recipe_id)
    except RECIPE_CANNOT_OPEN:
        return RecipeShown(recipe_id, notices=(RECIPE_TEXT_NOT_OPEN,))
    if run is not None and run.held:
        told = [HELD_TEXT_NOTE.format(day=run.taken_at[:10] or "an unknown day")]
    else:
        told = [READ_TEXT_NOTE]
    told.append(FLAT_TEXT_NOTE)
    text = without_machine_paths(copy.text)
    if text != copy.text:
        told.append(HIDDEN_NOTE)
    return RecipeShown(recipe_id, text, tuple(told))


def status_line(view: GuideView) -> str:
    """The one short line under the button, so that the user knows without opening the page that there is no guide or that there is something to read first; "" when there is nothing to say."""
    if view.missing:
        return "This recipe has no guide: its author wrote no overall explanation of it."
    if not view.notices:
        return ""
    return "There is 1 note about this guide." if len(view.notices) == 1 else f"There are {len(view.notices)} notes about this guide."
