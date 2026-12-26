"""The notice that a template changed, and what its two buttons do (slice W7 of `.claude/design/session_workspace.md`; D-0954, D-0958, D-0979, D-0999 (as changed by D-1062), D-1028 (delete part replaced by D-1061), D-1029).

What the HOME user needs: a session works on its own copy of its template (W2). When the template file is edited later, the session does not change, and the user is TOLD, once, with the
choice the owner decided: "Keep my copy" (the session goes on as it is) or "Start a new session on the new template" (the old session is KEPT, D-1061; the new one starts from the template as
it is now, with no audit steps and no data carried over). There is no update button (D-0958).

How it works:
- `check` flattens the template now (the same one-file writer as the session's copy, `recipe_copy.import_template`) and compares its CONTENT HASH with the copy the view runs (D-0979). Equal:
  nothing is said. Different: a `TemplateNotice` with the template's name, the day it changed, which top-level parts differ (read from the two flat recipes) and whether the template still
  passes its gate (ADR-107; the gate is handed in, `Bootloader.copy_gate`). A template that does not pass its gate, or cannot be read, still gets the notice, with "Keep my copy" only
  (`can_start_new` is False).
- "Keep my copy" (`keep_my_copy`) writes ONE event into the session's register (`template_kept`, naming the template it was kept against): nothing else of the session changes. The notice is
  not shown again until the template changes again, because the event is compared with the template as it is now (`kept_key`); no second place holds the answer.
- "Start a new session" (D-1028, the owner's development rule): `new_session_question` says what the old session holds (its audit steps: how many and where they are written) so that the
  question can name them; only after a yes `start_new_session` makes the view forget its run on the old session (which stays on disk, D-1061), and gives back the run of the template as it is now. The register of the
  new session is written by HOME's sync (the same path as any new session, D-1006). A session is one template content plus main data (D-1062), so the same data under the changed template make a new session beside the old one.
  Cancel never reaches this module. Versioning of templates (D-1029) is built after the demo and is not here.

PROVISIONAL (the builder's, the owner has not seen them): every sentence; that the day is the modification time of the template's files; that the difference is the list of top-level parts;
the name and fields of the event `template_kept`; that a template that cannot be read is "kept" against a key made from its problems.

Pure: no Shiny. Consumed by: app/handlers/template_notice_handlers.py (the notice, Keep), app/handlers/session_handlers.py (the question and the new session).
If deleted: a session cannot be told that its template changed.

# @deps
# provides: class:TemplateNotice, class:NewSessionQuestion, class:NewSession, exception:NewSessionRefused, function:check, function:differing_parts, function:changed_on, function:kept_key, function:keep_my_copy, function:new_session_question, function:start_new_session, function:notice_lines, function:internal_names, function:question_lines
# consumes: libs/utils/src/utils/step_texts.py (recipe_texts, without_recipe_step_texts), app/modules/recipe_copy.py (import_template, template_files, FlatCopy, CopyError), app/modules/session_register.py (EVENT_TEMPLATE_KEPT, add_event via the session manager), app/modules/audit_places.py (place_words), libs/utils/src/utils/timestamps.py
# consumed_by: app/handlers/template_notice_handlers.py, app/handlers/session_handlers.py, app/tests/test_template_notice.py
# doc: .claude/design/session_workspace.md (W7), .claude/design/session_register.md (9m), .claude/knowledge/decision_ledger.md (D-0954, D-0958, D-0979, D-0999 (as changed by D-1062), D-1028 (delete part replaced by D-1061), D-1029)
# @end_deps
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from app.modules.import_switch import NO_SESSION_PANEL


from app.modules import recipe_copy as rc
from app.modules import session_register as sr
from utils.place_names import place_name
from utils.step_texts import column_texts, recipe_texts, without_recipe_step_texts
from utils.step_for_one_plot import with_places_for_plots

KEEP_BUTTON = "template_keep"                    # the ids of the two buttons of the notice (the handler draws them, the session handler listens to the second)
NEW_SESSION_BUTTON = "template_new_session"

# What the top-level parts of a recipe are called for a person (PROVISIONAL); a part not in the list is shown by its key.
_PART_WORDS = {
    "info": "the recipe's info",
    "data_schemas": "the data tables",
    "metadata_schema": "the metadata table",
    "additional_datasets_schemas": "the look-up tables",
    "joins": "the joined tables",
    "analysis_groups": "the groups and plots",
    "plot_defaults": "the plot defaults",
    "data_engine": "the data engine",
    "plot_engine": "the plot engine",
}


CHANGED_WAITING = "the template changed since this session took its copy, so nothing is built or drawn until you choose in the notice:"      # how HOME's status of a waiting recipe starts (PROVISIONAL words)


class NewSessionRefused(RuntimeError):
    """"Start a new session" cannot go on; the message is the plain reason and nothing was changed."""


@dataclass(frozen=True)
class TemplateNotice:
    """What HOME tells the user about a template that changed since the session took its copy."""
    recipe_id: str
    label: str                       # the template's name as shown (its `info.ui_label`, else the id)
    session_id: str
    template_key: str                # what "Keep my copy" is recorded against: the content hash of the flat template, or "gate:<hash>" when it cannot be read
    copy_content_sha256: str         # the session's copy
    changed_on: str                  # "YYYY-MM-DD", or "" when the day is not known
    parts: tuple                     # the top-level parts that differ, as (key, words)
    problems: tuple                  # why the template does not pass its gate or cannot be read; empty when it does
    other_guide: bool = False        # the recipe has another guide now than the session keeps (item 636)
    texts_changed: bool = False      # headings or sentences of recipe steps differ; they are no part of `parts` (item 649)
    only_words: bool = False         # and nothing else is written differently (`words_only`)

    @property
    def can_start_new(self) -> bool:
        """A new session can start only on a template that passes its gate (ADR-107); otherwise only "Keep my copy" is offered."""
        return not self.problems


def differing_parts(copy_raw: Mapping, template_raw: Mapping) -> list[tuple[str, str]]:
    """The top-level parts of the two flat recipes that are not equal, in the template's order and then those only the copy has: `[(key, words)]`. Reads nothing else."""
    keys = list(template_raw) + [k for k in copy_raw if k not in template_raw]
    return [(str(k), _PART_WORDS.get(str(k), str(k))) for k in keys if copy_raw.get(k) != template_raw.get(k)]


