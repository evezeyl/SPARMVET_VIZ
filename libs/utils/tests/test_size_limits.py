"""The limits on the size of a data file and of a step (`utils.size_limits`), and the count of what a workbook unpacks to (`utils.zip_check`).

No test makes a large file: the limits are set small for the test."""
import io
import os
import subprocess
import sys
import zipfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from utils import size_limits
from utils.size_limits import MB, SizeLimits, file_refusal, size_limits_from
from utils.zip_check import unpacks_to_more_than


def test_the_defaults_are_the_decided_numbers():
    assert (SizeLimits().max_data_file_mb, SizeLimits().max_step_rows, size_limits.DEFAULT_TREND_LINE_ROWS) == (200, 10_000_000, 10_000)


def test_a_missing_block_or_key_keeps_the_default():
    assert size_limits_from({}) == size_limits_from({"size_limits": None}) == size_limits_from({"size_limits": {}}) == SizeLimits()
    assert size_limits_from({"size_limits": {"max_step_rows": 7}}) == SizeLimits(max_step_rows=7)
    assert size_limits_from({"size_limits": {"max_data_file_mb": 9}}) == SizeLimits(max_data_file_mb=9)


@pytest.mark.parametrize("key", ["max_data_file_mb", "max_step_rows"])
@pytest.mark.parametrize("value", ["many", "200", 0, -1, 2.5, True, None])
def test_a_value_that_is_no_whole_number_above_0_is_refused_naming_the_key(key, value):
    with pytest.raises(ValueError) as caught:
        size_limits_from({"size_limits": {key: value}}, "/x/dep.yaml")
    text = str(caught.value)
    assert f"size_limits.{key}" in text and "/x/dep.yaml" in text and "whole number above 0" in text and "\n" not in text


@pytest.mark.parametrize("block", [{"max_rows": 5}, [5], 5])
def test_an_unknown_key_or_no_block_is_refused(block):
    with pytest.raises(ValueError, match="max_step_rows"):
        size_limits_from({"size_limits": block})


def test_a_file_of_the_limit_is_read_and_one_byte_more_is_refused():
    with size_limits.using(max_data_file_mb=2):
        assert file_refusal("a.tsv", 2 * MB) is None
        what, way_out = file_refusal("a.tsv", 2 * MB + 1)
    assert "'a.tsv' is too large: it is 2.1 MB" in what and "at most 2.0 MB" in what
    assert "size_limits.max_data_file_mb" in way_out


def test_using_gives_the_limits_back():
    before = size_limits.current()
    with pytest.raises(RuntimeError):
        with size_limits.using(max_step_rows=1):
            raise RuntimeError
    assert size_limits.current() == before


@pytest.mark.parametrize("key", ["max_data_file_mb", "max_step_rows"])
@pytest.mark.parametrize("value", ["many", None, 0, -1, 2.5, True, MagicMock()])
def test_a_limit_that_is_no_whole_number_above_0_cannot_be_set_and_the_old_one_stays(key, value):
    before = size_limits.current()
    with pytest.raises(ValueError) as caught:
        with size_limits.using(**{key: value}):
            pass
    assert f"size_limits.{key} must be a whole number above 0" in str(caught.value) and "\n" not in str(caught.value)
    assert size_limits.current() == before


@pytest.mark.parametrize("value", [None, 5, {"max_step_rows": 5}, MagicMock()])
def test_use_takes_only_size_limits_and_the_old_ones_stay(value):
    before = size_limits.current()
    with pytest.raises(TypeError, match="must be a SizeLimits"):
        size_limits.use(value)
    assert size_limits.current() == before


def test_the_limits_one_test_sets_are_put_back_before_the_next(tmp_path):
    """The limits are one value of the process: the fixture of the root `conftest.py` puts them back, also when a test leaves them set."""
    root = Path(__file__).resolve().parents[3]
    (tmp_path / "conftest.py").write_text((root / "conftest.py").read_text())
    (tmp_path / "pytest.ini").write_text("[pytest]\n")
    (tmp_path / "test_two.py").write_text(
        "from utils import size_limits\n\n\n"
        "def test_1_leaves_them_set():\n    size_limits.use(size_limits.SizeLimits(max_step_rows=1))\n\n\n"
        "def test_2_finds_the_default():\n    assert size_limits.current() == size_limits.SizeLimits()\n")
    env = {**os.environ, "PYTHONPATH": str(root / "libs" / "utils" / "src")}
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:randomly", "test_two.py"],
                         cwd=tmp_path, env=env, capture_output=True, text=True, timeout=300)
    assert run.returncode == 0 and "2 passed" in run.stdout, run.stdout + run.stderr


# --- what a zip unpacks to ----------------------------------------------------------------------------------------------------
def _zip(path, sizes, compression=zipfile.ZIP_DEFLATED):
    with zipfile.ZipFile(path, "w", compression) as archive:
        for number, size in enumerate(sizes):
            archive.writestr(f"part{number}.xml", b"a" * size)
    return path


@pytest.mark.parametrize("compression", [zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED])
def test_the_members_are_added_up_and_the_limit_itself_passes(tmp_path, compression):
    path = _zip(tmp_path / "a.zip", [600, 401], compression)
    assert unpacks_to_more_than(path, 1001) is False
    assert unpacks_to_more_than(path, 1000) is True


def _claims(path, told: int):
    """The same zip with every size of its list and of its headers rewritten to `told` (the lie of a list)."""
    raw = bytearray(path.read_bytes())
    for mark, offset in ((b"PK\x03\x04", 22), (b"PK\x01\x02", 24)):
        at = raw.find(mark)
        while at >= 0:
            raw[at + offset:at + offset + 4] = told.to_bytes(4, "little")
            at = raw.find(mark, at + 4)
    path.write_bytes(bytes(raw))
    return path


def test_a_list_that_tells_a_smaller_size_does_not_pass(tmp_path):
    """The bytes are counted as they come out: a member that says 10 bytes and holds 3 MB is over a limit of 1 MB."""
    path = _claims(_zip(tmp_path / "a.zip", [3 * MB]), 10)
    assert sum(info.file_size for info in zipfile.ZipFile(path).infolist()) == 10
    assert unpacks_to_more_than(path, MB) is True


def test_a_list_that_tells_a_smaller_size_within_the_limit_is_read_to_the_end(tmp_path):
    assert unpacks_to_more_than(_claims(_zip(tmp_path / "a.zip", [500]), 10), 499) is True
    assert unpacks_to_more_than(_claims(_zip(tmp_path / "b.zip", [500]), 10), 500) is False


def test_another_compression_is_refused_not_counted(tmp_path):
    with pytest.raises(zipfile.BadZipFile, match="part0.xml"):
        unpacks_to_more_than(_zip(tmp_path / "a.zip", [10], zipfile.ZIP_BZIP2), 1000)


def test_an_error_marked_whole_is_not_cut_by_the_build():
    from utils.build_failure import short_engine_text

    error = ValueError("x" * 600)
    assert len(short_engine_text(error)) <= 404
    error.whole_text = True
    assert short_engine_text(error) == "x" * 600
