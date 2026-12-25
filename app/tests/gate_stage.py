"""Staging for the browser tests of the HOME load gate (GATE-GAP-1): a staged copy of a shipped recipe, a running app, breaks and repairs.

The copy is `zz_gg` in a work folder of its own under the folder `gate_stage` of this process (`conftest.own_run_folder`, removed at its end) in a subfolder with a unique name (recipes, data, cache and
user data, and a deployment file that points at them); the app is started on that deployment. No tracked folder is written, so
a test that lists `testing/data` or `config/` in parallel never sees it. The folder is removed at the end.
One exception, forced by the app: Blueprint lists its recipes from `testing/recipes` of the working
folder and ignores the deployment's recipes location, so a test that drives Blueprint (`blueprint=True`) must put the staged
RECIPE there; only its recipe files go there (its data, cache and user data stay in the work folder) and they are removed at the end.
Its `info.ui_label` is unique, so a test can see whether anything of the recipe is still on the page.
"""
import contextlib
import os
import re
import shutil
import socket
import subprocess
import time
import urllib.request
import uuid
from pathlib import Path

import yaml

from app.tests.conftest import own_run_folder
from app.tests.fresh_user_data import ONE_USER
from app.tests.subprocess_env import app_command, app_env

REPO = Path(__file__).resolve().parents[2]
PIPELINES = REPO / "testing" / "recipes"
# where a Blueprint stage is written and looked for: the shipped folder (Blueprint reads only that one); the test of the staging logic points it at a tmp folder so that no file of it is visible to a test that globs the shipped folder
STAGE_DIR = PIPELINES
TEST_DATA = REPO / "testing" / "data"


def shipped_recipe_raw(recipe_id: str = "1_test_data_ST22_dummy") -> dict:
    """A shipped pipeline recipe read as plain data with its `!include` files resolved, for a test that derives a number (plots, tables, ids) from the recipe and the raw files
    instead of writing a count by hand that the next edit of the recipe makes wrong. Reads the recipe with yaml only, never through the app."""
    class _Loader(yaml.SafeLoader):
        pass
    _Loader.add_constructor("!include", lambda loader, node: yaml.load((PIPELINES / loader.construct_scalar(node)).read_text(encoding="utf-8"), _Loader))
    return yaml.load((PIPELINES / f"{recipe_id}.yaml").read_text(encoding="utf-8"), _Loader)


def shipped_plots_with_own_tier3(recipe_id: str = "1_test_data_ST22_dummy") -> list:
    """The ids of the plots whose entry writes tier-3 steps: the only plots that have a `T3_data_<plot>.tsv` in an export that audited nothing (D-0623, D-0343)."""
    return sorted(plot for group in shipped_recipe_raw(recipe_id)["analysis_groups"].values() for plot, entry in group["plots"].items()
                  if (entry.get("tier3") or {}).get("steps"))


def shipped_plot_ids(recipe_id: str = "1_test_data_ST22_dummy") -> list:
    """The ids of every plot of the recipe: each has a `T3_data_<plot>.tsv` in an export (D-1269)."""
    return sorted(plot for group in shipped_recipe_raw(recipe_id)["analysis_groups"].values() for plot in group["plots"])


def shipped_plot_count(recipe_id: str = "1_test_data_ST22_dummy") -> int:
    return sum(len(group["plots"]) for group in shipped_recipe_raw(recipe_id)["analysis_groups"].values())
SOURCE = "1_test_data_ST22_dummy"
STAGE_PREFIX = "zz_gg"                 # short on purpose: the staged recipe id is `<prefix>_p<pid>_<8 hex>` and the demo recipe sits 4 characters under the path budget of D-1117 (120), so the id may be at most 26 characters
# the staged name carries the pid of the process that owns it: `zz_gg_p<pid>_<hex>`; set by stage()
STAGE = STAGE_PREFIX
OTHER = "zz_gate_gap_other"
LABEL = "ZZ Gate Gap Stage Label"
LABEL_OF_SOURCE = "ST22 Dummy Dataset"
WORK_ROOT = own_run_folder("gate_stage")

