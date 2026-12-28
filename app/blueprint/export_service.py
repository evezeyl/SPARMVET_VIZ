"""BLUEPRINT's export of a recipe for HOME (slice BP-S15; design 6.2; D-1142, D-1382, D-1148, D-1134, D-1022, D-1144, D-0009, D-0495).

What a BLUEPRINT user needs: a finished recipe leaves BLUEPRINT as one folder that the user moves to HOME by hand (D-1134). The folder is made only when HOME would open
the recipe (HOME's verdict, `CheckService.home_would_say`, the shared gate); a recipe HOME would refuse is not exported, with the sentence of design 6.2, and nothing is
written. Building is never blocked (D-0009): the session export (6.4) keeps unfinished work.

The folder `<target>/<id>_YYYY-MM-DD/` holds (D-1382: the date is in the folder name and in `info.exported_date`, never in the recipe id; the id and the file name stay):
- `<id>.yaml`: the recipe, its `id:` unchanged, with `info.exported_date` set to the day (`Exported.id_change` says so);
- every file the recipe includes, at the same relative path (an include that leaves the recipe's folder is refused: a draft holds none, BLUEPRINT copies them into `imported/`);
- `<id>_guide.md`: the guide of the recipe, when the draft has one (D-1634); a recipe without a guide is exported all the same (D-1656);
- `<id>.data.yaml` (D-1022) with `data/<file>`, paths from the recipe's own folder (D-1148), and the copies of the data files: a data file that lies
  outside the draft's folder, even outside the project, is copied, so the folder is self-contained. A listed file that cannot be used is told and left out.
Nothing of the draft is written (D-0495), nothing is written into HOME's recipe folder by the app (D-1134), and a folder that is already there is never touched (6.2).
The exported folder is made whole or not at all: it is built in a hidden folder next to its place, judged there with HOME's verdict again (the new id is longer, so
HOME's rule of the stored names may refuse it), then renamed into place.
No two recipes may carry one name (D-1382): the user keeps them different. An export whose id is already used by a recipe in the target folder, or in another export folder
next to it, is made, and the user is told in plain words (nothing is overwritten, nothing is renamed for the user).

PROVISIONAL (the builder's; no decision names them): the sentences other than the two of design 6.2 (not exported, id clash, folder there), that data problems of
the exported folder refuse the export when the data is included (the screen asks a complete run first, `complete_run.py`), the id clash compared with the recipes
directly inside the target folder (the way HOME finds recipes: its folder holds one level of `*.yaml`), `_<n>`-less names of the data copies (`<sha8>_<name>` for a second
file of the same name, as the draft session does), the second export of one day (refused as design 6.2 says; the user names another folder), `info.exported_date` as the key that holds the date.

# @deps
# provides: function:export_for_home, class:Exported, class:Refused, constant:EXPORT_DATE_KEY
# consumes: app/blueprint/check_service.py (CheckService), libs/utils/src/utils/recipe_edit.py (include_places), libs/utils/src/utils/example_data.py (read_example_data, example_data_text, example_data_file_of, is_example_data_file), libs/utils/src/utils/recipe_guide.py (find_guide, guide_name, read_guide), libs/utils/src/utils/recipe_check.py (RECIPE_ID_FORM)
# consumed_by: app/tests/test_blueprint_export_service.py
# doc: .claude/design/spaces/BLUEPRINT.md (6.2), .claude/knowledge/decision_ledger.md (D-1142, D-1148, D-1134, D-1022)
# @end_deps
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Dict, List, Sequence, Union

from app.blueprint.check_service import CheckService
from utils.data_folders import default_data_folders
from utils.example_data import example_data_file_of, example_data_text, is_example_data_file, read_example_data
from utils.recipe_check import RECIPE_ID_FORM
from utils.recipe_edit import EditRefused, add_key, include_places, read_text, set_value
from utils.links import is_any_link
from utils.recipe_guide import find_guide, guide_name, read_guide

DATA_DIR = "data"
EXPORT_DATE_KEY = "exported_date"   # the key of `info` that holds the day of the export (D-1382; PROVISIONAL name)
STAGE_PREFIX = ".export-"          # the hidden folder an export is built in: `.export-<process id>-<random>`
_STAGE_NAME = re.compile(r"^\.export-(\d+)-[^/\\]+$")
_ID_LINE = re.compile(r"^id:[ \t]*(\S[^\r\n]*?)[ \t]*$", re.M)


@dataclass(frozen=True)
class Exported:
    """The export was made. `folder`: the new folder; `recipe_file` in it; `id_change`: the one change shown to the user; `warnings`: what the user is told (id clash,
    data that HOME would not read, example data that was not copied); `data_files`: the copies written under `data/`."""
    folder: Path
    recipe_file: Path
    recipe_id: str
    id_change: str
    warnings: tuple = ()
    data_files: tuple = ()


@dataclass(frozen=True)
class Refused:
    """Nothing was written. `text`: the sentence for the user; `problems`: HOME's problems, in HOME's words, when HOME's verdict is the reason."""
    text: str
    problems: tuple = ()


