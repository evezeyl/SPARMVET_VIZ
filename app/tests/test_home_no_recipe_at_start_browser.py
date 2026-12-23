"""HOME opens with NO recipe chosen when it must (D2, ledger D-0741), and a recipe whose data is missing or wrong stays in the list and says which file (D-0760, D-0763, D-0764; no periodic check, D-0768).

Browser test (about 1 to 2 minutes). Each test starts its own app with its own deployment, so that no default recipe is named unless the test says so
(the deployment the other browser tests share names one, `conftest._own_state_deployment`).

What the design expects (Eve's rule, written before the run):
1. recipe selector visible, nothing named: the selector shows the empty choice with its prompt, the centre says one plain line, NOTHING is built
   (the folder of the stored tables stays empty); choosing a recipe opens it.
2. a recipe named by the run: it opens first, and the empty choice is still in the selector (D-0765).
3. a listed recipe whose data is missing: chosen, the centre says which file is missing; the data appears and NOTHING happens by itself (no poll); the user goes
   back to the empty choice, chooses the recipe again, and it opens.
4. a listed recipe with a wrong file: the centre reports the file (which, what is wrong), never "recipe refused".
5. a named recipe that has a bug: HOME opens on the empty choice and shows the error of the named recipe; no other recipe is opened.
"""
import os
import shutil
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

from app.tests.conftest import own_run_folder
import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.subprocess_env import app_command, app_env
from app.tests.tiny_recipe import tiny_recipe, write_tiny

REPO = Path(__file__).resolve().parents[2]
SERVER_ERRORS = ("Unhandled error", "Traceback", "ReactiveWarning")
SELECTOR = "#data_analysis_recipe_id"
PROMPT = "Choose a data analysis template"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _deployment(tmp_path: Path, recipes_dir: str, **extra) -> tuple[Path, Path]:
    user = tmp_path / "user"
    user.mkdir(exist_ok=True)
    # a copy of the gallery folder (the app rewrites its index at start; a test must not change a tracked file); the folder keeps its name
    gallery = tmp_path / "gallery_data"
    if not gallery.exists():
        shutil.copytree(REPO / "assets" / "gallery_data", gallery)
    body = {
        "deployment_type": "filesystem",
        "default_app_features": "qa",
        # Rule 8 (D-1157): a missing `users` line counts as many, and the developer app features allow the Claude login, so the app is refused at start
        "users": "one",
        "locations": {"data_analysis_recipes": recipes_dir, "user_data": str(user), "gallery": str(gallery)},
        **extra,
    }
    path = tmp_path / "dep.yaml"
    path.write_text(yaml.safe_dump(body))
    return path, user


class _App:
    def __init__(self, dep: Path, tmp_path: Path, **env):
        self.log = tmp_path / "server.log"
        self.port = _free_port()
        # the variables of the launch are set EXPLICITLY: the recipe name of the environment of a run of the suite is not inherited
        self.env = app_env(SPARMVET_APP_FEATURES="qa", SPARMVET_DEPLOYMENT=str(dep), **env)
        if "SPARMVET_DATA_ANALYSIS_RECIPE" not in env:
            self.env.pop("SPARMVET_DATA_ANALYSIS_RECIPE", None)

    def __enter__(self):
        self.out = open(self.log, "w")
        self.proc = subprocess.Popen(app_command(self.port), cwd=REPO, env=self.env, stdout=self.out, stderr=subprocess.STDOUT)
        self.url = f"http://127.0.0.1:{self.port}/"
        for _ in range(90):
            try:
                urllib.request.urlopen(self.url, timeout=2)
                break
            except Exception:
                time.sleep(1)
        return self

    def __exit__(self, *exc):
        self.proc.terminate()
        self.proc.wait(timeout=30)
        self.out.close()


def _options(page: Page) -> list[tuple[str, str]]:
    return page.evaluate(f"() => Array.from(document.querySelectorAll('{SELECTOR} option')).map(o => [o.value, o.textContent.trim()])")