def words_only(copy_raw: Mapping, template_raw: Mapping) -> bool:
    """True when the two recipes without the headings and sentences of their steps are written the same: the same order in every mapping and list, and the same kind of every value (1, 1.0 and true
    differ). `==` sees none of this, and the order of columns, of new columns or of plots changes what is shown; so only then may the notice say that no table and no figure changes."""
    return repr(without_recipe_step_texts(copy_raw)) == repr(without_recipe_step_texts(template_raw))


def _texts_differ(copy_raw: Mapping, template_raw: Mapping, *, same_without_texts: bool) -> bool:
    """True when texts for the reader differ: the comparison of the export (`utils.step_texts.recipe_texts`, `column_texts`), and also two recipes that differ in nothing else (a heading moved to
    another step). A template that cannot be read as a recipe graph is judged by the second alone."""
    if same_without_texts and dict(copy_raw) != dict(template_raw):
        return True
    try:
        return recipe_texts(copy_raw) != recipe_texts(template_raw) or column_texts(copy_raw) != column_texts(template_raw)
    except Exception:      # noqa: BLE001 - the check of the template says what is wrong with it
        return False


def changed_on(template_path: Path) -> str:
    """The day the template changed: the latest modification time of the files it is made of (the file itself and every file it includes), as `YYYY-MM-DD` in local time; "" when no file can be
    read. PROVISIONAL: nothing in the app records when it first saw the change (it does not watch the files), so this is when the files were last written."""
    files: Iterable = [template_path]
    try:
        files = rc.template_files(template_path) or files
    except rc.CopyError:      # a template that cannot be loaded still has its own file
        pass
    stamps = []
    for f in files:
        try:
            stamps.append(os.stat(f).st_mtime)
        except OSError:
            continue
    return datetime.fromtimestamp(max(stamps)).astimezone().isoformat(timespec="seconds")[:10] if stamps else ""


def kept_key(register: Mapping | None) -> str | None:
    """What the user last chose "Keep my copy" against (the key of the latest `template_kept` event of the register), or None."""
    for event in reversed((register or {}).get("events") or []):
        if isinstance(event, Mapping) and event.get("kind") == sr.EVENT_TEMPLATE_KEPT:
            return event.get("template_key")
    return None