# set by stage(): the work folder of the running app and the fragment a test breaks (one app per process at a time)
WORK: Path | None = None
FRAGMENT: Path | None = None


def stage(blueprint: bool = False, deployment_extra: dict | None = None) -> Path:
    """Build the staged recipe, its data and a deployment of their own in a new folder under tmpAI; returns the deployment file."""
    global WORK, FRAGMENT, STAGE
    STAGE = f"{STAGE_PREFIX}_p{os.getpid()}_{uuid.uuid4().hex[:8]}"
    WORK = WORK_ROOT / uuid.uuid4().hex[:12]
    recipes, data = (STAGE_DIR if blueprint else WORK / "recipes"), WORK / "data"
    WORK.mkdir(parents=True)
    recipes.mkdir(exist_ok=True)
    shutil.copytree(PIPELINES / SOURCE, recipes / STAGE)
    shutil.copytree(TEST_DATA / SOURCE, data / STAGE)
    rel_data = "./" + os.path.relpath(data, REPO)
    text = (PIPELINES / f"{SOURCE}.yaml").read_text()
    text = text.replace(f"./testing/data/{SOURCE}/", f"{rel_data}/{STAGE}/")
    text = text.replace(f"{SOURCE}/", f"{STAGE}/")
    text = text.replace(f"id: {SOURCE}", f"id: {STAGE}", 1).replace(f"ui_label: {LABEL_OF_SOURCE}", f"ui_label: {LABEL}", 1)
    (recipes / f"{STAGE}.yaml").write_text(text)
    # W5 (D-0967): the recipe names no data file; its example-data file lists the staged data, relative to the recipe's folder (D-1148)
    listing = (PIPELINES / f"{SOURCE}.data.yaml").read_text().replace(f"../data/{SOURCE}/", f"{Path(os.path.relpath(data, recipes)).as_posix()}/{STAGE}/")
    listing = listing.replace("../../config/", Path(os.path.relpath(REPO / "config", recipes)).as_posix() + "/")      # the references stay where they are in the project
    (recipes / f"{STAGE}.data.yaml").write_text(listing.replace(f"recipe_id: {SOURCE}\n", f"recipe_id: {STAGE}\n", 1))
    if not blueprint:
        # a second, healthy recipe: when the open one is dropped by the gate, HOME shows another (the shipped folder has many)
        shutil.copytree(PIPELINES / SOURCE, recipes / OTHER)
        other = (PIPELINES / f"{SOURCE}.yaml").read_text()
        other = other.replace(f"{SOURCE}/", f"{OTHER}/").replace(f"id: {SOURCE}", f"id: {OTHER}", 1)
        (recipes / f"{OTHER}.yaml").write_text(other)
        (recipes / f"{OTHER}.data.yaml").write_text(listing.replace(f"recipe_id: {SOURCE}\n", f"recipe_id: {OTHER}\n", 1))
    FRAGMENT = recipes / STAGE / "wrangling" / "MLST_wrangling.yaml"
    locations = {"data_analysis_recipes": str(recipes),
                 "user_data": str(WORK / "user"), "gallery": str(REPO / "assets" / "gallery_data")}
    for key in ("user_data",):
        Path(locations[key]).mkdir()
    deployment = WORK / "deployment.yaml"
    deployment.write_text(yaml.safe_dump({"deployment_type": "filesystem", "locations": locations,
                                          "default_data_analysis_recipe": STAGE, "default_app_features": "qa", **ONE_USER, **(deployment_extra or {})}), encoding="utf-8")
    return deployment


_OWNED = re.compile(rf"^{STAGE_PREFIX}_p(\d+)_[0-9a-f]+(\.data)?(\.yaml)?$")      # the recipe, its folder and its example-data file (W5)


def remove_path(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path, ignore_errors=True)
    else:
        path.unlink(missing_ok=True)


def _staged(owner_filter) -> list[Path]:
    found = []
    for path in sorted(STAGE_DIR.glob(f"{STAGE_PREFIX}_p*")):
        match = _OWNED.match(path.name)
        if match and owner_filter(int(match.group(1))):
            found.append(path)
    return found


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def own_leftovers() -> list[Path]:
    """Staged recipe files of this process that are still in the shipped recipe folder."""
    return _staged(lambda pid: pid == os.getpid())


