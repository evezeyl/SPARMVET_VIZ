"""The session's copy of a template: ONE flat recipe file, made once when the template is imported into a session, and the run of a view on it (slices W2 and W4a of
`.claude/design/session_workspace.md`; D-0954, D-0975, D-0977, D-0999, D-1002, D-0960, D-1034).

What the HOME user needs: the recipes HOME lists are templates. Choosing one opens a SESSION, and the session works on its own copy of the template, made at that moment. A later edit of
the template does not change the session's rows, plots or export (D-0954); the same template chosen on the same data files reopens the same session and its copy (D-0999).

How it works:
- `import_template` resolves the template (the loader reads every `!include`) into one flat text with its comments (`utils.recipe_flat_text`; the parsed recipe written by `flat_recipe`, D-0975,
  where that is not possible). The text is built once for one content of the template's files and then remembered.
- W4a (D-1034): the session's copy is ONE file in the session's OWN folder, named by the template id, `sessions/<session id>/<template id>.yaml` (`keep`). That file is both the record and
  the file that runs: the app knows a recipe by its file name (ADR-092), and nothing is written beside it to run it. Deleting the session deletes it with the folder.
- `CopyOpener` is what `DataOrchestrator.recipe_file` asks when a view has no run for a recipe yet: it reads the data files the template names (the per-session mapping of the view
  included), finds the session of this template on this exact set of main data (read only; D-0999), and runs the view on THAT session's file (`run_on_session`). With no such session it
  imports the template now: the fresh copy waits in the view's intake folder (`run_on`, `session_data`), and HOME's sync writes the register with it, copying it into the new session's
  folder; the view then runs the session's own file.
- The guide of the template (`<template id>_guide.md`, `utils.recipe_guide`; D-1634, D-1763) travels with the copy: it is read when the template is imported and written beside the copy in the session's
  folder by `keep`, so every zip of the session holds it. It changes no result: a guide that cannot be kept stops nothing (the register says why). `guide_for` gives the guide HOME and the
  export show: the session's own, or, for a session that holds none, the one the template has now, with a sentence that says so (D-1662).
- The copy is checked like any recipe (structure and data, ADR-107) before anything is built from it, at every opening (D-1002): `Bootloader.copy_gate` and `data_status` on the run file.
- A copy that is gone or changed outside the app is never used, never written again and never replaced by the template: the opener and the run raise `CopyError` with the plain reason
  (D-0960), HOME says it, and nothing is built.

PROVISIONAL (the builder's, the owner has not seen them): the record's field names, the intake run folder, every sentence.

Pure: no Shiny. Consumed by: app/modules/orchestrator.py (recipe_file asks the opener), app/src/server.py (makes the opener), app/modules/session_manager.py (the copy in a new
register), app/handlers/session_handlers.py (Restore), app/handlers/home_theater.py (the sync), app/handlers/export_handlers.py (the record in the export),
app/handlers/recipe_run_handlers.py (the line of HOME), app/modules/session_import.py (a bundle's recipe is imported the same way).
If deleted: a session cannot keep its template, and every view runs the template file on disk.

# @deps
# provides: function:content_matches, function:other_text, class:GuideShown, function:guide_for, function:newer_guide, function:guide_changed_in_session, class:FlatCopy, class:RecipeRun, class:CopyOpener, exception:CopyError, exception:SeveralSessions, exception:SessionOtherVersion, exception:TemplateUnreadable, function:import_template, function:forget_made_texts, function:template_file, function:keep, function:fresh_record, function:read_kept, function:run_on, function:run_on_session, function:copy_check_refusal, function:run_banner_words, function:run_record, function:recipe_run_words, function:recipe_sha256_of, function:comments_travel_words
# consumes: libs/utils/src/utils/recipe_guide.py (Guide, find_guide, read_guide, guide_name: the guide beside a template and beside its copy), app/shared/gate.py (checker_problems: the recipe check with the profile audit), app/modules/flat_recipe.py (flat_recipe_of, recipe_text: the one-file writer), libs/utils/src/utils/recipe_flat_text.py (one_text: the copy with the comments, item 667), app/modules/session_data.py (path_in, sha256_of, write_once), libs/utils/src/utils/table_keys.py (load_data_analysis_recipe, files_signature, fileset_hash_of, dataset_file_hashes), app/modules/session_register.py (copy_record), libs/utils/src/utils/timestamps.py (now_iso), libs/utils/src/utils/error_notice.py (notice)
# consumed_by: app/modules/recipe_guide_view.py, app/modules/orchestrator.py, app/src/server.py, app/modules/session_manager.py, app/handlers/session_handlers.py, app/handlers/home_theater.py, app/handlers/export_handlers.py, app/handlers/recipe_run_handlers.py, app/modules/session_import.py, app/tests/test_session_flat_copy.py, app/tests/test_session_sandbox.py
# doc: .claude/design/session_workspace.md (W2, W4a), .claude/design/session_register.md, .claude/knowledge/decision_ledger.md (D-0954, D-0975, D-0977, D-0999, D-1002, D-0960, D-1034)
# @end_deps
"""
from __future__ import annotations

