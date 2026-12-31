"""The selection of browser test files (`assets/scripts/select_browser_tests.py`) and the map recorder (`build_browser_map.py`, `selection_hook/sitecustomize.py`, `selection_hook/page_coverage.py`).

# @deps
# consumes: assets/scripts/select_browser_tests.py, assets/scripts/build_browser_map.py, assets/scripts/selection_hook/sitecustomize.py, assets/scripts/selection_hook/page_coverage.py, assets/scripts/selection_page.py, assets/scripts/list_browser_tests.py
# doc: .claude/rules/rules_verification_testing.md#8
# @end_deps

What is proved, on small made-up git repositories with a hand-written map (ledger D-0798; the rules are the module docstring of the script):
- the method: a change inside a function body selects only the tests that ran that function; a change at module level, in a signature, in a deleted file or in a file that also
  changed since the map was made selects every test that ran the file; a comment-only change selects nothing; a new plain function selects nothing (a changed call selects), a new
  decorated function or class selects the file's tests;
- the conservative rules: no map, a dirty map, an old map, a map of another format or of a commit that is not an ancestor give the WHOLE list; a changed browser test, a test not in the
  map and a test that was not clean in the map run are selected; the core files of the app select the whole list outside a function body; `conftest.py` and vendored web files select the whole list; page
  scripts, the style sheet and `pyproject.toml` (D-1937) select by page function, by paint-only change and by key, and the whole list whenever that cannot be told; a data file that nothing is known to read or name selects the whole list; documents select nothing; the smoke set is always in the list;
- the recorder: the hook writes the data files a process opened (and not the ones it wrote, or Python files), line ranges are exact, the recorder refuses a dirty checkout and a
  missing `coverage` with a plain message; a real run with `coverage` records the lines of a small program when `coverage` is installed.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_select_browser_tests.py -q
"""
import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "assets" / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


sel = load("select_browser_tests")
bmap = load("build_browser_map")

MODULE = """import os
X = 1

def a(x):
    return x + 1

def b(x):
    y = x * 2
    return y
"""
BROWSER = "def test_x(page):\n    pass\n"
TESTS = ["app/tests/test_one_browser.py", "app/tests/test_two_browser.py", "app/tests/test_three_browser.py"]
SMOKE_FILES = list(sel.SMOKE)


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout.strip()


def commit(cwd, files, message="c"):
    for name, text in files.items():
        path = cwd / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    git(cwd, "add", "-A")
    git(cwd, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", message)
    return git(cwd, "rev-parse", "HEAD")


def new_repo(tmp_path, extra=None):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "dev")
    files = {"app/modules/m.py": MODULE, **{t: BROWSER for t in TESTS + SMOKE_FILES}, **(extra or {})}
    return root, commit(root, files, "base")


def rec(files=None, reads=(), status="passed"):
    return {"status": status, "seconds": 1.0, "files": files or {}, "reads": list(reads)}


def make_map(commit_id, tests=None, **over):
    base_tests = {
        TESTS[0]: rec({"app/modules/m.py": [[1, 5]]}),                     # runs the import, X and function a
        TESTS[1]: rec({"app/modules/m.py": [[1, 2], [7, 9]]}),             # runs the import, X and function b
        TESTS[2]: rec({"app/modules/m.py": [[1, 2]]}),                     # imports it only
    }
    for f in SMOKE_FILES:
        base_tests[f] = rec()
    data = {"format": 1, "commit": commit_id, "dirty": False, "created": datetime.now(timezone.utc).isoformat(timespec="seconds"), "partial": False,
            "tests": tests if tests is not None else base_tests}
    data.update(over)
    return data


def run(root, base, head, data, drifted=()):
    changes = sel.changed_files(root, base, head)
    browser = sorted(str(p) for p in load("list_browser_tests").classify(root)[0])
    return sel.select(root, base, head, sel.Map(data) if data else None, browser, changes, set(drifted))


def chosen(res):
    return set(res.selected()) - set(SMOKE_FILES)


# ---------------------------------------------------------------- the method

def test_a_change_inside_a_function_body_selects_only_the_tests_that_ran_it(tmp_path):
    root, base = new_repo(tmp_path)
    head = commit(root, {"app/modules/m.py": MODULE.replace("return x + 1", "return x + 2")})
    assert chosen(run(root, base, head, make_map(base))) == {TESTS[0]}
    head2 = commit(root, {"app/modules/m.py": MODULE.replace("return x + 1", "return x + 2").replace("y = x * 2", "y = x * 3")})
    assert chosen(run(root, base, head2, make_map(base))) == {TESTS[0], TESTS[1]}


def test_a_change_at_module_level_selects_every_test_that_ran_the_file(tmp_path):
    root, base = new_repo(tmp_path)
    head = commit(root, {"app/modules/m.py": MODULE.replace("X = 1", "X = 2")})
    assert chosen(run(root, base, head, make_map(base))) == set(TESTS)


def test_a_changed_constant_selects_the_tests_that_ran_a_function_that_names_it(tmp_path):
    consts = "LIMIT = 3\nOTHER = 5\n\ndef use(x):\n    return x + LIMIT\n\ndef other(x):\n    return x + OTHER\n"
    root, base = new_repo(tmp_path, {"app/modules/k.py": consts, "app/modules/n.py": "from app.modules.k import LIMIT\n\ndef far(x):\n    return LIMIT * x\n"})
    data = make_map(base)
    data["tests"][TESTS[0]]["files"]["app/modules/k.py"] = [[1, 2], [4, 5]]                # ran `use`
    data["tests"][TESTS[1]]["files"]["app/modules/k.py"] = [[1, 2], [7, 8]]                # ran `other`
    data["tests"][TESTS[2]]["files"]["app/modules/n.py"] = [[1, 1], [3, 4]]                # ran `far`, which names LIMIT through an import
    data["tests"][TESTS[1]]["files"]["app/modules/n.py"] = [[1, 1]]                         # only imported it
    res = run(root, base, commit(root, {"app/modules/k.py": consts.replace("LIMIT = 3", "LIMIT = 4")}), data)
    assert chosen(res) == {TESTS[0], TESTS[2]}
    git(root, "reset", "-q", "--hard", base)
    assert chosen(run(root, base, commit(root, {"app/modules/k.py": consts.replace("OTHER = 5", "OTHER = 6")}), data)) == {TESTS[1]}


