"""The message of an assert on a program a test ran (`app/tests/program_said.py`) holds the exit code and the last lines of what the program said; and no test that renders with Quarto throws them away."""
import ast
import subprocess
from pathlib import Path

from app.tests.program_said import KEPT_LINES, said

TESTS = Path(__file__).resolve().parent


def _done(code, out, err):
    return subprocess.CompletedProcess(["quarto"], code, out, err)


def test_the_exit_code_and_the_last_lines_of_both_streams_are_said():
    message = said(_done(3, "out one\nout two\n", "\n".join(f"err {i}" for i in range(KEPT_LINES + 5))))
    assert message.startswith("exit code 3\n")
    assert "out two" in message and f"err {KEPT_LINES + 4}" in message
    assert "err 4\n" not in message and "err 5\n" in message


def test_bytes_and_nothing_are_said():
    message = said(_done(-9, b"\xff broken", None))
    assert "exit code -9" in message and "broken" in message and "(nothing)" in message


# the file whose tests run Quarto through its own `_render`, which returns the result
_THROUGH_A_HELPER = "test_export_report_texts.py"


def _renders(path: Path, function: ast.FunctionDef) -> bool:
    words = {n.value for n in ast.walk(function) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    calls = {n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", "") for n in ast.walk(function) if isinstance(n, ast.Call)}
    if path.name == _THROUGH_A_HELPER and "_render" in calls:
        return True
    return {"quarto", "render"} <= words and bool(calls & {"run_group", "run"})


def test_every_quarto_run_of_the_tests_says_what_quarto_said():
    silent = []
    for path in sorted(TESTS.glob("test_*.py")):
        if path.name == Path(__file__).name:
            continue
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.FunctionDef) and _renders(path, node):
                names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
                returned = any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(node))
                if "said" not in names and not returned:
                    silent.append(f"{path.name}::{node.name}")
    assert silent == []
