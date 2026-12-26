"""No code tests the start of a component name itself (impact list 6.3, slice SV).

`name.startswith("geom_")` is false for `plotnine_geom_point`: a layer would silently stop being a geom. The kind of a
component is asked of `utils.component_names` (`component_family`, `is_family`, `scale_aesthetic`). This test reads every
production Python file with `ast` and fails on a `startswith` or `removeprefix` whose text is a family word followed by
an underscore. Names written as VALUES stay plotnine's own (D-0214, D-0277), so the few places that test such a value are
listed in `VALUE_SITES` with their reason; the list may not hold a line that does not exist.

# @deps
# consumes: libs/utils/src/utils/component_names.py
# @end_deps
"""
import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
FAMILY_WORDS = ("geom", "stat", "scale", "theme", "coord", "facet", "guide", "position", "element")
PRODUCTION = ("libs", "app", "assets/scripts", "scripts")

# (file, function) pairs that test a VALUE written in a recipe (plotnine's own name), not a component name
VALUE_SITES = {
    ("libs/utils/src/utils/weight_use.py", "statistic_of"): "`stat: stat_bin` written in the params of a layer is plotnine's own name",
    ("libs/viz_factory/src/viz_factory/checked_plot.py", "describe_failure"): "a typed value `{name: element_text}` names the plotnine element",
    # reads recipes written BEFORE the rename (the old engine-keys migration): it sees old names by design; the S3 migration of the
    # rename (FROM-KEYWORD-FORMAT) is the one that writes the new names
    ("libs/utils/src/utils/engine_keys_migration.py", "complete"): "reads a recipe of the format before the rename",
}


def _is_family_text(node):
    return isinstance(node, ast.Constant) and isinstance(node.value, str) and any(node.value.startswith(w + "_") or node.value == w + "_" for w in FAMILY_WORDS)


def findings(source: str, filename: str = "<string>"):
    """(line, enclosing function) of every startswith / removeprefix on a family word."""
    tree = ast.parse(source, filename)
    found = []

    def walk(node, function):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function = node.name
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("startswith", "removeprefix", "lstrip") and node.args:
            argument = node.args[0]
            texts = argument.elts if isinstance(argument, ast.Tuple) else [argument]
            if any(_is_family_text(t) for t in texts):
                found.append((node.lineno, function))
        for child in ast.iter_child_nodes(node):
            walk(child, function)

    walk(tree, "<module>")
    return found


def test_the_guard_sees_a_prefix_test():
    assert findings('x = name.startswith("geom_")') == [(1, "<module>")]
    assert findings('def f(n):\n    return n.startswith(("geom_", "stat_"))') == [(2, "f")]
    assert findings('def f(n):\n    return n.removeprefix("scale_fill_")') == [(2, "f")]
    assert findings('x = name.startswith("plotnine_")') == []
    assert findings('x = name.endswith("_x")') == []


def _production_files():
    for top in PRODUCTION:
        for path in sorted((ROOT / top).rglob("*.py")):
            relative = path.relative_to(ROOT).as_posix()
            if "/tests/" in relative or "/.venv/" in relative or "build" in path.relative_to(ROOT).parts or relative.startswith(("libs/viz_factory/tests", "app/tests")):
                continue
            if path.name.startswith("test_"):
                continue
            yield relative, path


def test_no_production_code_tests_the_start_of_a_component_name():
    bad = []
    seen_sites = set()
    for relative, path in _production_files():
        for line, function in findings(path.read_text(encoding="utf-8"), relative):
            if (relative, function) in VALUE_SITES:
                seen_sites.add((relative, function))
                continue
            bad.append(f"{relative}:{line} ({function})")
    assert not bad, "a component name is tested by its start; use utils.component_names:\n" + "\n".join(bad)
    assert seen_sites == set(VALUE_SITES), "VALUE_SITES lists a place that no longer tests a value: " + str(set(VALUE_SITES) - seen_sites)
