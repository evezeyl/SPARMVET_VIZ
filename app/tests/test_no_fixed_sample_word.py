"""The app is for any data (item 643, item 653): no text of the app has a fixed word "sample" for what is counted. A recipe names it (its section `entity`, `utils.entity_words`); where no recipe is
open the app says "entity" or "entities", or words that need no noun ("ids").

The guard reads every string of the Python code of `app/` and `libs/*/src` (docstrings and comments are not shown to anyone and are not read) and the help texts, and fails on one that holds the
word sample or samples. What may keep it is named below with its reason; an entry that no longer matches fails too, so the list cannot go stale.

# @deps
# consumes: libs/utils/src/utils/entity_words.py
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_fixed_sample_word.py -q
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORD = re.compile(r"(?<![A-Za-z0-9_])samples?(?![A-Za-z0-9_])", re.IGNORECASE)

# (file, a part of the text): why it may keep the word
EXCEPTIONS = {
    # a key of the program, never shown
    ("app/handlers/audit_stack.py", "samples"): "the key of a reader of HOME and of a fold, the CSS class",
    ("app/handlers/audit_stack.py", "audit_stack.samples"): "the name of a fault place in the log of the program",
    ("app/handlers/audit_stack.py", "spv-text-sm spv-audit-samples"): "a CSS class",
    ("app/handlers/home_theater.py", "samples"): "the key of a reader of HOME",
    ("app/modules/audit_sections.py", "samples"): "the key of the fold of the counts",
    # the action polars_sample: a random sample of rows, a term of statistics
    ("app/modules/audit_readers.py", "(head, sample or unique)"): "names of actions",
    ("libs/transformer/src/transformer/actions/polars_calls.py", "sample"): "the action and its Polars method",
    ("libs/transformer/src/transformer/actions/polars_calls.py", "A random sample of rows"): "a random sample of rows",
    ("libs/transformer/src/transformer/step_rows.py", "this sample"): "the random sample of rows a step asks for",
    ("libs/utils/src/utils/formula_check.py", "sample"): "the action and the Polars method of that name",
    ("libs/utils/src/utils/formula_check.py", "random sample of rows"): "a random sample of rows",
    ("libs/utils/src/utils/step_migration.py", "sample"): "the Polars method of that name",
    # statistics
    ("libs/transformer/src/transformer/actions/polars_aggregations.py", "the sample standard deviation"): "statistics",
    ("libs/transformer/src/transformer/actions/polars_aggregations.py", "the sample variance"): "statistics",
    ("libs/transformer/src/transformer/actions/polars_aggregations.py", "1 (sample)"): "statistics",
    ("libs/viz_factory/src/viz_factory/geoms/core.py", "sample"): "statistics: sample size, sample quantiles",
    ("libs/viz_factory/src/viz_factory/rows_not_drawn.py", "sample"): "the aesthetic `sample` of plotnine",
    ("app/modules/gallery_viewer.py", "Data Sample"): "a sample of the data of an example (an extract), not what is counted",
    ("app/src/help/gallery.md", "Sample Size"): "statistics: the size of a sample",
    ("app/src/help/gallery.md", "Data Sample"): "a sample of the data of an example (an extract)",
    ("app/src/help/gallery.md", "example's sample data"): "a sample of data",
    # an example introduced as an example
    ("app/src/help/home.md", "for example samples"): "introduced as an example",
    ("app/blueprint/form_model.py", "for example the sample"): "introduced as an example",
    ("libs/transformer/src/transformer/actions/texts.py", "for example the sample and the gene"): "introduced as an example",
    ("libs/transformer/src/transformer/actions/texts.py", "for example the number of samples"): "introduced as an example",
    ("libs/transformer/src/transformer/actions/texts.py", "Keep a random sample of the rows"): "a random sample of rows",
    ("libs/test_lab/src/test_lab/dummy.py", "Example: python -m test_lab.dummy"): "a command-line example",
    # read in the module, never shown
    ("libs/utils/src/utils/engine_boundary.py", "from a sample of its file"): "the description of a place of an engine, for developers",
    ("libs/utils/src/utils/table_compare.py", "sample"): "CANNOT_CATCH: the limits of the comparison for the documentation of the code, on no screen",
}


def texts():
    """(file, line, text) of every string the guard reads."""
    for folder in ("app", "libs"):
        for path in sorted((ROOT / folder).rglob("*.py")):
            relative = path.relative_to(ROOT).as_posix()
            if "/tests/" in f"/{relative}" or (folder == "libs" and "/src/" not in relative) or "/build/" in relative:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            docstrings = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                          and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
                    yield relative, node.lineno, node.value
    for path in sorted((ROOT / "app/src/help").glob("*.md")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            yield path.relative_to(ROOT).as_posix(), number, line


def judged():
    """(the texts with the word that nothing allows, the exceptions that were used)."""
    bad, used = [], set()
    for file, line, text in texts():
        if not WORD.search(text):
            continue
        keys = [(f, part) for (f, part) in EXCEPTIONS if f == file and part in text]
        # a bare key of the program ("sample", "samples") allows only that very string, never a sentence that holds it
        keys = [(f, part) for f, part in keys if part not in ("sample", "samples") or text.strip() == part
                or file.endswith(("geoms/core.py", "table_compare.py"))]
        used.update(keys)
        if not keys:
            bad.append(f"{file}:{line}: {text[:160]!r}")
    return bad, used


def test_no_text_of_the_app_has_a_fixed_word_sample():
    bad, used = judged()
    assert bad == [], "write the recipe's word (utils.entity_words) or 'ids':\n" + "\n".join(bad)
    assert set(EXCEPTIONS) - used == set(), "exceptions that match nothing any more"


def test_the_guard_finds_the_word_and_passes_an_identifier():
    assert WORD.search("Samples removed") and WORD.search("samples: 3 before") and WORD.search("the removed sample.")
    assert not WORD.search("sample_id") and not WORD.search("polars_sample") and not WORD.search("resample")
