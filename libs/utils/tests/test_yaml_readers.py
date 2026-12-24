"""Every reader of a YAML file that can come from somebody else refuses YAML shortcuts (D-1595).

Two checks: (1) a plain reader (`yaml.safe_load`, `yaml.load`) appears in the source only in a named place whose file is written by
the operator or by the app itself; (2) each reader that was converted refuses a small file with a shortcut, with the plain
refusal of its place, and still reads `*` and `&` inside quoted text.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_yaml_readers.py -q
"""
import ast
import io
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ("libs", "app", "assets/scripts", "scripts", "release")

# Files that may keep a plain reader, and why. Anything not here must use utils.strict_yaml.load_no_shortcuts.
OPERATOR_FILES = {
    # written by the operator of the deployment
    "app/src/bootloader.py", "app/modules/app_features_validator.py", "app/modules/sidebar_validator.py", "release/launch.py",
    "scripts/audit_palette_registry.py", "scripts/audit_task_drift.py", "scripts/audit_parity_coverage.py", "assets/scripts/recipe_pictures.py",
    # shipped with the app (the format spec, the rules of a script), or read back from text the app has just written
    "libs/utils/src/utils/recipe_check.py", "libs/viz_gallery/src/viz_gallery/example_recipe.py", "assets/scripts/rename_vocabulary.py",
    # tools the operator runs on the operator's own folder
    "libs/utils/src/utils/engine_keys_migration.py", "assets/scripts/audit_uml_model.py", "assets/scripts/inventory_config_keys.py",
    "assets/scripts/check_recipe_ids.py", "assets/scripts/move_data_paths.py", "assets/scripts/migrate_plot_specs.py",
    # the from: migration and its golden check: the operator's own recipes and mapping file; the reader of the recipes and of the scalars of one recipe
    "libs/utils/src/utils/from_migration.py", "assets/scripts/migrate_from_keyword.py", "assets/scripts/golden_vs_s0.py",
    # a configuration file the user names on the command line of a script or tool of their own
    "libs/ingestion/src/ingestion/excel_handler.py", "libs/test_lab/src/test_lab/extractor.py",
    # reads a recipe text in order to edit it; it refuses anchors and aliases itself, with its own sentence (EditRefused, "edit it as text")
    "libs/utils/src/utils/recipe_edit.py",
    # the loaders themselves
    "libs/utils/src/utils/strict_yaml.py",
}
PLAIN = {"safe_load", "load", "full_load", "unsafe_load", "safe_load_all", "load_all"}


SAFE_BASES = {"NoShortcutLoader", "_StrictLoader"}


def _safe_loader_names(tree) -> set:
    """Names of the classes in the file that derive, step by step, from a loader that refuses shortcuts."""
    names = set(SAFE_BASES)
    changed = True
    while changed:
        changed = False
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name not in names and any(isinstance(b, ast.Name) and b.id in names for b in node.bases):
                names.add(node.name)
                changed = True
            elif isinstance(node, ast.Assign) and _made_on_a_safe_base(node.value, names):
                for target in (t.id for t in node.targets if isinstance(t, ast.Name) and t.id not in names):
                    names.add(target)
                    changed = True
    return names


def _made_on_a_safe_base(value, names) -> bool:
    """True for include_loader(include) and include_loader(include, <safe base>): a private loader of one read."""
    if not (isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == "include_loader"):
        return False
    base = value.args[1] if len(value.args) > 1 else next((k.value for k in value.keywords if k.arg == "base"), None)
    return base is None or (isinstance(base, ast.Name) and base.id in names)


def _plain_readers(path: Path) -> list:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    safe = _safe_loader_names(tree)
    hits = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in PLAIN):
            continue
        if not (isinstance(node.func.value, ast.Name) and node.func.value.id in ("yaml", "_yaml")):
            continue
        loader = next((k.value for k in node.keywords if k.arg == "Loader"), None)
        if loader is None and len(node.args) > 1:
            loader = node.args[1]
        if isinstance(loader, ast.Name) and loader.id in safe:
            continue
        hits.append(f"{path.relative_to(ROOT).as_posix() if ROOT in path.parents else path.name}:{node.lineno}")
    return hits