def test_a_changed_constant_nothing_else_names_or_used_at_module_level_or_renamed_on_import_is_not_placed(tmp_path):
    consts = "LIMIT = 3\nLONELY = 1\n\ndef use(x):\n    return x + LIMIT\n"
    root, base = new_repo(tmp_path, {"app/modules/k.py": consts, "app/modules/n.py": "from app.modules.k import LIMIT as CAP\nDOUBLE = [CAP, CAP]\n\ndef far(x):\n    return CAP * x\n"})
    data = make_map(base)
    data["tests"][TESTS[0]]["files"]["app/modules/k.py"] = [[1, 2], [4, 5]]
    data["tests"][TESTS[1]]["files"]["app/modules/k.py"] = [[1, 2]]
    data["tests"][TESTS[2]]["files"]["app/modules/n.py"] = [[1, 2]]
    res = run(root, base, commit(root, {"app/modules/k.py": consts.replace("LONELY = 1", "LONELY = 2")}), data)
    assert chosen(res) == {TESTS[0], TESTS[1]}                                             # named nowhere else: every test that ran k.py
    git(root, "reset", "-q", "--hard", base)
    res = run(root, base, commit(root, {"app/modules/k.py": consts.replace("LIMIT = 3", "LIMIT = 4")}), data)
    assert chosen(res) == {TESTS[0], TESTS[2]}                                             # `import ... as` is a module-level use of n.py


def test_a_constant_used_in_a_file_that_also_changed_since_the_map_selects_every_test_that_ran_that_file(tmp_path):
    consts = "LIMIT = 3\n\ndef use(x):\n    return x + LIMIT\n"
    root, base = new_repo(tmp_path, {"app/modules/k.py": consts, "app/modules/n.py": "from app.modules.k import LIMIT\n\ndef far(x):\n    return LIMIT * x\n"})
    data = make_map(base)
    data["tests"][TESTS[0]]["files"]["app/modules/k.py"] = [[1, 1], [3, 4]]
    data["tests"][TESTS[1]]["files"]["app/modules/n.py"] = [[1, 1]]                         # imported n.py only: not `far`
    head = commit(root, {"app/modules/k.py": consts.replace("LIMIT = 3", "LIMIT = 4")})
    assert chosen(run(root, base, head, data)) == {TESTS[0]}
    assert chosen(run(root, base, head, data, drifted={"app/modules/n.py"})) == {TESTS[0], TESTS[1]}   # its line numbers are not the map's


def test_a_constant_named_in_a_comment_or_a_docstring_or_a_plain_import_is_not_used_there(tmp_path):
    consts = "LIMIT = 3\n\ndef use(x):\n    return x + LIMIT\n"
    other = '"""Uses LIMIT from k."""\n# consumes: k.py (LIMIT)\nfrom app.modules.k import LIMIT\n\ndef far(x):\n    return x\n'
    root, base = new_repo(tmp_path, {"app/modules/k.py": consts, "app/modules/n.py": other})
    data = make_map(base)
    data["tests"][TESTS[0]]["files"]["app/modules/k.py"] = [[1, 1], [3, 4]]
    data["tests"][TESTS[1]]["files"]["app/modules/n.py"] = [[1, 5]]
    res = run(root, base, commit(root, {"app/modules/k.py": consts.replace("LIMIT = 3", "LIMIT = 4")}), data)
    assert chosen(res) == {TESTS[0]}                                    # n.py names it only in a docstring, a comment and an import


def test_a_new_constant_or_import_is_inert_but_a_call_or_a_clash_is_not(tmp_path):
    root, base = new_repo(tmp_path)
    for added, inert in (("NEW = 1\n", True), ("import json\n", True), ("from os import path as p\n", True), ("NEW = make()\n", False), ("X = 2\n", False),
                         ("from os import *\n", False), ("NEW = 1\nOTHER = 2\n", True), ("NEW = {'a': 1}\nx = NEW['a']\n", True), ("class C:\n    pass\n", False), ("print(1)\n", False)):
        head = commit(root, {"app/modules/m.py": MODULE.replace("\ndef a(x):", added + "\ndef a(x):")}, "n")
        got = chosen(run(root, base, head, make_map(base)))
        assert (got == set()) == inert, (added, got)
        git(root, "reset", "-q", "--hard", base)


def test_a_change_of_a_signature_is_placed_at_the_tests_that_ran_the_function(tmp_path):
    root, base = new_repo(tmp_path)
    head = commit(root, {"app/modules/m.py": MODULE.replace("def a(x):", "def a(x, z=0):")})
    assert chosen(run(root, base, head, make_map(base))) == {TESTS[0]}
    git(root, "reset", "-q", "--hard", base)
    both = commit(root, {"app/modules/m.py": MODULE.replace("def a(x):\n    return x + 1", "def a(x, z=0):\n    return x + 5")})
    assert chosen(run(root, base, both, make_map(base))) == {TESTS[0]}          # the header and the first body line in one hunk


def test_a_change_at_a_decorator_or_a_class_body_selects_every_test_that_ran_the_file(tmp_path):
    root, base = new_repo(tmp_path, {"app/modules/c.py": "import os\n\n@register\ndef f(x):\n    return x\n\nclass K:\n    LIMIT = 3\n\n    def g(self):\n        return self.LIMIT\n"})
    data = make_map(base)
    data["tests"][TESTS[0]]["files"]["app/modules/c.py"] = [[1, 5], [8, 11]]
    data["tests"][TESTS[1]]["files"]["app/modules/c.py"] = [[1, 1]]
    text = (root / "app/modules/c.py").read_text()
    for new in (text.replace("@register", "@register(1)"), text.replace("LIMIT = 3", "LIMIT = 4"), text.replace("def f(x):", "def f(x, y=1):")):
        head = commit(root, {"app/modules/c.py": new}, "c")
        assert chosen(run(root, base, head, data)) == {TESTS[0], TESTS[1]}, new      # a decorated signature, a class attribute: not placed
        git(root, "reset", "-q", "--hard", base)


def test_a_change_of_comments_or_layout_selects_nothing(tmp_path):
    root, base = new_repo(tmp_path)
    head = commit(root, {"app/modules/m.py": MODULE.replace("X = 1", "X = 1  # the first value\n\n").replace("y = x * 2", "y = (x *\n         2)")})
    res = run(root, base, head, make_map(base))
    assert chosen(res) == set() and any("only comments or layout" in n for n in res.notes)