import atexit
from copy import deepcopy
import hashlib
import os
import shutil
import uuid
import tempfile
import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Mapping

import yaml
from utils.strict_yaml import load_no_shortcuts

from app.modules import session_data
from utils.table_keys import dataset_file_hashes, files_signature, fileset_hash_of, load_data_analysis_recipe
from app.modules.flat_recipe import flat_recipe_of, recipe_text
from utils.recipe_flat_text import Unplaced, one_text
from utils.recipe_guide import Guide, find_guide, guide_name, old_file_note, read_guide
from utils.timestamps import now_iso
from utils.error_notice import notice
from app.shared.gate import checker_problems



class CopyError(ValueError):
    """The session's copy of a template cannot be made, read or trusted; the message is the plain reason."""


class TemplateUnreadable(CopyError):
    """The TEMPLATE cannot be read now (a missing include, a YAML error), before any copy exists: the fault is the template's, not a session's, so the remedy is to fix the template."""


class SessionOtherVersion(CopyError):
    """The stored session of this template on this data was made with another app, polars or plotnine version (W8; D-0961): HOME runs nothing for it; the user deletes it (D-0962)."""


class SeveralSessions(CopyError):
    """More than one stored session holds this template on this exact set of main data, so the app does not know which copy to run (D-0999, an error state): it is one kind of
    "this session cannot run", so every caller that handles an unusable copy handles it; the message names the sessions so that the user can tell them apart. `identical` is the
    sentence that names the identical ones among them, "" when none are (`session_manager.identical_words`)."""

    def __init__(self, message: str, identical: str = ""):
        super().__init__(message)
        self.identical = identical


def content_matches(copy: "FlatCopy", record: Mapping) -> bool:
    """True when the copy says what its record says. A record made before item 667 holds no `file_sha256`: its `content_sha256` is the hash of the file's bytes, which the caller has compared,
    and it is not computed again (writing the parsed recipe again does not give the same bytes for every text, for example one that holds the character U+0085)."""
    return not record.get("file_sha256") or copy.content_sha256 == record.get("content_sha256")


def other_text(before: "RecipeRun | None", after: "RecipeRun") -> bool:
    """True when the view moves to a file with other bytes, comments included: what is on screen (the "?Recipe" page, the keys of the view) is then read again. Tables are keyed by
    what the recipe says, so a difference in comments alone builds none."""
    return before is None or before.file_sha256 != after.file_sha256


def recipe_sha256_of(recipe_id: str, content_sha256: str) -> str:
    """The recipe hash of a flat copy: the hash the loader gives its run file `<recipe id>.yaml` (a file set of one file, `table_keys.fileset_hash_of`), so the register, the keys of the
    view and the saves record one number for the copy."""
    return fileset_hash_of([(f"{recipe_id}.yaml", content_sha256)])


def _sha_of_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _copy_of(path: Path, recipe_id: str, loaded) -> "FlatCopy":
    """The flat copy of a loaded template: its files written as one text with their comments (`utils.recipe_flat_text`), or, where that text would not read as the same recipe, the parsed recipe
    written again, with the reason why the comments are not in it."""
    recipe = flat_recipe_of(loaded.raw)
    may_pass = False
    try:
        text, problem = one_text(path, recipe), ""
    except Unplaced as error:
        text, problem, may_pass = recipe_text(recipe), str(error), error.may_pass
    copy = FlatCopy(recipe_id=recipe_id, text=text, guide=read_guide(find_guide(path)), comments_problem=problem)
    copy.__dict__["_may_pass"] = may_pass      # asking again can give the comments: not remembered
    return copy


