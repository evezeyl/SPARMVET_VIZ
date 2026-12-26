"""Check the commands written in a document: start every `shiny run`, and check the options of script commands.

Why: launch commands in the test plan, the retest procedure and the guides are copied by
people. After a change of names or rules (ADR-091) a command can silently stop working.
This script finds the command lines, starts each one on a free port, waits for HTTP 200 (or
for the process to stop with a fatal message) and prints PASS or FAIL per command.

Only lines that start with one or more VAR=value settings (optionally after a leading "> " or
spaces) and contain `shiny run` are started. PYTHONPATH=. is added when missing. --reload is removed and the port is replaced.

Commands of the form `[VAR=value] ./.venv/bin/python <path>.py --option ...` or `python -m <module of this repository>`
are NOT run: the script is asked for its `--help` and every long option of the command must be listed there. A script
that does not exist, or does not use argparse, fails. They are read from lines that start with the command (also over
several lines ending in `\\`) and from `inline code` anywhere (table rows, list items). The command inside `$(...)`, after
` -- `, `&&`, `;` or `|` is a command of its own.
NOT seen: a command without `python` before it, options written as `[--option]`, values, missing required options,
placeholders such as `<script>.py`, and modules that are not of this repository (pytest, pip). An option of any
subcommand of a script is accepted. A script name that is not found from the root is looked for beside the document.
A command without options only has to exist. Run from the project root.

Examples:
  .venv/bin/python assets/scripts/check_launch_commands.py .claude/tasks/test_plan_2026-06.md
  .venv/bin/python assets/scripts/check_launch_commands.py README.md DEPLOYMENT_CHECKLIST.md --timeout 40
  .venv/bin/python assets/scripts/check_launch_commands.py docs/appendix/running_helper_scripts.qmd
"""
import argparse
import os
import re
import shlex
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

LINE = re.compile(r"^[>\s`$]*((?:[A-Z_]+=\S*\s+)+.*shiny run .*)$")


SCRIPT = re.compile(r"^[>\s$({]*(?:[A-Z_]+=\S*\s+)*(?:\S*\.venv/bin/|\./)?python3?\s+(?:-m\s+([\w.]+)|(\S+\.py))(?!\S)(.*)$")
SEPARATOR = re.compile(r"\s--(?=\s|$)|&&|;|\|")
SUBSTITUTION = re.compile(r"\$\(([^()]*)\)")


def commands_of(text: str):
    """Split a shell line into its commands and yield (script or "-m module", long options)."""
    parts, text = [], text.replace("\\|", "|")
    while (inner := SUBSTITUTION.search(text)):
        parts.append(inner.group(1))
        text = text[:inner.start()] + " " + text[inner.end():]
    parts.append(text)
    for part in parts:
        part = re.sub(r"\"[^\"]*\"|'[^']*'", " ", part)
        for command in SEPARATOR.split(re.split(r"(?:^|\s)#", part)[0]):
            m = SCRIPT.match(command)
            if m and not re.search(r"[<>{}*]", m.group(2) or ""):
                name = f"-m {m.group(1)}" if m.group(1) else m.group(2)
                yield name, re.findall(r"(?<!\S)--[A-Za-z][\w-]*", m.group(3))


def script_commands_in(path: Path):
    """Yield (line number, script or "-m module", long options) for each documented script command."""
    lines = path.read_text(encoding="utf-8").split("\n")
    n = 0
    while n < len(lines):
        start, line = n, lines[n]
        while line.rstrip().endswith("\\") and n + 1 < len(lines):
            n += 1
            line = line.rstrip()[:-1] + " " + lines[n].strip()
        n += 1
        if line.lstrip().startswith("```"):
            continue
        for text in re.findall(r"`([^`]+)`", line) or [line]:
            for script, flags in commands_of(text):
                if not script.startswith("-m ") and not Path(script).is_file() and (path.parent / script).is_file():
                    script = str(path.parent / script)
                yield start + 1, script, flags


def module_file(module: str, root: Path) -> Path | None:
    """The file of a module of this repository, or None for a module from elsewhere."""
    parts = module.split(".")
    for base in [root, *sorted(root.glob("libs/*/src"))]:
        for file in (base.joinpath(*parts).with_suffix(".py"), base.joinpath(*parts, "__main__.py")):
            if file.is_file():
                return file
    return None