def _open_recipes_panel(page: Page) -> None:
    page.wait_for_selector(SELECTOR, state="attached", timeout=40_000)


def _no_server_errors(app: _App) -> None:
    text = app.log.read_text()
    assert not any(marker in text for marker in SERVER_ERRORS), text[-1500:]


def _tables_built(user: Path) -> list[Path]:
    return [p for p in (user / "SPARMVET-VIZ_APP" / "tables").rglob("*") if p.is_file()] if (user / "SPARMVET-VIZ_APP" / "tables").exists() else []


def test_selector_visible_and_nothing_named_starts_with_no_recipe_and_builds_nothing(page: Page, tmp_path):
    dep, user = _deployment(tmp_path, "testing/recipes/")
    with _App(dep, tmp_path) as app:
        page.goto(app.url)
        _open_recipes_panel(page)
        options = _options(page)
        assert options[0] == ["", PROMPT], options                     # the empty choice with its prompt comes first
        assert page.evaluate(f"() => document.querySelector('{SELECTOR}').value") == ""
        expect(page.locator("#home_no_recipe_chosen")).to_be_visible(timeout=20_000)
        expect(page.locator("#home_no_recipe_chosen")).to_contain_text("No data analysis template is chosen yet")
        assert page.locator(".nav-link:has-text('Quality Control')").count() == 0   # no recipe content
        time.sleep(5)                                                  # long enough for an opening to start if one were going to
        assert _tables_built(user) == [], "nothing may be built or read before the user chooses"
        # choosing a recipe opens it
        page.select_option(SELECTOR, "1_test_data_ST22_dummy")
        expect(page.locator(".nav-link:has-text('Quality Control')").first).to_be_visible(timeout=180_000)
        expect(page.locator("#home_no_recipe_chosen")).to_have_count(0)
        assert _tables_built(user), "choosing the recipe builds its tables"
        _no_server_errors(app)


def test_a_recipe_named_by_the_run_opens_first_and_the_empty_choice_is_still_in_the_selector(page: Page, tmp_path):
    dep, user = _deployment(tmp_path, "testing/recipes/")
    with _App(dep, tmp_path, SPARMVET_DATA_ANALYSIS_RECIPE="1_test_data_ST22_dummy") as app:
        page.goto(app.url)
        _open_recipes_panel(page)
        assert _options(page)[0] == ["", PROMPT], _options(page)               # D-0765: always there
        assert page.evaluate(f"() => document.querySelector('{SELECTOR}').value") == "1_test_data_ST22_dummy"
        expect(page.locator(".nav-link:has-text('Quality Control')").first).to_be_visible(timeout=180_000)
        page.select_option(SELECTOR, "")                                        # the user can go back to the empty choice
        expect(page.locator("#home_no_recipe_chosen")).to_be_visible(timeout=30_000)
        _no_server_errors(app)


