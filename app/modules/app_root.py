# @deps
# provides: function:blueprint_folder_inside_home, constant:APP_ROOT_NAME, constant:FOLDERS, function:app_root, function:app_folder, function:build_app_root, class:AppRootError, class:AppRootReport
# consumes: app/modules/session_data.py (SESSIONS_README_TEXT: the README of `sessions`)
# consumed_by: app/src/bootloader.py, app/modules/session_manager.py, app/modules/id_check_run.py, app/modules/steps_effect.py, app/tests/test_app_root.py
# doc: .claude/design/session_register.md#5b, .claude/knowledge/decision_ledger.md (D-0720, D-0731, D-0739, D-1034)
# @end_deps
"""The ONE app-owned folder inside the user's place (`locations.user_data`), and the names of what is inside it (session register slice S2).

Everything the app writes in the user's place goes under `<user_data>/SPARMVET-VIZ_APP` (D-0720). The names of the folders are spelled here and nowhere else;
every writer asks `app_folder`. `build_app_root` makes the folder at start: it creates only what is missing, never overwrites or deletes anything, says what it
created and what it found, and refuses with one plain line when something is in the way (a file where a folder is expected). The build at start is DECIDED
(M742); the wording of the README and of the messages is PROVISIONAL.

`sessions` holds one folder per session, a sandbox with its own copies of its template and its data files (W4a, D-1034, `app/modules/session_data.py`); its README is written at
start like the app folder's. Headless, no Shiny.
"""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

APP_ROOT_NAME = "SPARMVET-VIZ_APP"
README_NAME = "README.txt"

# key -> folder name inside the app folder. The keys are what the code asks for; PROVISIONAL names (the folder name `SPARMVET-VIZ_APP` is decided).
FOLDERS: Dict[str, str] = {
    "sessions": "sessions",
    "tables": "tables",
    "audit_tables": "audit_tables",
    "audit_trial": "audit_trial",
    "logs": "logs",                    # the logs of the app (D-0748); the audit log will sit beside `logs/id_logs` later
    "id_logs": "logs/id_logs",         # must come after "logs": the folders are made in this order, one level at a time
    "audit_logs": "logs/audit_logs",   # the audit log of each session (`app/modules/audit_log.py`, D-0679, D-0748)
    "blueprint_drafts": "blueprint_drafts",
    "blueprint": "blueprint",          # must come before "blueprint_sessions"; BLUEPRINT's own place (D-1144)
    "blueprint_sessions": "blueprint/sessions",   # the sessions of BLUEPRINT: SPARMVET-VIZ_APP/blueprint/sessions/<session id>/ (D-1144)
    "recipes": "recipes",
    "exports": "exports",              # every export (the results bundle, the session zip) is also written here when it is made (`app/modules/export_copy.py`, D-1095, D-1100)
    "session_intake": "session_intake",  # W4a: the copies of a view that has no session yet (an upload, a fresh template copy); `app/modules/session_data.py`; scratch, removed at start
    "testlab_work": "testlab_work",    # TEST_LAB "Prepare and check files": the working copies of one browser session, on disk; `app/modules/testlab_work.py`; removed when the session ends, swept at start
}



README_TEXT = (
    "SPARMVET-VIZ app folder\n"
    "=======================\n\n"
    "This folder belongs to the SPARMVET-VIZ app. The app writes here everything it keeps for you: your sessions (each with its audit steps and its own copies of its\n"
    "template and of the data files you gave it, see the README of 'sessions'), the stored tables,\n"
    "the logs (the logs of the ids in `logs/id_logs`, the audit log of each session in `logs/audit_logs`), a copy of every export you make (`exports`; the browser gets the same file), the data of imported bundles\n"
    "and your unsaved BLUEPRINT drafts. The app writes nothing else in your directory.\n\n"
    "Please do not edit, rename or move the files in this folder by hand: the app reads them back and refuses what it cannot trust.\n"
    "You may copy the folder to keep a backup. The stored tables ('tables', 'audit_tables') can be deleted: the app builds them again.\n"
)


def _sessions_readme() -> str:
    from app.modules.session_data import SESSIONS_README_TEXT      # deferred: the module of a session's files is the owner of its text
    return SESSIONS_README_TEXT


class AppRootError(RuntimeError):
    """Something is in the way of the app folder (a file where a folder is expected, or a folder that cannot be made). The text is one plain line."""


