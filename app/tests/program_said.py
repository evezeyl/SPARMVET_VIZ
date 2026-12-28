"""What a program a test ran (Quarto, pandoc) said, for the message of an assert: a test that throws the exit code and the error text away leaves a failure that cannot be explained.

`said(result)` takes the `subprocess.CompletedProcess` of `run_group`, `subprocess.run` or a `Popen` wrapped in one; it never judges the result.
"""
import subprocess

KEPT_LINES = 40


def _last(text) -> str:
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="replace")
    lines = (text or "").strip().splitlines()[-KEPT_LINES:]
    return "\n".join(lines) if lines else "(nothing)"


def said(result: subprocess.CompletedProcess) -> str:
    """The exit code and the last lines of stderr and stdout."""
    return f"exit code {result.returncode}\n--- stderr (last {KEPT_LINES} lines)\n{_last(result.stderr)}\n--- stdout (last {KEPT_LINES} lines)\n{_last(result.stdout)}"