def check_script_command(script: str, flags: list[str], root: Path) -> tuple[bool, str]:
    """Ask the script for its --help and compare the options of a documented command with it."""
    if script.startswith("-m "):
        file = module_file(script[3:], root)
        if file is None:
            return True, f"{script[3:]} is not a module of this repository: not checked"
        call = ["-m", script[3:]]
    else:
        file = root / script
        call = [str(file)]
    if not file.is_file():
        return False, f"script not found: {script}"
    if "argparse" not in file.read_text(encoding="utf-8"):
        if not flags:
            return True, f"{script} exists; it was not run"
        return False, f"{script} does not use argparse: not run"
    # the libraries of this checkout come first: the environment may install them from another one
    folders = [str(root), *map(str, sorted(root.glob("libs/*/src"))), os.environ.get("PYTHONPATH")]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, folders))}

    def help_of(*subcommand):
        return subprocess.run([sys.executable, *call, *subcommand, "--help"], cwd=root, env=env, capture_output=True,
                              text=True, encoding="utf-8", timeout=120)

    run = help_of()
    if run.returncode or "\noptions:\n" not in run.stdout:
        last = (run.stderr.strip() or "no 'options:' part in its help").split("\n")[-1]
        return False, f"--help of {script} failed: {last[:160]}"
    listed = options_in(run.stdout)
    subcommands = re.search(r"\npositional arguments:\n  \{([\w,-]+)\}", run.stdout)
    if subcommands and set(flags) - listed:
        for name in subcommands.group(1).split(","):
            listed |= options_in(help_of(name).stdout)
    unknown = [f for f in flags if f not in listed]
    return (False, f"{script} has no option {', '.join(unknown)}") if unknown else (True, "options accepted")


def options_in(help_text: str) -> set[str]:
    """The long options that the option lines of an argparse help list."""
    listed = set()
    for line in help_text.rsplit("\noptions:\n", 1)[-1].split("\n"):
        if re.match(r"  -", line):
            listed.update(re.findall(r"(?<![\w-])--[A-Za-z][\w-]*", re.split(r"\s{2,}", line.strip())[0]))
    return listed


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def commands_in(path: Path):
    for n, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        m = LINE.match(line)
        if m:
            cmd = re.sub(r"\s+", " ", m.group(1).strip().rstrip("`"))
            yield n, cmd


def try_command(cmd: str, timeout: int) -> tuple[bool, str]:
    port = free_port()
    cmd = re.sub(r"--reload\s*", "", cmd)
    if "PYTHONPATH=" not in cmd:
        cmd = "PYTHONPATH=. " + cmd
    cmd = re.sub(r"--port\s+\d+", f"--port {port}", cmd)
    if "--port" not in cmd:
        cmd += f" --port {port}"
    proc = subprocess.Popen(["bash", "-c", cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    start, status = time.time(), (False, "no answer before the timeout")
    try:
        while time.time() - start < timeout:
            if proc.poll() is not None:
                out = proc.stdout.read()
                fatal = [l for l in out.split("\n") if "[FATAL]" in l or "Error" in l]
                status = (False, (fatal[0] if fatal else out.strip().split("\n")[-1])[:160])
                break
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2) as r:
                    if r.status == 200:
                        status = (True, "HTTP 200")
                        break
            except Exception:
                time.sleep(1)
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()
    return status


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", type=Path, help="documents that contain commands")
    ap.add_argument("--timeout", type=int, default=45, help="seconds to wait for each app (default 45)")
    ap.add_argument("--list", action="store_true", help="only list the commands found")
    args = ap.parse_args()
    failed = 0
    for f in args.files:
        for n, cmd in commands_in(f):
            if args.list:
                print(f"{f}:{n}: {cmd}")
                continue
            ok, msg = try_command(cmd, args.timeout)
            failed += not ok
            print(f"{'PASS' if ok else 'FAIL'}  {f}:{n}  {msg}\n      {cmd[:150]}")
        for n, script, flags in script_commands_in(f):
            if args.list:
                print(f"{f}:{n}: {script} {' '.join(flags)}")
                continue
            ok, msg = check_script_command(script, flags, Path.cwd())
            failed += not ok
            print(f"{'PASS' if ok else 'FAIL'}  {f}:{n}  {msg}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