def check(run, template_path: Path, register: Mapping | None, gate: Callable[[str], Sequence[str]]) -> TemplateNotice | None:
    """The notice for the session `run` belongs to, or None.

    None when: the view has no run or the run has no session yet; the template flattened now has the same content hash as the session's copy (D-0979); or the user already chose "Keep my copy"
    against this very template (`kept_key`). `gate(path)` gives the plain problems of the template's structure check (ADR-107), empty when it passes. Reads files, writes nothing."""
    if run is None or not getattr(run, "session_id", ""):
        return None
    copy = rc.FlatCopy(recipe_id=run.recipe_id, text=run.text)
    problems: list[str] = []
    parts: list[tuple[str, str]] = []
    label = run.label
    texts_changed = only_words = False
    try:
        fresh = rc.fresh_template(template_path, run.recipe_id)      # kept while no file of the template changed: HOME asks on every redraw
    except rc.CopyError as exc:
        fresh = None
        problems = [str(exc)]
    if fresh is not None:
        if fresh.content_sha256 == run.content_sha256:
            return None
        key = fresh.content_sha256
        template_raw = fresh.raw
        info = template_raw.get("info") if isinstance(template_raw, dict) else None
        label = str((info or {}).get("ui_label") or run.recipe_id) if isinstance(info, dict) else run.recipe_id
        bare_copy, bare_template = without_recipe_step_texts(copy.raw), without_recipe_step_texts(template_raw)
        parts = differing_parts(bare_copy, bare_template)
        texts_changed = _texts_differ(copy.raw, template_raw, same_without_texts=not parts)
        only_words = texts_changed and words_only(copy.raw, template_raw)
        try:
            problems = [str(p) for p in gate(str(template_path))]
        except Exception as exc:      # noqa: BLE001 - a check that raises refuses the template, as the gate does
            problems = [f"the check of the template could not be made ({exc})"]
    else:
        # a template that cannot be read has no content hash: "kept" is recorded against the reasons and the bytes of its own file, so another edit of it brings the notice back
        try:
            written = Path(template_path).read_bytes()
        except OSError:
            written = b""
        key = "gate:" + hashlib.sha256("\n".join(problems).encode("utf-8") + b"\0" + written).hexdigest()
    if kept_key(register) == key:
        return None
    return TemplateNotice(recipe_id=run.recipe_id, label=label, session_id=run.session_id, template_key=key, copy_content_sha256=run.content_sha256,
                          changed_on=changed_on(template_path), parts=tuple(parts), problems=tuple(problems), other_guide=rc.newer_guide(run, template_path) is not None,
                          texts_changed=texts_changed, only_words=only_words)


def pending(session_manager, orchestrator, recipe_id: str, gate: Callable[[str], Sequence[str]]) -> TemplateNotice | None:
    """The notice of the template `recipe_id` NOW, or None: the ONE question "has the template changed since the session took its copy and has the user not answered yet?".

    HOME builds and draws nothing from the recipe while this is not None (`recipe_gate_handlers.view_data_status`), so that the changed template is never run, built or drawn before the user chooses
    "Keep my copy" or "Start a new session" (Eve, 2026-12-06). None also when there is no sessions folder, no session, or the session's copy cannot be used (the theater says why)."""
    if session_manager is None or not getattr(session_manager, "writable", False) or not recipe_id:
        return None
    try:
        run = orchestrator.recipe_run(recipe_id)
        if run is None or not run.session_id:
            return None
        return check(run, rc.template_file(orchestrator, recipe_id), session_manager.read_register(run.session_id), gate)
    except Exception:      # noqa: BLE001 - `CopyError` and an unreadable register: HOME's theater says why; this question only adds information
        return None


