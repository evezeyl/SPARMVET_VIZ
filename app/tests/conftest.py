"""conftest.py — shared pytest fixtures for SPARMVET_VIZ tests.

Provides:
  - `shiny_app`: ShinyAppProc fixture for Playwright-based UI tests
  - `page`: module-scoped Playwright Page (one browser session per test module)

`page` is intentionally module-scoped (not the default function-scope) so all
tests in a module share one Shiny WebSocket session. This prevents session
accumulation on resource-constrained machines where 10+ concurrent sessions
cause T1 materialization timeouts.
"""

import atexit
import os
import re
import shutil
import time
from collections import deque
from pathlib import Path

import pytest
import yaml

from app.tests.subprocess_env import app_env
from playwright.sync_api import sync_playwright
from shiny.pytest import create_app_fixture

APP_PATH = Path(__file__).parent.parent / "src" / "main.py"
REPO = Path(__file__).resolve().parents[2]
GENERATED_MARK = "SPARMVET_TEST_GENERATED_DEPLOYMENT"
STATE_ROOT_ENV = "SPARMVET_TEST_BROWSER_STATE"       # a test that starts a nested pytest run gives it a root of its own, so the inner workers (gw0 ...) never touch the outer ones
BROWSER_STATE = Path(os.environ[STATE_ROOT_ENV]) if os.environ.get(STATE_ROOT_ENV) else REPO / "tmpAI" / "browser_state"
BLUEPRINT_ENV = "SPARMVET_TEST_BLUEPRINT_FOLDER"


_OWN_FOLDER = re.compile(r"^main-(\d+)$")


def _state_folder_name(environ=None, pid: int | None = None) -> str:
    """The name of this process's state folder: the xdist worker id, or `main-<pid>` without xdist.

    Why the pid: two pytest runs in one checkout (a browser file and another, or two agents) both got `main`, and one run emptied the sessions of the other (the app then said "the session's
    copy of its template is no longer in the session's folder"). The name holds the pid so that a left-over folder of a dead process can be told from the folder of a living one."""
    environ = os.environ if environ is None else environ
    worker = environ.get("PYTEST_XDIST_WORKER")
    return worker if worker else f"main-{os.getpid() if pid is None else pid}"


def _process_is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _remove_dead_state_folders(base: Path, own_pid: int | None = None) -> list[str]:
    """Remove the `main-<pid>` folders of `base` whose process no longer lives (a run that was killed); never the folder of a living process, never one of another name."""
    own_pid = os.getpid() if own_pid is None else own_pid
    removed = []
    if not base.is_dir():
        return removed
    for child in sorted(base.iterdir()):
        match = _OWN_FOLDER.match(child.name)
        if not match or not child.is_dir() or child.is_symlink():
            continue
        pid = int(match.group(1))
        if pid == own_pid or _process_is_alive(pid):
            continue
        shutil.rmtree(child, ignore_errors=True)
        removed.append(child.name)
    return removed


_RUN_FOLDER = re.compile(r"^.+-p(\d+)$")


def _remove_dead_run_folders(base: Path, own_pid: int | None = None) -> list[str]:
    """Remove the `<name>-p<pid>` folders of `own_run_folder` that sit inside the other state folders of `base` (the xdist workers `gw0` ...) when their process no longer lives (a killed worker); the folders of `main-<pid>` go with their parent."""
    own_pid = os.getpid() if own_pid is None else own_pid
    removed = []
    if not base.is_dir():
        return removed
    for state in sorted(base.iterdir()):
        if not state.is_dir() or state.is_symlink() or _OWN_FOLDER.match(state.name):
            continue
        for child in sorted(state.iterdir()):
            match = _RUN_FOLDER.match(child.name)
            if not match or not child.is_dir() or child.is_symlink():
                continue
            pid = int(match.group(1))
            if pid == own_pid or _process_is_alive(pid):
                continue
            shutil.rmtree(child, ignore_errors=True)
            removed.append(f"{state.name}/{child.name}")
    return removed


