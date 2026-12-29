"""No advice of the recipe checker (nor of the join errors of the engine) sends the user to a key that is refused (REFUSED-KEY-IN-TEXTS).

Read: every text of the refused keys in `recipe_spec.yaml` (what to write instead), every text written in the code of the libraries (`libs/*/src`) and of `app/`, and the
instructions of the recipe agent. An occurrence that must stay is one line of `STAYS`, with its reason. A refused key is a key of `renamed`, `old_shapes` or `from_forms` that no element of the format holds. Keys that are also ordinary words
(`ORDINARY_WORDS`) cannot be told from the sentence around them and are not looked for.

# @deps
# consumes: libs/utils/src/utils/recipe_spec.yaml, libs/*/src/**/*.py, app/**/*.py, config/ui/agents/*.md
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
SOURCES = tuple(sorted(p.relative_to(REPO).as_posix() for folder in (*REPO.glob("libs/*/src"), REPO / "app") for p in folder.rglob("*.py")
                       if "tests" not in p.relative_to(REPO).parts))

_UTILS = "libs/utils/src/utils"
# (file, the words that stay): why. The words are taken out of the file's texts before the search, so another refused key beside them is still found.
STAYS = {
    ("app/handlers/export_handlers.py", "through the wrangling and the joins"): "the export report: the plain word for the data steps, not the key",
    ("app/handlers/export_handlers.py", "source → wrangling → join"): "the export report: the name of a kind of node of the lineage diagram",
    ("app/handlers/export_handlers.py", "lineage for this export"): "the export report: the sentence names the kinds of node of the diagram",
    ("app/modules/data_analysis_recipe_validator.py", "'wrangling' is not a key any more"): "a refusal that names the old key",
    ("app/shared/gate.py", "wrangling cannot run on this dataset"): "the plain word for the data steps of a table, not the key",
    ("app/shared/gate.py", "the wrangling step"): "the plain word for a data step, not the key",
    ("libs/transformer/src/transformer/data_wrangler.py", "wrangling step"): "the plain word for a data step, not the key",
    (f"{_UTILS}/contract_migration.py", "final_contract"): "the note of the migration tool says which old key it rewrote",
    (f"{_UTILS}/contract_migration.py", "output_fields removed"): "the note of the migration tool says which old key it removed",
    (f"{_UTILS}/from_migration.py", "target_dataset -> from"): "the note of the migration tool says which old key it rewrote",
    (f"{_UTILS}/from_migration.py", "still holds target_dataset"): "a refusal of the migration tool that names the old key",
    (f"{_UTILS}/from_migration.py", "both target_dataset and from"): "a refusal of the migration tool that names the old key",
    (f"{_UTILS}/from_migration.py", "ingredients -> from"): "the note of the migration tool says which old key it rewrote",
    (f"{_UTILS}/pipeline_error.py", "'wrangling' | 'assembly'"): "the name of a stage of the pipeline in the description of a field, not the key",
    (f"{_UTILS}/recipe_graph.py", "`ingredients` is now `from:`"): "a refusal that names the old key",
    (f"{_UTILS}/recipe_graph.py", "`target_dataset` is now `from:`"): "a refusal that names the old key",
    (f"{_UTILS}/recipe_migration.py", "display_name -> ui_label"): "the note of the migration tool says which old key it rewrote",
    (f"{_UTILS}/recipe_structure.py", " / wrangling"): "the label of a lineage step: the plain word, not the key",
    (f"{_UTILS}/strict_form_migration.py", "wrangling: "): "the migration tool writes and names the old key it rewrites",
    (f"{_UTILS}/strict_form_migration.py", "wrangling []"): "the note of the migration tool says which old form it rewrote",
    ("libs/viz_factory/src/viz_factory/checked_plot.py", "show_legend: false"): "show_legend is an argument of a plot layer; refused only in plot_defaults",
}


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


def _texts_without_what_stays(path: str):
    stays = [words for file, words in STAYS if file == path]
    for where, text in _written_in(path):
        for words in stays:
            text = text.replace(words, "")
        yield where, text


def test_no_message_of_the_code_names_a_refused_key():
    assert any(p.startswith("libs/viz_factory/") for p in SOURCES) and any(p.startswith("app/") for p in SOURCES)
    assert not {where: _named(text) for path in SOURCES for where, text in _texts_without_what_stays(path) if _named(text)}


def test_every_line_of_the_list_of_what_stays_is_still_needed():
    unused = [(path, words) for path, words in STAYS if not any(words in text and _named(text) for _, text in _written_in(path))]
    assert not unused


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
