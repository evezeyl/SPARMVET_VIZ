"""The output of other programs is read as UTF-8 (D-1297, refining D-1283).

Why: `subprocess.run(..., text=True)` decodes with the system locale; on Windows that is not UTF-8, so a Nordic letter in the
output of git, ps or the Claude CLI became another character or raised. The test walks app/, libs/, assets/scripts, scripts and
release with `ast` and fails on any call with `text=True` or `universal_newlines=True` and no `encoding`. A call that reads bytes
(no text mode) is not touched. The one exception by decision: the error text of Quarto uses `errors="replace"`, so that an
unreadable byte shows as the replacement character and does not stop the report from telling what went wrong.
Not run on Windows (the dev machine is Linux; the behaviour test below uses a byte that is not UTF-8 on any system).
"""
import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = ("app", "libs", "assets/scripts", "scripts", "release")
TEXT_KEYS = {"text", "universal_newlines"}


def text_calls_without_encoding(source: str) -> list[int]:
    found = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        keywords = {k.arg for k in node.keywords}
        text_mode = any(k.arg in TEXT_KEYS and isinstance(k.value, ast.Constant) and k.value.value is True for k in node.keywords)
        if text_mode and "encoding" not in keywords:
            found.append(node.lineno)
    return found


def test_checker_finds_the_calls_it_must_find():
    assert text_calls_without_encoding('subprocess.run(c, capture_output=True, text=True)') == [1]
    assert text_calls_without_encoding('subprocess.Popen(c, universal_newlines=True)') == [1]
    assert text_calls_without_encoding('subprocess.run(c, capture_output=True)') == []
    assert text_calls_without_encoding('subprocess.run(c, text=True, encoding="utf-8")') == []
    assert text_calls_without_encoding('FlatCopy(recipe_id=r, text=some_text)') == []


def test_every_text_mode_program_call_names_utf8():
    problems = []
    for folder in FOLDERS:
        for path in (ROOT / folder).rglob("*.py"):
            rel = path.relative_to(ROOT).as_posix()
            if "/tests/" in rel or "/.venv" in rel or "node_modules" in rel:
                continue
            for line in text_calls_without_encoding(path.read_text(encoding="utf-8")):
                problems.append(f"{rel}:{line}")
    assert not problems, 'Program output read in text mode without encoding="utf-8" (D-1297):\n' + "\n".join(problems)


def _quarto_call_keywords() -> dict:
    tree = ast.parse((ROOT / "app/handlers/export_handlers.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Call)
                and getattr(node.args[0].func, "id", "") == "render_command"):
            return {k.arg: ast.literal_eval(k.value) for k in node.keywords if isinstance(k.value, ast.Constant)}
    raise AssertionError("the Quarto render call of the export was not found")


def test_quarto_error_text_with_a_bad_byte_gives_the_replacement_character():
    keywords = _quarto_call_keywords()
    assert keywords.get("encoding") == "utf-8" and keywords.get("errors") == "replace"
    result = subprocess.run(
        [sys.executable, "-c", "import sys; sys.stderr.buffer.write(b'fail \\xff end')"],
        capture_output=True, text=keywords["text"], encoding=keywords["encoding"], errors=keywords["errors"],
    )
    assert result.stderr == "fail � end"


def test_other_program_output_is_strict_utf8():
    result = subprocess.run([sys.executable, "-c", "import sys; sys.stdout.buffer.write('æøå'.encode())"],
                            capture_output=True, text=True, encoding="utf-8")
    assert result.stdout == "æøå"
