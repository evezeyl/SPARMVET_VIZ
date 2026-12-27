"""What HOME and the export say about the guide of the recipe a view runs (D-1634 to D-1663).

What a HOME user needs: one page with the author's text, the notices the app owes her about that text, and the places and steps read from the recipe itself, so that she can compare the two. The notices
are told and never stop anything (D-1656, D-1661): the recipe has no guide; the guide cannot be read; it is not the session's own (D-1662); it names another version or none (D-1657, D-1663); its first
sentence or a heading is missing (D-1660, D-1661).

The text goes to the page only through `app/shared/safe_markdown.py`: nothing in it runs, HTML is shown as text, no picture is loaded (D-1662, D-1668). The export writes the guide as the file it is,
byte for byte, and no line is added to it (D-1660); the report and README.txt only name the file.

Every sentence here is PROVISIONAL. No Shiny.

# @deps
# provides: class:RecipeShown, function:recipe_shown, function:without_machine_paths, constant:AUDIT_TEXT_NOTE, function:guide_view, function:guide_failed, function:readme_lines, function:report_guide_lines, function:page_view, function:status_line, constant:NO_GUIDE_PANEL, constant:READ_GUIDE_LINK, constant:RECIPE_NOT_OPEN
# consumes: app/modules/recipe_copy.py (guide_for, import_template, template_file), app/modules/recipe_open.py (RECIPE_CANNOT_OPEN), libs/utils/src/utils/recipe_guide.py (guide_name), app/shared/guide_page.py (GuideView, read_page: the page shared with BLUEPRINT; NO_GUIDE, WHY_A_GUIDE)
# consumed_by: app/handlers/recipe_guide_handlers.py, app/handlers/export_handlers.py, app/tests/test_recipe_guide_view.py, app/tests/test_recipe_guide_export.py, app/tests/test_recipe_text_page.py
# doc: .claude/design/spaces/HOME.md (the guide of the recipe), .claude/design/export_specification.md
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Tuple

from app.modules import recipe_copy
from app.modules.session_register import EVENT_IMPORTED
from app.modules.recipe_open import RECIPE_CANNOT_OPEN
from app.shared.guide_page import NO_GUIDE, WHY_A_GUIDE, GuideView, NewerGuide, read_page
from utils import recipe_guide


def guide_view(orchestrator, recipe_id: str, run, raw: Any) -> GuideView:
    """The guide page of the recipe `raw` (resolved) that the view runs (`run`: its `RecipeRun`, None in a context with no sessions). Reads only; never raises for a fault of the guide."""
    shown = recipe_copy.guide_for(orchestrator, recipe_id, run)
    return read_page(recipe_id, shown.guide, raw, told=[shown.note] if shown.note else [])


def guide_failed(recipe_id: str, error: BaseException) -> GuideView:
    """The page for a guide whose reading failed with an error nobody foresaw (not the machine's): no text, one plain sentence; the log has the error. The export writes no guide and says this (PROVISIONAL words)."""
    return GuideView(recipe_id, recipe_guide.guide_name(recipe_id),
                     notices=(f"The guide of the recipe could not be read for this export (a fault inside the app), so the bundle holds no guide. The rest of the export is complete.",))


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
# the right panel of Audit mode has one short line only; the long words stay on the guide page (PROVISIONAL words)
NO_GUIDE_PANEL = "This recipe has no guide. Ask whoever wrote it before you rely on a figure."
READ_GUIDE_LINK = "Read the recipe guide"
HELD_TEXT_NOTE = "Read only. This is the recipe this session runs: its own copy, taken on {day}. An edit of the recipe file after that day is not in it."
READ_TEXT_NOTE = "Read only. This is the recipe as the app read it for this view."
FLAT_TEXT_NOTE = "The files the recipe includes are written in their places, with their comment lines, shown in another colour and in italics."
NO_COMMENTS_NOTE = "The files the recipe includes are written in their places. The comment lines of the files are not in this text: {why}."
OLD_COPY_NOTE = "The files the recipe includes are written in their places. This session's copy holds no comment lines: it was made before the app kept them."
AUDIT_TEXT_NOTE = "The steps you add in Audit mode are not in this text. They are listed in the Pipeline Audit panel, and an export writes them in the file audit_steps.yaml."
HIDDEN_FOLDER = "(a folder of the computer that runs the app)"
HIDDEN_NOTE = f"A folder of the computer that runs the app that was written in the text is shown as {HIDDEN_FOLDER}. The recipe file itself, and an export of it, holds the text as it was written."


def _copy_in_use(orchestrator, recipe_id: str):
    """(run, copy) of the recipe chosen in HOME. Before a session exists (the question about the example data stands, W4b) it is the template, read and nothing opened (run None), so
    that the user can read about the recipe first; after that it is the copy the view runs."""
    run = None if orchestrator.example_offer(recipe_id) else orchestrator.recipe_run(recipe_id)
    copy = recipe_copy.FlatCopy(run.recipe_id, run.text) if run is not None else recipe_copy.import_template(recipe_copy.template_file(orchestrator, recipe_id), recipe_id)
    return run, copy


def _which_word(run, session_manager) -> str:
    """"newer" for a guide that changed after a session made here was begun, "different" when the app cannot know which of the two is newer: a session that came in from a zip or a bundle, a
    guide changed inside the session's folder, or a register that cannot be read."""
    if session_manager is None or recipe_copy.guide_changed_in_session(run):
        return "different"
    try:
        register = session_manager.read_register(run.session_id) or {}
    except Exception:      # noqa: BLE001 - the register is told about where it is read; this word only gets weaker
        return "different"
    return "different" if any(e.get("kind") == EVENT_IMPORTED for e in register.get("events") or []) else "newer"


def _other_guide(orchestrator, recipe_id: str, run, raw: Any, session_manager):
    """`(word, NewerGuide or None)` when the recipe has another guide now than the session of `run` keeps (item 636), else None. A session that keeps no guide already shows the recipe's guide
    of now on its page, so there is no second text for it."""
    now = recipe_copy.newer_guide(run, recipe_copy.template_file(orchestrator, recipe_id))
    if now is None:
        return None
    word = _which_word(run, session_manager)
    if run.guide is None:
        return word, None
    named, runs = recipe_guide.guide_version(now.text), recipe_guide.version_of(raw)
    version_line = f"Written for recipe version {named}. This session runs {f'version {runs}' if runs else 'a recipe that names no version'}." if named and named != runs else ""
    note = f"The recipe has a {word} guide than the one this session keeps. The session stays as it is: its own guide is shown on this page, and an export holds its own guide. The other one is at the end of the page."
    return word, NewerGuide(note, version_line, now.text, now.problem)


def page_view(orchestrator, recipe_id: str, session_manager=None) -> GuideView:
    """The guide page of the recipe chosen in HOME (`_copy_in_use`). Where the recipe has another guide now than the session keeps, the page says so and holds it to read (item 636)."""
    try:
        run, copy = _copy_in_use(orchestrator, recipe_id)
        view = guide_view(orchestrator, recipe_id, run, copy.raw)
        other = _other_guide(orchestrator, recipe_id, run, copy.raw, session_manager)
        return view if other is None else replace(view, newer_word=other[0], newer=other[1])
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
    if run is not None and "comments" not in run.record:      # a session made before item 667
        told.append(OLD_COPY_NOTE)
    else:
        problem = run.comments_problem if run is not None else copy.comments_problem
        told.append(NO_COMMENTS_NOTE.format(why=problem) if problem else FLAT_TEXT_NOTE)
    text = without_machine_paths(copy.text)
    if text != copy.text:
        told.append(HIDDEN_NOTE)
    return RecipeShown(recipe_id, text, tuple(told))


def status_line(view: GuideView, *, tell_newer: bool = True) -> str:
    """The one short line under the button, so that the user knows without opening the page that there is no guide or that there is something to read first; "" when there is nothing to say.
    `tell_newer`: False while HOME's notice of a changed recipe stands, which says it (item 636: never two notices that say nearly the same)."""
    lines = [f"The recipe has a {view.newer_word} guide. Press ?Recipe guide to read it."] if view.newer_word and tell_newer else []
    if view.missing:
        lines.append("This recipe has no guide: its author wrote no overall explanation of it.")
    elif view.notices:
        lines.append("There is 1 note about this guide." if len(view.notices) == 1 else f"There are {len(view.notices)} notes about this guide.")
    return " ".join(lines)
