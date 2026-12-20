"""The check codes of the recipe check and the recipe loader: one code, one meaning (spec section 11: ids are permanent).

The codes are read from the source with `ast` (every string constant that has the form of a code, in `libs/utils/src/utils`, and the
`code:` values of `recipe_spec.yaml`) and compared with the table of codes of `.claude/design/recipe_format_spec.md` section 11:
each code of the source is in the table, each code of the table is in the source or is marked retired there.

The named lists below hold today's state; a new entry in one of them is a decision, not a convenience.
"""
import ast
import re
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "libs" / "utils" / "src" / "utils"
SPEC = ROOT / ".claude" / "design" / "recipe_format_spec.md"
CODE = re.compile(r"^[A-Z]{1,3}[0-9]{1,2}$")
TIER_WORDS = {"T1", "T2", "T3"}   # the tiers, which have the form of a code
# Listed twice in the table: once in a range row and once in its own row (the same meaning).
TWO_ROWS_SAME_MEANING = {"GP07", "GP08"}

# Codes that carry two meanings today (found 2026-12-20; NOT renumbered here: a code is never reused, a new code is a decision).
TWO_MEANINGS_TODAY = {
    "F09": "a reserved word as place id; an id that ends with an export word",
    "N02": "two ids that differ only by capitals or Unicode form; two places with the very same id",
}
# One meaning, raised by both the loader (while reading) and the checker (for a tree the loader did not read).
ONE_MEANING_IN_TWO_FILES = {"T01", "T07", "E06"}   # E06: told by id_completion.py, marked an advice by recipe_check.py
# In the table and built, but written as a string nowhere in the source (the code is in text only, or the row is a rule
# of section 10 that other codes carry).
TABLE_ONLY = {"PA01": "recipe_paths.py names it in text; it is the shape rule of an example-data path",
              "X2": "section 10 rule, told by F03 and F05", "X3": "section 10 rule, told by E02", "X4": "removed (D-1365)",
              "X5": "removed (D-0771)", "X6": "section 10 rule, not a check", "X7": "section 10 rule, told by J08 and the graph"}


def _source_codes():
    """code -> set of file names that write it as a string constant (not a word in a docstring)."""
    places = defaultdict(set)
    for path in sorted(SRC.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        docstrings = {id(n.body[0].value) for n in ast.walk(tree)
                      if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))
                      and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings \
                    and CODE.match(node.value) and node.value not in TIER_WORDS:
                places[node.value].add(path.name)
    spec = yaml.safe_load((SRC / "recipe_spec.yaml").read_text(encoding="utf-8"))
    for forms in spec.get("from_forms", {}).values():
        for rule in forms.values():
            places[rule["code"]].add("recipe_spec.yaml")
    return places


def _expand(token):
    span = re.match(r"^([A-Z]+)(\d+)-[A-Z]*(\d+)$", token)
    if span:
        width = len(span.group(2))
        return [f"{span.group(1)}{n:0{width}d}" for n in range(int(span.group(2)), int(span.group(3)) + 1)]
    return [token]


def _table():
    """(code -> number of rows it has in section 11, the retired codes)."""
    lines = SPEC.read_text(encoding="utf-8").split("\n")
    start = next(i for i, line in enumerate(lines) if line.startswith("## 11."))
    end = next(i for i, line in enumerate(lines) if line.startswith("## 12"))
    rows, retired = defaultdict(int), set()
    for line in lines[start:end]:
        if not line.startswith("| ") or line.startswith("| ID"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        for token in cells[0].split(","):
            for code in _expand(token.strip()):
                rows[code] += 1
                if cells[1] == "-" or cells[1].startswith("REMOVED"):
                    retired.add(code)
    return rows, retired


def test_the_reading_finds_the_codes_it_should():
    """The reading is not empty and sees both families (a PASS with 0 codes would prove nothing)."""
    places, (rows, retired) = _source_codes(), _table()
    assert len(places) > 90 and len(rows) > 100
    assert {"T13", "F01"} <= set(places) and {"S07", "J14"} <= retired


def test_every_code_of_the_source_is_in_the_table():
    places, (rows, _) = _source_codes(), _table()
    assert sorted(set(places) - set(rows)) == []


def test_every_code_of_the_table_is_in_the_source_or_retired():
    places, (rows, retired) = _source_codes(), _table()
    assert sorted(set(rows) - set(places) - retired - set(TABLE_ONLY)) == []
    assert set(TABLE_ONLY) <= set(rows)        # a named exception that left the table must leave the list
    assert not set(TABLE_ONLY) & set(places)   # and one that entered the source must leave the list too


def test_a_code_has_one_row_in_the_table():
    rows, _ = _table()
    assert sorted(code for code, n in rows.items() if n > 1) == sorted(TWO_ROWS_SAME_MEANING)


def test_the_loader_wrapper_code_is_not_the_from_code():
    """F01 is the missing `from:` of the checker; the wrapper of a fragment is T13 of the loader (F01 never again)."""
    places = _source_codes()
    assert places["F01"] == {"recipe_check.py"}
    assert places["T13"] == {"recipe_loader.py"}


def test_a_code_of_two_files_is_named():
    """A code raised in the loader and in the checker is listed (one meaning, two places); no other code is in two files."""
    in_two = {code for code, files in _source_codes().items() if len(files - {"recipe_spec.yaml"}) > 1}
    assert in_two == ONE_MEANING_IN_TWO_FILES


def test_the_codes_with_two_meanings_are_named_and_still_exist():
    """F09 and N02 hold two meanings today (reported, not renumbered); the list leaves with the second meaning."""
    places, (rows, _) = _source_codes(), _table()
    for code in TWO_MEANINGS_TODAY:
        assert code in places and code in rows