def _remove_own_state_folder(folder: Path, base: Path | None = None) -> bool:
    """Remove the state folder of this process at its end, only when it lies inside `tmpAI/browser_state` (links resolved) and is no link; returns whether it was removed.

    Why: an xdist worker folder is named by the worker (`gw0` ...), not by the pid, so the sweep of dead `main-<pid>` folders never saw it and it stayed after the run.
    Two runs at once would share `gw0`, but the one heavy lock allows one run at a time."""
    base = (BROWSER_STATE if base is None else base).resolve()
    if folder.is_symlink() or not folder.is_dir():
        return False
    resolved = folder.resolve()
    if resolved.parent != base:
        return False
    shutil.rmtree(resolved, ignore_errors=True)
    return True


def _own_state_deployment() -> None:
    """Give each test process its own user data and cache folders (found in parallel runs: browser tests of different files
    seeded and deleted sessions in the one `tmp/UI_TEST/user/` of the local deployment, so a delete-all of one file emptied
    the sessions of another).

    The local deployment is copied with `user_data` under `tmpAI/browser_state/<worker>/` (`main-<pid>` without xdist); the in-process
    bootloader of the tests and the app they start (it inherits the variable) read the same file, so a test that seeds
    sessions through `bootloader.get_location("user_data")` still seeds what its app reads. Runs at import, before any
    test module imports the bootloader. A caller that sets SPARMVET_DEPLOYMENT keeps its own; one inherited from the xdist controller (marked by
    SPARMVET_TEST_GENERATED_DEPLOYMENT) is replaced by the worker's own.
    """
    inherited = os.environ.get("SPARMVET_DEPLOYMENT")
    # a file this module generated is told from a caller's choice by the second variable, set together with it: under
    # pytest-xdist the workers inherit both from the controller, and a worker must not keep the controller's folder
    if inherited and os.environ.get(GENERATED_MARK) != inherited:
        return
    worker = _state_folder_name()
    base = BROWSER_STATE
    _remove_dead_state_folders(base)
    _remove_dead_run_folders(base)
    folder = base / worker
    (folder / "user").mkdir(parents=True, exist_ok=True)
    atexit.register(_remove_own_state_folder, folder)   # the process (main or xdist worker) takes its folder with it; the app it started has ended by then
    config = yaml.safe_load((REPO / "testing" / "deployments" / "local.yaml").read_text(encoding="utf-8"))
    config["locations"]["user_data"] = str(folder / "user")
    # The app rewrites `gallery_index.json` at start when it differs from what the examples give (DEC48). A test run must not change a tracked file, so the
    # deployment points at a copy of the gallery folder. The copy keeps the folder NAME `gallery_data` (the stored paths of the index start with it) and is made
    # again at every start of a process, so that a changed example is never hidden by an old copy.
    gallery_copy = folder / "gallery_data"
    shutil.rmtree(gallery_copy, ignore_errors=True)
    shutil.copytree(REPO / "assets" / "gallery_data", gallery_copy)
    config["locations"]["gallery"] = str(gallery_copy)
    # D2 (D-0741): with the recipe selector visible and no recipe named, HOME opens with NONE chosen. The browser tests were written for an app that opens a
    # recipe by itself (they took the first one, in an unspecified file order, and assume this one: its groups and plots), so the deployment generated for
    # them NAMES it. It is the recipe that opened in practice on 2026-11-28 (read by running the bootloader on `dev` 95e1451a with this deployment:
    # `1_Abromics_general_pipeline`, the first recipe found; that recipe was dropped on 2026-11-29 and the demo recipe `1_test_data_ST22_dummy`, the suite's default recipe, is named now: RE-POINTED, NOT RUN); the tests that need another recipe choose it in the selector, as before. A test of the start with no
    # recipe (test_home_no_recipe_at_start_browser.py) starts its own deployment without a default.
    config["default_data_analysis_recipe"] = "1_test_data_ST22_dummy"
    deployment = folder / "deployment.yaml"
    deployment.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    os.environ["SPARMVET_DEPLOYMENT"] = str(deployment)
    os.environ[GENERATED_MARK] = str(deployment)


_own_run_folders: set = set()


