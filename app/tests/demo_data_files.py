"""Reads the demo data folder for the demo data tests, with its own code (nothing of the generator is imported,
so that a mistake of the generator cannot hide in the check, the rule of app/tests/equality).

Until the shipped files are replaced (SHIPPED_FILES_REPLACED), the tests read a folder that the generator
writes in a subprocess. SPARMVET_DEMO_DATA_DIR points them at another folder.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "assets" / "scripts" / "generate_demo_data.py"
REFERENCE = ROOT / "assets" / "demo_reference"
SHIPPED = ROOT / "testing" / "data" / "1_test_data_ST22_dummy"
LOOKUP = ROOT / "config" / "references" / "amr_phenotypes" / "test_amr_categories_phenotype.tsv"
# AFTER REPLACEMENT: set to True; the tests then read the shipped files and check them against a fresh run.
SHIPPED_FILES_REPLACED = True

SUFFIX = "_20260307_105756.tsv"
FILES = {
    "metadata": "test_metadata" + SUFFIX,
    "Summary": "test_data_Summary" + SUFFIX,
    "Quality_metrics": "test_data_Quality_metrics" + SUFFIX,
    "FastP": "test_data_FastP" + SUFFIX,
    "Quast": "test_data_Quast" + SUFFIX,
    "Bracken": "test_data_Bracken" + SUFFIX,
    "ResFinder": "test_data_ResFinder" + SUFFIX,
    "PlasmidFinder": "test_data_PlasmidFinder" + SUFFIX,
    "MLST": "test_data_MLST_results" + SUFFIX,
    "VirulenceFinder": "test_data_VIGAS_VirulenceFinder" + SUFFIX,
}


def run_generator(out_dir, *extra):
    return subprocess.run([sys.executable, str(SCRIPT), "--out", str(out_dir), *extra],
                          capture_output=True, text=True, cwd=ROOT)


def data_folder(tmp_path_factory):
    override = os.environ.get("SPARMVET_DEMO_DATA_DIR")
    if override:
        return Path(override)
    if SHIPPED_FILES_REPLACED:
        return SHIPPED
    out = tmp_path_factory.mktemp("demo_data")
    result = run_generator(out)
    assert result.returncode == 0, result.stderr
    return out


def read_tsv(path):
    """Rows as dicts of text, exactly as written."""
    lines = Path(path).read_text(encoding="utf-8").rstrip("\n").split("\n")
    header = lines[0].split("\t")
    rows = [line.split("\t") for line in lines[1:]]
    assert all(len(row) == len(header) for row in rows), f"{path}: a line with another number of columns"
    return [dict(zip(header, row)) for row in rows]


def read_tables(folder):
    return {name: read_tsv(Path(folder) / filename) for name, filename in FILES.items()}


def reference_tables():
    return {name: read_tsv(REFERENCE / f"{name}.tsv")
            for name in ("resistance_genes", "sequence_types", "plasmid_replicons", "virulence_genes", "serotypes")}


def by_sample(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row["sample_id"], []).append(row)
    return groups


def passes(hit):
    """The limits of the recipe (D-0757): identity above 90 and overlap above 80."""
    return float(hit["%Identity"]) > 90 and float(hit["%Overlap"]) > 80


# A sample that the tests of a removal take out: it has hits in ResFinder (antimicrobial and disinfectant genes), a plasmid, virulence genes and a row in every other file.
_SAMPLE = "56464969"


def demo_sample():
    """The id of that sample. It FAILS when the sample is not in every shipped file, so that a test that removes it can never remove nothing and pass."""
    for name, rows in read_tables(SHIPPED).items():
        assert _SAMPLE in {row["sample_id"] for row in rows}, f"the demo data of {name} holds no sample {_SAMPLE}: choose another sample for the tests of a removal"
    return _SAMPLE
