# @deps
# provides: function:is_release, release_field, function:git_describe, function:has_no_git_history, function:uv_lock_file, constant:NO_GIT_HISTORY, function:runs_in_container, function:has_uncommitted_changes, constant:UNCOMMITTED_WORDS, constant:APPTAINER_VARIABLES, function:current_versions, function:app_version, function:git_commit, function:versions_problem, function:versions_words, constant:COMPARED, constant:UNKNOWN
# consumes: pyproject.toml (the app version), stdlib (tomllib, importlib.metadata, subprocess), app/modules/program_run.py
# consumed_by: app/modules/session_register.py, app/modules/session_manager.py, app/modules/audit_log_use.py, app/modules/session_import.py, app/handlers/export_handlers.py, app/handlers/session_handlers.py
# doc: .claude/design/session_register.md, .claude/knowledge/decision_ledger.md (D-0956, D-0961, D-0962, D-0963)
# @end_deps
"""The ONE place that says which software a session or an export was made with (SESSION-WORKSPACE-BUILD, slice W1; D-0961).

`current_versions()` gives `{"app", "polars", "plotnine", "git_commit"}`: the app version is read from `pyproject.toml` at the root of the checkout (the root package is not installed, so the
installed-package metadata says nothing), the polars and plotnine versions from the installed packages at the moment they are asked (never typed in), and the git commit from `git` in the
folder of the checkout. Nothing here fails: a value that cannot be read is the word `unknown` (a container with no git has no commit to record).

`versions_problem` is the refusal rule of D-0961: a session is refused only when the app version, the polars version or the plotnine version differs; the commit is recorded for traceability
and is NEVER compared (`COMPARED` names the three keys). A record with no versions (made before W1) cannot differ, so it is not refused here; the caller says that the versions were not
recorded (PROVISIONAL, open point for Eve). The words are PROVISIONAL. Headless, no Shiny.
"""
from __future__ import annotations

import subprocess
from functools import lru_cache
from importlib import metadata
from pathlib import Path
from typing import Dict, Mapping, Optional

from app.modules.program_run import run_group

UNKNOWN = "unknown"
# PROVISIONAL words (item 465): what an export writes for the commit and the release of a copy of the app that is no release and no git checkout.
NO_GIT_HISTORY = "not a release, no git history"
# PROVISIONAL words: added to the commit and the release name of an export when the checkout had changes that the commit does not hold.
UNCOMMITTED_WORDS = ", with changes in app/, libs/ or config/ that are not in this commit"
BUILD_FLAVOURS = ("full", "source", "container")      # what `flavour:` of the VERSION.txt of a release build says; the VERSION.txt of bundle_connect.sh says none
CODE_FOLDERS = ("app", "libs", "config")      # where a change not committed changes what the app does
# Apptainer (and Singularity, its older name) sets one of these in every container; it sets neither `/.dockerenv` nor `container`. release/container_start.py reads the same two
# (it cannot import the app, which is not on its path before launch.py; a test holds the two equal).
APPTAINER_VARIABLES = ("APPTAINER_CONTAINER", "SINGULARITY_CONTAINER")
# PROVISIONAL: how long `git describe` is waited for; an export records that it could not be read, and never waits without an end.
GIT_DESCRIBE_SECONDS = 30
COMPARED = ("app", "polars", "plotnine")       # the keys whose difference refuses a session (D-0961); `git_commit` is recorded, never compared
KEYS = COMPARED + ("git_commit",)
RELEASE_FILE = "VERSION.txt"      # written by the release build at the root of the app
_ROOT = Path(__file__).resolve().parents[2]    # the root of the checkout: app/modules/app_versions.py -> app/modules -> app -> root