ExportResult = Union[Exported, Refused]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _recipe_ids_in(folder: Path) -> Dict[str, List[str]]:
    """{id: file names} of the recipes directly inside `folder` (the way HOME finds them), by the `id:` they hold (D-0967, D-0914); a file that cannot be read has none."""
    found: Dict[str, List[str]] = {}
    if not folder.is_dir():
        return found
    for file in sorted(folder.glob("*.yaml")):
        if is_example_data_file(file):
            continue
        try:
            match = _ID_LINE.search(file.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        if match:
            found.setdefault(match.group(1).strip("'\""), []).append(file.name)
    return found


def _clashes(target_dir: Path, recipe_id: str) -> List[str]:
    """The files that already carry `recipe_id`: recipes directly in `target_dir`, and the recipes of the export folders next to the new one (`<target_dir>/<folder>/`; the user moves
    them to one HOME folder, where two of one id are refused, D-0923)."""
    found = []
    found.extend(_recipe_ids_in(target_dir).get(recipe_id, []))
    if target_dir.is_dir():
        for folder in sorted(target_dir.iterdir()):
            if folder.is_dir() and not is_any_link(folder) and not folder.name.startswith("."):
                found.extend(f"{folder.name}/{name}" for name in _recipe_ids_in(folder).get(recipe_id, []))
    return found


def _with_date(text: str, today: date) -> str:
    """The recipe text with `info.exported_date` set to the day (a text edit: comments and layout stay). Raises `EditRefused` when the edit cannot be placed."""
    value = read_text(text)
    info = value.get("info") if isinstance(value, dict) else None
    day = today.isoformat()
    if not isinstance(info, dict):
        return add_key(text, (), "info", {EXPORT_DATE_KEY: day}).text
    if EXPORT_DATE_KEY in info:
        return set_value(text, ("info", EXPORT_DATE_KEY), day).text
    return add_key(text, ("info",), EXPORT_DATE_KEY, day).text


def _free_name(folder: Path, name: str, data: bytes) -> str:
    if not (folder / name).exists() or (folder / name).read_bytes() == data:
        return name
    return f"{_sha(data)[:8]}_{name}"


def export_for_home(recipe_file: Union[str, Path], target_dir: Union[str, Path], today: date, *, check: CheckService, with_data: bool = True) -> ExportResult:
    """Export the draft recipe `recipe_file` (`<id>.yaml` with its fragments and example data next to it) into the new folder `<target_dir>/<id>_<today>/`.

    `check`: BLUEPRINT's check service, made with HOME's rule of the stored names (it judges the recipe as HOME would). `today`: handed in, so that a test and a caller
    choose the day (no hidden clock). Returns `Exported`, or `Refused` with nothing written (HOME would refuse the recipe; the folder is there; an include leaves the recipe's
    folder; the file is not a recipe)."""
    source = Path(os.path.normpath(Path(recipe_file).absolute()))
    target_dir = Path(os.path.normpath(Path(target_dir).absolute()))
    if not source.is_file() or source.suffix != ".yaml" or is_example_data_file(source):
        return Refused(f"Not exported: {source.name} is not a recipe file. Nothing was written.")
    recipe_id = source.stem
    folder_name = f"{recipe_id}_{today.isoformat()}"     # the date is in the folder name only (D-1382)
    if not RECIPE_ID_FORM.match(recipe_id):
        return Refused(f"Not exported: {recipe_id} is not the form of a recipe id (letters, digits, underscore, hyphen). Nothing was written.")

    if not _ID_LINE.search(source.read_text(encoding="utf-8")):
        return Refused(f"Not exported: the recipe {source.name} has no line 'id: {recipe_id}' at its top level. Nothing was written.")
    verdict = check.home_would_say(source)
    if verdict.refused:
        return _refused_by_home(verdict)

    final = target_dir / folder_name
    if final.exists():
        return Refused(f"A folder named {folder_name} is already there. Nothing was written. Choose another name or folder.")

    try:
        places = include_places(source)
    except EditRefused as error:
        return Refused(f"Not exported: the recipe {source.name} cannot be read ({error.reason}). Nothing was written.")
    includes: Dict[str, Path] = {}
    outside: List[str] = []
    for target in places:
        try:
            rel = os.path.relpath(target, source.parent)
        except ValueError:          # another drive (Windows)
            rel = None
        if rel is None or rel == ".." or rel.startswith(".." + os.sep) or os.path.isabs(rel):
            outside.append(str(target))
        else:
            includes[Path(rel).as_posix()] = target
    if outside:
        return Refused(f"Not exported: the recipe includes {_plural(len(outside), 'file', 'files')} outside its own folder ({', '.join(outside)}). "
                       "A file outside the folder cannot be exported at the same relative path. Nothing was written.")

    warnings: List[str] = []
    clashes = _clashes(target_dir, recipe_id)
    if clashes:
        warnings.append(f"A recipe with the id {recipe_id} is already there: {', '.join(clashes)}. Nothing was overwritten. HOME refuses two recipes with one id, "
                        "so change the id (and the file name) of one of them before both are in HOME's recipe folder.")

    made_target = not target_dir.exists()
    remove_stale_stages(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f"{STAGE_PREFIX}{os.getpid()}-", dir=target_dir))
    try:
        built = stage / folder_name
        data_files, notes = _build(source, recipe_id, today, includes, built, (source.parent, *(check.data_folders or default_data_folders())), with_data=with_data)
        warnings += notes
        staged = check.home_would_say(built / f"{recipe_id}.yaml")
        if staged.refused:
            return _refused_by_home(staged)
        if with_data and staged.data_problems:      # the exported folder is what is tried last: a file can be missing only there
            return Refused("Not exported: HOME would not read the data of the exported folder. Nothing was written.", (*notes, *(p.text() for p in staged.data_problems)))
        warnings += list(staged.warnings)
        os.rename(built, final)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
        if made_target and not any(target_dir.iterdir()):
            target_dir.rmdir()
    return Exported(final, final / f"{recipe_id}.yaml", recipe_id, f"The recipe id stays {recipe_id}; the date {today.isoformat()} is in the folder name and in info.{EXPORT_DATE_KEY}",
                    tuple(warnings), tuple(data_files))