def notice_lines(notice: TemplateNotice, *, sessions_offered: bool) -> list[str]:
    """The plain sentences of the notice, one per line (PROVISIONAL words): the name, the day, the short difference, what the two buttons do, and the gate when it fails."""
    day = notice.changed_on or "an unknown day"
    lines = [f"The template '{notice.label}' has changed since this session took its copy (the template file was last changed on {day})."]
    if notice.parts:
        lines.append("Parts that differ: " + ", ".join(words for _key, words in notice.parts) + "."
                     + (" Headings or sentences of recipe steps, or explanations of columns, changed too." if notice.texts_changed else ""))
    elif notice.only_words:
        kept = "'Keep my copy' keeps the old words"
        lines.append("Only headings or sentences of recipe steps, or explanations of columns, differ: no table and no figure changes. "
                     + (f"{kept}; a new session on the new template shows the new ones." if notice.can_start_new else f"{kept}."))
    elif notice.texts_changed:
        lines.append("Headings or sentences of recipe steps, or explanations of columns, differ. The template is also written differently from the copy (an order or the kind of a value), so a table or a figure can differ.")
    elif notice.can_start_new:
        lines.append("No top-level part differs; the template is written differently from the copy.")
    if notice.problems:
        first = notice.problems[0]
        more = f" (and {len(notice.problems) - 1} more)" if len(notice.problems) > 1 else ""
        lines.append(f"The changed template no longer passes its checks, so a new session cannot start on it: {first}{more}")
        lines.append("This session goes on with its own copy. 'Keep my copy' hides this notice until the template changes again.")
    else:
        lines.append("This session goes on with its own copy until you choose. 'Keep my copy' hides this notice until the template changes again. "
                     f"'Start a new session on the new template' leaves this session as it is (it is kept{' in the session list and can be restored' if sessions_offered else ', not deleted'}) and starts a new session without audit steps and without data: its tables wait for their files.")
    if notice.other_guide:      # item 636: one notice for both; the line under "?Recipe guide" stays quiet while this one stands
        lines.append("The recipe's guide has changed too; '?Recipe guide' shows it.")
    return lines


def internal_names(notice: TemplateNotice) -> list[str]:
    """The internal key of each part that differs, for the fold the user can open (D-1705; the recipe maker finds the key there): "words: key" for a part whose words are not its key; none when no part
    has a different key (the fold is then not shown). PROVISIONAL words."""
    return [f"{words}: {key}" for key, words in notice.parts if words != key]


def keep_my_copy(session_manager, notice: TemplateNotice) -> dict | None:
    """Record "Keep my copy": ONE event `template_kept` in the register of the session, nothing else of it changes. Idempotent: when the register already holds this choice against this template no
    event is added (returns None). Raises what the register write raises (the caller says so, never silent); None too when the sessions folder cannot be written."""
    if not getattr(session_manager, "writable", False):
        return None
    register = session_manager.read_register(notice.session_id)
    if register is None or kept_key(register) == notice.template_key:
        return None
    return session_manager.add_event(notice.session_id, sr.EVENT_TEMPLATE_KEPT, template_key=notice.template_key, copy_content_sha256=notice.copy_content_sha256,
                                     detail=f"kept the session's own copy of the template; the template had changed (key {notice.template_key[:12]})")


@dataclass(frozen=True)
class NewSessionQuestion:
    """What the question before "Start a new session" names: the session that stays and its audit steps, and the uploaded files it keeps (they are not loaded into the new session)."""
    session_id: str
    label: str
    steps: int
    where: tuple                     # (words of a place, number of steps there), in the order of first appearance
    kept_uploads: tuple = ()         # the original names of the uploaded files this view reads; the new session reads the same copies


def _own_recipe(session_manager, session_id: str, steps: list) -> dict:
    """The session's OWN copy of its template, with the places the audit made for the plots of `steps`: the recipe the steps belong to, so the one that names their places (the recipe of the view is
    empty while the question is open). {} when the copy cannot be read: a place is then named by its id."""
    try:
        record = sr.copy_record(session_manager.read_register(session_id) or {})
        raw = rc.read_kept(session_manager.folder_of(session_id), record).raw
        return with_places_for_plots(raw, [s["for_plot"] for s in steps if s.get("for_plot")])
    except Exception:      # noqa: BLE001 - the names are information for the question; the question is asked with the ids
        return {}


def new_session_question(session_manager, session_id: str, session_files: Mapping | None = None) -> NewSessionQuestion:
    """What the old session holds, read from its newest save (every Add and every removal of a step writes a save, so it is the steps the session has). READ ONLY: nothing changes.
    `session_files`: the view's per-session mapping (`orchestrator.session_files`), the uploaded files the new session keeps reading (named in the question). The places are named from the
    session's own copy of its template (D-1766, `_own_recipe`); a place it does not have is named by its id."""
    label = ""
    try:
        label = (session_manager.get_session_label(session_id) or "").strip()
    except Exception:      # noqa: BLE001 - information for the question; the deletion reads the register again
        label = ""
    steps: list = []
    try:
        saves, _skipped = session_manager.scan_t3_ghosts(session_id)
        steps = list(saves[0]["audit_pipeline"]) if saves else []
    except Exception:      # noqa: BLE001
        steps = []
    where: dict[str, int] = {}
    recipe_raw = _own_recipe(session_manager, session_id, steps)
    for step in steps:
        words = place_name(recipe_raw, step["place"]) if step.get("place") else "an unknown place"
        where[words] = where.get(words, 0) + 1
    # only the files the user UPLOADED are named as such: the example data of the template (W4b; every session starts from it since W5) is copied too and is not an upload
    names = sorted({str(f.original_name or Path(f.rel).name) for f in (session_files or {}).values() if getattr(f, "origin", "uploaded") == "uploaded"})
    return NewSessionQuestion(session_id=session_id, label=label or session_id, steps=len(steps), where=tuple(where.items()), kept_uploads=tuple(names))