DOC_SRC = ('"""Module doc one."""\nX = 1\n\nclass K:\n    """Class doc one."""\n    v = 1\n\n\ndef f():\n    """Func doc one."""\n    return 1\n')


def _doc_case(tmp_path, extra=None):
    root, base = new_repo(tmp_path, {"app/modules/d.py": DOC_SRC, **(extra or {})})
    data = make_map(base)
    data["tests"][TESTS[0]]["files"]["app/modules/d.py"] = [[1, 11]]
    return root, base, data


def test_a_change_wholly_inside_a_module_class_or_function_docstring_selects_nothing(tmp_path):
    root, base, data = _doc_case(tmp_path)
    for old in ("Module doc one.", "Class doc one.", "Func doc one."):
        head = commit(root, {"app/modules/d.py": DOC_SRC.replace(old, old.replace("one", "two"))}, "doc")
        res = run(root, base, head, data)
        assert chosen(res) == set() and any("only docstrings" in n for n in res.notes), old
        git(root, "reset", "-q", "--hard", base)


def test_a_change_of_code_and_docstring_together_selects_as_before(tmp_path):
    root, base, data = _doc_case(tmp_path)
    head = commit(root, {"app/modules/d.py": DOC_SRC.replace("Func doc one.", "Func doc two.").replace("return 1", "return 2")})
    assert chosen(run(root, base, head, data)) == {TESTS[0]}
    git(root, "reset", "-q", "--hard", base)
    head = commit(root, {"app/modules/d.py": DOC_SRC.replace("Module doc one.", "Module doc two.").replace("X = 1", "X = 2")})
    assert chosen(run(root, base, head, data)) == {TESTS[0]}          # a module-level change: every test that ran the file


def test_a_docstring_change_where_code_reads_docstrings_is_placed_as_code(tmp_path):
    reader = "def help_of(f):\n    return f.__doc__\n"
    root, base, data = _doc_case(tmp_path, {"app/modules/reader.py": reader})
    head = commit(root, {"app/modules/d.py": DOC_SRC.replace("Func doc one.", "Func doc two.")})
    res = run(root, base, head, data)
    assert chosen(res) == {TESTS[0]} and any("reads docstrings" in n for n in res.notes)


def test_a_new_plain_function_selects_nothing_but_a_decorated_one_or_a_class_selects_the_file(tmp_path):
    root, base = new_repo(tmp_path)
    plain = commit(root, {"app/modules/m.py": MODULE.replace("def b(x):", "def c(x):\n    return x\n\ndef b(x):")})
    res = run(root, base, plain, make_map(base))
    assert chosen(res) == set() and any("inert" in n for n in res.notes)
    for added in ("@register\ndef c(x):\n    return x\n", "class C:\n    pass\n", "def a(x):\n    return 0\n"):
        head = commit(root, {"app/modules/m.py": MODULE.replace("def b(x):", added + "\ndef b(x):")}, "again")
        assert chosen(run(root, base, head, make_map(base))) == set(TESTS), added
        git(root, "reset", "-q", "--hard", plain)


def test_a_deleted_file_selects_every_test_that_ran_it(tmp_path):
    root, base = new_repo(tmp_path)
    git(root, "rm", "-q", "app/modules/m.py")
    git(root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "rm")
    assert chosen(run(root, base, git(root, "rev-parse", "HEAD"), make_map(base))) == set(TESTS)


def test_a_file_that_also_changed_since_the_map_is_placed_at_file_level(tmp_path):
    root, base = new_repo(tmp_path)
    head = commit(root, {"app/modules/m.py": MODULE.replace("return x + 1", "return x + 2")})
    assert chosen(run(root, base, head, make_map(base), drifted={"app/modules/m.py"})) == set(TESTS)


def test_a_file_the_map_does_not_know_selects_the_tests_that_ran_its_folder(tmp_path):
    root, base = new_repo(tmp_path)
    head = commit(root, {"app/modules/new.py": "def f():\n    return 1\n"})
    assert chosen(run(root, base, head, make_map(base))) == set(TESTS)
    head2 = commit(root, {"libs/other/src/other/x.py": "def f():\n    return 1\n"})
    res = run(root, head, head2, make_map(base))
    assert chosen(res) == set() and any("nothing selected" in n for n in res.notes)


def test_a_test_file_no_browser_test_ran_selects_nothing(tmp_path):
    root, base = new_repo(tmp_path)
    head = commit(root, {"app/tests/test_headless.py": "def test_a():\n    assert True\n", "libs/x/tests/conftest.py": "A = 1\n"})
    assert chosen(run(root, base, head, make_map(base))) == set()


# ---------------------------------------------------------------- the conservative rules

def test_a_changed_browser_test_a_test_not_in_the_map_and_a_test_not_clean_in_the_map_are_selected(tmp_path):
    root, base = new_repo(tmp_path)
    head = commit(root, {TESTS[2]: BROWSER + "# changed\n\ndef test_y(page):\n    pass\n"})
    assert TESTS[2] in chosen(run(root, base, head, make_map(base)))
    data = make_map(base)
    del data["tests"][TESTS[1]]
    data["tests"][TESTS[0]]["status"] = "exit 1"
    head2 = commit(root, {"docs/x.md": "doc\n"})
    res = run(root, head, head2, data)
    assert chosen(res) == {TESTS[0], TESTS[1]}
    assert "not in the map" in res.reasons[TESTS[1]][0] and "not clean" in res.reasons[TESTS[0]][0]


@pytest.mark.parametrize("path", ["app/tests/conftest.py", "app/tests/subprocess_env.py", "app/src/www/vendor/x/y.css"])
def test_the_files_that_every_browser_test_uses_select_the_whole_list(tmp_path, path):
    root, base = new_repo(tmp_path, {path: "a\n"})
    head = commit(root, {path: "b\n"})
    data = make_map(base)
    # the file IS known to the map and read by one test: only the whole-list rule can make the selection whole (without it the data or the Python rule gives that one test)
    data["tests"][TESTS[0]]["reads"] = [path]
    data["tests"][TESTS[0]]["files"][path] = [[1, 1]]
    res = run(root, base, head, data)
    assert res.whole and f"{path} changed" in res.whole and set(res.selected()) == set(TESTS) | set(SMOKE_FILES)


