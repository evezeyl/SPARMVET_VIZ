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
PINNED = {
    "metadata": "efb9bdd0d2563f6b27093c991271331be724c1e237aaa93be21c93c17cf091e6",
    "Summary": "c16eeb4bf69f2f2487cabeb359e4718e307a4ad9051b169a00d7f972c2d5c763",
    "Quality_metrics": "6f8f56858a27efdef57286efbcf9e947e2cdd6529887d426ab50b4ad202ead43",
    "FastP": "0e6083436402e5ca27990789be7f65dc4b170d5522900262d1db0724eaf1841a",
    "Quast": "c0e1f17a4b80c0ce7831f7fb867ed9a0465f35d18d84697e97b8cfc36a273441",
    "Bracken": "ccfe24b8a74fb3d1919b1e01b9325bc46371e216bd97cef30cd801574e99589c",
    "ResFinder": "35867aac06e99380ee91139c1d160e7722ee34846b29d1d7dc5c39d6b685788c",
    "PlasmidFinder": "85767b4d42abb5b187153c7d01add8b54dc84c1da0be86d13da7982e41759a14",
    "MLST": "e13c035a1e4eefa0a371b867f5c7e1a1f1cf1866ef8738ed7084a9f468c639c3",
    "VirulenceFinder": "5660d406e887b4f38d7f65d6e7b7df6c24df0a2fd237c711ca0ba72024050ad0",
}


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
