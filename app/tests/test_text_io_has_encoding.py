"""Every text read or write of the app's own files names its encoding (D-1190: the app's files are UTF-8).

Why: `open(path)` and `Path.read_text()` use the system locale. On a system that is not in UTF-8 mode a recipe with a Nordic
letter was refused as a "YAML syntax error". The test walks app/, libs/ and assets/scripts with `ast` and fails on a text-mode
`open`, `read_text` or `write_text` call without `encoding`. Binary calls (mode with "b") and non-file `open` (Image.open, os.open,
tarfile.open, zipfile `.open`) are not text reads. A file that may be in another encoding is read as bytes and detected by
`utils.text_encoding`; it needs no entry here.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_RECEIVERS = {"Image", "os", "tarfile", "zf", "tar", "zipfile"}
# (relative path, call) allowed without encoding, each with its reason; empty today.
ALLOWED: dict[tuple[str, str], str] = {}


def missing_encoding(source: str) -> list[tuple[int, str]]:
    found = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        keywords = {k.arg for k in node.keywords}
        if "encoding" in keywords or None in keywords:
            continue
        if isinstance(func, ast.Attribute) and func.attr in ("read_text", "write_text") and not (isinstance(func.value, ast.Name) and func.value.id == "reading"):
            found.append((node.lineno, func.attr))
        elif isinstance(func, ast.Name) and func.id == "open" or isinstance(func, ast.Attribute) and func.attr == "open":
            if isinstance(func, ast.Attribute):
                receiver = func.value
                if isinstance(receiver, ast.Name) and receiver.id in SKIP_RECEIVERS:
                    continue
                if isinstance(receiver, ast.Name) and receiver.id.endswith("zf"):
                    continue
                mode = node.args[0] if node.args else None
            else:
                mode = node.args[1] if len(node.args) > 1 else None
            for k in node.keywords:
                if k.arg == "mode":
                    mode = k.value
            if isinstance(mode, ast.Constant) and isinstance(mode.value, str) and "b" in mode.value:
                continue
            if mode is not None and not isinstance(mode, ast.Constant):
                continue
            found.append((node.lineno, "open"))
    return found


def test_checker_finds_the_calls_it_must_find():
    bad = 'open(p)\nopen(p, "r")\nPath(p).read_text()\nPath(p).write_text("x")\np.open()\n'
    assert len(missing_encoding(bad)) == 5
    good = (
        'open(p, encoding="utf-8")\nopen(p, "rb")\nPath(p).read_text(encoding="utf-8")\nImage.open(p)\n'
        'os.open(p, 0)\nzf.open(i)\nopen(p, "wb")\nPath(p).write_text("x", encoding="utf-8")\n'
    )
    assert missing_encoding(good) == []


def test_every_text_read_and_write_names_its_encoding():
    problems = []
    for folder in ("app", "libs", "assets/scripts", "scripts"):
        for path in (ROOT / folder).rglob("*.py"):
            rel = path.relative_to(ROOT).as_posix()
            if "/tests/" in rel or "/.venv" in rel or "node_modules" in rel or "build" in path.relative_to(ROOT).parts:      # build/: the copy a package build leaves (git-ignored)
                continue
            for line, call in missing_encoding(path.read_text(encoding="utf-8")):
                if (rel, call) not in ALLOWED:
                    problems.append(f"{rel}:{line} {call}")
    assert not problems, 'Text file access without encoding="utf-8":\n' + "\n".join(problems)