@pytest.mark.parametrize("path", sel.CORE_APP_FILES)
def test_a_core_file_selects_the_whole_list_outside_a_function_body_and_is_placed_inside_one(tmp_path, path):
    core = "import os\nVALUE = 1\n\ndef f(x):\n    return x + 1\n"
    root, base = new_repo(tmp_path, {path: core})
    data = make_map(base)
    data["tests"][TESTS[0]]["files"][path] = [[1, 5]]
    data["tests"][TESTS[1]]["files"][path] = [[1, 3]]
    assert run(root, base, commit(root, {path: core.replace("VALUE = 1", "VALUE = 2")}), data).whole
    git(root, "reset", "-q", "--hard", base)
    res = run(root, base, commit(root, {path: core.replace("x + 1", "x + 3")}), data)
    assert not res.whole and chosen(res) == {TESTS[0]}


def test_a_data_file_is_tied_to_the_tests_that_opened_it_or_that_name_it(tmp_path):
    root, base = new_repo(tmp_path, {"config/rec/a.yaml": "x: 1\n", "config/rec/b.yaml": "uses: data_b_file.tsv\n", "assets/data/data_b_file.tsv": "a\n1\n",
                                     "app/tests/test_named_browser.py": "def test_x(page):\n    open('config/rec/special_name.yaml')\n"})
    data = make_map(base, reads={})
    data["tests"][TESTS[0]]["reads"] = ["config/rec/a.yaml"]
    data["tests"][TESTS[1]]["reads"] = ["config/rec/b.yaml"]
    data["tests"]["app/tests/test_named_browser.py"] = rec()
    h1 = commit(root, {"config/rec/a.yaml": "x: 2\n"})
    assert chosen(run(root, base, h1, data)) == {TESTS[0]}
    git(root, "reset", "-q", "--hard", base)
    h2 = commit(root, {"assets/data/data_b_file.tsv": "a\n2\n"})
    assert chosen(run(root, base, h2, data)) == {TESTS[1]}                                       # a file that opened b.yaml names it
    git(root, "reset", "-q", "--hard", base)
    (root / "config/rec/special_name.yaml").write_text("n: 1\n")
    git(root, "add", "-A")
    h3 = commit(root, {"config/rec/special_name.yaml": "n: 2\n"})
    assert "app/tests/test_named_browser.py" in chosen(run(root, base, h3, data))               # a test source names it


def test_a_data_file_nothing_is_known_to_open_or_name_selects_the_whole_list(tmp_path):
    root, base = new_repo(tmp_path, {"assets/data/lonely_unknown.tsv": "a\n1\n"})
    res = run(root, base, commit(root, {"assets/data/lonely_unknown.tsv": "a\n2\n"}), make_map(base))
    assert res.whole and "no browser test is known to open or name" in res.whole


def test_a_new_data_file_selects_the_tests_that_opened_a_file_of_its_folder(tmp_path):
    root, base = new_repo(tmp_path, {"config/rec/a.yaml": "x: 1\n"})
    data = make_map(base)
    data["tests"][TESTS[1]]["reads"] = ["config/rec/a.yaml"]
    res = run(root, base, commit(root, {"config/rec/new_recipe.yaml": "y: 1\n"}), data)
    assert not res.whole and chosen(res) == {TESTS[1]}


@pytest.mark.parametrize("path", ["docs/guide/x.qmd", ".claude/rules/r.md", "README.md", "libs/utils/README.md", "FOR_EVE/note.md", "CLAUDE.md", "tmpAI/x.txt"])
def test_documents_select_nothing(tmp_path, path):
    root, base = new_repo(tmp_path)
    res = run(root, base, commit(root, {path: "text\n"}), make_map(base))
    assert not res.whole and chosen(res) == set()


def test_a_file_named_like_a_root_file_deeper_in_the_tree_is_not_a_document(tmp_path):
    root, base = new_repo(tmp_path, {"app/src/www/vendor/x/manifest.json": "{}\n", "assets/data/Makefile": "a\n"})
    head = commit(root, {"app/src/www/vendor/x/manifest.json": '{"a": 1}\n'})
    assert run(root, base, head, make_map(base)).whole                    # a vendored file of the web folder: the whole list
    res = run(root, head, commit(root, {"assets/data/Makefile": "b\n"}, "again"), make_map(base))
    assert res.whole and "assets/data/Makefile" in res.whole              # not the root Makefile: a data file nothing is known to open


def test_a_markdown_file_the_app_reads_is_not_a_document(tmp_path):
    root, base = new_repo(tmp_path, {"assets/gallery_data/x/example_meta.md": "a\n"})
    data = make_map(base)
    data["tests"][TESTS[2]]["reads"] = ["assets/gallery_data/x/example_meta.md"]
    assert chosen(run(root, base, commit(root, {"assets/gallery_data/x/example_meta.md": "b\n"}), data)) == {TESTS[2]}


# ---------------------------------------------------------------- the map is usable or the whole list

@pytest.mark.parametrize("what", ["missing", "dirty", "format", "old", "unknown_commit", "not_ancestor"])
def test_a_map_that_cannot_be_trusted_gives_the_whole_list_with_a_warning(tmp_path, capsys, what):
    root, base = new_repo(tmp_path)
    head = commit(root, {"app/modules/m.py": MODULE.replace("return x + 1", "return x + 2")})
    data = make_map(base)
    if what == "dirty":
        data["dirty"] = True
    elif what == "format":
        data["format"] = 99
    elif what == "old":
        data["created"] = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat(timespec="seconds")
    elif what == "unknown_commit":
        data["commit"] = "0" * 40
    elif what == "not_ancestor":
        git(root, "checkout", "-q", "-b", "other", base)
        side = commit(root, {"side.txt": "s\n"}, "side")
        git(root, "checkout", "-q", "dev")
        data["commit"] = side
    path = tmp_path / "map.json"
    if what != "missing":
        path.write_text(json.dumps(data))
    assert sel.main(["--affected-by", f"{base}..{head}", "--project-root", str(root), "--map", str(path)]) == 0
    out, err = capsys.readouterr()
    listed = set(out.split())
    assert "WARNING" in err and "WHOLE browser list" in err
    assert listed == set(TESTS) | set(SMOKE_FILES)


