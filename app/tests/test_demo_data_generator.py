"""The demo data generator: the same seed writes the same bytes, another seed other files, and it writes only
into the folder it is told (item 382).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_demo_data_generator.py -q
"""
import hashlib
import subprocess
import sys

import pytest

from app.tests.demo_data_files import (FILES, SCRIPT, SHIPPED, SHIPPED_FILES_REPLACED, by_sample, passes, read_tables,
                                       run_generator)

# SHA-256 of each file of the default seed: a change of the data is made on purpose, here.
PINNED = {}


def _bytes(folder):
    return {name: (folder / filename).read_bytes() for name, filename in FILES.items()}


@pytest.fixture(scope="module")
def default_run(tmp_path_factory):
    out = tmp_path_factory.mktemp("default")
    result = run_generator(out)
    assert result.returncode == 0, result.stderr
    return out


def test_the_same_seed_writes_the_same_bytes(default_run, tmp_path):
    assert run_generator(tmp_path).returncode == 0
    assert _bytes(tmp_path) == _bytes(default_run)


def test_the_bytes_of_the_default_seed_are_pinned(default_run):
    assert {name: hashlib.sha256(data).hexdigest() for name, data in _bytes(default_run).items()} == PINNED


def test_only_the_ten_files_are_written(default_run):
    assert sorted(p.name for p in default_run.iterdir()) == sorted(FILES.values())


def test_another_seed_writes_other_files_with_the_same_designed_numbers(tmp_path, default_run):
    assert run_generator(tmp_path, "--seed", "5").returncode == 0
    assert all(_bytes(tmp_path)[name] != data for name, data in _bytes(default_run).items())
    tables = read_tables(tmp_path)
    samples = {r["sample_id"] for r in tables["metadata"]}
    assert len(samples - set(by_sample(tables["ResFinder"]))) == 4
    assert len([s for s, hits in by_sample(tables["ResFinder"]).items() if not any(passes(h) for h in hits)]) == 12


def test_the_folder_must_be_named():
    result = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
    assert result.returncode != 0 and "--out" in result.stderr


def test_files_that_exist_are_not_replaced_without_overwrite(tmp_path):
    (tmp_path / FILES["MLST"]).write_text("kept\n")
    result = run_generator(tmp_path)
    assert result.returncode != 0 and "--overwrite" in result.stderr
    assert (tmp_path / FILES["MLST"]).read_text() == "kept\n"
    assert len(list(tmp_path.iterdir())) == 1
    assert run_generator(tmp_path, "--overwrite").returncode == 0
    assert (tmp_path / FILES["MLST"]).read_text() != "kept\n"


def test_help_runs():
    result = run_generator("unused", "--help")
    assert result.returncode == 0 and "--seed" in result.stdout


@pytest.mark.skipif(not SHIPPED_FILES_REPLACED, reason="the shipped files are replaced in stage 2")
def test_the_shipped_files_are_a_fresh_run_of_the_default_seed(default_run):
    assert _bytes(SHIPPED) == _bytes(default_run)