@dataclass
class AppRootReport:
    root: Path
    created: List[str] = field(default_factory=list)   # names relative to the app folder ("" is the app folder itself)
    found: List[str] = field(default_factory=list)

    def text(self) -> str:
        """One plain line for the start log (PROVISIONAL wording)."""
        made = ", ".join(self.created) if self.created else "nothing"
        return f"The app folder {self.root}: created {made}; found {len(self.found)} already there."


def app_root(user_data) -> Path:
    """`<user_data>/SPARMVET-VIZ_APP`. A path only: nothing is made."""
    return Path(user_data) / APP_ROOT_NAME


def app_folder(user_data, key: str) -> Path:
    """The folder `key` of the app folder (a key of `FOLDERS`). A path only: nothing is made."""
    if key not in FOLDERS:
        raise KeyError(f"'{key}' is not a folder of the app folder; the known ones are {sorted(FOLDERS)}.")
    return app_root(user_data) / FOLDERS[key]


BLUEPRINT_FOLDER_KEY = "blueprint_sessions"   # the BLUEPRINT sessions folder inside the app folder (not a deployment setting; BP-S12c, D-1144)


def blueprint_folder_inside_home(user_data, recipes_folder) -> str:
    """The plain sentence when the BLUEPRINT folder is inside (or is) the folder HOME reads recipes from, else "" (D-1144; words PROVISIONAL).

    Paths are resolved first, so a link or a `..` cannot hide it. A path only: nothing is made.
    """
    blueprint = app_folder(user_data, BLUEPRINT_FOLDER_KEY).resolve()
    home = Path(recipes_folder).resolve()
    if blueprint == home or home in blueprint.parents:
        return (f"The BLUEPRINT folder {blueprint} is inside HOME's recipe folder {home}. "
                "Move one of them (locations.user_data or locations.data_analysis_recipes in the deployment file); nothing was started.")
    return ""


def _ensure_folder(path: Path, label: str, report: AppRootReport) -> None:
    if path.is_symlink() and not path.exists():
        raise AppRootError(f"Cannot start: '{path}' is a link that leads nowhere. Remove it, then start the app again.")
    if path.exists():
        if not path.is_dir():
            raise AppRootError(f"Cannot start: '{path}' is a file, but the app needs a folder there for its own data. "
                               "Move or rename that file, then start the app again. The app changes nothing of your files.")
        report.found.append(label)
        return
    try:
        path.mkdir()
    except OSError as error:
        raise AppRootError(f"Cannot start: the folder '{path}' cannot be made ({error.strerror or error}). "
                           "Give the app the right to write in the user's directory, or name another directory in the deployment file (locations.user_data).") from error
    report.created.append(label)


def build_app_root(user_data) -> AppRootReport:
    """Make the app folder and its subfolders where they are missing. Never overwrites or deletes; raises `AppRootError` (one plain line) when something is in the way.

    The user's directory itself is made when it does not exist (the deployment names it); the README is written only when it is missing.
    """
    user_data = Path(user_data)
    root = app_root(user_data)
    report = AppRootReport(root=root)
    if user_data.exists() and not user_data.is_dir():
        raise AppRootError(f"Cannot start: the user directory '{user_data}' is a file, not a folder. Fix locations.user_data in the deployment file.")
    try:
        user_data.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise AppRootError(f"Cannot start: the user directory '{user_data}' cannot be made ({error.strerror or error}). Fix locations.user_data in the deployment file.") from error
    _ensure_folder(root, "", report)
    for name in FOLDERS.values():
        _ensure_folder(root / name, name, report)
    _ensure_readme(root / README_NAME, README_NAME, README_TEXT, report)
    _ensure_readme(root / FOLDERS["sessions"] / README_NAME, f"{FOLDERS['sessions']}/{README_NAME}", _sessions_readme(), report)
    return report


def _ensure_readme(readme: Path, label: str, text: str, report: AppRootReport) -> None:
    """Write a README when it is missing; never overwrite one; refuse plainly when something else is in its place."""
    if readme.exists() or readme.is_symlink():
        if not readme.is_file():
            raise AppRootError(f"Cannot start: '{readme}' is not a file. Move or rename it, then start the app again.")
        report.found.append(label)
        return
    try:
        readme.write_text(text, encoding="utf-8")
    except OSError as error:
        raise AppRootError(f"Cannot start: the file '{readme}' cannot be written ({error.strerror or error}).") from error
    report.created.append(label)