def test_a_usable_map_gives_the_selection_and_the_smoke_set(tmp_path, capsys):
    root, base = new_repo(tmp_path)
    head = commit(root, {"app/modules/m.py": MODULE.replace("return x + 1", "return x + 2")})
    path = tmp_path / "map.json"
    path.write_text(json.dumps(make_map(base)))
    assert sel.main(["--affected-by", f"{base}..{head}", "--project-root", str(root), "--map", str(path)]) == 0
    out, err = capsys.readouterr()
    assert set(out.split()) == {TESTS[0]} | set(SMOKE_FILES)
    assert "smoke set" in err and "are in a function body" in err and f"selected {1 + len(SMOKE_FILES)} of {len(TESTS) + len(SMOKE_FILES)}" in err


def test_the_smoke_set_is_present_even_when_nothing_changes_that_a_browser_test_runs(tmp_path, capsys):
    root, base = new_repo(tmp_path)
    head = commit(root, {"docs/a.md": "x\n"})
    path = tmp_path / "map.json"
    path.write_text(json.dumps(make_map(base)))
    sel.main(["--affected-by", f"{base}..{head}", "--project-root", str(root), "--map", str(path)])
    assert set(capsys.readouterr().out.split()) == set(SMOKE_FILES)
    assert {"app/tests/test_shiny_smoke.py", "app/tests/test_every_app_features_starts.py", "app/tests/test_demo_walk_audit.py"} <= set(SMOKE_FILES)


def test_a_range_git_cannot_read_is_refused(tmp_path, capsys):
    root, base = new_repo(tmp_path)
    assert sel.main(["--affected-by", "nonsense..alsonot", "--project-root", str(root)]) == 2
    assert "git cannot read the range" in capsys.readouterr().err


