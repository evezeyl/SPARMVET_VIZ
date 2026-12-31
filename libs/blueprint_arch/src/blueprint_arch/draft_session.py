"""BLUEPRINT's draft sessions (slice S12, D-1144, D-1142): the folder of a session, its store, its journal, undo and redo, and
the verbs on sessions (new recipe, import recipe, rename, restore, delete, export and import of a session). Headless (no Shiny);
BLUEPRINT only: HOME does not read these folders and its sessions are HOME's own.

What a user of BLUEPRINT needs: a recipe is built in a session; every change is written into the session at once (D-1144), so a
crash loses nothing and the session can be closed and opened again where it was left, undo included. The file a recipe was
imported from is never written (D-0495, D-0847): the session holds its own copy.

Branch actions (slice S12a, D-1145, D-1149): `DraftSession.branch` writes a new join, a new plot or a copy of a plot at the end of a tier as ONE change (the
element and its fragment file together; one undo), `copy_steps` is the ordinary edit "Copy steps to ..."; the logic is `utils.recipe_branch`.

The folder of a session (design of BLUEPRINT round 2, 1.3; the root is handed in by the caller, `<app folder>/blueprint`, D-1144):

    sessions/<session id>/
      session.yaml               the card: id, name, created, recipe id, where the recipe was imported from, the formats
      recipe/<id>.yaml           the recipe file
      recipe/<included files>    its fragments, at the same paths relative to the recipe as in the original
      recipe/<id>_guide.md      the guide of the recipe, when it has one (D-1634); a recipe without a guide is as good in BLUEPRINT (D-1656)
      recipe/<id>.data.yaml      the example-data file of the draft (D-1022), its paths start at the recipe's folder (D-1148)
      recipe/data/               the copies of the data files it lists
      journal/                   the edit journal of `utils.recipe_edit.Journal` (one line per change, the texts before and after)
      preview/                   the tables the preview stores (slice S13); emptied when the session opens

The one store is the text of the recipe files (D-1139): the recipe as a dictionary and the problems of reading it are derived
from the text after each change (`DraftSession.recipe`). Only the files whose bytes changed are parsed again: the session keeps a
`utils.recipe_loader.RecipeReadCache` (the main file is parsed every time; an included file only when it or a file it includes
changed). Edits, their check and the journal are `utils.recipe_edit` (BP-S10): this module adds no second journal.

PROVISIONAL (the builder's, MINE in the design; the owner has not seen them): the session id form, the card's keys, the folder
`recipe/data/` for the data copies, the folder `imported/` for an include that left the recipe's folder, every sentence.

# @deps
# provides: constant:IMPORT_LIMITS, class:ImportLimits, class:DraftStore, class:DraftSession, class:SessionRefused, class:OutsideIncludes, class:SessionEntry, class:ImportResult, class:EarlierRecipes, class:GuideRead, constant:SCAFFOLD_PREFIX, constant:SESSION_FORMAT
# consumes: libs/utils/src/utils/links.py (files_below), libs/utils/src/utils/zip_check.py, libs/utils/src/utils/zip_write.py (ZipWriter), libs/utils/src/utils/recipe_branch.py (offers_at, branch_edit, copy_steps, plot_path), libs/utils/src/utils/recipe_edit.py (change_for, include_places, Journal, SetValue, EditRefused), libs/utils/src/utils/recipe_loader.py (load_recipe, RecipeReadCache), libs/utils/src/utils/recipe_factory.py (recipe_text, Include), libs/utils/src/utils/example_data.py (read_example_data, example_data_text, example_data_file_of), libs/utils/src/utils/recipe_guide.py (find_guide, guide_name, read_guide), libs/utils/src/utils/recipe_check.py (RECIPE_ID_FORM, spec), libs/utils/src/utils/path_length.py (path_problem), libs/utils/src/utils/durable_io.py, libs/utils/src/utils/timestamps.py, libs/blueprint_arch/src/blueprint_arch/new_recipe.py
# consumed_by: libs/blueprint_arch/tests/test_draft_session.py, libs/blueprint_arch/tests/debug_cost_per_change.py, app/blueprint/preview_service.py, app/blueprint/helper_proposal.py, app/tests/test_blueprint_preview_service.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (sections 1.3, 1.4, 6.1, 6.3, 6.4; slice S12)
# @end_deps
"""
from __future__ import annotations

import hashlib
import json
import os
import posixpath
import re
import secrets
import shutil
import tempfile
import time
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

import yaml

from blueprint_arch.new_recipe import new_recipe_draft
from utils.data_folders import default_data_folders
from utils.durable_io import fsync_dir, fsync_file
from utils.example_data import example_data_file_of, example_data_text, read_example_data
from utils.links import files_below
from utils.path_length import path_problem
from utils.recipe_check import RECIPE_ID_FORM, spec
from utils import recipe_branch, zip_check
from utils.recipe_edit import Change, Edit, EditRefused, Journal, SetValue, change_for, include_places
from utils.recipe_factory import Include, recipe_text
from utils.recipe_guide import find_guide, guide_file_of, guide_name, old_name_of, read_guide
from utils.recipe_loader import RecipeReadCache, load_recipe
from utils.strict_yaml import dump_plain, load_strict
from utils.timestamps import now_iso
from utils.zip_write import ZipWriter

SESSION_FORMAT = 1
CARD = "session.yaml"
RECIPE_DIR = "recipe"
JOURNAL_DIR = "journal"
PREVIEW_DIR = "preview"
EARLIER_CHANGES_READ = 200        # PROVISIONAL: the list "these texts still say ..." compares this many of the newest changes
EARLIER_SECONDS = 5.0             # PROVISIONAL: after this time no further earlier state is read for the first time (it is at the next change)
DATA_DIR = "data"                 # inside recipe/: the example-data file names `data/<file>` (D-1148)
STATES_DIR = "read-states"                # in the session folder: earlier states of the recipe already read (a copy that only saves time)
OUTSIDE_DIR = "imported"          # inside recipe/: a file the original included from outside its folder
_SESSION_ID = re.compile(r"^s_\d{8}T\d{6}_[0-9a-f]{6}$")
_KEPT_TEXT = re.compile(r"journal/texts/[0-9a-f]{64}")