def test_a_recipe_without_its_data_names_the_missing_file_and_opens_only_when_the_user_chooses_it_again(page: Page, tmp_path):
    data_dir = own_run_folder("d1_browser") / tmp_path.name
    data_dir.mkdir(parents=True)
    data = data_dir / "A.tsv"
    recipes = tmp_path / "recipes"
    recipes.mkdir()
    write_tiny(recipes, tiny_recipe("late_data"), data_path="./" + os.path.relpath(data, REPO))
    dep, user = _deployment(tmp_path, str(recipes) + "/")
    try:
        with _App(dep, tmp_path) as app:
            page.goto(app.url)
            _open_recipes_panel(page)
            assert ["late_data", "late_data"] in [list(o) for o in _options(page)]      # listed although its data is not there
            page.select_option(SELECTOR, "late_data")
            waiting = page.locator("#home_recipe_waiting_data")
            expect(waiting).to_be_visible(timeout=30_000)
            expect(waiting).to_contain_text("The table 'A'")                            # which table (W4b: a template reads only the session; it names no file place)
            expect(waiting).to_contain_text("has no data file in this session yet")     # what is missing
            expect(waiting).to_contain_text("Upload a file for each in the Data Import panel")   # the way out
            expect(waiting).not_to_contain_text("by itself")
            assert _tables_built(user) == []
            shutil.copy(REPO / "testing" / "data" / "tiny" / "A.tsv", data)            # the data appears: no poll, nothing happens by itself
            time.sleep(6)
            expect(page.locator("#home_recipe_waiting_data")).to_be_visible()
            assert _tables_built(user) == []
            page.select_option(SELECTOR, "")                                            # back to the empty choice (D-0765) ...
            expect(page.locator("#home_no_recipe_chosen")).to_be_visible(timeout=30_000)
            page.select_option(SELECTOR, "late_data")                                   # ... and the recipe is chosen again: the data is checked now (D-0768)
            expect(page.locator("#dynamic_tabs .nav-link:has-text('G')").first).to_be_visible(timeout=120_000)
            expect(page.locator("#home_recipe_waiting_data")).to_have_count(0)
            _no_server_errors(app)
    finally:
        shutil.rmtree(data_dir, ignore_errors=True)


def test_a_wrong_file_is_reported_as_a_problem_of_the_file_and_the_recipe_stays_listed(page: Page, tmp_path):
    data_dir = own_run_folder("d1_browser") / tmp_path.name
    data_dir.mkdir(parents=True)
    data = data_dir / "A.tsv"
    data.write_text("not_the_column\nx\n")
    recipes = tmp_path / "recipes"
    recipes.mkdir()
    write_tiny(recipes, tiny_recipe("wrong_data"), data_path="./" + os.path.relpath(data, REPO))
    dep, user = _deployment(tmp_path, str(recipes) + "/")
    try:
        with _App(dep, tmp_path) as app:
            page.goto(app.url)
            _open_recipes_panel(page)
            assert ["wrong_data", "wrong_data"] in [list(o) for o in _options(page)]
            page.select_option(SELECTOR, "wrong_data")
            report = page.locator("#home_recipe_waiting_data")
            expect(report).to_be_visible(timeout=30_000)
            expect(report).to_contain_text("'A.tsv'")                                    # which file
            expect(report).to_contain_text("is refused")                                  # the FILE is refused ...
            expect(report).to_contain_text("not found")                                   # ... and what is wrong with it
            expect(report).to_contain_text("misspelt header")                             # and where to look
            body = page.locator("#dynamic_tabs").inner_text().lower()
            assert "recipe is refused" not in body and "not available" not in body
            assert ["wrong_data", "wrong_data"] in [list(o) for o in _options(page)]      # still in the list
            _no_server_errors(app)
    finally:
        shutil.rmtree(data_dir, ignore_errors=True)


def test_a_named_recipe_with_a_bug_opens_the_empty_choice_and_shows_its_error(page: Page, tmp_path):
    recipes = tmp_path / "recipes"
    recipes.mkdir()
    write_tiny(recipes, tiny_recipe("good_one"))
    (recipes / "buggy.yaml").write_text("id: buggy\n")                                  # its structure check fails
    dep, user = _deployment(tmp_path, str(recipes) + "/")
    with _App(dep, tmp_path, SPARMVET_DATA_ANALYSIS_RECIPE="buggy") as app:
        page.goto(app.url)
        _open_recipes_panel(page)
        assert page.evaluate(f"() => document.querySelector('{SELECTOR}').value") == ""      # no other recipe is opened for the user
        failure = page.locator("#home_named_recipe_failure")
        expect(failure).to_be_visible(timeout=30_000)
        expect(failure).to_contain_text("buggy")
        expect(failure).to_contain_text("failed its checks")
        assert "buggy" not in [value for value, _ in _options(page)]                        # not in the list
        assert page.locator("#dynamic_tabs .nav-link").count() == 0
        _no_server_errors(app)