def test_the_working_tree_against_a_base_counts_uncommitted_and_new_files(tmp_path, capsys):
    root, base = new_repo(tmp_path)
    (root / "app/modules/m.py").write_text(MODULE.replace("return x + 1", "return x + 2"), encoding="utf-8")
    (root / "app/modules/new_untracked.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    assert sel.changed_files(root, base, None) == [("A", "app/modules/new_untracked.py"), ("M", "app/modules/m.py")]
    path = tmp_path / "map.json"
    path.write_text(json.dumps(make_map(base)))
    sel.main(["--affected-by", base, "--project-root", str(root), "--map", str(path)])
    assert set(capsys.readouterr().out.split()) - set(SMOKE_FILES) == set(TESTS)


def test_insertions_are_reported_with_their_two_neighbours(tmp_path):
    root, base = new_repo(tmp_path)
    head = commit(root, {"app/modules/m.py": MODULE.replace("    y = x * 2\n", "    y = x * 2\n    z = 1\n")})
    assert [h[:2] for h in sel.hunks(root, base, head, "app/modules/m.py")] == [(8, 9)]
    assert [h[4] for h in sel.hunks(root, base, head, "app/modules/m.py")] == [0]                # no old lines: a pure insertion


# ---------------------------------------------------------------- the recorder

def test_ranges_are_exact():
    assert bmap.ranges({1, 2, 3, 7, 9, 10}) == [[1, 3], [7, 7], [9, 10]]
    assert bmap.ranges(set()) == []


def test_the_recorder_refuses_a_dirty_checkout_and_a_missing_coverage_package(tmp_path, capsys, monkeypatch):
    root, base = new_repo(tmp_path)
    (root / "app/modules/m.py").write_text(MODULE + "# edit\n", encoding="utf-8")
    monkeypatch.setitem(sys.modules, "coverage", None)
    assert bmap.main(["--project-root", str(root)]) == 2
    assert "`coverage` is not installed" in capsys.readouterr().err
    monkeypatch.delitem(sys.modules, "coverage")
    if importlib.util.find_spec("coverage"):
        assert bmap.main(["--project-root", str(root), "--map", str(tmp_path / "m.json")]) == 2
        assert "uncommitted changes" in capsys.readouterr().err


def test_the_hook_records_the_data_files_a_process_opened_and_not_the_others(tmp_path):
    project = tmp_path / "project"
    (project / "config").mkdir(parents=True)
    (project / "config" / "read_me.yaml").write_text("a: 1\n")
    (project / "tmpAI").mkdir()
    (project / "tmpAI" / "scratch.txt").write_text("x")
    out = tmp_path / "out"
    program = ("import os\nos.chdir(%r)\nopen('config/read_me.yaml').read()\nopen('written.txt', 'w').write('w')\nopen('tmpAI/scratch.txt').read()\nimport json\n" % str(project))
    env = {**os.environ, "PYTHONPATH": str(SCRIPTS / "selection_hook"), "SPARMVET_SELECTION_DIR": str(out), "SPARMVET_SELECTION_ROOT": str(project)}
    subprocess.run([sys.executable, "-c", program], env=env, check=True)
    assert bmap.read_reads(out) == ["config/read_me.yaml"]
    assert len(bmap.recorded_pids(out)) == 1


def test_the_hook_is_silent_and_writes_nothing_when_not_asked(tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith("SPARMVET_SELECTION")}
    env["PYTHONPATH"] = str(SCRIPTS / "selection_hook")
    done = subprocess.run([sys.executable, "-c", "print('ok')"], env=env, capture_output=True, text=True, cwd=tmp_path)
    assert done.stdout == "ok\n" and done.stderr == "" and not list(tmp_path.iterdir())


@pytest.mark.skipif(importlib.util.find_spec("coverage") is None, reason="coverage is not installed here: uv pip install -e '.[test]'")
def test_a_real_run_with_coverage_records_the_lines_a_program_ran(tmp_path):
    project = tmp_path / "project"
    (project / "app").mkdir(parents=True)
    (project / "app" / "prog.py").write_text("def used():\n    return 1\n\ndef unused():\n    return 2\n\nused()\n")
    out = tmp_path / "out"
    out.mkdir()
    bmap.write_rcfile(out / "cov.rc", project.resolve(), out / ".coverage")
    inherited = os.environ.get("PYTHONPATH")
    env = {**os.environ, "PYTHONPATH": str(SCRIPTS / "selection_hook") + (os.pathsep + inherited if inherited else ""), "SPARMVET_SELECTION_DIR": str(out),
           "SPARMVET_SELECTION_ROOT": str(project.resolve()), "COVERAGE_PROCESS_START": str(out / "cov.rc")}
    subprocess.run([sys.executable, str(project / "app" / "prog.py")], env=env, check=True, cwd=project)
    assert bmap.read_coverage(out, project.resolve()) == {"app/prog.py": [[1, 2], [4, 4], [7, 7]]}


def test_a_record_that_may_be_short_is_called_incomplete(tmp_path):
    folder = tmp_path / "f"
    folder.mkdir()
    assert "hook did not run" in bmap.incomplete_reason(folder, [], [])
    assert "did not end" in bmap.incomplete_reason(folder, [11, 12], [12])
    (folder / ".coverage.host.pid11.abc").write_text("")
    (folder / "touched.11.txt").write_text("")
    (folder / "touched.12.txt").write_text("")
    assert "[12] left no coverage data" in bmap.incomplete_reason(folder, [11, 12], [])
    (folder / ".coverage.host.pid12.def").write_text("")
    assert bmap.incomplete_reason(folder, [11, 12], []) is None


def test_the_recorder_waits_for_a_process_that_ends_and_stops_one_that_will_not(tmp_path):
    quick = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(1)"])
    assert bmap.wait_for_processes([quick.pid], seconds=20) == []
    quick.wait()
    stubborn = subprocess.Popen([sys.executable, "-c", "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); print('up', flush=True); time.sleep(60)"], stdout=subprocess.PIPE, text=True)
    try:
        stubborn.stdout.readline()
        assert bmap.wait_for_processes([stubborn.pid], seconds=2) == [stubborn.pid]
    finally:
        stubborn.kill()
        stubborn.wait()
    polite = subprocess.Popen(["sleep", "60"])
    assert bmap.wait_for_processes([polite.pid], seconds=4) == []        # told to end (SIGTERM) halfway, it ends
    polite.wait()


def test_a_pytest_summary_with_a_skip_or_a_failure_or_nothing_is_not_a_clean_record():
    ok = "....\n4 passed in 3.20s\n"
    assert bmap.summary_problem(ok) is None
    assert bmap.summary_problem("..s.\n3 passed, 1 skipped in 3.20s\n") == "pytest reported 1 skipped"
    assert "2 xfailed" in bmap.summary_problem("3 passed, 2 xfailed in 1.0s")
    assert "1 deselected" in bmap.summary_problem("3 passed, 1 deselected in 1.0s")
    assert "1 failed" in bmap.summary_problem("1 failed, 3 passed in 1.0s")
    assert "0 passed" in bmap.summary_problem("2 skipped in 0.5s")
    assert "no pytest summary" in bmap.summary_problem("Traceback...\n")
    assert bmap.summary_problem("1 passed, 1 xpassed in 1.0s") is None


def test_a_run_that_exits_0_with_a_skipped_test_is_marked_incomplete_and_therefore_selected(tmp_path, monkeypatch):
    root, base = new_repo(tmp_path, {"app/tests/test_skips_browser.py": "import pytest\n\ndef test_a(page):\n    pass\n\n@pytest.mark.skip(reason='x')\ndef test_b(page):\n    pass\n"})
    monkeypatch.setattr(bmap, "wait_for_processes", lambda pids, seconds=0: [])
    monkeypatch.setattr(bmap, "recorded_pids", lambda folder: [1])
    monkeypatch.setattr(bmap, "incomplete_reason", lambda folder, pids, still: None)
    monkeypatch.setattr(bmap, "read_coverage", lambda folder, root: {})
    work = tmp_path / "work"
    work.mkdir()
    fake_python = tmp_path / "fakepytest.py"
    fake_python.write_text("import sys\nprint('.s')\nprint('1 passed, 1 skipped in 0.1s')\n")
    real_run = subprocess.run
    monkeypatch.setattr(bmap.subprocess, "run", lambda cmd, **kw: real_run([sys.executable, str(fake_python)], **kw))
    record = bmap.run_one(root, "app/tests/test_skips_browser.py", work, "qa", [])
    assert record["exit"] == 0 and record["status"].startswith("incomplete: pytest reported 1 skipped")
    data = make_map(base)
    data["tests"][TESTS[1]] = record
    head = commit(root, {"docs/x.md": "doc\n"})
    res = run(root, base, head, data)
    assert TESTS[1] in chosen(res) and "not clean" in res.reasons[TESTS[1]][0]


def _run_hooked(tmp_path, code, kill=False):
    """Run `python -c code` through the recorder hook (as build_browser_map.run_one sets it up) and return the folder of its records."""
    root = tmp_path / "proj"
    (root / "app").mkdir(parents=True)
    (root / "app" / "m.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    folder = tmp_path / "rec"
    folder.mkdir()
    rc = folder / "coverage.rc"
    bmap.write_rcfile(rc, root, folder / ".coverage")
    env = {**os.environ, "COVERAGE_PROCESS_START": str(rc), "SPARMVET_SELECTION_DIR": str(folder), "SPARMVET_SELECTION_ROOT": str(root),
           "PYTHONPATH": str(bmap.HOOK_DIR) + os.pathsep + str(root / "app")}
    subprocess.run([sys.executable, "-c", code], env=env, cwd=root, check=False)
    return folder


def test_a_process_that_imported_no_project_file_and_was_killed_is_not_incomplete(tmp_path):
    folder = _run_hooked(tmp_path, "import os; os._exit(0)")
    pids = bmap.recorded_pids(folder)
    assert len(pids) == 1
    assert list(folder.glob(".coverage.*")) == [] and list(folder.glob("touched.*.txt")) == []
    assert bmap.incomplete_reason(folder, pids, []) is None


def test_a_process_that_measured_source_and_left_no_data_is_still_incomplete(tmp_path):
    folder = _run_hooked(tmp_path, "import m; m.f()\nimport os, signal; os.kill(os.getpid(), signal.SIGKILL)")
    pids = bmap.recorded_pids(folder)
    assert len(pids) == 1 and len(list(folder.glob("touched.*.txt"))) == 1
    assert "left no coverage data" in bmap.incomplete_reason(folder, pids, [])


def test_a_process_that_measured_source_and_ended_normally_leaves_coverage_data(tmp_path):
    folder = _run_hooked(tmp_path, "import m; m.f()")
    pids = bmap.recorded_pids(folder)
    assert len(list(folder.glob(".coverage.*"))) == 1
    assert bmap.incomplete_reason(folder, pids, []) is None


KNOWN_DOC_READERS = {
    "libs/transformer/src/transformer/actions/polars_calls.py",   # sets __doc__ of an action from its description
    "libs/transformer/src/transformer/actions/polars_rows.py",    # copies inner.__doc__ (same folder as the actions it wraps)
    "libs/utils/src/utils/engine_help.py",                        # reads the docs of third-party (Polars, plotnine) objects only
}


def doc_readers(root):
    """The non-test .py files of libs/ and app/ that read docstrings at run time (`__doc__`, `getdoc`, `cleandoc`)."""
    import ast
    found = set()
    for top in ("libs", "app"):
        for path in (root / top).rglob("*.py"):
            rel = path.relative_to(root)
            if "tests" in rel.parts or ".venv" in rel.parts:
                continue
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                continue
            for n in ast.walk(tree):
                if (isinstance(n, ast.Attribute) and n.attr in ("__doc__", "getdoc", "cleandoc")) or \
                   (isinstance(n, ast.Name) and n.id in ("getdoc", "cleandoc")) or \
                   (isinstance(n, ast.Constant) and n.value == "__doc__"):
                    found.add(rel.as_posix())
                    break
    return found


def test_no_docstring_reader_appears_outside_the_known_list():
    new = doc_readers(ROOT) - KNOWN_DOC_READERS
    assert not new, (f"code that reads docstrings at run time is new: {sorted(new)}. select_browser_tests.py treats a docstring-only change as inert "
                     "unless code in the SAME folder (or below) reads docstrings; extend that rule in the script, or add the file to KNOWN_DOC_READERS "
                     "when its folder rule is enough.")


def test_the_docstring_reader_scan_finds_a_planted_reader(tmp_path):
    (tmp_path / "libs" / "x").mkdir(parents=True)
    (tmp_path / "app").mkdir()
    (tmp_path / "libs" / "x" / "r.py").write_text("def h(f):\n    return f.__doc__\n")
    assert doc_readers(tmp_path) == {"libs/x/r.py"}


# ---------------------------------------------------------------- page scripts, the style sheet, pyproject.toml (D-1937)

SCRIPT = """// head
(function () {
  var LIMIT = 1;
  function a(x) {
    return x + LIMIT;
  }
  function b(x) {
    return x * 2;
  }
  function never(x) {
    return x;
  }
})();
"""
JS = "app/src/www/s.js"
SHELL, FA, FB, NEVER = [2, 13], [4, 6], [7, 9], [10, 12]


def page_map(base):
    data = make_map(base)
    data["js_functions"] = {JS: [SHELL, FA, FB, NEVER]}
    for test in data["tests"].values():
        test["js"] = {}
    data["tests"][TESTS[0]]["js"] = {JS: [SHELL, FA]}
    data["tests"][TESTS[1]]["js"] = {JS: [SHELL, FB]}
    data["tests"][TESTS[2]]["js"] = {JS: [SHELL]}
    return data


@pytest.mark.parametrize("old,new,expected", [("x + LIMIT", "x - LIMIT", {TESTS[0]}), ("x * 2", "x * 3", {TESTS[1]}), ("LIMIT = 1", "LIMIT = 2", set(TESTS))])
def test_a_page_script_change_selects_the_tests_that_ran_its_function(tmp_path, old, new, expected):
    root, base = new_repo(tmp_path, {JS: SCRIPT})
    res = run(root, base, commit(root, {JS: SCRIPT.replace(old, new)}), page_map(base))
    assert not res.whole and chosen(res) == expected


def test_a_test_without_a_page_record_is_selected_for_every_page_change(tmp_path):
    root, base = new_repo(tmp_path, {JS: SCRIPT})
    data = page_map(base)
    data["tests"][TESTS[2]]["js"] = None
    assert chosen(run(root, base, commit(root, {JS: SCRIPT.replace("x * 2", "x * 3")}), data)) == {TESTS[1], TESTS[2]}


@pytest.mark.parametrize("what", ["top_level", "declaration_line", "never_ran", "drifted", "no_record", "added", "deleted", "no_map"])
def test_a_page_script_change_that_cannot_be_placed_selects_the_whole_list(tmp_path, what):
    other = "app/src/www/new.js"
    root, base = new_repo(tmp_path, {JS: SCRIPT})
    data, drifted = page_map(base), []
    changed = {JS: SCRIPT.replace("x + LIMIT", "x - LIMIT")}
    if what == "top_level":
        changed = {JS: SCRIPT.replace("// head", "var y = 1;")}
    elif what == "declaration_line":
        data["js_functions"][JS] = [FA]
        changed = {JS: SCRIPT.replace("function a(x)", "function a(x, y)")}
    elif what == "never_ran":
        changed = {JS: SCRIPT.replace("return x;", "return -x;")}
    elif what == "drifted":
        drifted = [JS]
    elif what == "no_record":
        del data["js_functions"]
    elif what == "added":
        changed = {other: SCRIPT}
    elif what == "deleted":
        (root / JS).unlink()
        changed = {}
    res = run(root, base, commit(root, changed), None if what == "no_map" else data, drifted)
    assert res.whole and "app/src/www/" in res.whole


SHEET = """/* head */
.a { color: #000; display: none; }
@media (max-width: 10px) { .b { background-color: #fff; } }
.c::after { content: "} ;"; }
"""
CSS = "config/ui/theme.css"
GEOMETRY = "def test_x(page):\n    page.locator('a').bounding_box()\n"


@pytest.mark.parametrize("old,new", [("#000", "#111"), ("#fff", "#eee"), ("display: none; }", "display: none; box-shadow: none; }"), ("max-width: 10px", "max-width: 20px")])
def test_a_paint_only_change_of_the_style_sheet_selects_the_tests_that_read_layout(tmp_path, old, new):
    root, base = new_repo(tmp_path, {CSS: SHEET, TESTS[1]: GEOMETRY})
    res = run(root, base, commit(root, {CSS: SHEET.replace(old, new)}), make_map(base))
    assert not res.whole and chosen(res) == {TESTS[1]}


def test_a_comment_in_the_style_sheet_selects_nothing(tmp_path):
    root, base = new_repo(tmp_path, {CSS: SHEET, TESTS[1]: GEOMETRY})
    res = run(root, base, commit(root, {CSS: SHEET.replace("head", "other words")}), make_map(base))
    assert not res.whole and chosen(res) == set()


@pytest.mark.parametrize("old,new", [("display: none", "display: block"), (" display: none;", ""), (".a {", ".a, .z {"), ("#000", "transparent"),
                                     ('"} ;"', '"x"'), (".a { color: #000; display: none; }", "@media print { .a { color: #000; display: none; } }"), ("#000;", "#000; visibility: hidden;"), ("#000;", "#000; --x: 1;"),
                                     ("#000;", "#000; z-index: 3;"), (".c::after", "} .c::after"), ("/* head */", "/* head"), ("@media", "/* @media")])
def test_a_style_change_that_can_hide_move_or_cover_selects_the_whole_list(tmp_path, old, new):
    root, base = new_repo(tmp_path, {CSS: SHEET})
    assert old in SHEET
    res = run(root, base, commit(root, {CSS: SHEET.replace(old, new)}), make_map(base))
    assert res.whole and CSS in res.whole


def test_a_layout_reader_in_an_imported_helper_counts(tmp_path):
    root, _ = new_repo(tmp_path, {"app/tests/helper.py": "def box(p):\n    return p.bounding_box()\n", TESTS[0]: "from app.tests.helper import box\n",
                                  TESTS[1]: "from app.tests import helper\n"})
    reads = load("selection_page").reads_layout
    assert reads(root, TESTS[0]) and reads(root, TESTS[1]) and not reads(root, TESTS[2])


PYPROJECT = """[project]
name = "x"
version = "1"
description = "d"
dependencies = ["a"]
[tool.ruff]
line-length = 1
[tool.pytest.ini_options]
addopts = "-q"
"""


@pytest.mark.parametrize("old,new,whole", [('"d"', '"e"', False), ("line-length = 1", "line-length = 2", False), ('["a"]', '["b"]', True), ('"-q"', '"-v"', True),
                                           ('version = "1"', 'version = "2"', True), ("[tool.ruff]", "[build-system]\nrequires = []\n[tool.ruff]", True),
                                           ("[tool.ruff]", "[tool.unknown]\nk = 1\n[tool.ruff]", True), ('"x"', '"x', True)])
def test_pyproject_selects_the_whole_list_unless_only_text_or_lint_settings_change(tmp_path, old, new, whole):
    root, base = new_repo(tmp_path, {"pyproject.toml": PYPROJECT})
    res = run(root, base, commit(root, {"pyproject.toml": PYPROJECT.replace(old, new)}), make_map(base))
    assert bool(res.whole) is whole and (whole or chosen(res) == set())


def test_offsets_become_lines_in_utf16_units():
    lines = load("selection_page").function_lines
    source = "// \U0001F600\nfunction f() {\n}\nx\n"
    start = 6                                       # "// " (3), the character outside the basic plane (2 units), the newline
    assert lines(source, [(start, start + 16)]) == [[2, 3]]


def test_a_page_record_that_may_be_short_counts_as_not_recorded(tmp_path):
    root, folder = tmp_path / "p", tmp_path / "run"
    (root / "app/src/www").mkdir(parents=True)
    folder.mkdir()
    (root / JS).write_text(SCRIPT)
    record = {"pages": 1, "ran": {"/s.js": [[9, 40]]}, "all": {"/s.js": [[9, 40]], "/vendor/v.js": [[0, 3]]}, "problems": []}
    page = load("selection_page")
    (folder / "js.1.json").write_text(json.dumps(record))
    ran, known = bmap.read_page_record(folder, root, page)
    assert list(known) == [JS] and ran == known and ran[JS]
    (folder / "js.2.json").write_text(json.dumps({"pages": 1, "ran": {}, "all": {}, "problems": ["a popup was opened"]}))
    assert bmap.read_page_record(folder, root, page)[0] is None
    (folder / "js.2.json").unlink()
    (folder / "js.1.json").write_text(json.dumps({**record, "pages": 0}))
    assert bmap.read_page_record(folder, root, page)[0] is None


def test_the_page_recorder_keeps_functions_across_a_reload_and_names_what_it_cannot_see(tmp_path):
    """A real Chromium: what ran before a reload is kept; a reload started by the page itself marks the record."""
    program = tmp_path / "test_t_browser.py"
    program.write_text("""
import os
from playwright.sync_api import sync_playwright
JS = "(function(){ window.early = function(){ return 1 }; window.late = function(){ return 2 }; window.never = function(){ return 3 }; })();"

def serve(route):
    js = ".js" in route.request.url
    route.fulfill(body=JS if js else '<script src="/a.js?v=1"></script>', content_type="application/javascript" if js else "text/html")

def test_x():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.route("**/*", serve)
        page.goto("http://x.test/")
        page.evaluate("early()")
        page.reload()
        page.evaluate("late()")
        if os.environ.get("SELF_RELOAD"):
            with page.expect_navigation():
                page.evaluate("setTimeout(() => location.reload(), 10)")
        browser.close()
""")
    found = {}
    for name, extra in (("plain", {}), ("self", {"SELF_RELOAD": "1"})):
        out = tmp_path / name
        out.mkdir()
        env = {**os.environ, "PYTHONPATH": str(SCRIPTS / "selection_hook"), "SPARMVET_SELECTION_DIR": str(out), **extra}
        env.pop("COVERAGE_PROCESS_START", None)
        done = subprocess.run([sys.executable, "-m", "pytest", str(program), "-q", "-p", "page_coverage", "-p", "no:cacheprovider", "--rootdir", str(tmp_path)],
                              env=env, capture_output=True, text=True, cwd=tmp_path)
        assert done.returncode == 0, done.stdout + done.stderr
        found[name] = json.loads(next(out.glob("js.*.json")).read_text())
    assert len(found["plain"]["ran"]["/a.js"]) == 3 and len(found["plain"]["all"]["/a.js"]) == 4         # the shell, early, late; never did not run
    assert found["plain"]["problems"] == [] and any("loaded by something" in p for p in found["self"]["problems"])