@dataclass(frozen=True)
class EarlierRecipes:
    """The earlier states of a draft: `original` before its first change (None when there is no change or it does not read), `states` before each of the `compared` newest of its `changes`."""
    original: Optional[dict]
    states: Tuple[dict, ...]
    compared: int
    changes: int


@dataclass(frozen=True)
class ImportLimits:
    """How large a session file may be before it is refused. The caller may hand in its own numbers."""
    max_zip_bytes: int
    max_unpacked_bytes: int
    max_members: int
    max_changes: int = 10_000           # changes in its edit history; PROVISIONAL, far above what editing by hand makes


# PROVISIONAL: the two sizes are the ones HOME's import starts with (D-0972, D-0973); the count is the builder's
IMPORT_LIMITS = ImportLimits(max_zip_bytes=500 * 1024 * 1024, max_unpacked_bytes=2048 * 1024 * 1024, max_members=50_000)

# PROVISIONAL words
_MEMBER_WORDS = {
    zip_check.EMPTY_NAME: "has an empty name",
    zip_check.ABSOLUTE: "is an absolute path",
    zip_check.PARENT_PART: "leaves the session folder",
    zip_check.BACKSLASH: "holds a backslash",
    zip_check.TOO_LONG: "has a name that is too long",
    zip_check.SAME_NAME: "appears twice",
    zip_check.NULL_CHARACTER: "holds a null character",
    zip_check.SPECIAL_FILE: "is a link or a special file",
    zip_check.ENCRYPTED: "is encrypted",
    zip_check.COMPRESSION: "is compressed in a way the app does not read (only stored and deflate)",
    zip_check.NOT_PLAIN: "has an empty or '.' part in its name",
    zip_check.FORBIDDEN_CHARACTER: "holds a character that a file name cannot hold on every system",
    zip_check.END_DOT_OR_SPACE: "has a part that ends with a dot or a space",
    zip_check.DEVICE_NAME: "has a name that Windows reserves for a device",
    zip_check.SAME_NAME_ELSEWHERE: "differs from another member only by capitals or the form of its letters",
    zip_check.FILE_AND_FOLDER: "is a file and also a folder of other members",
}


def _size_words(code: str, limits: ImportLimits) -> str:
    return {zip_check.ZIP_TOO_LARGE: f"the file is larger than {limits.max_zip_bytes} bytes",
            zip_check.TOO_MANY_MEMBERS: f"it holds more than {limits.max_members} files",
            zip_check.UNPACKED_TOO_LARGE: f"it would unpack to more than {limits.max_unpacked_bytes} bytes"}[code]


class SessionRefused(Exception):
    """The verb was not done; `reason` says why in plain words, and nothing was written."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class OutsideIncludes(SessionRefused):
    """The recipe includes files outside its own folder, which cannot be copied at the same relative place. `files` lists them
    (the include as written and where the recipe reads it). Import again with `copy_outside=True`, or cancel."""

    def __init__(self, files: Tuple[Tuple[str, str], ...]) -> None:
        self.files = files
        listed = "; ".join(f"{name} (read at {where})" for name, where in files)
        super().__init__(f"The recipe includes {len(files)} file(s) outside its own folder: {listed}. They cannot be copied at the same place. "
                         "Import again and choose to copy them into the draft (each include line then reads the copy), or cancel. Nothing was written.")


SCAFFOLD_PREFIX = "bp_scaffold_"      # the scratch folder a new recipe is written in before it is imported: it is gone after, so it is not a place to read from


@dataclass(frozen=True)
class GuideRead:
    """What "read the guide again" did. `outcome`: "read" (the draft's copy is now the file's text), "same" (the file reads as the copy), "gone" (no guide file is there)
    or "problem" (there is one that cannot be used; `problem` says why). In the last two the draft keeps its copy. `file`: the guide file that was looked for."""
    outcome: str
    file: Path
    problem: str = ""


@dataclass(frozen=True)
class SessionEntry:
    """One session as listed: its id, name, recipe id, when it was made and last changed; `problem` when it cannot be opened."""
    id: str
    name: str
    recipe_id: str
    created: str
    last_change: str
    problem: Optional[str] = None


@dataclass(frozen=True)
class ImportResult:
    """A session made by an import, and what the user must be told (each in plain words)."""
    session: "DraftSession"
    notes: Tuple[str, ...] = ()


# -- small helpers

def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_atomic(path: Path, data: bytes) -> None:
    """Write a file whole: a temporary file in the same folder, flushed, then renamed over the old one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    tmp.write_bytes(data)
    fsync_file(tmp)
    os.replace(tmp, path)
    fsync_dir(path.parent)


def _card_text(card: dict) -> bytes:
    head = "# The card of a BLUEPRINT draft session (written by the app). The recipe is in recipe/, the edit journal in journal/.\n"
    return (head + dump_plain(card, sort_keys=False, allow_unicode=True)).encode("utf-8")


def _words(path: Tuple[Any, ...]) -> str:
    return ".".join(str(p) for p in path) or "the top of the recipe"


def _free_name(folder: Path, name: str, data: bytes) -> str:
    """`name`, or `<sha8>_<name>` when another file of that name is in `folder` already (two different files with one name)."""
    if not (folder / name).exists() or (folder / name).read_bytes() == data:
        return name
    return f"{_sha(data)[:8]}_{name}"


def _check_paths(folder: Path, rels: List[str], windows: Optional[bool]) -> None:
    """Every file of a session must fit the path budget of the system (D-1115, D-1117): told before anything is written."""
    for rel in rels:
        problem = path_problem(folder / rel, f"the session file {rel}", windows=windows)
        if problem:
            raise SessionRefused(problem + " Nothing was written.")


def _files_of(folder: Path) -> List[str]:
    """Every regular file below `folder`, as a path relative to it with '/' (sorted; temporary files of a write left out)."""
    out = []
    for path in files_below(folder):
        if not path.is_symlink() and ".tmp-" not in path.name:
            out.append(path.relative_to(folder).as_posix())
    return out


# -- one session