@dataclass(frozen=True)
class FlatCopy:
    """The text of a session's flat copy of the template `recipe_id`, and the guide that lay beside the template when it was read (None: it had none). The guide is no part of the copy's hash: it
    changes no result.

    Two hashes (item 667). `content_sha256`: what the recipe SAYS, the hash of the parsed recipe written again, so a comment changes it not (D-0979): it finds the session of a template and tells
    that a template changed. `file_sha256`: the bytes of this text, comments included: it tells that the kept file is the file that was made. `comments_problem`: why the comment lines of the
    template's files are not in the text ("" when they are, None when that was never recorded)."""
    recipe_id: str
    text: str
    guide: Guide | None = field(default=None, compare=False, repr=False)
    comments_problem: str | None = field(default="", compare=False)      # None: the record it was taken from says nothing about comments (a session made before item 667)

    @cached_property
    def content_sha256(self) -> str:
        return _sha_of_text(recipe_text(self.raw))

    @property
    def file_sha256(self) -> str:
        return _sha_of_text(self.text)

    @property
    def sha256(self) -> str:
        return recipe_sha256_of(self.recipe_id, self.file_sha256)

    @property
    def raw(self) -> dict:
        """The recipe dictionary of the copy (plain YAML: a flat copy has no `!include`). A new one at every call, so that a caller may change it."""
        parsed = self.__dict__.get("_parsed")      # set by `import_template` for a remembered text: reading a large text takes most of a second
        return deepcopy(parsed) if parsed is not None else load_no_shortcuts(self.text) or {}


# What `import_template` built, kept by the CONTENT of every file the text is made of (their SHA-256, `loaded.signature`): never by name or time alone. It holds only values no caller can change
# (three strings, and the parsed recipe, of which each call of `raw` is a copy); every caller gets a new `FlatCopy`. The guide is not part of it: it is read at every call. A text whose comments the
# content of the files cannot hold is kept with its reason. A refusal, an error and a text without comments because a file could not be read just now are not kept.
MADE_MAX = 32
_MADE: OrderedDict = OrderedDict()      # {(template path, ((file, sha256), ...)): (text, content_sha256, the parsed recipe, comments_problem)}, the least recently used first
_MADE_LOCK = threading.Lock()


def forget_made_texts() -> None:
    with _MADE_LOCK:
        _MADE.clear()


def import_template(path: Path, recipe_id: str | None = None) -> FlatCopy:
    """The template at `path` resolved and written as one flat file. The text is built once for one content of its files (HOME asks for it from many readers, and building it costs more than a
    second for a large recipe). Raises `CopyError` in plain words when the template cannot be loaded."""
    path = Path(path)
    recipe_id = recipe_id or path.stem
    try:
        loaded = load_data_analysis_recipe(path)
    except Exception as exc:      # noqa: BLE001 - the reason is the engine's own, told plainly
        raise TemplateUnreadable(f"the template {path.name} cannot be read now ({exc})") from exc
    key = (os.path.abspath(path), loaded.signature)
    with _MADE_LOCK:      # held while building: two windows that ask at once build it once
        made = _MADE.get(key)
        if made is None:
            built = _copy_of(path, recipe_id, loaded)
            # a file may have changed between the loader's reading and ours: what was built then is not this content's text
            if built.__dict__["_may_pass"] or files_signature(loaded.files) != loaded.signature:
                return built
            parsed = built.raw
            made = _MADE[key] = (built.text, _sha_of_text(recipe_text(parsed)), parsed, built.comments_problem)
            while len(_MADE) > MADE_MAX:
                _MADE.popitem(last=False)
        _MADE.move_to_end(key)
    given = FlatCopy(recipe_id=recipe_id, text=made[0], guide=read_guide(find_guide(path)), comments_problem=made[3])
    given.__dict__.update(content_sha256=made[1], _parsed=made[2])      # what would be computed again from the same text
    return given


def template_file(orchestrator, recipe_id: str) -> Path:
    """The template on disk of a recipe, for the notice of a changed template to compare with the session's copy (W7). Here, with the opener, because only `recipe_copy` may ask the orchestrator for the
    template (`test_recipe_file_authority.py`)."""
    return orchestrator.recipe_disk_file(recipe_id)


