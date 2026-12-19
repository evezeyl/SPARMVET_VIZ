"""A recipe has no YAML shortcuts (anchors, aliases, merge keys): they are refused when read (check T12) and never written.

A shortcut lets a small file name itself in layers, so that reading it costs far more than its size. PyYAML also writes
`&id001` and `*id001` by itself when the same object occurs twice; every writer of recipe text uses `PlainDumper`.
The tests use small inputs only and each has its own time limit.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_yaml_shortcuts.py -q
"""
import ast
import io
import re
import signal
import zipfile
from pathlib import Path

import pytest
import yaml

from utils.recipe_factory import inline_text, recipe_text
from utils.recipe_loader import check_recipe_file, load_recipe
from utils.recipe_migration import _dump_steps
from utils.strict_yaml import NoShortcutLoader, PlainDumper, ShortcutError, dump_plain, load_no_shortcuts, load_strict

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(autouse=True)
def _own_time_limit():
    def _stop(signum, frame):
        raise TimeoutError("took more than 10 seconds")
    old = signal.signal(signal.SIGALRM, _stop)
    signal.alarm(10)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, old)


SHORTCUTS = [
    ("a: &x {b: 1}\nc: 2\n", 1, "anchor &x"),
    ("a: 1\nb: *x\n", 2, "alias *x"),
    ("a: {b: 1}\nc:\n  <<: {d: 2}\n", 3, "merge key <<"),
    ("base: &d\n  k: 1\nuse:\n  <<: *d\n", 1, "anchor &d"),
    ("l:\n  - &i 1\n  - *i\n", 2, "anchor &i"),
]


@pytest.mark.parametrize("text, line, what", SHORTCUTS)
def test_the_loader_refuses_a_shortcut_and_gives_the_line(text, line, what):
    for load in (load_no_shortcuts, load_strict):
        with pytest.raises(ShortcutError) as caught:
            load(text)
        assert caught.value.line == line and caught.value.what == what
        assert f"line {line}" in str(caught.value) and "write the content out" in str(caught.value)


def test_plain_text_with_the_signs_is_not_a_shortcut():
    text = 'a: "&x"\nb: "*y"\nc: "<<"\nd: "x & y * z"\n"<<": 1\n'
    assert load_no_shortcuts(text) == {"a": "&x", "b": "*y", "c": "<<", "d": "x & y * z", "<<": 1}


def test_a_recipe_file_with_a_shortcut_gets_one_plain_message_naming_the_file_and_the_line(tmp_path):
    path = tmp_path / "r.yaml"
    path.write_text("id: r\nx: &a {k: 1}\ny: *a\n", encoding="utf-8")
    raw, problems = load_recipe(path)
    assert raw is None and [p.code for p in problems] == ["T12"]
    text = problems[0].message
    assert "r.yaml" in text and "line 2" in text and "anchor &a" in text and "write the content out" in problems[0].fix
    assert [p.code for p in check_recipe_file(path).problems][:1] == ["T12"]


def test_a_shortcut_in_an_included_file_is_refused_and_names_that_file(tmp_path):
    (tmp_path / "frag.yaml").write_text("steps:\n  - a: &s 1\n  - b: *s\n", encoding="utf-8")
    (tmp_path / "r.yaml").write_text("id: r\ntier1: !include frag.yaml\n", encoding="utf-8")
    _raw, problems = load_recipe(tmp_path / "r.yaml")
    t12 = [p for p in problems if p.code == "T12"]
    assert len(t12) == 1 and "frag.yaml" in t12[0].message and "line 2" in t12[0].message


def test_a_small_layered_file_is_refused_at_once_and_never_walked(tmp_path):
    layers = 6          # ten parts per layer would be a million parts if it were read; it is refused at the first alias
    lines = ["l0: &l0 [a, b, c, d, e, f, g, h, i, j]"]
    for n in range(1, layers):
        lines.append(f"l{n}: &l{n} [" + ", ".join([f"*l{n - 1}"] * 10) + "]")
    path = tmp_path / "r.yaml"
    path.write_text("id: r\n" + "\n".join(lines) + "\n", encoding="utf-8")
    _raw, problems = load_recipe(path)
    assert [p.code for p in problems] == ["T12"]


def test_the_loader_does_not_refuse_what_the_recipes_use():
    assert load_no_shortcuts("a: [1, 2]\nb: {c: d}\ne: !!str 5\n") == {"a": [1, 2], "b": {"c": "d"}, "e": "5"}


# ---- no shipped file uses a shortcut

def test_no_shipped_yaml_file_uses_a_shortcut():
    skip = {".git", ".venv", "node_modules", "tmpAI", "worktrees", "outdated", "__pycache__", "vendor", "tmp", "USER_DIRECTORY", "build"}
    found = []
    for folder, dirs, files in __import__("os").walk(ROOT):
        dirs[:] = [d for d in dirs if d not in skip]
        for name in files:
            if name.endswith((".yaml", ".yml")):
                path = Path(folder) / name
                try:
                    load_text = path.read_text(encoding="utf-8")
                    for event in yaml.parse(load_text, Loader=yaml.SafeLoader):
                        if isinstance(event, yaml.AliasEvent) or getattr(event, "anchor", None):
                            found.append(f"{path.relative_to(ROOT)}:{event.start_mark.line + 1}")
                            break
                except (yaml.YAMLError, UnicodeDecodeError):
                    continue
    assert found == []


# ---- the writers never write a shortcut

SHARED = {"k": [1, 2]}