class DraftSession:
    """One open draft session. `apply` writes a change at once (D-1144) and records it in the journal; `undo` and `redo` put the
    texts back byte for byte, also after the session was closed and opened again; a file changed outside BLUEPRINT is never
    overwritten by undo or redo (`utils.recipe_edit.Journal`)."""

    def __init__(self, folder: Union[str, Path], *, clock: Callable[[], str] = now_iso, data_folders: Tuple[Path, ...] = ()) -> None:
        # D-1596: the folders (besides the project folder) a data file named by the draft's example data may lie in, handed in by the app from the deployment; the draft's own folder is
        # always one of them (its own copies, `data/`)
        self.data_folders: Tuple[Path, ...] = (Path(folder).absolute(), *map(Path, data_folders or default_data_folders()))
        self.folder = Path(os.path.normpath(Path(folder).absolute()))
        self.card = _read_card(self.folder)
        self.recipe_folder = self.folder / RECIPE_DIR
        self.recipe_file = self.recipe_folder / f"{self.recipe_id}.yaml"
        if not self.recipe_file.is_file():
            raise SessionRefused(f"The recipe file {RECIPE_DIR}/{self.recipe_file.name} of the session '{self.name}' is missing; the session cannot be opened.")
        self.journal = Journal(self.recipe_folder, self.folder / JOURNAL_DIR, clock=clock)
        try:
            self.journal.check()
        except EditRefused as error:
            raise SessionRefused(f"The session '{self.name}' cannot be opened. {error.reason}")
        self._cache = RecipeReadCache()
        self._read: Optional[Tuple[Optional[dict], list]] = None
        self._states: Dict[str, Optional[dict]] = {}          # the earlier states of the recipe already read, see `earlier_recipes`
        self._states_cache = RecipeReadCache()

    @property
    def id(self) -> str:
        return str(self.card["id"])

    @property
    def name(self) -> str:
        return str(self.card["name"])

    @property
    def recipe_id(self) -> str:
        return str(self.card["recipe_id"])

    @property
    def example_data_file(self) -> Path:
        return example_data_file_of(self.recipe_file)

    @property
    def read_cache(self) -> RecipeReadCache:
        """The cache of the included files read (its counters say how many were parsed and how many reused)."""
        return self._cache

    def recipe_origin(self) -> Optional[Path]:
        """The recipe file on this computer that this draft was imported from, as the app recorded it in the card. None when there is none: a new recipe, or a draft from a
        session file (the path of the computer it came from is never taken in, `import_session`)."""
        came = self.card.get("imported_from")
        written = came.get("path") if isinstance(came, dict) else None
        if not isinstance(written, str) or not os.path.isabs(written):
            return None
        origin = Path(written)
        if origin.name != f"{self.recipe_id}.yaml":
            return None
        if origin.is_relative_to(tempfile.gettempdir()) and any(part.startswith(SCAFFOLD_PREFIX) for part in origin.parts):
            return None                 # a new recipe made before the card left the scratch path out
        return origin

    def guide_origin(self) -> Optional[Path]:
        """The guide file beside the recipe file this draft was imported from (there or not), None when the draft has no such place."""
        origin = self.recipe_origin()
        if origin is None:
            return None
        found = find_guide(origin)
        return guide_file_of(origin) if found is None or found.name == old_name_of(origin.stem) else found      # where to WRITE a guide: never the old name

    def reread_guide(self) -> GuideRead:
        """Replace the draft's copy of the guide by the guide as it is now where the recipe came from: found, read and limited as at the import. Only the draft's copy is
        written; nothing is written where it is read."""
        file = self.guide_origin()
        if file is None:
            raise SessionRefused("This draft records no place on the computer that runs the app to read the guide from. Nothing was changed.")
        guide = read_guide(find_guide(self.recipe_origin()))
        if guide is None:
            return GuideRead("gone", file)
        if guide.problem:
            return GuideRead("problem", file, guide.problem)
        copy = self.recipe_folder / guide_name(self.recipe_id)
        if copy.is_file() and copy.read_bytes() == guide.data:
            return GuideRead("same", file)
        _write_atomic(copy, guide.data)
        return GuideRead("read", file)

    def recipe(self) -> Tuple[Optional[dict], list]:
        """The recipe as it reads now (a dictionary, or None when the main file does not read) and the problems of reading it.
        Derived from the text; an include may not leave the recipe's folder (T11 names it)."""
        if self._read is None:
            self._read = load_recipe(self.recipe_file, include_root=self.recipe_folder, cache=self._cache)
        return self._read

    def reread(self) -> None:
        """Read the recipe from its files again at the next `recipe()`: another window that holds this session may have written them."""
        self._read = None

    def change(self, edit: Edit, *, change_shared: bool = False) -> Change:
        """The change one edit makes, computed and checked, NOT written (to be shown before it is applied)."""
        try:
            return change_for(self.recipe_file, edit, change_shared=change_shared)
        except EditRefused:
            raise
        except OSError as error:
            raise EditRefused(f"a file of the session cannot be read ({error.strerror})")

    def apply(self, edit: Edit, *, origin: str = "form", change_shared: bool = False) -> dict:
        """Compute, check and write one edit (one change, one undo); returns its journal line. Refused (`EditRefused`, nothing
        written) when it cannot be placed so that the recipe reads as intended, or when it changes a shared fragment and
        `change_shared` is False (`SharedFragment` names the places)."""
        return self.commit(self.change(edit, change_shared=change_shared), origin=origin)

    def commit(self, change: Change, *, origin: str = "form") -> dict:
        """Write a change computed by `change` (refused when a file changed since); returns its journal line."""
        try:
            return self.journal.commit(change, origin=origin)
        finally:
            self._read = None

    def undo(self) -> dict:
        try:
            return self.journal.undo()
        finally:
            self._read = None

    def redo(self) -> dict:
        try:
            return self.journal.redo()
        finally:
            self._read = None

    # -- branch actions (slice S12a, D-1145, D-1149): `utils.recipe_branch`, one change each, one undo
    def branch_offers(self, place: str) -> Dict[str, Optional[str]]:
        """What the end of a tier at `place` (a graph node id: `T1:<table>`, `T2:<table>`, `P:<plot>`) offers: for each branch action None, or the
        plain reason it is not offered. EditRefused when the recipe does not read or cannot be drawn as a graph, or `place` is not one of it."""
        return recipe_branch.offers_at(self.recipe()[0], place)

    def branch_edit(self, action: str, place: str, **params: Any) -> Edit:
        """The edit of one branch action (`recipe_branch.BRANCH_ACTIONS`) at `place`, computed on the recipe as it reads now; to be shown with
        `change` and written with `commit`, or written at once with `branch`. A plot copied keeps the comments of the file it is written in."""
        raw = self.recipe()[0]
        if action == recipe_branch.COPY_PLOT and "source_text" not in params:
            params["source_text"] = self._plot_file_text(raw, place)
        return recipe_branch.branch_edit(raw, action, place, **params)

    def branch(self, action: str, place: str, *, origin: str = "form", change_shared: bool = False, **params: Any) -> dict:
        """Write one branch action at `place` (one change, one undo); returns its journal line. The new element and its fragment file are written
        together or not at all."""
        return self.apply(self.branch_edit(action, place, **params), origin=origin, change_shared=change_shared)

    def copy_steps_edit(self, source: str, target: str, *, steps: Optional[Sequence[int]] = None, at: Optional[int] = None) -> Edit:
        """The ordinary edit "Copy steps to ...": steps of the tier at `source` copied into the tier at `target` (not a branch)."""
        return recipe_branch.copy_steps(self.recipe()[0], source, target, steps=steps, at=at)

    def copy_steps(self, source: str, target: str, *, steps: Optional[Sequence[int]] = None, at: Optional[int] = None, origin: str = "form",
                   change_shared: bool = False) -> dict:
        """Copy steps from one tier to another (one change, one undo; the change carries the note that the copies are repeated work)."""
        return self.apply(self.copy_steps_edit(source, target, steps=steps, at=at), origin=origin, change_shared=change_shared)

    def _plot_file_text(self, raw: Any, place: str) -> Optional[str]:
        """The text of the file that holds the plot at `place` as a whole (an `!include` of the plot entry), or None."""
        try:
            kind, _, pid = place.partition(":")
            path = tuple(recipe_branch.plot_path(raw, pid)) if kind == "P" else None
            if path is None:
                return None
            for file, paths in include_places(self.recipe_file).items():
                if path in [tuple(p) for p in paths]:
                    return file.read_text(encoding="utf-8")
        except (EditRefused, OSError, UnicodeDecodeError):
            return None
        return None

    def can_undo(self) -> bool:
        return self.journal.can_undo()

    def can_redo(self) -> bool:
        return self.journal.can_redo()

    def _kept_state(self, key: str) -> Optional[dict]:
        """An earlier state read before (None when there is none that can be used: it is then read again)."""
        try:
            held = json.loads((self.folder / STATES_DIR / f"{key}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return held if isinstance(held, dict) else None

    def _keep_state(self, key: str, state: Optional[dict]) -> None:
        """Keep an earlier state on disk, only when it comes back exactly as it was read (a date or a number as a key would not): else it is read again in a later run of the app."""
        try:
            text = json.dumps(state, allow_nan=False)
            if state is None or json.loads(text) != state:
                return
            target = self.folder / STATES_DIR / f"{key}.json"
            target.parent.mkdir(exist_ok=True)
            made = target.with_name(f".{target.name}.tmp-{os.getpid()}")
            made.write_text(text, encoding="utf-8")
            os.replace(made, target)
        except (OSError, TypeError, ValueError, RecursionError):
            return                  # the copy only saves time

    def earlier(self) -> "EarlierRecipes":
        """The recipe as it read before each of the newest changes in force, oldest first, rebuilt from the texts the journal kept. The list "these texts still say ..." compares them with the
        recipe as it is now.

        At most `EARLIER_CHANGES_READ` changes are compared, and no state is read for the first time after `EARLIER_SECONDS` (one is always read, so that the next call goes further):
        `compared` says how many newest changes it was. A state is known by the content of the recipe's files, so equal texts are one state, read once and kept in memory and in the
        session's folder `read-states` (never exported). The files are rebuilt in a folder of its own inside the session, removed at once; a state that does not read without a problem is left
        out. A damaged journal raises `EditRefused`."""
        changes = self.journal.changes()
        total = len(changes)
        if not total:
            return EarlierRecipes(None, (), 0, 0)
        first = max(0, total - EARLIER_CHANGES_READ)
        now = {rel: _sha(path.read_bytes()) for rel, path in self._text_files()}
        keys: Dict[int, str] = {}                       # change number (from 0) -> the state before it
        for number in range(total - 1, -1, -1):
            for rel, (before, _) in changes[number]["files"].items():
                if rel.endswith(".md"):
                    continue
                if before is None:
                    now.pop(rel, None)
                else:
                    now[rel] = before
            if number >= first or number == 0:
                keys[number] = _sha(json.dumps(sorted(now.items())).encode("utf-8"))
        for key in set(keys.values()) - set(self._states):
            held = self._kept_state(key)
            if held is not None:
                self._states[key] = held
        made = self.folder / "earlier-states"          # always the same path, so that the read cache knows the unchanged files again
        deadline = time.monotonic() + EARLIER_SECONDS
        applied = total                                # the folder `made` holds the recipe as it was before the change of this number
        read = 0

        def load(number: int) -> None:
            nonlocal applied, read
            if applied == total:
                shutil.rmtree(made, ignore_errors=True)
                shutil.copytree(self.recipe_folder, made, ignore=lambda folder, names: [DATA_DIR] if Path(folder) == self.recipe_folder else [])
            while applied > number:
                applied -= 1
                for rel, (before, _) in changes[applied]["files"].items():
                    target = made / rel
                    if before is None:
                        target.unlink(missing_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(self.journal.kept_text(before))
            recipe, problems = load_recipe(made / self.recipe_file.relative_to(self.recipe_folder), include_root=made, cache=self._states_cache)
            self._states[keys[number]] = recipe if isinstance(recipe, dict) and not problems else None
            self._keep_state(keys[number], self._states[keys[number]])
            read += 1

        oldest = total                                 # the oldest change that is compared
        try:
            for number in range(total - 1, first - 1, -1):
                if keys[number] not in self._states:
                    if read and time.monotonic() >= deadline:
                        break
                    load(number)
                oldest = number
            if keys[0] not in self._states:
                load(0)
        finally:
            shutil.rmtree(made, ignore_errors=True)
        self._drop_kept_states(set(keys.values()))
        states = tuple(self._states[keys[n]] for n in range(oldest, total) if self._states[keys[n]] is not None)
        return EarlierRecipes(self._states[keys[0]], states, total - oldest, total)

    def _text_files(self) -> List[Tuple[str, Path]]:
        """(name, path) of the files a recipe can be read from: every file of its folder but its data and its guide."""
        found = []
        for path in self.recipe_folder.rglob("*"):
            rel = path.relative_to(self.recipe_folder)
            if rel.parts[0] != DATA_DIR and path.suffix != ".md" and path.is_file():
                found.append((rel.as_posix(), path))
        return found

    def _drop_kept_states(self, wanted: set) -> None:
        """A kept state that no compared change leads to is removed, so that the folder does not grow with the history."""
        for path in (self.folder / STATES_DIR).glob("*.json"):
            if path.stem not in wanted:
                path.unlink(missing_ok=True)

    def changes(self) -> List[dict]:
        return self.journal.changes()


def _read_card(folder: Path) -> dict:
    try:
        card = load_strict((folder / CARD).read_text(encoding="utf-8"))
    except OSError:
        raise SessionRefused(f"The folder {folder.name} is not a BLUEPRINT session: it has no {CARD}.")
    except (ValueError, RecursionError, yaml.YAMLError) as error:
        raise SessionRefused(f"The card of the session {folder.name} cannot be read ({type(error).__name__}).")
    if not isinstance(card, dict):
        raise SessionRefused(f"The card of the session {folder.name} cannot be read (it is not a mapping).")
    if card.get("session_format") != SESSION_FORMAT:
        raise SessionRefused(f"The session {folder.name} was made by another version of BLUEPRINT (session format {card.get('session_format')!r}; "
                             f"this version reads format {SESSION_FORMAT}). It is not opened and not converted.")
    if card.get("id") != folder.name:
        raise SessionRefused(f"The card of the session {folder.name} names another session ({card.get('id')!r}).")
    if not isinstance(card.get("recipe_id"), str) or not RECIPE_ID_FORM.match(card["recipe_id"]):
        raise SessionRefused(f"The card of the session {folder.name} has no valid recipe id.")
    card.setdefault("name", card["recipe_id"])
    return card


# -- the store of the sessions

class DraftStore:
    """The sessions of BLUEPRINT, in `<root>/sessions/` (D-1144). `root` is BLUEPRINT's own folder, handed in by the caller.

    `windows`: judge the path lengths as on Windows (None: the system the app runs on; the tests pass True)."""

    def __init__(self, root: Union[str, Path], *, clock: Callable[[], str] = now_iso, windows: Optional[bool] = None, data_folders: Tuple[Path, ...] = ()) -> None:
        self.root = Path(os.path.normpath(Path(root).absolute()))
        self.sessions = self.root / "sessions"
        self.clock = clock
        self.windows = windows
        self.data_folders: Tuple[Path, ...] = tuple(Path(f) for f in data_folders)      # D-1596: what the deployment allows for data files (the app builds it); see DraftSession

    # ids and folders
    def _new_id(self) -> str:
        while True:
            sid = f"s_{datetime.now().strftime('%Y%m%dT%H%M%S')}_{secrets.token_hex(3)}"
            if not (self.sessions / sid).exists():
                return sid

    def _folder(self, session_id: str) -> Path:
        if not isinstance(session_id, str) or not _SESSION_ID.match(session_id):
            raise SessionRefused(f"{session_id!r} is not the id of a BLUEPRINT session.")
        folder = self.sessions / session_id
        if not folder.is_dir():
            raise SessionRefused(f"There is no BLUEPRINT session {session_id}.")
        return folder

    def _build(self, session_id: str) -> Path:
        """A temporary folder in which a new session is made; it becomes the session only when complete (a rename). Its name has
        the length of the session id, so that a path that fits in the session fits in it too (D-1115), and is never listed."""
        tmp = self.sessions / f"~{session_id[1:]}"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        return tmp

    def _finish(self, tmp: Path, card: dict) -> DraftSession:
        sid = card["id"]
        _check_paths(self.sessions / sid, _files_of(tmp) + [CARD], self.windows)
        (tmp / PREVIEW_DIR).mkdir(exist_ok=True)
        _write_atomic(tmp / CARD, _card_text(card))
        os.replace(tmp, self.sessions / sid)
        fsync_dir(self.sessions)
        return DraftSession(self.sessions / sid, clock=self.clock, data_folders=self.data_folders)

    def _card(self, sid: str, name: str, recipe_id: str) -> dict:
        return {"session_format": SESSION_FORMAT, "id": sid, "name": name, "created": self.clock(), "recipe_id": recipe_id,
                "spec_format_version": spec()["format_version"]}

    # the verbs
    def list(self) -> List[SessionEntry]:
        """The sessions, the last changed first; a folder that cannot be opened is listed with its problem."""
        entries = []
        if not self.sessions.is_dir():
            return entries
        for folder in self.sessions.iterdir():
            if not folder.is_dir() or not _SESSION_ID.match(folder.name):
                continue
            try:
                card = _read_card(folder)
            except SessionRefused as error:
                entries.append(SessionEntry(folder.name, folder.name, "", "", "", error.reason))
                continue
            created, problem = str(card.get("created", "")), None
            last = created
            try:
                events = Journal(folder / RECIPE_DIR, folder / JOURNAL_DIR).check()
                last = events[-1]["time"] if events else created
            except EditRefused as error:
                problem = error.reason
            entries.append(SessionEntry(folder.name, str(card["name"]), str(card["recipe_id"]), created, last, problem))
        return sorted(entries, key=lambda e: (e.last_change, e.id), reverse=True)

    def open(self, session_id: str) -> DraftSession:
        """Restore a session where it was left (its files and its journal as they are on disk); the preview's tables are removed."""
        folder = self._folder(session_id)
        session = DraftSession(folder, clock=self.clock, data_folders=self.data_folders)
        preview = folder / PREVIEW_DIR
        shutil.rmtree(preview, ignore_errors=True)
        preview.mkdir()
        return session

    def new(self, recipe_id: str, label: str, *, name: Optional[str] = None, description: str = "", author: str = "") -> DraftSession:
        """A new session with a new recipe that has no table, no join and no plot yet (`new_recipe_draft`)."""
        if not isinstance(recipe_id, str) or not RECIPE_ID_FORM.match(recipe_id):
            raise SessionRefused(f"{recipe_id!r} is not the form of a recipe id (letters, digits, underscore, hyphen; it is also the file name). Nothing was written.")
        try:
            recipe = new_recipe_draft(recipe_id, label, description=description, author=author, created=self.clock()[:10])
        except ValueError as error:
            raise SessionRefused(f"{error}. Nothing was written.")
        sid = self._new_id()
        tmp = self._build(sid)
        try:
            _write_atomic(tmp / RECIPE_DIR / f"{recipe_id}.yaml", recipe_text(recipe).encode("utf-8"))
            return self._finish(tmp, self._card(sid, (name or label).strip() or recipe_id, recipe_id))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def rename(self, session_id: str, name: str) -> None:
        """Give a session another name (the name the user knows it by; the recipe id does not change)."""
        if not isinstance(name, str) or not name.strip():
            raise SessionRefused("A session needs a name. Nothing was changed.")
        folder = self._folder(session_id)
        card = _read_card(folder)
        card["name"] = name.strip()
        _write_atomic(folder / CARD, _card_text(card))

    def delete(self, session_id: str) -> None:
        """Delete a session and everything in its folder (its recipe copy, its data copies, its journal). The file a recipe was
        imported from is not touched. The question to the user (with the session's name) is the screen's."""
        shutil.rmtree(self._folder(session_id))

    def import_recipe(self, source: Union[str, Path], *, name: Optional[str] = None, copy_outside: bool = False, data_folders: Sequence[Path] = (),
                      record_origin: bool = True) -> ImportResult:
        """A new session with a copy of the recipe file `source` and of every file it includes, at the same relative paths, and
        of its guide, its example-data file and the data files it lists (design 6.3). Nothing is ever written next to `source`.
        `record_origin=False`: `source` is a scratch file of the app (a new recipe), so the card records nothing about it.

        An include that leaves the recipe's folder is refused (`OutsideIncludes`, nothing written) unless `copy_outside`: the file
        is then copied into `imported/` of the draft and the include line reads the copy (each such line is told in the notes;
        it is the draft's first state, not a change of the journal, so that the old include, possibly an absolute path of this
        computer, is kept nowhere in the session)."""
        source = Path(os.path.normpath(Path(source).absolute()))
        if not source.is_file() or source.suffix != ".yaml" or source.name.endswith(".data.yaml"):
            raise SessionRefused(f"{source.name} is not a recipe file (a .yaml file that is not an example-data file). Nothing was written.")
        recipe_id = source.stem
        if not RECIPE_ID_FORM.match(recipe_id):
            raise SessionRefused(f"The file name {source.name} is not the form of a recipe id (letters, digits, underscore, hyphen). Nothing was written.")
        folder = source.parent
        try:
            places = include_places(source)
        except EditRefused as error:
            raise SessionRefused(f"The recipe {source.name} cannot be read: {error.reason}. Nothing was written.")
        inside: Dict[str, Path] = {}
        outside: Dict[Path, List[Tuple[Any, ...]]] = {}
        notes: List[str] = []
        for target, where in places.items():
            try:
                rel = os.path.relpath(target, folder)
            except ValueError:          # another drive (Windows)
                rel = None
            if rel is None or rel == ".." or rel.startswith(".." + os.sep) or os.path.isabs(rel):
                outside[target] = where
            elif target.is_file():
                inside[Path(rel).as_posix()] = target
            else:
                notes.append(f"The included file {Path(rel).as_posix()} is not there (read at {_words(where[0])}); the check will name it.")
        missing_outside = [t for t in outside if not t.is_file()]
        if missing_outside:
            # an include line that stays would keep the absolute path of this computer in the draft and in an exported session zip
            gone = ", ".join(f"{self._include_words(source, t)} (read at {_words(outside[t][0])})" for t in missing_outside)
            raise SessionRefused(f"The recipe includes {len(missing_outside)} file(s) outside its own folder that are not found: {gone}. "
                                 "Put the file there or correct the include line, then import again. Nothing was written.")
        if outside and not copy_outside:
            raise OutsideIncludes(tuple((self._include_words(source, t), _words(w[0])) for t, w in outside.items()))
        sid = self._new_id()
        tmp = self._build(sid)
        try:
            recipe_folder = tmp / RECIPE_DIR
            main = recipe_folder / source.name
            _write_atomic(main, source.read_bytes())
            for rel, target in inside.items():
                _write_atomic(recipe_folder / rel, target.read_bytes())
            notes += self._copy_outside(main, outside)
            notes += self._copy_guide(source, recipe_id, recipe_folder)
            notes += self._copy_example_data(source, recipe_id, recipe_folder, data_folders)
            card = self._card(sid, (name or recipe_id).strip() or recipe_id, recipe_id)
            if record_origin:
                card["imported_from"] = {"name": source.name, "path": str(source), "sha256": _sha(source.read_bytes())}
            return ImportResult(self._finish(tmp, card), tuple(notes))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    @staticmethod
    def _include_words(source: Path, target: Path) -> str:
        try:
            return os.path.relpath(target, source.parent).replace(os.sep, "/")
        except ValueError:
            return str(target)

    def _copy_outside(self, main: Path, outside: Dict[Path, List[Tuple[Any, ...]]]) -> List[str]:
        """Copy each file the original includes from outside its folder into `imported/`, and make every include line that read it
        read the copy (computed and checked by `utils.recipe_edit.change_for`, the one text edit)."""
        notes = []
        recipe_folder = main.parent
        copies: Dict[Path, str] = {}
        for target in outside:
            data = target.read_bytes()
            name = _free_name(recipe_folder / OUTSIDE_DIR, target.name, data)
            _write_atomic(recipe_folder / OUTSIDE_DIR / name, data)
            copies[target] = f"{OUTSIDE_DIR}/{name}"
        # the outer includes first: a place inside an outside fragment is reached through its copy
        todo = sorted(((len(p), p, target) for target, ps in outside.items() if target in copies for p in ps), key=lambda x: (x[0], repr(x[1])))
        for _, place, target in todo:
            try:
                change = change_for(main, SetValue(tuple(place), Include(copies[target])), change_shared=True)
            except EditRefused as error:
                raise SessionRefused(f"The include at {_words(place)} could not be made to read the copy {copies[target]}: {error.reason}. Nothing was written.")
            for fc in change.files:
                if fc.after is not None and fc.after != fc.before:
                    _write_atomic(fc.file, fc.after)
            notes.append(f"The include at {_words(place)} read {target.name} outside the recipe's folder; it now reads the copy {copies[target]}.")
        return notes

    @staticmethod
    def _copy_guide(source: Path, recipe_id: str, recipe_folder: Path) -> List[str]:
        """Copy the guide of the original (`utils.recipe_guide`; the guidance page of a Gallery example counts, D-1662) into the draft as `<id>_guide.md`. A recipe without a guide says nothing here
        (D-1656: HOME says it); a guide that cannot be used as a text is told and not copied."""
        guide = read_guide(find_guide(source))
        if guide is None:
            return []
        if guide.problem:
            return [f"The guide of the recipe was not copied: {guide.problem}"]
        _write_atomic(recipe_folder / guide_name(recipe_id), guide.data)
        return [guide.note] if guide.note else []

    def _copy_example_data(self, source: Path, recipe_id: str, recipe_folder: Path, extra: Sequence[Path] = ()) -> List[str]:
        """Copy the example-data file of the original and the data files it lists into the draft (`data/`, paths from the recipe's
        folder, D-1148). A listed file that cannot be used is told; nothing is copied for it."""
        listing = example_data_file_of(source)
        if not listing.is_file():
            return []
        found = read_example_data(listing, recipe_id, allowed=(source.parent, *(self.data_folders or default_data_folders()), *extra))      # the original's list: the project, its own folder, what the deployment allows
        notes = [f"Example data: {p}" for p in found.problems]
        entries: Dict[str, str] = {}
        comments: Dict[str, str] = {}
        for table, entry in found.entries.items():
            if not entry.usable:
                notes.append(f"Example data of the table {table}: {entry.problem}; it was not copied.")
                continue
            data = entry.path.read_bytes()
            name = _free_name(recipe_folder / DATA_DIR, entry.path.name, data)
            _write_atomic(recipe_folder / DATA_DIR / name, data)
            entries[table] = f"{DATA_DIR}/{name}"
            if entry.comment:
                comments[table] = entry.comment
        if entries:
            text = example_data_text(recipe_id, entries, comments, relative_to="the recipe's folder")
            _write_atomic(example_data_file_of(recipe_folder / f"{recipe_id}.yaml"), text.encode("utf-8"))
        return notes

    # export and import of a session (design 6.4)
    def export_session(self, session_id: str, target: Union[str, Path], *, include_data: bool = False) -> Path:
        """Write the session as one zip file `target`: the card, the recipe files, the example-data file and the journal; the data
        copies only with `include_data`. The zip holds no absolute path of this computer (the card keeps only the NAME of the file
        a recipe was imported from) and no key. A target that exists is refused (nothing written)."""
        folder = self._folder(session_id)
        card = _read_card(folder)
        target = Path(target)
        if target.exists():
            raise SessionRefused(f"A file named {target.name} is already there. Nothing was written. Choose another name or folder.")
        members = []
        for rel in _files_of(folder):
            top = rel.split("/", 1)[0]
            if top not in (RECIPE_DIR, JOURNAL_DIR):
                continue
            if not include_data and rel.startswith(f"{RECIPE_DIR}/{DATA_DIR}/"):
                continue
            members.append(rel)
        shipped = dict(card)
        if isinstance(shipped.get("imported_from"), dict):
            shipped["imported_from"] = {k: v for k, v in shipped["imported_from"].items() if k != "path"}
        shipped["exported"] = self.clock()
        shipped["data_included"] = bool(include_data)
        shipped["files"] = {rel: _sha((folder / rel).read_bytes()) for rel in members}
        tmp = target.with_name(f".{target.name}.tmp-{os.getpid()}")
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with ZipWriter(tmp, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr(CARD, _card_text(shipped))
                for rel in members:
                    archive.write(folder / rel, rel)
            fsync_file(tmp)
            os.replace(tmp, target)
        finally:
            if tmp.exists():
                tmp.unlink()
        return target

    def import_session(self, archive: Union[str, Path], *, limits: ImportLimits = IMPORT_LIMITS) -> ImportResult:
        """Unpack a session file (zip) into a NEW session (a new id; never merged into a session that exists). The SHA-256 of
        every file the card lists is compared, and each difference is told (the files are imported as they are).

        The file is from somebody else: nothing becomes a session before its size, its members, its card, its edit history and
        its include lines have passed; the first that does not refuses the whole file."""
        archive = Path(archive)
        unreadable = f"{archive.name} cannot be read as a session file"

        def refused(why: str) -> SessionRefused:
            why = "".join(c if c.isprintable() else "?" for c in why)
            return SessionRefused(f"{archive.name} is refused: {why.rstrip('.')}. Nothing was written.")

        try:
            size = archive.stat().st_size
            problem = zip_check.size_problem(size, None, max_zip_bytes=limits.max_zip_bytes, max_unpacked_bytes=limits.max_unpacked_bytes)
            if problem:                     # before the zip is opened: opening reads its whole list of members
                raise refused(_size_words(problem, limits))
            handle = zipfile.ZipFile(archive)
        except (OSError, zipfile.BadZipFile, NotImplementedError, ValueError) as error:
            raise SessionRefused(f"{unreadable} ({type(error).__name__}). Nothing was written.")
        with handle:
            every = handle.infolist()
            problem = zip_check.size_problem(size, every, max_zip_bytes=limits.max_zip_bytes, max_unpacked_bytes=limits.max_unpacked_bytes,
                                             max_members=limits.max_members)
            if problem:
                raise refused(_size_words(problem, limits))
            found = zip_check.names_problem(every, portable=True)
            if found:
                raise refused(f"the member {found[0].filename[:200]} {_MEMBER_WORDS[found[1]]}")
            infos = [i for i in every if not i.is_dir()]
            for info in infos:
                if not _of_a_session(info.filename):
                    raise refused(f"the member {info.filename[:200]} is not part of a session")
            by_name = {i.filename: i for i in infos}
            names = set(by_name)
            if CARD not in names:
                raise SessionRefused(f"{archive.name} is not a BLUEPRINT session file (it has no {CARD}). Nothing was written.")
            room = limits.max_unpacked_bytes

            def unpack(info: zipfile.ZipInfo) -> bytes:
                nonlocal room
                try:
                    data = zip_check.read_member(handle, info, room)
                except zip_check.ZipUnreadable as error:
                    raise refused(_size_words(error.code, limits) if error.code else f"the member {info.filename} is damaged")
                room -= len(data)
                return data

            try:
                card = load_strict(unpack(by_name[CARD]).decode("utf-8"))
            except (ValueError, RecursionError, yaml.YAMLError) as error:
                raise SessionRefused(f"The card in {archive.name} cannot be read ({type(error).__name__}). Nothing was written.")
            if not isinstance(card, dict):
                raise SessionRefused(f"The card in {archive.name} cannot be read. Nothing was written.")
            if card.get("session_format") != SESSION_FORMAT:
                raise SessionRefused(f"{archive.name} was made by another version of BLUEPRINT (session format {card.get('session_format')!r}; "
                                     f"this version reads format {SESSION_FORMAT}). Nothing was written.")
            recipe_id = card.get("recipe_id")
            if not isinstance(recipe_id, str) or not RECIPE_ID_FORM.match(recipe_id):
                raise SessionRefused(f"The card in {archive.name} has no valid recipe id. Nothing was written.")
            if f"{RECIPE_DIR}/{recipe_id}.yaml" not in names:
                raise SessionRefused(f"{archive.name} holds no recipe file {RECIPE_DIR}/{recipe_id}.yaml. Nothing was written.")
            listed = card.get("files") if isinstance(card.get("files"), dict) else {}
            notes = []
            sid = self._new_id()
            tmp = self._build(sid)
            try:
                for info in infos:
                    if info.filename == CARD:
                        continue
                    data = unpack(info)
                    try:
                        _write_atomic(tmp / info.filename, data)
                    except OSError as error:
                        raise refused(f"the member {info.filename} cannot be written ({error.strerror})")
                    if info.filename not in listed:
                        notes.append(f"The file {info.filename} is in the session file but not in its list of files.")
                    elif listed[info.filename] != _sha(data):
                        notes.append(f"The file {info.filename} differs from what the session recorded.")
                for rel in listed:
                    if rel not in names:
                        notes.append(f"The file {rel} is listed by the session but is not in the session file.")
                recipe_folder = tmp / RECIPE_DIR
                try:
                    events = Journal(recipe_folder, tmp / JOURNAL_DIR).check(texts=True)
                except EditRefused as error:
                    raise refused(f"its edit history cannot be used. {error.reason.replace(' Nothing was changed.', '')}")
                made_changes = sum(1 for e in events if e["event"] == "change")
                if made_changes > limits.max_changes:
                    raise refused(f"its edit history holds {made_changes} changes; at most {limits.max_changes} are accepted")
                try:
                    outside = _outside_include(tmp)
                except _Unchecked as unread:
                    raise refused(f"the file {unread} cannot be read, so its include lines cannot be checked")
                if outside:
                    raise refused(f"an include line in {outside[0]} reads {outside[1][:200]}, outside the recipe's folder")
                found_data = read_example_data(example_data_file_of(recipe_folder / f"{recipe_id}.yaml"), recipe_id, base=recipe_folder, allowed=(recipe_folder,))      # the session file's own copies
                missing = [t for t, e in found_data.entries.items() if not e.usable]
                if missing:
                    notes.append(f"The example data of {', '.join(missing)} is not in the session file (it was exported without the data); give the data files again.")
                old = {"id": card.get("id"), "name": card.get("name")}
                new_card = self._card(sid, str(card.get("name") or recipe_id), recipe_id)
                if isinstance(card.get("imported_from"), dict):
                    new_card["imported_from"] = {k: v for k, v in card["imported_from"].items() if k in ("name", "sha256")}
                new_card["imported_session"] = old
                return ImportResult(self._finish(tmp, new_card), tuple(notes))
            finally:
                shutil.rmtree(tmp, ignore_errors=True)


def _of_a_session(name: str) -> bool:
    """True for a file a session file may hold: the card, a file in `recipe/`, the edit journal and its kept texts."""
    return name in (CARD, f"{JOURNAL_DIR}/journal.jsonl") or name.startswith(f"{RECIPE_DIR}/") or bool(_KEPT_TEXT.fullmatch(name))


class _Unchecked(Exception):
    """A file of the session that the include check cannot read: it is refused, never passed."""


def _outside_include(session_folder: Path) -> Optional[Tuple[str, str]]:
    """(the file, the include as written) of the first `!include` that leaves the recipe's folder, else None. Looked for in every
    recipe file, in every file an include reads, and in the texts the history keeps (Undo would put one back). Only the text of
    files inside the session is read; no include is followed outside. The parser is the one the readers of the app use (the
    Python one: the C parser stops at a `%YAML 1.3` line that the readers accept). Raises `_Unchecked` for a file it cannot read."""
    recipe_folder = session_folder / RECIPE_DIR
    todo = [p for p in recipe_folder.rglob("*") if p.suffix in (".yaml", ".yml") and p.is_file()]
    todo += [p for p in (session_folder / JOURNAL_DIR / "texts").glob("*") if p.is_file()]
    seen = set(todo)
    while todo:
        file = todo.pop()
        includes = []
        try:
            for event in yaml.parse(file.read_bytes().decode("utf-8"), Loader=yaml.SafeLoader):
                if isinstance(event, yaml.ScalarEvent) and event.tag == "!include":
                    includes.append(event.value)
        except (OSError, yaml.YAMLError, ValueError, RecursionError):
            raise _Unchecked(file.relative_to(session_folder).as_posix())
        for written in includes:
            flat = written.replace("\\", "/")
            if "\x00" in flat or flat.startswith("/") or re.match(r"[A-Za-z]:", flat) or posixpath.normpath(flat).split("/")[0] == "..":
                return file.relative_to(session_folder).as_posix(), written
            target = recipe_folder / posixpath.normpath(flat)
            if target not in seen and target.is_file():
                seen.add(target)
                todo.append(target)
    return None