def template_content_sha256(orchestrator, recipe_id: str) -> str:
    """The content hash of the template as it is now (comments ignored), for finding the session of THIS template content (D-1062); "" when the template cannot be read now ("" matches no session: the theater says why the template cannot be used)."""
    try:
        return import_template(template_file(orchestrator, recipe_id), recipe_id).content_sha256
    except CopyError:
        return ""


def template_state(path: Path):
    """The signature of the content of every file the template is made of, or None when it cannot be read."""
    try:
        return load_data_analysis_recipe(Path(path)).signature
    except Exception:      # noqa: BLE001 - the opener tells why a template cannot be read
        return None


def template_files(path: Path) -> tuple[str, ...]:
    """The files a template is made of (itself and every file it includes), as the loader read them: what the notice of a changed template dates (W7). Raises `CopyError` in plain words
    when the template cannot be loaded."""
    try:
        return tuple(load_data_analysis_recipe(Path(path)).files)
    except Exception as exc:      # noqa: BLE001 - the reason is the engine's own, told plainly
        raise CopyError(f"the template {Path(path).name} cannot be read now ({exc})") from exc


def copy_file_name(recipe_id: str) -> str:
    """The name of a session's copy of its template inside the session folder: the template id (D-1034; ADR-092: a recipe is known by its file name)."""
    return f"{recipe_id}.yaml"


def _keep_guide(session_dir: Path, recipe_id: str, guide: Guide | None) -> dict | None:
    """Write the guide beside the session's copy of its template and return its record: `{name, stored, sha256, reason}`; None when the template had no guide. A guide that cannot be read or written
    never stops the session: the record says why it is not kept."""
    if guide is None:
        return None
    record = {"name": guide_name(recipe_id), "stored": False, "sha256": guide.sha256, "reason": guide.problem}
    if not guide.data:
        return record
    try:
        session_data.write_once(session_data.path_in(session_dir, guide_name(recipe_id)), lambda temporary: temporary.write_bytes(guide.data))
    except OSError as error:
        return {**record, "reason": f"the guide could not be written into the session's folder ({error.strerror or error.__class__.__name__})"}
    return {**record, "stored": True, "reason": ""}


def _comments_of(copy: FlatCopy) -> dict:
    """The record's `comments` key; no key when it was never recorded, so that a record never says more about a copy than the one it came from."""
    return {} if copy.comments_problem is None else {"comments": copy.comments_problem}


def keep(session_dir: Path, copy: FlatCopy, now: str, label: str | None = None) -> dict:
    """Write `copy` into the session folder as `<template id>.yaml` and return the record the register holds: `{recipe_id, sha256 (the recipe hash), content_sha256, copy_path (relative to
    the session folder, D-1036 point 2), file_sha256 (the bytes of the file), comments ("" when the comment lines are kept, else why not), stored, original_name (the words the deletion uses), taken_at, label, guide (the record of the guide beside it, `_keep_guide`)}`. Written once, in one step; a file of that name already in the folder is
    never overwritten (a copy is made once and never changes, D-0958): raises CopyError when it holds other content, OSError when the folder cannot be written."""
    rel = copy_file_name(copy.recipe_id)
    target = session_data.path_in(session_dir, rel)
    data = copy.text.encode("utf-8")
    if not session_data.write_once(target, lambda temporary: temporary.write_bytes(data)) and target.read_bytes() != data:
        raise CopyError(f"the session folder already holds another copy of the template {copy.recipe_id}")
    return {"recipe_id": copy.recipe_id, "sha256": copy.sha256, "content_sha256": copy.content_sha256, "file_sha256": copy.file_sha256, **_comments_of(copy),
            "copy_path": rel, "stored": True,
            "original_name": f"the template {copy.recipe_id} as taken on {now[:10]}", "taken_at": now, "label": label or copy.recipe_id,
            "guide": _keep_guide(session_dir, copy.recipe_id, copy.guide)}


def fresh_record(copy: FlatCopy, now: str, label: str | None = None) -> dict:
    """The record of a copy that is in no session yet (the template was just imported for data that has no session; HOME's sync writes it into the new session's folder, `keep`). Also the
    record of a view whose user folder cannot be written (no session is saved then, D-0581): the view still runs the flat copy, never the template."""
    return {"recipe_id": copy.recipe_id, "sha256": copy.sha256, "content_sha256": copy.content_sha256, "file_sha256": copy.file_sha256, **_comments_of(copy),
            "copy_path": None, "stored": False,
            "original_name": f"the template {copy.recipe_id} as taken on {now[:10]}", "taken_at": now, "label": label or copy.recipe_id}