def _process_runs(pid: int) -> bool:
    """True unless the process is known not to run. POSIX only (`os.kill(pid, 0)` would end the process on Windows): elsewhere it answers True, so nothing is removed."""
    if os.name != "posix":
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:          # PermissionError: it runs, as another user
        return True
    return True


def remove_stale_stages(target_dir: Path) -> List[str]:
    """Remove the staging folders of exports whose process is gone (a kill in the middle of a build leaves one). Only a real folder named `.export-<pid>-...` is
    touched, and never one whose process runs (this one included). Returns the names removed."""
    removed: List[str] = []
    if not target_dir.is_dir():
        return removed
    for folder in target_dir.iterdir():
        match = _STAGE_NAME.match(folder.name)
        if match and folder.is_dir() and not is_any_link(folder) and not _process_runs(int(match.group(1))):
            shutil.rmtree(folder, ignore_errors=True)
            removed.append(folder.name)
    return removed


def _refused_by_home(verdict) -> Refused:
    problems = tuple(p.text() for p in verdict.problems) or ((verdict.check_failed,) if verdict.check_failed else ())
    n = max(len(problems), 1)
    return Refused(f"Not exported: HOME would refuse this recipe ({_plural(n, 'error', 'errors')}, below). "
                   "Correct them, or use Export session to keep or share your work.", problems)


def _build(source: Path, recipe_id: str, today: date, includes: Dict[str, Path], built: Path, allowed: Sequence[Path] = (), *, with_data: bool = True) -> tuple:
    """Write the exported folder `built`: the recipe with its new id, the included files, the guide, the example-data file and the data copies. Returns (the copies written, the notes)."""
    built.mkdir(parents=True)
    try:
        text = _with_date(source.read_text(encoding="utf-8"), today)
    except EditRefused:
        text = source.read_text(encoding="utf-8")      # the date could not be placed in the text: the recipe is written as it is and the note says so
        notes_first = [f"The date could not be written into info.{EXPORT_DATE_KEY}; it is in the folder name only."]
    else:
        notes_first = []
    (built / f"{recipe_id}.yaml").write_text(text, encoding="utf-8")
    for rel, target in includes.items():
        (built / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(target, built / rel)
    notes: List[str] = notes_first
    copies: List[str] = []
    guide = read_guide(find_guide(source))
    if guide is not None and guide.problem:
        notes.append(f"The guide of the recipe was not copied: {guide.problem}")
    elif guide is not None:
        (built / guide_name(recipe_id)).write_bytes(guide.data)
    if guide is not None and guide.note:
        notes.append(guide.note)
    listing = example_data_file_of(source)
    if with_data and listing.is_file():
        found = read_example_data(listing, recipe_id, None, allowed=allowed or None)
        notes += [f"Example data: {p}" for p in found.problems]
        entries: Dict[str, str] = {}
        comments: Dict[str, str] = {}
        for table, entry in found.entries.items():
            if not entry.usable:
                notes.append(f"Example data of the table {table}: {entry.problem}; it was not copied.")
                continue
            data = Path(entry.path).read_bytes()
            name = _free_name(built / DATA_DIR, Path(entry.path).name, data)
            (built / DATA_DIR).mkdir(exist_ok=True)
            (built / DATA_DIR / name).write_bytes(data)
            entries[table] = f"{DATA_DIR}/{name}"
            copies.append(f"{DATA_DIR}/{name}")
            if entry.comment:
                comments[table] = entry.comment
        if entries:
            (built / f"{recipe_id}.data.yaml").write_text(example_data_text(recipe_id, entries, comments, relative_to="the recipe's folder"), encoding="utf-8")
    return sorted(set(copies)), notes
