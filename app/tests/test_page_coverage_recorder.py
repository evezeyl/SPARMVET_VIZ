"""The recorder of page functions (`assets/scripts/selection_hook/page_coverage.py`) and the map run that uses it, with a real Chromium on made-up pages (ledger D-1937).

# @deps
# consumes: assets/scripts/selection_hook/page_coverage.py, assets/scripts/build_browser_map.py, assets/scripts/select_browser_tests.py
# doc: .claude/rules/rules_verification_testing.md#8
# @end_deps

Proved: a page script is placed by its content however the page got it; what cannot be placed, a popup, a crashed page, a page with an open dialog or an endless script, a
page closed without a read and a reload by the page mark the record, and none of them hangs or changes the test; the map run loads the recorder, ends a file over its time
limit with its own processes only, and writes the map after every file, beside the older one until the run has finished.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_page_coverage_recorder.py -q
"""
import importlib.util
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

pytest.importorskip("playwright")           # this file drives a browser: `list_browser_tests.py` puts it in the browser list

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "assets" / "scripts"
JS = "app/src/www/s.js"
SCRIPT = """(function () {
  window.early = function () { return "the first of the marker functions"; };
  window.late = function () { return "the second of the marker functions"; };
  window.never = function () { return "the third of the marker functions"; };
})();
"""