def question_lines(question: NewSessionQuestion, *, sessions_offered: bool) -> list[str]:
    """The sentences of the question (PROVISIONAL words; D-1057, D-1058): the session and its audit
    steps and where they are written, what happens, and that the new session starts with no data."""
    if question.steps:
        placed = "; ".join(f"{n} at {words}" for words, n in question.where)
        steps = f"It holds {question.steps} audit step{'s' if question.steps != 1 else ''}: {placed}."
    else:
        steps = "It holds no audit step."
    data = "The new session starts with no data: its tables wait for their files"
    if question.kept_uploads:
        data += f" (the files you uploaded to this session, {', '.join(question.kept_uploads)}, stay in it and are not loaded into the new one)"
    return [f"This session stays as it is: {question.label}. It is not deleted and keeps its own copy of the old template, its data and its audit steps. {steps}",
            "The app starts a new session on the template as it is now, with no audit steps. " + ("You can reopen the old session from the session list (Restore); it then runs on its own copy."
                                                                                  if sessions_offered else f"The old session is kept. {NO_SESSION_PANEL}"),
            data + "."]


@dataclass(frozen=True)
class NewSession:
    """What `start_new_session` did: the deletion, the recipes whose data this view reads again, and the run of the template as it is now (the new session's register is written by HOME's sync)."""
    removed: object                  # `session_manager.DeletedSession`, or None when nothing could be deleted
    data_changed: tuple              # the recipes that read a copy that was deleted with the session: they read their own data again
    run: object                      # the `RecipeRun` of the template as it is now, with no session id yet


def start_new_session(session_manager, orchestrator, session_id: str, recipe_id: str, template_path: Path, gate: Callable[[str], Sequence[str]]) -> NewSession:
    """The YES of the question: the view LEAVES the old session and runs the template as it is now. Raises `NewSessionRefused`, with nothing changed, when the view is no longer on this session,
    when the template does not pass its gate (only "Keep my copy" is offered then), or when the sessions folder cannot be written.

    Eve, 2026-12-06 (option a, replacing D-1028): the OLD SESSION IS NOT DELETED. It stays on disk byte for byte (register, saves, its copy of the old template, its data, its audit log), is
    listed in the session list and can be restored: it then runs on its own copy. What changes is the view: (1) it forgets the run on the old session's copy; (2) it forgets every file it read
    for this recipe (D-1057, D-1058: the new session runs on data the user chooses, never earlier data); (3) the next read opens the template as it is now (`orchestrator.recipe_run`: no
    files, so no session is found and the opener imports the template fresh). The new session's register is written by HOME's sync when the user has chosen data.
    D-1062: a session is one template content plus one set of main data, so when the user chooses the very files of the old session the new template makes a NEW session beside it; the old
    session is never found for the new template (`SessionManager.find_session`, `content_sha256`).
    """
    if not getattr(session_manager, "writable", False):
        raise NewSessionRefused(session_manager.not_writable_text())
    run = orchestrator.recipe_run(recipe_id)
    if run is None or run.session_id != session_id:
        raise NewSessionRefused("this view is no longer on that session, so nothing was changed")
    problems = list(gate(str(template_path)))
    if problems:
        raise NewSessionRefused(f"the changed template no longer passes its checks ({problems[0]}), so nothing was changed; only 'Keep my copy' is possible")
    changed = [recipe_id] if orchestrator.session_files(recipe_id) else []
    orchestrator.forget_runs_of({session_id})
    orchestrator.set_session_files(recipe_id, None)
    orchestrator.want_new_session(recipe_id)      # item 633: also when a session of the new template already holds the data she chooses
    return NewSession(removed=None, data_changed=tuple(changed), run=orchestrator.recipe_run(recipe_id))