def own_run_folder(name: str) -> Path:
    """The scratch folder `name` of THIS test process: `tmpAI/browser_state/<worker>/<name>-p<pid>` (not created, removed when the process ends).

    Why: a fixed folder under `tmpAI/` (`browser_typed_values`, `blueprint_map_app` ...) is shared by two runs at the same time and a leftover of an
    earlier run changes the next one (a session kept from an older run blocked the page). The pid is unique on the machine, also for the workers of
    pytest-xdist, so two runs never meet. A test that starts an app process hands the folder to it (a deployment file or an environment variable)."""
    folder = BROWSER_STATE / _state_folder_name() / f"{name}-p{os.getpid()}"
    if folder not in _own_run_folders:
        _own_run_folders.add(folder)
        atexit.register(shutil.rmtree, folder, True)
    return folder


_own_state_deployment()


@pytest.fixture(scope="module", autouse=True)
def _blueprint_folder_env(request):
    """A test module that starts a BLUEPRINT test app names the folder in its attribute `BLUEPRINT_FOLDER`; the variable the app reads is set for that module only and put back at its end (a module that set it for good made the apps of other modules start on its folder). `None` = the module sets the variable itself."""
    if not hasattr(request.module, "BLUEPRINT_FOLDER"):
        yield
        return
    mp = pytest.MonkeyPatch()
    mp.delenv(BLUEPRINT_ENV, raising=False)
    if request.module.BLUEPRINT_FOLDER is not None:
        mp.setenv(BLUEPRINT_ENV, str(request.module.BLUEPRINT_FOLDER))
    yield
    mp.undo()


@pytest.fixture(autouse=True)
def _bootloader_caches_start_empty():
    """The Bootloader keeps settings in class-level caches keyed by the file's path. pytest cuts a test folder name to 30 characters
    and, since it deletes the folders of passed tests (D-1249), two tests whose names share those 30 characters get the SAME folder
    and so the same path: the second would read the first one's settings. Each test starts with empty caches."""
    from app.src.bootloader import Bootloader

    Bootloader._deployment_cache.clear()
    Bootloader._resolved_locations_cache.clear()
    Bootloader._app_features_cache.clear()
    yield


@pytest.fixture(scope="session", autouse=True)
def _staged_recipes_do_not_leak():
    """Remove staged recipes of earlier runs that were killed, and fail when this process leaves one in the tracked folder."""
    from app.tests import gate_stage

    gate_stage.remove_dead_leftovers()
    yield
    leaked = gate_stage.own_leftovers()
    for path in leaked:
        gate_stage.remove_path(path)
    assert not leaked, f"staged recipe files left in testing/recipes by this process: {[p.name for p in leaked]}"


@pytest.fixture(scope="session", autouse=True)
def _app_runs_this_checkouts_sources():
    """`create_app_fixture` starts the app with the environment of this process: give it this checkout's sources.

    Without it, in a git worktree the editable installs of the shared .venv make the app import the main checkout.
    """
    mp = pytest.MonkeyPatch()
    mp.setenv("PYTHONPATH", app_env()["PYTHONPATH"])
    yield
    mp.undo()


def empty_folder_inside(root, allowed_base) -> list[str]:
    """Empty `root` (its children only) and return the names removed, but only when `root` RESOLVES (symbolic links followed) to a place inside `allowed_base`.

    The guard is on the resolved path, so a link that points out of the test's own place (for example to a real user folder) is refused and that folder keeps its content; a child that is a
    link is removed as a link, never followed."""
    import shutil
    from pathlib import Path
    root = Path(root)
    removed = []
    if root.is_dir():
        real_root, real_base = root.resolve(), Path(allowed_base).resolve()
        assert real_base in real_root.parents, f"refusing to empty a folder outside {real_base}: {root} resolves to {real_root}"
        for child in sorted(real_root.iterdir()):
            removed.append(child.name)
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child)
            else:
                child.unlink()
    return removed


def _empty_sessions_folder() -> list[str]:
    """Remove the session folders of this test process's own user data (`tmpAI/browser_state/<worker>/user/SPARMVET-VIZ_APP/sessions`); returns the names removed.

    A session is a register of one recipe on one main data, so a leftover of an earlier module (a test that seeded one on the real data and did not delete it, or a run that was killed) makes a
    second session of the same recipe and data, and the session tests then fail on the leftovers and not on the code (found by the final review of S1, 2026-11-28). Test scratch only: the folder
    belongs to the test deployment generated above, never to a real one.
    """
    from app.src.bootloader import bootloader
    return empty_folder_inside(bootloader.get_app_folder("sessions"), REPO / "tmpAI" / "browser_state")