def _walk() -> list:
    hits = []
    for folder in SOURCE:
        for path in (ROOT / folder).rglob("*.py"):
            rel = path.relative_to(ROOT).as_posix()
            if "/tests/" in rel or "/.venv/" in rel or "/build/" in rel or rel in OPERATOR_FILES:
                continue
            hits += _plain_readers(path)
    return hits


def test_no_new_plain_yaml_reader_outside_the_named_places():
    assert _walk() == [], "read a file that can come from others with utils.strict_yaml.load_no_shortcuts, or name the file in OPERATOR_FILES with the reason"


def test_every_named_place_exists_and_still_has_a_plain_reader():
    for rel in OPERATOR_FILES:
        assert (ROOT / rel).is_file(), rel
    stale = [rel for rel in OPERATOR_FILES if rel != "libs/utils/src/utils/strict_yaml.py" and not _plain_readers(ROOT / rel)]
    assert stale == [], f"the place no longer has a plain reader, take it off the list: {stale}"


def test_the_walk_can_fail(tmp_path):
    f = tmp_path / "x.py"
    f.write_text("import yaml\nyaml.safe_load('a: 1')\nyaml.load('a', Loader=NoShortcutLoader)\nclass L(NoShortcutLoader): pass\nyaml.load('a', Loader=L)\nyaml.load('a', Loader=yaml.SafeLoader)\n", encoding="utf-8")
    assert _plain_readers(f) == ["x.py:2", "x.py:6"]


ALIAS = "name: &x a\nother: *x\n"
QUOTED = 'name: "a * b & c"\n'


def test_a_session_card_with_a_shortcut_is_refused(tmp_path):
    from blueprint_arch.draft_session import CARD, SessionRefused, _read_card
    folder = tmp_path / "s1"
    folder.mkdir()
    (folder / CARD).write_text(ALIAS, encoding="utf-8")
    with pytest.raises(SessionRefused, match="cannot be read"):
        _read_card(folder)


def test_an_example_data_file_with_a_shortcut_is_refused_and_quoted_signs_are_read(tmp_path):
    from utils.example_data import read_example_data, with_table_added
    file = tmp_path / "t.data.yaml"
    file.write_text("recipe_id: t\ntables: &x\n  a: {path: a.tsv}\n", encoding="utf-8")
    result = read_example_data(file, "t")
    assert any("cannot be read" in p and "shortcut" in p for p in result.problems)
    with pytest.raises(Exception, match="shortcut"):
        with_table_added("recipe_id: t\ntables: &x\n  a: {path: a.tsv}\n", "b", "b.tsv")
    quoted = 'recipe_id: t\ntables:\n  a: {path: "a * b & c.tsv"}\n'
    assert "a * b & c.tsv" in with_table_added(quoted, "b", "b.tsv")


def test_an_id_log_with_a_shortcut_is_refused(tmp_path):
    from utils.id_log import read_log
    path = tmp_path / "log.yaml"
    path.write_text("format: 1\nentries: &e []\n", encoding="utf-8")
    with pytest.raises(Exception, match="shortcut"):
        read_log(path)


def test_a_decision_record_with_a_shortcut_is_refused():
    from test_lab.assistant import RECORD_FIRST_LINE, AssistantError, read_record
    with pytest.raises(AssistantError, match="cannot be read"):
        read_record(RECORD_FIRST_LINE + "\n" + ALIAS)


def test_the_recipe_text_editor_refuses_an_alias_with_its_own_sentence():
    from utils import recipe_edit
    with pytest.raises(recipe_edit.EditRefused, match="anchors and aliases"):
        recipe_edit.set_value(ALIAS, ("name",), "b")


def test_a_private_include_loader_counts_as_safe_only_on_a_safe_base(tmp_path):
    reader = tmp_path / "reader.py"
    reader.write_text("Good = include_loader(f)\nAlso = include_loader(f, _StrictLoader)\nBad = include_loader(f, yaml.SafeLoader)\n"
                      "yaml.load(t, Loader=Good)\nyaml.load(t, Loader=Also)\nyaml.load(t, Loader=Bad)\n")
    assert _plain_readers(reader) == ["reader.py:6"]