def read_kept(session_dir: Path, record: Mapping | None) -> FlatCopy:
    """The copy a register's record points to in the session folder, checked: the record is there, the file is there, its content is the hash recorded when it was made, and it holds the
    recipe id of the record. Raises `CopyError` with the plain reason otherwise; nothing is used from a copy that fails any check (D-0960)."""
    if not record:
        raise CopyError("this session has no copy of its template")
    try:
        path = session_data.path_in(session_dir, record.get("copy_path"))
    except ValueError as exc:
        raise CopyError(f"its record names a place outside the session folder ({exc})") from exc
    if not path.is_file():
        raise CopyError("the session's copy of its template is no longer in the session's folder (it was deleted outside the app)")
    if session_data.sha256_of(path) != (record.get("file_sha256") or record.get("content_sha256")):      # a session made before item 667 records one hash: its file is the parsed recipe written again
        raise CopyError("the session's copy of its template was changed outside the app and is no longer the one that was kept")
    try:
        copy = FlatCopy(recipe_id=str(record.get("recipe_id") or ""), text=path.read_bytes().decode("utf-8"), comments_problem=record.get("comments"))
        held = copy.raw
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise CopyError(f"the session's copy of its template cannot be read ({exc})") from exc
    if not isinstance(held, dict) or str(held.get("id")) != copy.recipe_id or copy.sha256 != record.get("sha256") or path.name != copy_file_name(copy.recipe_id) \
            or not content_matches(copy, record):
        raise CopyError("the session's copy of its template is not the recipe its record names")
    return copy


def copy_check_refusal(path: Path, opening: str) -> str | None:
    """The plain line that refuses to open a session whose copy of its template fails the recipe check with the profile `audit`, or None when it passes (D-1313, refines D-1296, D-1294, D-1290).

    Run at Restore and at every import, before the session is opened: the copy of a session is the only recipe that may hold audit steps, so the checker judges it in the profile `audit`
    (a step with an audit id must be a filter or a column drop with a reason, a recipe of the wrong shape is refused). `opening` says what was not done ("restored", "imported"); the line
    names the FIRST problem the checker reports, in the checker's own words (`path` is a file, it is read, never changed). PROVISIONAL wording."""
    problems = checker_problems(Path(path), "audit")
    if not problems:
        return None
    unmarked = next((p for p in problems if "[S13]" in p.problem), None)      # an older session: its reason is told first
    first = unmarked or problems[0]
    more = f" (and {len(problems) - 1} more)" if len(problems) > 1 else ""
    way_out = (first.tip or "").removeprefix("Suggestion:").strip()
    if unmarked:      # the checker's fix is for a template; a session's copy is never edited
        way_out = ("start a new session from a template whose metadata_schema marks its id column (is_entity_id: true), or ask the person who maintains the recipe to mark it; "
                   "the audit steps of this session are not carried over")
    return notice(
        f"The session's copy of its template does not pass the recipe check, so the session was not {opening} and nothing was changed. First problem: {first.problem}{more} (at {first.location})",
        way_out or "delete this session (Session panel; where this app has none, ask the person who runs it) and start again from the template; the files of a session are not to be edited by hand")


@dataclass(frozen=True)
class RecipeRun:
    """A view that runs the flat copy of a template. `path` is the file `recipe_file` returns; `sha256` the recipe hash of the copy; `session_id` the session it belongs to ("" while the
    register of a new session is not written yet); `record` the register's record of the copy. `held` (W4a): `path` is the session's OWN copy in its folder (the record and the file that
    runs, D-1034): it is never written by a run; otherwise it is a file of the view's intake folder, written again from the text when it is missing (scratch)."""
    recipe_id: str
    sha256: str
    content_sha256: str
    path: Path
    text: str = field(repr=False)
    taken_at: str = ""
    label: str = ""
    session_id: str = ""
    record: Mapping = field(default_factory=dict, compare=False)
    held: bool = False
    guide: Guide | None = field(default=None, compare=False, repr=False)      # the guide that travels with this copy (held: the file in the session's folder)

    @property
    def file_sha256(self) -> str:
        """The bytes of the file that runs, comments included (`FlatCopy.file_sha256`)."""
        return _sha_of_text(self.text)

    @property
    def comments_problem(self) -> str | None:
        """Why the comment lines are not in the copy ("" when they are); None when the record does not say (a session made before item 667)."""
        return str(self.record["comments"] or "") if "comments" in self.record else None

    def ensure(self) -> Path:
        """The file to run. The session's own copy is read and must still be the copy (D-0960: a copy deleted or changed outside the app raises `CopyError`, it is never written again or
        replaced); an intake file is written again from the text when it is missing or not the copy."""
        data = self.text.encode("utf-8")
        try:
            if self.path.is_file() and self.path.read_bytes() == data:
                return self.path
        except OSError:
            pass
        if self.held:
            raise CopyError("the session's copy of its template is no longer in the session's folder, or was changed outside the app")
        _write(self.path, data)
        return self.path