def app_version() -> str:
    """The version of the app, read from `pyproject.toml` at the root of the checkout (D-0961); `unknown` when the file cannot be read (for example an installed copy without it)."""
    try:
        import tomllib
        text = (_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        found = tomllib.loads(text).get("project", {}).get("version")
        if isinstance(found, str) and found.strip():
            return found.strip()
    except Exception:       # noqa: BLE001 - a version that cannot be read is told as unknown, never an error of the caller
        pass
    return UNKNOWN


def _package_version(package: str) -> str:
    try:
        return metadata.version(package)
    except Exception:       # noqa: BLE001
        return UNKNOWN


def _version_line(key: str) -> Optional[str]:
    """The value of `key` in the `VERSION.txt` at the root of the app as written, or None when the file or the line is not there."""
    try:
        for line in (_ROOT / RELEASE_FILE).read_text(encoding="utf-8").splitlines():
            name, sep, value = line.partition(":")
            if sep and name.strip() == key:
                return value.strip()
    except (OSError, UnicodeDecodeError):
        pass
    return None


def is_release() -> bool:
    """True when `VERSION.txt` at the root of the app is the one of a release build (it names a build flavour): then it stays the release, also when somebody made a git history of their own in the
    folder, whose commit is not the app's. A `VERSION.txt` without a flavour counts only where there is no `.git`: one left in a checkout would state the commit of older code."""
    if not (_ROOT / RELEASE_FILE).exists():
        return False
    return _version_line("flavour") in BUILD_FLAVOURS or not (_ROOT / ".git").exists()


def git_checkout_root() -> Optional[Path]:
    """The folder of the app when it is a git checkout (a worktree holds a `.git` file), else None: git walks up to any repository around the folder, which is not the app's."""
    return _ROOT if (_ROOT / ".git").exists() else None


def has_no_git_history() -> bool:
    """True for a copy of the app that is neither a release (no `VERSION.txt`) nor a git checkout (no `.git`): there is no commit and no release name to read, which is no fault (item 465)."""
    return not is_release() and git_checkout_root() is None


def uv_lock_file() -> Path:
    """The `uv.lock` at the root of the app: the list of the locked libraries. A checkout and every build of a release hold it."""
    return _ROOT / "uv.lock"


def release_field(key: str) -> str:
    """One value of `VERSION.txt` at the root of the app, which the release build writes (`assets/scripts/build_portable_release.py`); `unknown` when the file or the value is not there
    (see `is_release`) or says `nogit` (a release built without git)."""
    value = _version_line(key) if is_release() else None
    return UNKNOWN if value in (None, "", "nogit") else value


def runs_in_container(env: Mapping) -> bool:
    """True when the app runs in a container. Our own image says so itself (`flavour: container` of its VERSION.txt), whatever program runs it. The traces of a container program (Docker
    `/.dockerenv`, Podman and others that set `container`, Apptainer or Singularity) are the second sign, for a zip that somebody runs in a container of their own."""
    if release_field("flavour") == "container":
        return True
    return Path("/.dockerenv").exists() or any(env.get(name) for name in ("container",) + APPTAINER_VARIABLES)


def _git_says(folder: Path, *arguments: str) -> str:
    done = run_group(["git", "--no-optional-locks", *arguments], cwd=str(folder), encoding="utf-8", timeout=GIT_DESCRIBE_SECONDS)
    done.check_returncode()
    return done.stdout.strip()


def _refuse_another_repository(folder: Path) -> None:
    """Raise unless `folder` is the top of its own git repository: with an empty or broken `.git`, git walks up and answers for a repository around the folder, which is not the app's."""
    if not Path(_git_says(folder, "rev-parse", "--show-toplevel")).samefile(folder):
        raise RuntimeError("git answers for a repository around the folder of the app")


def has_uncommitted_changes() -> bool:
    """True when app/, libs/ or config/ differ from the commit of the checkout: a tracked file changed, or a new file git does not ignore. Raises when git cannot say it. Asked at each export: the files of config/ are read while the app runs."""
    _refuse_another_repository(_ROOT)
    return bool(_git_says(_ROOT, "status", "--porcelain", "--untracked-files=normal", "--", *CODE_FOLDERS))


@lru_cache(maxsize=1)
def git_commit() -> str:
    """The short commit of the code that runs: `VERSION.txt` of a release, else the git of the app's own folder; `unknown` when it cannot be read or the folder is no git checkout. Read once per process: the running code does not change
    under it. In a release git is never asked, so that a release unzipped inside another repository never reports that repository's commit."""
    if is_release():
        return release_field("git_commit")
    app_folder = git_checkout_root()      # as the release name of an export: never the repository around the app's folder
    if app_folder is None:
        return UNKNOWN
    try:
        _refuse_another_repository(app_folder)
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(app_folder), capture_output=True, text=True, encoding="utf-8", timeout=5, check=True).stdout.strip()
        return out or UNKNOWN
    except Exception:       # noqa: BLE001
        return UNKNOWN


def git_describe(app_folder: Path) -> str:
    """The release name git gives the checkout `app_folder` (its tag, else the commit), for the export. Raises when git cannot say it in time."""
    _refuse_another_repository(app_folder)
    done = run_group(["git", "describe", "--tags", "--always"], cwd=str(app_folder), encoding="utf-8", timeout=GIT_DESCRIBE_SECONDS)
    done.check_returncode()
    return done.stdout.strip()


def current_versions() -> Dict[str, str]:
    """The versions of the running app now: `{"app", "polars", "plotnine", "git_commit"}` (every value a string, `unknown` when it cannot be read)."""
    return {"app": app_version(), "polars": _package_version("polars"), "plotnine": _package_version("plotnine"), "git_commit": git_commit()}


def versions_problem(recorded: Optional[Mapping], now: Optional[Mapping] = None) -> Optional[Dict[str, tuple]]:
    """`{key: (recorded, now)}` for each compared key (app, polars, plotnine) whose version differs, or None when none differs or there is no record to compare.

    `recorded` is the `versions` a register or a save holds; None or an empty mapping (made before the versions were recorded) is not a difference: the caller decides what to say. A key the
    record does not hold is not compared. The commit is never compared (D-0961)."""
    if not recorded:
        return None
    now = current_versions() if now is None else now
    differing = {key: (str(recorded[key]), str(now.get(key, UNKNOWN))) for key in COMPARED if key in recorded and str(recorded[key]) != str(now.get(key, UNKNOWN))}
    return differing or None


def versions_words(versions: Optional[Mapping]) -> str:
    """The versions in one line for a person: `app 0.1.0, polars 1.2, plotnine 0.14, commit abc1234` (PROVISIONAL words); a record with none says so."""
    if not versions:
        return "versions not recorded"
    return f"app {versions.get('app', UNKNOWN)}, polars {versions.get('polars', UNKNOWN)}, plotnine {versions.get('plotnine', UNKNOWN)}, commit {versions.get('git_commit', UNKNOWN)}"