def _no_shortcut(text: str) -> None:
    assert not re.search(r"&id\d+|\*id\d+", text), text
    assert load_no_shortcuts(text) is not None


def test_dump_plain_writes_a_value_used_twice_twice():
    value = {"a": SHARED, "b": SHARED, "c": [SHARED, SHARED]}
    assert re.search(r"&id\d+", yaml.safe_dump(value))          # what PyYAML does by itself: the reason for the writer
    _no_shortcut(dump_plain(value, sort_keys=False))
    assert load_no_shortcuts(dump_plain(value, sort_keys=False)) == value


def test_the_recipe_factory_writes_no_shortcut():
    _no_shortcut(recipe_text({"a": SHARED, "b": SHARED}))
    _no_shortcut(recipe_text([SHARED, SHARED]))
    assert "&id" not in inline_text({}, flow=True)


def test_the_migration_writer_of_steps_writes_no_shortcut():
    text = _dump_steps([{"action": "x", "p": SHARED, "q": SHARED}], 2)       # a fragment of a list: the first dash is already in place
    assert not re.search(r"&id\d+|\*id\d+", text) and text.count("- 1") == 0 and text.count("k:") == 2


def test_the_flat_copy_of_a_template_writes_no_shortcut():
    from app.modules.flat_recipe import recipe_text as flat_text
    _no_shortcut(flat_text({"info": {"a": SHARED}, "data_schemas": {"t": {"f": SHARED}}}))


def test_the_gallery_example_writer_writes_no_shortcut():
    from viz_gallery.example_recipe import _Dumper
    text = yaml.dump({"a": SHARED, "b": SHARED}, Dumper=_Dumper, sort_keys=False)
    _no_shortcut(text)


def test_the_blueprint_draft_card_writes_no_shortcut():
    from blueprint_arch.draft_session import _card_text
    _no_shortcut(_card_text({"a": SHARED, "b": SHARED}).decode("utf-8"))


def test_the_scaffolder_writes_no_shortcut():
    from test_lab.scaffolder import DataAnalysisRecipeScaffolder
    buffer = io.BytesIO()
    scaffolder = DataAnalysisRecipeScaffolder()
    with zipfile.ZipFile(buffer, "w") as zf:
        scaffolder._write_fragment(zf, "f.yaml", {"a": SHARED, "b": SHARED})
        scaffolder._write_wrangling(zf, "w.yaml", [], [SHARED, SHARED])
    with zipfile.ZipFile(buffer) as zf:
        for name in zf.namelist():
            _no_shortcut(zf.read(name).decode("utf-8"))


def test_the_bootstrapper_writes_no_shortcut(tmp_path):
    from test_lab.bootstrapper import DataAnalysisRecipeBootstrapper
    tsv = tmp_path / "t.tsv"
    tsv.write_text("sample_id\tx\ns1\t1\n", encoding="utf-8")
    DataAnalysisRecipeBootstrapper().write_table_files(tmp_path, "t", tsv, [SHARED, SHARED])
    for name in tmp_path.glob("t_*.yaml"):
        _no_shortcut(name.read_text(encoding="utf-8"))


def _raw_dump_calls(path: Path) -> list:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("dump", "safe_dump", "dump_all", "safe_dump_all") \
                and isinstance(node.func.value, ast.Name) and node.func.value.id in ("yaml", "_yaml"):
            dumper = next((k.value for k in node.keywords if k.arg == "Dumper"), None)
            if dumper is None or not (isinstance(dumper, ast.Name) and dumper.id.lstrip("_") in ("RecipeDumper", "Flow", "Dumper", "PlainDumper", "IncludeDumper")):
                hits.append(f"{path.name}:{node.lineno}" if ROOT not in path.parents else f"{path.relative_to(ROOT)}:{node.lineno}")
    return hits


# Files that write YAML which is not a recipe, an audit steps file, a flat copy or a draft card (each writes data of its own kind):
NOT_RECIPE_WRITERS = {
    "libs/utils/src/utils/strict_yaml.py",                   # the one writer itself
    "libs/utils/src/utils/example_data.py",                  # one path or comment text per line
    "libs/utils/src/utils/id_log.py", "app/modules/id_check_run.py",                          # id logs and the id-check run record
    "libs/id_reconciliation/src/id_reconciliation/data_structures.py", "libs/id_reconciliation/src/id_reconciliation/id_transformation.py",
    "libs/test_lab/src/test_lab/aqua_synthesizer.py", "libs/test_lab/src/test_lab/anonymiser.py", "libs/test_lab/src/test_lab/dummy.py",   # records of a tool, not recipes
    "assets/scripts/create_test_deployment.py",              # a deployment file
}


def test_no_writer_of_recipe_text_uses_a_raw_yaml_dump():
    hits = []
    for folder in ("libs", "app", "assets/scripts"):
        for path in (ROOT / folder).rglob("*.py"):
            rel = path.relative_to(ROOT).as_posix()
            if "/tests/" in rel or "/.venv/" in rel or rel in NOT_RECIPE_WRITERS or "/build/" in rel:
                continue
            hits += _raw_dump_calls(path)
    assert hits == [], f"write recipe text with utils.strict_yaml.dump_plain (or a PlainDumper subclass): {hits}"


def test_the_walk_can_fail(tmp_path):
    f = tmp_path / "x.py"
    f.write_text("import yaml\nyaml.safe_dump({})\n", encoding="utf-8")
    assert _raw_dump_calls(f) == ["x.py:2"]