@pytest.fixture(scope="module", autouse=True)
def _browser_module_starts_and_ends_with_no_sessions(request):
    """A module that starts the app (`shiny_app`) starts from an empty sessions folder and leaves it empty, so that no session test depends on the leftovers of another."""
    uses_app = any("shiny_app" in item.fixturenames for item in request.session.items if getattr(item, "module", None) is request.module)
    if uses_app:
        _empty_sessions_folder()
    yield
    if uses_app:
        _empty_sessions_folder()


@pytest.fixture()
def no_stored_sessions():
    """Opt-in, per test: empty the sessions folder of the test user data AFTER the module's app has started and before the test body.

    The module-level fixture above runs before the app starts, and the app can write a register of its own for the default recipe after that
    (found 2026-12-04: two sessions of one template and data, 3 s apart, the test's seed and the app's, and the app refuses to run two, D-0999).
    Not autouse: a module whose page stays open across tests (module-scoped `page` fixtures) must keep the session its live page works on.
    A test file that seeds a session of the open recipe uses it (`pytestmark = pytest.mark.usefixtures("no_stored_sessions")`)."""
    _empty_sessions_folder()
    yield


shiny_app = create_app_fixture(str(APP_PATH), scope="module")


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


def _keep_requests(page) -> None:
    """Keep the last requests, failed requests and downloads of a page, with their times, for the report of a failed test (`pytest_runtest_makereport`)."""
    seen = deque(maxlen=60)
    page.sparmvet_seen = seen
    for event, text in (("request", lambda r: f"{r.method} {r.url}"), ("requestfailed", lambda r: f"FAILED {r.url}: {r.failure}"),
                        ("download", lambda d: f"DOWNLOAD {d.suggested_filename} {d.url}")):
        page.on(event, lambda item, text=text: seen.append(f"{time.strftime('%H:%M:%S')} {text(item)}"))


_EXPORT_BUTTON = "() => { const b = document.getElementById('export_bundle_download'); return b ? b.outerHTML : '(no Export button on the page)'; }"


@pytest.fixture(scope="module")
def page(browser, request):
    """A page of the module. W4b: it answers "Continue" to the question asked before the first run on a template's example data (`example_data_page`), unless the module
    tests that question itself (`ANSWERS_THE_EXAMPLE_DATA_QUESTION = True`)."""
    from app.tests.example_data_page import MODULE_FLAG, SESSION_LIST_FLAG, auto_continue
    page = browser.new_page()
    _keep_requests(page)
    if not getattr(request.module, MODULE_FLAG, False):
        auto_continue(page, sessions=not getattr(request.module, SESSION_LIST_FLAG, False))
    yield page
    page.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Put into the report of a failed browser test what the app and the page did: the tail of the app's output (the fixture `shiny_app`, or the `server.log`
    of an app the test started in its `tmp_path`), the state of the Export button and the last requests of the page.

    `create_app_fixture` only logs the app output once, at fixture teardown, so a failure report never shows what the
    server did at that moment (error or nothing). A flaky failure must show which of the two it was.
    """
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    app = item.funcargs.get("shiny_app")
    if app is not None:
        for name in ("stdout", "stderr"):
            stream = getattr(app, name, None)
            lines = list(getattr(stream, "_lines", []))
            report.sections.append((f"app {name} (last 40 lines)", "".join(lines[-40:]) or "(no output)"))
    folder = item.funcargs.get("tmp_path")
    if folder is not None and (folder / "server.log").is_file():
        lines = (folder / "server.log").read_text(encoding="utf-8", errors="replace").splitlines()
        report.sections.append(("app server.log (last 80 lines)", "\n".join(lines[-80:]) or "(no output)"))
    page = item.funcargs.get("page")
    seen = getattr(page, "sparmvet_seen", None)
    if seen is not None:
        report.sections.append(("page requests (last 60)", "\n".join(seen) or "(none)"))
        try:
            state = page.evaluate(_EXPORT_BUTTON)
        except Exception as error:      # the page is closed or gone: that is part of the report, not a second failure
            state = f"(the page could not be read: {error})"
        report.sections.append(("Export button", state))
