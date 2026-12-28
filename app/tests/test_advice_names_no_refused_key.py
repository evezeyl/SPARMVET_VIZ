"""No advice of the recipe checker (nor of the join errors of the engine) sends the user to a key that is refused (REFUSED-KEY-IN-TEXTS).

Read: every text of the refused keys in `recipe_spec.yaml` (what to write instead), every text written in `recipe_check.py`, the join errors of the engine, and the
instructions of the recipe agent. A refused key is a key of `renamed`, `old_shapes` or `from_forms` that no element of the format holds. Keys that are also ordinary words
(`ORDINARY_WORDS`) cannot be told from the sentence around them and are not looked for.

# @deps
# consumes: libs/utils/src/utils/recipe_spec.yaml, libs/utils/src/utils/recipe_check.py, libs/transformer/src/transformer/data_assembler.py, libs/transformer/src/transformer/actions/polars_time_joins.py, config/ui/agents/*.md
# @end_deps
"""
import ast
import re
from pathlib import Path

import pytest
from utils.recipe_check import check_recipe, spec

REPO = Path(__file__).resolve().parents[2]
SECTIONS = ("renamed", "old_shapes", "from_forms")
ORDINARY_WORDS = {"category", "comments", "difficulty", "family", "fields", "height", "label", "labs", "metadata", "pattern", "reads", "recipe", "spec", "title"}
SOURCES = ("libs/utils/src/utils/recipe_check.py", "libs/transformer/src/transformer/data_assembler.py", "libs/transformer/src/transformer/actions/polars_time_joins.py")


def _refused_words() -> set:
    elements = [e for e in spec()["elements"].values() if isinstance(e, dict)]
    held = {key for e in elements for part in ("required", "optional") for key in e.get(part, ())}
    refused = {key for section in SECTIONS for keys in spec()[section].values() for key in keys}
    return refused - held - ORDINARY_WORDS


def _named(text: str) -> list:
    """The refused keys a text names. Not advice to write a key: the sentence that says it does not exist ("there is no wrangling key now"), and the
    engine's plain word "ingredients" for the tables a join was given ("no ingredients", "Available ingredients:")."""
    text = re.sub(r"there is no \w+ (key|container) now|\bno ingredients\b|\bAvailable ingredients:", "", text)
    return sorted(word for word in _refused_words() if re.search(rf"(?<![\w.]){word}(?!\w)", text))


def _advice_of_the_specification():
    for section in SECTIONS:
        for element, keys in spec()[section].items():
            for key, rule in keys.items():
                # `text` of from_forms says which old key was found; only `fix` is the advice
                yield f"{section}.{element}.{key}", rule["fix"] if isinstance(rule, dict) else rule


def _written_in(path: str):
    tree = ast.parse((REPO / path).read_text(encoding="utf-8"))
    docstrings = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
                  and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and " " in n.value and id(n) not in docstrings:
            yield f"{path}:{n.lineno}", n.value


def test_the_search_finds_a_refused_key():
    assert "wrangling" in _refused_words()
    assert _named("the type is changed in its own wrangling") == ["wrangling"]
    assert _named("write tier1; there is no wrangling key now") == []


def test_no_advice_of_the_specification_names_a_refused_key():
    assert not {where: _named(text) for where, text in _advice_of_the_specification() if _named(text)}


@pytest.mark.parametrize("path", SOURCES)
def test_no_message_of_the_code_names_a_refused_key(path):
    found = {where: _named(text) for where, text in _written_in(path) if _named(text)}
    assert not found


def test_the_instructions_of_the_recipe_agent_name_no_refused_key():
    lines = {f"{p.name}:{n}": line for p in (REPO / "config" / "ui" / "agents").glob("recipe_agent*.md")
             for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)}
    assert lines and not {where: _named(line) for where, line in lines.items() if _named(line)}


def test_the_advice_for_a_wrangling_key_at_the_top_can_be_followed():
    """The advice names keys that a table of data_schemas holds."""
    problems = [p for p in check_recipe({"wrangling": {}}).problems if p.path == "wrangling"]
    assert problems, "a top-level wrangling key is no longer refused"
    held = spec()["elements"]["schema"]
    for key in ("tier1", "tier2", "tier3"):
        assert key in problems[0].fix and key in (*held["required"], *held["optional"])
