"""The invented cgMLST example data: reproducible, built like the real data, and holding no real value (D-1203)."""
import csv
import importlib.util
import pathlib
import subprocess

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
COMMITTED = ROOT / "testing" / "data" / "cgmlst_hamming"
_spec = importlib.util.spec_from_file_location("cgmlst_synthetic_data", ROOT / "assets" / "scripts" / "cgmlst_synthetic_data.py")
csd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(csd)


def _rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def _real_dir():
    out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout
    return pathlib.Path(out.splitlines()[0].split(" ", 1)[1]) / "USER_DIRECTORY" / "demo_data" / "converted"


def test_script_reproduces_the_committed_files(tmp_path):
    assert csd.main(["--out", str(tmp_path)]) == 0
    for name in (csd.HAMMING_FILE, csd.INFO_FILE):
        assert (tmp_path / name).read_bytes() == (COMMITTED / name).read_bytes()


def test_other_seed_gives_other_data(tmp_path):
    csd.main(["--out", str(tmp_path), "--seed", "1"])
    assert (tmp_path / csd.HAMMING_FILE).read_bytes() != (COMMITTED / csd.HAMMING_FILE).read_bytes()


def test_too_few_samples_is_refused(tmp_path):
    assert csd.main(["--out", str(tmp_path), "--n-samples", "2"]) == 1
    assert not (tmp_path / csd.HAMMING_FILE).exists()


@pytest.mark.parametrize("n", [3, 12, 50])
def test_structure_of_the_real_pair_table(tmp_path, n):
    csd.main(["--out", str(tmp_path), "--n-samples", str(n)])
    rows = _rows(tmp_path / csd.HAMMING_FILE)
    assert list(rows[0]) == csd.COLUMNS
    pairs = [(r["isolate1"], r["isolate2"]) for r in rows]
    ids = {i for p in pairs for i in p}
    assert len(ids) == n and len(rows) == n * (n - 1) // 2          # every unordered pair once
    assert len(set(pairs)) == len(pairs) and all(a != b for a, b in pairs)       # no repeat, no diagonal
    assert not any((b, a) in set(pairs) for a, b in pairs)                       # no reverse pair
    per_isolate = {}
    for r in rows:
        assert int(r["compared_alleles_pair"]) == csd.SCHEME_SIZE - int(r["missing_alleles_pair"])
        assert 0 <= int(r["hamming"]) <= int(r["compared_alleles_pair"])
        mi, mj = int(r["missing_alleles_isolate1"]), int(r["missing_alleles_isolate2"])
        assert max(mi, mj) <= int(r["missing_alleles_pair"]) <= mi + mj          # a locus missing in either isolate is missing in the pair
        for side in ("1", "2"):
            typed, miss = int(r[f"typed_alleles_isolate{side}"]), int(r[f"missing_alleles_isolate{side}"])
            assert typed + miss == csd.SCHEME_SIZE
            # the counts of an isolate are the same in all its pairs
            assert per_isolate.setdefault(r[f"isolate{side}"], (typed, miss)) == (typed, miss)


def test_the_committed_set_is_50_samples_and_every_pair_of_them():
    rows = _rows(COMMITTED / csd.HAMMING_FILE)
    assert len(rows) == 1225
    assert len({r[k] for r in rows for k in ("isolate1", "isolate2")}) == 50


def test_the_default_set_has_close_pairs_far_pairs_and_poor_assemblies(tmp_path):
    """The figures need something to show: the red class of the scatter (7 or less, the recipe's limit), far pairs, isolates that lost many alleles."""
    csd.main(["--out", str(tmp_path)])          # the script's output, which is the committed file (the first test)
    rows = _rows(tmp_path / csd.HAMMING_FILE)
    ham = [int(r["hamming"]) for r in rows]
    assert sum(h <= 7 for h in ham) >= 10
    assert sum(8 <= h <= 40 for h in ham) >= 50
    assert sum(h > 80 for h in ham) >= 300
    missing = {r[f"isolate{s}"]: int(r[f"missing_alleles_isolate{s}"]) for r in rows for s in "12"}
    assert 3 <= sum(m > 60 for m in missing.values()) <= len(missing) // 2


def test_hamming_counts_only_the_loci_called_in_both(tmp_path, monkeypatch):
    """Profiles that differ at every locus: the distance is then the number of compared loci, and never counts a missing one."""
    monkeypatch.setattr(csd, "make_profiles", lambda rng, n: np.arange(n)[:, None] * np.ones(csd.SCHEME_SIZE, dtype=int))
    rows = csd.make_rows(csd.DEFAULT_SEED, 8)
    assert all(r[2] == r[3] for r in rows)
    monkeypatch.setattr(csd, "make_profiles", lambda rng, n: np.zeros((n, csd.SCHEME_SIZE), dtype=int))
    assert all(r[2] == 0 for r in csd.make_rows(csd.DEFAULT_SEED, 8))


def test_no_real_value_is_in_the_invented_data(tmp_path):
    real = _real_dir()
    files = sorted(real.glob("*/*.tsv")) if real.is_dir() else []
    if not files:
        pytest.skip("the owner's real cgMLST files are not on this machine")
    real_ids, real_rows, real_words = set(), set(), set()
    for f in files:
        for r in _rows(f):
            real_rows.add(tuple(r.values()))
            if "isolate1" in r:
                real_ids |= {r["isolate1"], r["isolate2"]}
            else:
                real_words |= set(r.values())
    assert real_ids and real_words
    for seed in (csd.DEFAULT_SEED, 1, 2, 3):          # the committed seed and some others
        csd.main(["--out", str(tmp_path), "--seed", str(seed), "--n-samples", "50"])
        text = (tmp_path / csd.HAMMING_FILE).read_text() + (tmp_path / csd.INFO_FILE).read_text()
        assert not [i for i in real_ids if i in text]
        assert not [w for w in real_words if w in text]
        assert not real_rows & {tuple(r.values()) for r in _rows(tmp_path / csd.HAMMING_FILE)}
    committed = (COMMITTED / csd.HAMMING_FILE).read_text() + (COMMITTED / csd.INFO_FILE).read_text()
    assert not [i for i in real_ids | real_words if i in committed]
