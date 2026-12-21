"""Every formula of the shipped recipes is allowed by the formula check.

Moved from libs/utils/tests/test_formula_check.py (D-0801, M751 point 2a): these tests read the shipped app recipes, data or examples, so they belong to the app and not to the library.
"""
from pathlib import Path
import polars as pl
import pytest
import yaml
from utils.strict_yaml import NoShortcutLoader
from utils.formula_check import (
    FormulaError,
    MATH_FUNCTIONS,
    denied_methods,
    evaluate_formula,
    formula_problems,
    function_string_problems,
)

REPO = Path(__file__).resolve().parents[2]


class _ReadsIncludes(NoShortcutLoader):
    """The shipped recipes with their `!include` tags left unread: the formulas of an included file are found when that file is walked on its own."""


_ReadsIncludes.add_constructor("!include", lambda loader, node: None)


def _formulas_of(node, where):
    """Every formula text of a recipe in format 1: the values of a `named_exprs` mapping (`polars_with_columns`, `polars_group_by`, ...)."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "named_exprs" and isinstance(value, dict):
                yield from ((where, text) for text in value.values() if isinstance(text, str))
            else:
                yield from _formulas_of(value, where)
    elif isinstance(node, list):
        for item in node:
            yield from _formulas_of(item, where)


def test_every_formula_in_the_shipped_recipes_is_allowed():
    """The allow-list must keep the shipped recipes working: every `named_exprs` formula (recipe format 1) of config, testing, assets and the libs' tests.
    (It looked for the key `expression:` of the old format, held only by the 193 old plot-component recipes dropped in e330f03ce; the search found nothing and failed.)"""
    found = []
    for root in ("config", "testing", "assets", "libs"):
        for path in (REPO / root).rglob("*.yaml"):
            if ".venv" in path.parts or "outdated" in path.parts:
                continue
            try:
                document = yaml.load(path.read_text(encoding="utf-8", errors="ignore"), Loader=_ReadsIncludes)
            except yaml.YAMLError:
                continue        # not a recipe (or a file the strict loader refuses: judged by the recipe check, not here)
            found.extend(_formulas_of(document, str(path.relative_to(REPO))))
    assert found, "no shipped formula found: the search is broken"
    refused = [(p, t, formula_problems(t)) for p, t in found if formula_problems(t)]
    assert not refused, refused
