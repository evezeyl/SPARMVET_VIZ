"""`utils.zip_write`: a zip is written whatever `SOURCE_DATE_EPOCH` of the computer holds, and otherwise it is the zip `zipfile` writes.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_zip_write.py -q
"""

# @deps
# consumes: libs/utils/src/utils/zip_write.py
# @end_deps
import ast
import io
import os
import time
import zipfile
from pathlib import Path

import pytest

from utils.zip_write import ZipWriter, drop_unreadable_source_date_epoch, zip_date_time

FIRST = (1980, 1, 1, 0, 0, 0)
LAST = (2107, 12, 31, 23, 59, 58)
START_1980 = 315532800      # 1980-01-01 00:00:00 UTC
ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def utc(monkeypatch):
    monkeypatch.setenv("TZ", "UTC")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


@pytest.mark.parametrize("value, expected", [
    ("0", FIRST), (str(START_1980 - 2), FIRST), (str(START_1980), FIRST), (str(START_1980 + 2), (1980, 1, 1, 0, 0, 2)),
    ("-1", FIRST), ("-99999999999999999999", FIRST), ("99999999999", LAST), ("99999999999999999999", LAST),
])
def test_the_member_time_is_one_a_zip_holds(utc, monkeypatch, value, expected):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", value)
    assert zip_date_time() == expected


@pytest.mark.parametrize("value", [None, "", "abc", "1.5"])
def test_no_number_counts_as_not_set(utc, monkeypatch, value):
    monkeypatch.delenv("SOURCE_DATE_EPOCH", raising=False)
    if value is not None:
        monkeypatch.setenv("SOURCE_DATE_EPOCH", value)
    before = time.gmtime(time.time() - 3)[:6]
    assert before <= zip_date_time() <= time.gmtime(time.time() + 3)[:6]


def _written(maker, folder: Path) -> bytes:
    buffer = io.BytesIO()
    with maker(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("a/text.txt", "Nordic å " * 50)
        archive.writestr("a/bytes.bin", bytes(range(256)))
        archive.writestr("a/folder/", "")
        archive.write(folder / "file.txt", "a/file.txt")
    return buffer.getvalue()


def test_the_zip_equals_the_one_of_the_standard_library(monkeypatch, tmp_path):
    (tmp_path / "file.txt").write_text("x")
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1000000000")
    assert _written(ZipWriter, tmp_path) == _written(zipfile.ZipFile, tmp_path)


def test_a_file_older_than_1980_is_added(tmp_path):
    (tmp_path / "file.txt").write_text("x")
    os.utime(tmp_path / "file.txt", (0, 0))
    archive = zipfile.ZipFile(io.BytesIO(_written(ZipWriter, tmp_path)))
    assert archive.getinfo("a/file.txt").date_time == FIRST and archive.read("a/file.txt") == b"x"


@pytest.mark.parametrize("value, dropped", [("abc", True), ("1.5", True), ("99999999999999999999", True), ("0", False), ("-1", False), ("", False), (None, False)])
def test_only_a_value_no_date_can_be_made_of_is_removed(monkeypatch, value, dropped):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", value or "")
    if value is None:
        monkeypatch.delenv("SOURCE_DATE_EPOCH")
    assert drop_unreadable_source_date_epoch() is dropped
    assert os.environ.get("SOURCE_DATE_EPOCH") == (None if dropped else value)


def test_every_zip_the_app_writes_goes_through_the_one_writer():
    """A new `zipfile.ZipFile(..., "w")` in the app or a library would bring the fault back. A member given as a `ZipInfo` with a fixed time needs no writer."""
    fixed_times = {"app/testlab/model.py", "libs/test_lab/src/test_lab/dummy.py", "libs/utils/src/utils/zip_write.py"}
    found = []
    for path in [*ROOT.glob("app/**/*.py"), *ROOT.glob("libs/*/src/**/*.py")]:
        name = path.relative_to(ROOT).as_posix()
        if "/tests/" in name or name in fixed_times:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", None)) == "ZipFile"):
                continue
            modes = [*node.args[1:2], *(k.value for k in node.keywords if k.arg == "mode")]
            if any(isinstance(m, ast.Constant) and m.value in ("w", "a", "x") for m in modes):
                found.append(f"{name}:{node.lineno}")
    assert found == []