def load(name, folder=SCRIPTS):
    spec = importlib.util.spec_from_file_location(name, folder / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# A test program: the page script reaches the page in the way HOW names; CASE names what else happens.
PROGRAM = '''
import os
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright

SCRIPT = Path(__file__).resolve().parent / "app/src/www/s.js"
CASE = os.environ.get("CASE", "plain")


def serve(route):
    url = route.request.url
    if ".js" in url:
        body = "window.other = function () {}; other();" if "other" in url else SCRIPT.read_text()
        return route.fulfill(body=body, content_type="application/javascript")
    route.fulfill(body="<p>x</p>", content_type="text/html")


@pytest.fixture
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        if CASE != "left_open":
            b.close()


def test_x(browser):
    page = browser.new_page()
    page.route("**/*", serve)
    page.goto("http://x.test/")
    how = os.environ.get("HOW", "url")
    if how == "url":
        page.add_script_tag(url="/s.js?v=1")
    elif how == "include_js":
        page.add_script_tag(url="/lib/include-js-abc-0.0/s.js")
    elif how == "path":
        page.add_script_tag(path=str(SCRIPT))
    elif how == "inline":
        page.set_content("<script>" + SCRIPT.read_text() + "</script>")
    page.wait_for_function("!!window.early")
    page.evaluate("early()")
    if CASE == "reload":
        page.reload()
        page.add_script_tag(url="/s.js?v=1")
        page.wait_for_function("!!window.late")
    page.evaluate("late()")
    if CASE == "self_reload":
        with page.expect_navigation():
            page.evaluate("setTimeout(() => location.reload(), 10)")
    elif CASE == "other_script":
        page.add_script_tag(url="/other.js")
    elif CASE == "changed_copy":
        page.set_content("<script>" + SCRIPT.read_text().replace("(function () {", "(function () { var z = 1;") + "</script>")
    elif CASE == "popup":
        with page.expect_popup():
            page.evaluate("window.open('about:blank'); 0")
    elif CASE == "dialog":
        page.on("dialog", lambda d: None)
        page.evaluate("setTimeout(() => alert(1), 0)")
        page.wait_for_event("dialog")
    elif CASE == "crash":
        with pytest.raises(Exception):
            page.goto("chrome://crash")
    elif CASE == "busy":
        page.evaluate("setTimeout(() => { for (;;) {} }, 0)")
        page.wait_for_timeout(200)
    elif CASE == "page_close":
        page.close()
    elif CASE == "closed_another_way":
        page._sync(page._impl_obj.close(None, None))       # a close that does not pass through the recorder
'''


def project(tmp_path):
    root = tmp_path / "p"
    (root / "app/src/www").mkdir(parents=True)
    (root / JS).write_text(SCRIPT)
    (root / "test_t_browser.py").write_text(PROGRAM)
    return root


def recorded(tmp_path, case="plain", how="url"):
    """(the record of one run of the test program under the recorder, as the map run reads it: functions that ran, the problems)."""
    root, out = project(tmp_path), tmp_path / "out"
    out.mkdir()
    env = {**os.environ, "PYTHONPATH": str(SCRIPTS / "selection_hook"), "SPARMVET_SELECTION_DIR": str(out), "SPARMVET_SELECTION_ROOT": str(root),
           "SPARMVET_SELECTION_CALL_SECONDS": "3", "CASE": case, "HOW": how}
    env.pop("COVERAGE_PROCESS_START", None)
    done = subprocess.run([sys.executable, "-m", "pytest", "test_t_browser.py", "-q", "-p", "page_coverage", "-p", "no:cacheprovider", "--rootdir", str(root)],
                          env=env, capture_output=True, text=True, cwd=root, timeout=90)
    assert done.returncode == 0, done.stdout + done.stderr
    data = json.loads(next(out.glob("js.*.json")).read_text())
    return len(data["ran"].get(JS, [])), data["problems"], data


@pytest.mark.parametrize("how", ["url", "include_js", "path", "inline"])
def test_a_page_script_is_placed_however_the_page_got_it(tmp_path, how):
    ran, problems, data = recorded(tmp_path, how=how)
    assert problems == [] and ran == 3 and len(data["all"][JS]) == 4            # the shell, early, late; never did not run
    lines = load("selection_page").function_lines(SCRIPT, data["ran"][JS])
    assert lines == [[1, 5], [2, 2], [3, 3]]


@pytest.mark.parametrize("case", ["reload", "page_close", "left_open"])
def test_what_ran_is_kept_across_a_reload_a_close_and_a_browser_nobody_closed(tmp_path, case):
    ran, problems, _ = recorded(tmp_path, case)
    assert ran == 3
    assert problems == [] if case != "left_open" else all("closed without" in p for p in problems)


@pytest.mark.parametrize("case,said", [("self_reload", "loaded by something"), ("other_script", "not a script of"), ("changed_copy", "not a script of"),
                                       ("popup", "popup"), ("closed_another_way", "closed without"), ("dialog", "could not be read"), ("crash", "crashed"),
                                       ("busy", "could not be read")])
def test_what_the_recorder_cannot_see_marks_the_record_and_never_hangs_the_test(tmp_path, case, said):
    started = time.time()
    _, problems, _ = recorded(tmp_path, case)
    assert any(said in p for p in problems), problems
    assert time.time() - started < 60


def test_a_recorder_that_cannot_start_says_so(monkeypatch):
    hook = load("page_coverage", SCRIPTS / "selection_hook")

    class Context:
        _impl_obj = None

    class Page:
        context = Context()
    hook._start(Page())
    assert any("could not be started" in p for p in hook.record()["problems"]) and hook.record()["pages"] == 0


# ---------------------------------------------------------------- the map run

def git_project(tmp_path, tests):
    root = tmp_path / "p"
    (root / "app/src/www").mkdir(parents=True)
    (root / "app/tests").mkdir(parents=True)
    (root / JS).write_text(SCRIPT)
    (root / ".gitignore").write_text("tmpAI/\n__pycache__/\n")
    for name, text in tests.items():
        (root / name).write_text(text)
    for args in (["init", "-q", "-b", "dev"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "c"]):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    return root


GOOD = '''
from pathlib import Path
from playwright.sync_api import sync_playwright

def test_x():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content("<script>" + Path("app/src/www/s.js").read_text() + "</script>")
        page.evaluate("early()")
        browser.close()
'''
STUCK = '''
import subprocess, sys, time
from pathlib import Path

def test_x(page=None):
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(300)"], start_new_session=True)
    Path("tmpAI").mkdir(exist_ok=True)
    Path("tmpAI/child.pid").write_text(str(child.pid))
    time.sleep(300)
'''


@pytest.fixture
def coverage_package():
    pytest.importorskip("coverage")


def test_the_map_run_loads_the_recorder_and_keeps_what_ran(tmp_path, coverage_package):
    bmap = load("build_browser_map")
    root = git_project(tmp_path, {"app/tests/test_good_browser.py": GOOD})
    record = bmap.run_one(root, "app/tests/test_good_browser.py", tmp_path / "work", "qa", [])
    assert record["status"] == "passed" and len(record["js"][JS]) == 2 and len(record["js_functions"][JS]) == 4


def test_a_file_over_its_time_limit_is_ended_with_its_own_processes_and_the_map_is_kept(tmp_path, coverage_package, capsys):
    bmap = load("build_browser_map")
    bystander = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    root = git_project(tmp_path, {"app/tests/test_a_browser.py": GOOD, "app/tests/test_b_browser.py": STUCK})
    path = tmp_path / "map.json"
    try:
        started = time.time()
        code = bmap.main(["--project-root", str(root), "--map", str(path), "--work-dir", str(tmp_path / "work"), "--file-timeout", "20"])
        assert code == 1 and time.time() - started < 80
        assert "FAILED app/tests/test_b_browser.py" in capsys.readouterr().out
        data = json.loads(path.read_text())
        assert not (tmp_path / "map.unfinished.json").exists()
        assert data["unfinished"] is False and "over the time limit" in data["tests"]["app/tests/test_b_browser.py"]["status"]
        assert data["tests"]["app/tests/test_a_browser.py"]["status"] == "passed"
        child = int((root / "tmpAI/child.pid").read_text())
        time.sleep(1)
        assert not bmap.alive(child) and bystander.poll() is None
    finally:
        bystander.kill()
        bystander.wait()


def test_a_map_of_a_run_that_stopped_holds_what_finished_and_selects_the_whole_list(tmp_path, coverage_package, monkeypatch):
    bmap, sel = load("build_browser_map"), load("select_browser_tests")
    root = git_project(tmp_path, {"app/tests/test_a_browser.py": GOOD, "app/tests/test_b_browser.py": STUCK})
    path = tmp_path / "map.json"
    path.write_text("the older map")
    real = bmap.run_one

    def stop_at_the_second(r, test_file, *args):
        if test_file.endswith("b_browser.py"):
            raise KeyboardInterrupt
        return real(r, test_file, *args)
    monkeypatch.setattr(bmap, "run_one", stop_at_the_second)
    with pytest.raises(KeyboardInterrupt):
        bmap.main(["--project-root", str(root), "--map", str(path), "--work-dir", str(tmp_path / "work")])
    assert path.read_text() == "the older map"
    data = json.loads((tmp_path / "map.unfinished.json").read_text())
    assert data["unfinished"] is True and list(data["tests"]) == ["app/tests/test_a_browser.py"]
    assert "did not finish" in sel.map_problem(data, root, "HEAD", 7, datetime.now(timezone.utc))