def _write(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{uuid.uuid4().hex[:8]}.tmp")      # short (D-1115): the template id is in the name of the target already
    tmp.write_bytes(data)
    os.replace(tmp, target)


_FALLBACK_ROOT: dict = {}


def _remove_fallback_root() -> None:
    """Removes the process's fallback folder at exit: /tmp may be a RAM disk (D-1249), nothing is left there."""
    root = _FALLBACK_ROOT.pop("root", None)
    if root is not None:
        shutil.rmtree(root, ignore_errors=True)


def _run_root(intake_dir: Path | None) -> Path:
    """The folder of the intake runs: the view's intake folder, or a folder of this process when there is none or the user folder cannot be written (D-0581: no session is saved then;
    the view still runs on its flat copy, never on the template)."""
    if intake_dir is not None:
        root = Path(intake_dir)
        try:
            root.mkdir(parents=True, exist_ok=True)
            probe = root / f".probe.{os.getpid()}"
            probe.write_text("x", encoding="utf-8")
            probe.unlink()
            return root
        except OSError:
            pass
    if "root" not in _FALLBACK_ROOT:
        _FALLBACK_ROOT["root"] = Path(tempfile.mkdtemp(prefix="sparmvet_template_copies_"))
        atexit.register(_remove_fallback_root)
    return _FALLBACK_ROOT["root"]


def run_on(intake_dir: Path | None, copy: FlatCopy, record: Mapping, session_id: str = "") -> RecipeRun:
    """The run of a view on a copy that is in no session folder yet (W4a: the view's intake folder, `<intake>/<content hash>/<template id>.yaml`): its file is written now."""
    path = _run_root(intake_dir) / copy.file_sha256[:24] / copy_file_name(copy.recipe_id)
    run = RecipeRun(recipe_id=copy.recipe_id, sha256=copy.sha256, content_sha256=copy.content_sha256, path=path, text=copy.text,
                    taken_at=str(record.get("taken_at") or ""), label=str(record.get("label") or copy.recipe_id), session_id=session_id or "", record=dict(record),
                    guide=copy.guide)
    run.ensure()
    return run


def run_on_session(session_dir: Path, copy: FlatCopy, record: Mapping, session_id: str) -> RecipeRun:
    """The run of a view on the session's OWN copy, checked by `read_kept`: the file in the session folder runs as it is (W4a, D-1034: the record is the file that runs)."""
    path = session_data.path_in(session_dir, record.get("copy_path"))
    run = RecipeRun(recipe_id=copy.recipe_id, sha256=copy.sha256, content_sha256=copy.content_sha256, path=path, text=copy.text,
                    taken_at=str(record.get("taken_at") or ""), label=str(record.get("label") or copy.recipe_id), session_id=session_id, record=dict(record), held=True,
                    guide=read_guide(find_guide(session_data.path_in(session_dir, copy_file_name(copy.recipe_id)))))
    run.ensure()
    return run


def _label_of(copy: FlatCopy) -> str:
    info = copy.raw.get("info") if isinstance(copy.raw, dict) else None
    return str((info or {}).get("ui_label") or copy.recipe_id) if isinstance(info, dict) else copy.recipe_id


def _one_line_end(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def newer_guide(run: RecipeRun | None, template_path: Path) -> Guide | None:
    """Item 636: the guide the recipe file `template_path` has NOW, when the session of `run` keeps another one, or none: compared by CONTENT, never by a date of a file. None when the two are
    the same, when the recipe has no guide now, or when `run` is not a session's own copy (then the guide shown is the recipe's own). Read with the one safe reader; nothing is written."""
    if run is None or not run.held:
        return None
    now = read_guide(find_guide(Path(template_path)))
    if now is None or (run.guide is not None and run.guide.unread):      # a guide the app did not read cannot be compared; the page says why
        return None
    if run.guide is not None:      # the same text with other line ends (another computer wrote the file) is the same guide
        return None if _one_line_end(run.guide.data) == _one_line_end(now.data) else now
    return None if _guide_record(run)[0].get("sha256") == now.sha256 else now


def guide_changed_in_session(run: RecipeRun) -> bool:
    """True when the guide in the session's folder is not the one that was copied into it (`CHANGED_GUIDE_NOTE`)."""
    recorded = _guide_record(run)[0]
    return run.guide is not None and not run.guide.unread and bool(recorded.get("stored")) and recorded.get("sha256") != run.guide.sha256


class CopyOpener:
    """Opens the session's copy of a template for a view (`DataOrchestrator.recipe_file` calls it when the view has no run for the recipe). `session_manager` gives the sessions folder;
    None (no sessions in this context) still imports the template as a flat copy, run from the view's intake folder (`orchestrator.intake_dir`) or a folder of the process."""

    def __init__(self, session_manager=None):
        self.session_manager = session_manager

    def __call__(self, orchestrator, recipe_id: str) -> RecipeRun:
        from app.modules import session_register as sr
        template = orchestrator.recipe_disk_file(recipe_id)
        fresh = import_template(template, recipe_id)
        sm = self.session_manager
        register = None
        if sm is not None and getattr(sm, "writable", False):
            files = orchestrator.source_files_of_raw(recipe_id, fresh.raw)
            hashes = dataset_file_hashes(files) if files else {}
            described = {t: {"path": str(p), "sha256": hashes[t]} for t, p in files.items()}
            from app.modules.session_manager import DuplicateSessions
            try:
                # read only; D-0999, D-1062: this template content and the exact set of main data files. Item 633: the session the view is on wins; after "Start a new session" no other counts
                register = sm.find_session(recipe_id, described, fresh.content_sha256, prefer=orchestrator.session_of(recipe_id), only_prefer=orchestrator.wants_new_session(recipe_id))
            except DuplicateSessions as exc:
                raise SeveralSessions(str(exc), exc.identical) from exc
        if register is not None:
            refusal = sm.version_refusal_of(register)
            if refusal:
                raise SessionOtherVersion(refusal)
            record = sr.copy_record(register)
            folder = sm.folder_of(register["session_id"])
            return run_on_session(folder, read_kept(folder, record), record, register["session_id"])
        return run_on(getattr(orchestrator, "intake_dir", None), fresh, fresh_record(fresh, now_iso(), _label_of(fresh)))


@dataclass(frozen=True)
class GuideShown:
    """The guide of the recipe a view runs, and where it comes from. `guide`: None when there is none. `note`: one plain sentence the reader needs about that place, "" when there is nothing to say."""
    guide: Guide | None = None
    note: str = ""


CURRENT_GUIDE_NOTE = ("This session holds no guide of its own (it may be older than the guide). This is the guide the recipe has now, so it may describe another version than the one this session runs.")      # D-1662, PROVISIONAL words
CHANGED_GUIDE_NOTE = "The guide in this session's folder was changed after it was copied from the recipe."      # PROVISIONAL words
LOST_GUIDE_NOTE = "The guide that was copied into this session is no longer in the session's folder."      # PROVISIONAL words
UNREADABLE_RECORD_NOTE = "The register of this session holds a record of its guide that the app cannot read, so it cannot say whether the guide was kept or changed."      # PROVISIONAL words
_REASON_LIMIT = 200


def _not_copied_note(reason: str) -> str:
    """The sentence for a session whose guide was not copied when it began (too long, unreadable, not writable): the reason is the one the register holds, cut so that it stays one line (PROVISIONAL words)."""
    shown = " ".join(reason.split())
    shown = shown if len(shown) <= _REASON_LIMIT else shown[:_REASON_LIMIT] + "..."
    return (f"The guide of the recipe was not copied into this session when it began ({shown}). This is the guide the recipe has now, "
            "so it may describe another version than the one this session runs.")


def _guide_record(run: RecipeRun | None) -> tuple[Mapping, str]:
    """The record of the session's guide that the register holds, and a sentence when it cannot be read. A register can come from a zip of somebody else, so nothing is taken for granted: the
    record must be a mapping with `stored` a bool, `sha256` a text and `reason` a text; anything else counts as no readable record (D-1656: told, never stopping)."""
    record = run.record if run is not None else None
    held = record.get("guide") if isinstance(record, Mapping) else None
    if held is None:
        return {}, ""
    if not (isinstance(held, Mapping) and isinstance(held.get("stored"), bool) and isinstance(held.get("sha256"), str) and isinstance(held.get("reason", ""), str)):
        return {}, UNREADABLE_RECORD_NOTE
    return held, ""


def guide_for(orchestrator, recipe_id: str, run: RecipeRun | None) -> GuideShown:
    """The guide of the recipe a view runs (D-1634, D-1662): the one that travels with the copy; for a session that holds none, the one beside the template now, with the sentence that says so. In a
    context with no sessions (`run` None) it is the one beside the template. Reads only; a guide never stops anything, and a register that is not what this app writes (a zip from somebody else)
    is told in one sentence and never raises."""
    if run is not None and not run.held:
        return GuideShown(run.guide)      # the template was read for this view: its guide, or none
    recorded, unreadable = _guide_record(run)
    if run is not None and run.guide is not None:
        changed = CHANGED_GUIDE_NOTE if guide_changed_in_session(run) else ""
        beside = old_file_note(template_file(orchestrator, recipe_id))      # the session keeps its own guide; whoever edits the old file beside the template must still hear it
        return GuideShown(run.guide, " ".join(line for line in (unreadable, changed, "" if beside == run.guide.note else beside) if line))
    lost = LOST_GUIDE_NOTE if recorded.get("stored") else ""
    current = read_guide(find_guide(template_file(orchestrator, recipe_id)))
    if current is None or run is None or current.problem:      # a guide that cannot be shown says why itself; it is not "the guide the recipe has now"
        told = ""
    elif recorded and not recorded["stored"] and recorded.get("reason"):
        told = _not_copied_note(recorded["reason"])
    else:
        told = CURRENT_GUIDE_NOTE
    return GuideShown(current, " ".join(line for line in (unreadable, lost, told) if line))


def run_banner_words(run: RecipeRun) -> str:
    """The plain sentence HOME shows above the theater: the session runs on its copy of the template (PROVISIONAL words, from the design page)."""
    return (f"This session runs on its copy of the template '{run.label}' (taken {run.taken_at[:10] or 'on an unknown day'}). "
            "An edit of the template file does not change this session's tables, plots or export.")


COMMENTS_TRAVEL = "The export holds your recipe with its comments."      # PROVISIONAL


def comments_travel_words(run: RecipeRun | None) -> str:
    """The line beside an export button: said only when the copy that runs keeps the comment lines ("" for a copy without them, or whose record does not say)."""
    return COMMENTS_TRAVEL if run is not None and run.comments_problem == "" else ""


def template_absent_words(recipe_id: str) -> str:
    """The one plain line that says a session runs on its own copy because the deployment has no template of that id (D-1252; PROVISIONAL words)."""
    return f"The template '{recipe_id}' itself is not in this deployment: this session runs on its own copy only."


def run_record(run: RecipeRun | None, recipe_id: str, view_sha256: str) -> dict:
    """The record of which recipe the figures ran on, for the export (`effective_run.yaml` and the texts): always written."""
    if run is None:
        return {"recipe_id": recipe_id, "ran_on": "the recipe file", "recipe_sha256": view_sha256}
    return {"recipe_id": recipe_id, "ran_on": "the session's copy of the template", "recipe_sha256": run.sha256, "copy_content_sha256": run.content_sha256, "copy_file_sha256": run.file_sha256,
            "taken_on": run.taken_at, "session_id": run.session_id}


def recipe_run_words(record: Mapping) -> str:
    """The one plain sentence of an export about the recipe the figures ran on (`run_record`'s dictionary): README.txt and report.qmd say it in every bundle."""
    if record.get("ran_on") != "the session's copy of the template":
        return f"the recipe file (hash {str(record.get('recipe_sha256') or 'not known')[:12]})"
    return (f"the session's copy of the template '{record.get('recipe_id')}', one flat file taken on {str(record.get('taken_on') or 'an unknown day')[:10]} "
            f"(hash of what the recipe says, comments not counted: {str(record.get('copy_content_sha256'))[:12]}; hash of the copy's file, comments included: "
            f"{str(record.get('copy_file_sha256'))[:12]}); an edit of the template after that day is not in these figures")