def remove_dead_leftovers() -> list[Path]:
    """Remove staged recipes of earlier runs whose owning process is gone; those of a live process are never touched."""
    dead = _staged(lambda pid: not _alive(pid))
    for path in dead:
        remove_path(path)
    return dead


def unstage_recipes():
    """Remove this process's staged recipe from the shipped recipe folder (only the Blueprint mode puts one there)."""
    shutil.rmtree(STAGE_DIR / STAGE, ignore_errors=True)
    (STAGE_DIR / f"{STAGE}.yaml").unlink(missing_ok=True)
    (STAGE_DIR / f"{STAGE}.data.yaml").unlink(missing_ok=True)      # its example-data file (W5)


def unstage():
    unstage_recipes()
    if WORK is not None:
        shutil.rmtree(WORK, ignore_errors=True)


def break_on_disk(kind: str) -> str:
    """Break the staged recipe behind the app's back; returns the text to restore with `repair`."""
    good = FRAGMENT.read_text()
    if kind == "missing_include":
        FRAGMENT.unlink()
    elif kind == "yaml_syntax":
        FRAGMENT.write_text(good + "\n  - [unclosed: {\n")
    elif kind == "unknown_action":
        FRAGMENT.write_text(good.replace("action: polars_fill_null", "action: zz_nope"))
    else:
        raise ValueError(kind)
    return good


def repair(good: str):
    FRAGMENT.write_text(good)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def running_app(tmp_path, features: str = "qa", recipe: str | None = None, blueprint: bool = False, deployment_extra: dict | None = None,
                command=app_command, env_extra: dict | None = None):
    """The app on the staged recipe (named by SPARMVET_DATA_ANALYSIS_RECIPE); yields (url, log path). Always removes its work folder.
    `deployment_extra` adds keys to the deployment file (for example `{"branding": {"show_recipe_name": False}}`). `command(port)` is what starts the app
    (default: `shiny run`) and `env_extra` adds environment variables of that process."""
    deployment = stage(blueprint, deployment_extra)
    recipe = recipe or STAGE
    log = tmp_path / "server.log"
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES=features, SPARMVET_DATA_ANALYSIS_RECIPE=recipe, SPARMVET_DEPLOYMENT=str(deployment), **(env_extra or {}))
    try:
        with open(log, "w") as out:
            proc = subprocess.Popen(command(port),
                                    cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
            try:
                url = f"http://127.0.0.1:{port}/"
                for _ in range(90):
                    try:
                        urllib.request.urlopen(url, timeout=2)
                        break
                    except Exception:
                        time.sleep(1)
                yield url, log
            finally:
                proc.terminate()
                proc.wait(timeout=30)
    finally:
        unstage()


def wait_shiny(page, timeout: int = 20_000) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=timeout)


def selector_options(page) -> list[str]:
    return page.evaluate("() => Array.from(document.querySelectorAll('#data_analysis_recipe_id option')).map(o => o.value)")


def selector_value(page):
    return page.evaluate("() => (document.querySelector('#data_analysis_recipe_id') || {}).value")


def theater_shows_content_of_a_recipe(page) -> dict:
    """What of a recipe is on the page: group tabs, tables, plots (the theater, not the sidebar)."""
    return page.evaluate("""() => ({
        tabs: document.querySelectorAll('#dynamic_tabs .nav-link').length,
        tables: document.querySelectorAll('#dynamic_tabs table, #dynamic_tabs .shiny-data-grid').length,
        plots: document.querySelectorAll('#dynamic_tabs img, #dynamic_tabs svg.main-svg, #dynamic_tabs .shiny-plot-output').length,
    })""")


SERVER_ERRORS = ("Exception in ASGI application", "SystemExit", "Unhandled error")


def server_errors(log: Path) -> list[str]:
    return [m for m in SERVER_ERRORS if m in log.read_text()]
