"""A sentence that names a button takes the word from `app/modules/button_words.py` (walk W4: the notice said "press Add", the button said "Confirm and add").

Held here: the sentence of Try names the real label of the button; the button of the step bar, the button at each pending place and the Filters panel use the same constants; no fixed text of the
app spells a button's word itself, or the old name "Add to audit pipeline" that no button has any more.

Mutation index (seen failing): TRY_SENTENCE written with a literal "press Add."

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_button_words.py -q
"""
import ast
import re
from pathlib import Path

from app.modules import button_words, renamed_keys, step_bar
from app.modules.audit_add import ADD_LABEL
from app.modules.audit_try import NO_CONDITION, TRY_SENTENCE

ROOT = Path(__file__).resolve().parents[2]


def test_the_sentence_of_try_names_the_button_that_applies():
    assert TRY_SENTENCE == f"Try is a test. To apply, press {button_words.ADD_LABEL}."
    assert ADD_LABEL == button_words.ADD_LABEL == "Confirm and add"
    assert "press Add." not in TRY_SENTENCE


def test_the_other_sentences_name_the_buttons_by_the_same_constants():
    assert step_bar.TRY_BUTTON == button_words.TRY_LABEL
    for sentence in (NO_CONDITION, step_bar.NEEDS_CONDITION, step_bar.CONDITION_HINT):
        assert button_words.FILTER_ADD_LABEL in sentence
    assert button_words.ADD_LABEL in renamed_keys.FIX_IN_APP and button_words.TRY_LABEL in renamed_keys.FIX_IN_APP


STALE = re.compile(r"Add to audit pipeline|press Add\b|Confirm and add|Confirm & add")
ALLOWED = {"app/modules/button_words.py"}      # the one place that spells the labels


def _fixed_texts(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body
            and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
            yield n.lineno, n.value


def test_no_fixed_text_of_the_app_spells_a_button_word_itself():
    found = []
    for path in sorted((ROOT / "app").rglob("*.py")):
        rel = str(path.relative_to(ROOT))
        if "/tests/" in rel or rel in ALLOWED:
            continue
        found += [f"{rel}:{line}: {text[:80]!r}" for line, text in _fixed_texts(path) if STALE.search(text)]
    assert found == [], "a sentence spells the word of a button; take it from app/modules/button_words.py:\n" + "\n".join(found)


def test_the_scan_can_fail(tmp_path):
    sample = tmp_path / "x.py"
    sample.write_text('"""doc: press Add"""\nNOTICE = "To apply, press Add to audit pipeline."\n', encoding="utf-8")
    assert [t for _, t in _fixed_texts(sample) if STALE.search(t)] == ["To apply, press Add to audit pipeline."]
