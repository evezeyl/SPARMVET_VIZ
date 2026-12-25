#!/usr/bin/env python3
"""Make INVENTED example data for the recipe testing/recipes/cgmlst_hamming.yaml.

WHY: the real cgMLST files are not public and stay in USER_DIRECTORY (read only). The golden
regression baseline needs real tables for this recipe, so this script invents a small set with the
same structure: the same two tables, the same columns and types, the same id form, the same pair
coverage (every unordered pair of isolates once, no diagonal, no reverse pair), the same rules
between the counts (compared = scheme size - missing in the pair; typed + missing of an isolate =
the scheme size, one value for the whole set). No real value is copied: the ids, the allele numbers
and the missing loci are drawn here from a fixed seed.

How the distances come about: each isolate gets an invented allele number at every locus of the scheme.
The isolates belong to a few invented groups (one founder each), and some are near copies of an earlier
isolate of their group, so that there are close pairs, pairs within a group and far pairs. Each isolate
has its own missing loci. The hamming distance of a pair is COUNTED from the two profiles over the loci
called in both, so it is a distance that two real profiles could have.

Files written to --out:
  invented_cgmlst_hamming_distance.tsv        one row per pair of isolates
  invented_cgmlst_additional_information.tsv  one line: species, schema, schema origin (invented)

Usage:
  ./.venv/bin/python assets/scripts/cgmlst_synthetic_data.py --out testing/data/cgmlst_hamming
  ./.venv/bin/python assets/scripts/cgmlst_synthetic_data.py --out tmpAI/cgmlst_check --n-samples 20 --seed 7

--out        folder to write (created when missing). Default: testing/data/cgmlst_hamming.
--seed       seed of the random draws (default 20261211): same seed, same bytes.
--n-samples  number of invented isolates (default 50, so 1225 pairs; at least 3).
"""
import argparse
import pathlib
import sys

import numpy as np

HAMMING_FILE = "invented_cgmlst_hamming_distance.tsv"
INFO_FILE = "invented_cgmlst_additional_information.tsv"
SCHEME_SIZE = 372
DEFAULT_SEED = 20261211
DEFAULT_SAMPLES = 50
COLUMNS = ["isolate1", "isolate2", "hamming", "compared_alleles_pair", "typed_alleles_pair", "missing_alleles_pair",
           "typed_alleles_isolate1", "typed_alleles_isolate2", "missing_alleles_isolate1", "missing_alleles_isolate2"]
INFO_LINE = ("Species\tSchema\tSchema origin\n"
             "Streptococcus invented\tinvented_cgmlst_schema_01.01.2000\tInvented by cgmlst_synthetic_data.py\n")


def make_ids(rng, n):
    """Invented ids of the form <number>_<k>_Stre_fasta; the number starts with 99, so it is not a real year prefix."""
    nums = rng.choice(np.arange(990000, 999999), size=n, replace=False)
    ids = []
    for i, v in enumerate(sorted(nums)):
        suffix = f"_{int(rng.integers(1, 10))}" if i % 3 else ""
        ids.append(f"{v}{suffix}_Stre_fasta")
    return ids


def make_profiles(rng, n):
    """Invented allele profiles (n isolates x SCHEME_SIZE loci). A mutation always gets a new allele number, so two changes never agree by chance."""
    ancestor = np.ones(SCHEME_SIZE, dtype=np.int64)
    new_allele = [2]

    def mutate(profile, k):
        out = profile.copy()
        for locus in rng.choice(SCHEME_SIZE, size=k, replace=False):
            out[locus] = new_allele[0]
            new_allele[0] += 1
        return out

    n_groups = max(2, n // 8)
    founders = [mutate(ancestor, int(rng.integers(30, 90))) for _ in range(n_groups)]
    weights = 1 / np.arange(1, n_groups + 1)          # groups of unequal size
    groups = rng.choice(n_groups, size=n, p=weights / weights.sum())
    profiles = []
    for i, g in enumerate(groups):
        earlier = [j for j in range(i) if groups[j] == g]
        if earlier and rng.random() < 0.35:           # near copy of an isolate of the same group: a close pair
            profiles.append(mutate(profiles[int(rng.choice(earlier))], int(rng.integers(0, 6))))
        else:
            profiles.append(mutate(founders[g], int(rng.integers(5, 30))))
    return np.array(profiles)


def make_rows(seed, n):
    """Return the rows (list of lists, COLUMNS order) of the invented pair table."""
    rng = np.random.default_rng(seed)
    ids = make_ids(rng, n)
    # missing loci per isolate: mostly small, a few larger (poor assemblies)
    missing = np.where(rng.random(n) < 0.2, rng.integers(60, 200, n), rng.integers(10, 30, n))
    profiles = make_profiles(rng, n)
    called = np.ones((n, SCHEME_SIZE), dtype=bool)
    for i in range(n):
        called[i, rng.choice(SCHEME_SIZE, size=int(missing[i]), replace=False)] = False
    rows = []
    for i in range(n):
        for j in range(i + 1, n):
            mi, mj = int(missing[i]), int(missing[j])
            both = called[i] & called[j]
            compared = int(both.sum())
            typed_pair = min(SCHEME_SIZE, compared + int(rng.integers(0, 5)))
            ham = int((profiles[i][both] != profiles[j][both]).sum())
            rows.append([ids[i], ids[j], ham, compared, typed_pair, SCHEME_SIZE - compared,
                         SCHEME_SIZE - mi, SCHEME_SIZE - mj, mi, mj])
    return rows


def write(out, seed, n):
    out.mkdir(parents=True, exist_ok=True)
    lines = ["\t".join(COLUMNS)] + ["\t".join(str(v) for v in r) for r in make_rows(seed, n)]
    (out / HAMMING_FILE).write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / INFO_FILE).write_text(INFO_LINE, encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default="testing/data/cgmlst_hamming", help="folder to write (default: testing/data/cgmlst_hamming)")
    p.add_argument("--seed", type=int, default=DEFAULT_SEED, help=f"seed of the draws (default {DEFAULT_SEED})")
    p.add_argument("--n-samples", type=int, default=DEFAULT_SAMPLES, help=f"number of invented isolates, at least 3 (default {DEFAULT_SAMPLES})")
    a = p.parse_args(argv)
    if a.n_samples < 3:
        print("--n-samples must be at least 3", file=sys.stderr)
        return 1
    write(pathlib.Path(a.out), a.seed, a.n_samples)
    return 0


if __name__ == "__main__":
    sys.exit(main())
