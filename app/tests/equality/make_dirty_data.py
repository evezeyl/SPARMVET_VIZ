"""Make the deliberately dirty copy of the data of `1_test_data_ST22_dummy` (the three files of the ResFinder, PlasmidFinder and metadata tables), and the staged recipes that read it.

(EQUALITY-CHECK-1, PROVISIONAL; re-pointed on 2026-11-29 from the dropped recipe `2_test_data_ST22_dummy` to the demo recipe.) The shipped test data is clean: the filters of the
recipe remove few rows, no value is missing, every sample id matches. This script writes small synthetic edits of the three shipped files, so that the equality test
(`test_recipe_equals_hand_written.py`) exercises what a real, messy data set does.

It writes, under --out-dir (default `app/tests/equality`):
  data/dirty/      the three files with the defects listed in `data/dirty/EDITS.md`
  data/emptied/    the same three files, but the plasmid filter leaves no hit (every sample keeps one empty line, "no hit")
  recipes/         staged recipes: the part of the shipped demo recipe that reads those files (the two tables ResFinder and PlasmidFinder, the metadata, the reference table,
                   the two joins and the three plots), as ONE file with the fragments written in it, pointing at the staged data (the shipped recipe is not changed)

Only the columns the recipe declares are written (the other columns, with the long sequences, are not read by the recipe). The edits are chosen with a fixed seed, so a second
run gives the same bytes. Run with the repository's Python (`./.venv/bin/python`, `PYTHONPATH` as for the tests): the staging reads the recipe with `utils.recipe_loader`.

Run:
  ./.venv/bin/python app/tests/equality/make_dirty_data.py            # writes the files
  ./.venv/bin/python app/tests/equality/make_dirty_data.py --help
"""
import argparse
import copy
import os
import csv
import random
from pathlib import Path

import yaml

RECIPE_ID = "1_test_data_ST22_dummy"
SOURCE_DIR = "testing/data/1_test_data_ST22_dummy"
FILES = {
    "metadata": "test_metadata_20260307_105756.tsv",
    "amr": "test_data_ResFinder_20260307_105756.tsv",
    "plasmid": "test_data_PlasmidFinder_20260307_105756.tsv",
    "mlst": "test_data_MLST_results_20260307_105756.tsv",      # the list of samples of the two joins with metadata; copied, never edited
}
# The columns the recipe declares (`original_name` of the input_fields), in the file's order.
COLUMNS = {
    "metadata": ["sample_id", "Source", "Year", "Country"],
    "amr": ["sample_id", "Gene", "Predicted Phenotype", "CGE Predicted Phenotype", "%Identity", "%Overlap", "Accession"],
    "plasmid": ["sample_id", "Plasmid", "%Identity", "%Overlap", "Accession"],
    "mlst": ["sample_id", "Scheme", "Sequence Type", *[f"Locus {i}" for i in range(1, 8)]],
}
# Staged recipes: scenario name -> (recipe id, data folder, the recipe's null_values)
SCENARIOS = {
    "dirty": (f"{RECIPE_ID}_dirty", "dirty", [""]),
    "emptied": (f"{RECIPE_ID}_emptied", "emptied", [""]),
    # the shipped recipe's own rule (no text means missing) on the dirty data: an empty number cell cannot be read
    "dirty_no_null_text": (f"{RECIPE_ID}_dirty_no_null_text", "dirty", []),
}
# The part of the shipped recipe that the equality check covers.
KEEP_SCHEMAS = ("ResFinder", "PlasmidFinder", "MLST")
KEEP_ADDITIONAL = ("AMR_phenotype_reference",)
KEEP_JOINS = ("ResFinder_genes", "ResFinder_with_metadata", "PlasmidFinder_with_metadata")
KEEP_GROUPS = ("AMR_Insight", "Plasmid_Insight")


def read_rows(path: Path, columns: list[str]) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE)
        return [{c: row[c] for c in columns} for row in reader]


def write_rows(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None, lineterminator="\n")
        writer.writerow(columns)
        for row in rows:
            writer.writerow([row[c] for c in columns])


class Picker:
    """Chooses distinct rows or samples with the fixed seed and remembers what each role was given."""

    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.used_samples: set[str] = set()
        self.log: list[str] = []

    def sample(self, role: str, candidates: list[str]) -> str:
        pool = sorted(set(candidates) - self.used_samples)
        chosen = self.rng.choice(pool)
        self.used_samples.add(chosen)
        self.log.append(f"- {role}: sample `{chosen}`")
        return chosen


def row_picker(rng: random.Random, rows: list[dict], taken: set[int], log: list[str], table: str):
    def pick(role: str, where=lambda r: True) -> dict:
        pool = [i for i, r in enumerate(rows) if i not in taken and where(r)]
        index = rng.choice(pool)
        taken.add(index)
        log.append(f"- {table} row {index + 2} of the file ({role}): sample `{rows[index]['sample_id']}`")
        return rows[index]

    return pick


def make_dirty(clean: dict[str, list[dict]], seed: int) -> tuple[dict[str, list[dict]], list[str]]:
    dirty = {name: [dict(r) for r in rows] for name, rows in clean.items()}
    meta, amr, plasmid = dirty["metadata"], dirty["amr"], dirty["plasmid"]
    picker = Picker(seed)
    picker.log.append("## Sample roles (the metadata row and the ResFinder rows named below are edited)")
    log: list[str] = []
    in_both = sorted({r["sample_id"] for r in amr} & {r["sample_id"] for r in plasmid} & {r["sample_id"] for r in meta})
    amr_count: dict[str, int] = {}
    for r in amr:
        amr_count[r["sample_id"]] = amr_count.get(r["sample_id"], 0) + 1
    two_rows = [s for s in in_both if amr_count.get(s, 0) == 2]
    single = [s for s in in_both if amr_count.get(s, 0) == 1]

    s_country_missing = picker.sample("Country missing in the metadata (grouping column)", in_both)
    s_year_missing = picker.sample("Year missing in the metadata", in_both)
    s_key_missing = picker.sample("sample_id missing in one metadata row (join key)", in_both)
    s_key_dup = picker.sample("repeated key in the metadata (two rows, different Source and Country)", in_both)
    s_country_spaces = picker.sample("Country with stray spaces", in_both)
    s_source_blank = picker.sample("Source is only spaces", in_both)
    s_country_na = picker.sample("Country is the text NA (Namibia)", in_both)
    s_country_lower = picker.sample("Country in lower case (norway)", in_both)
    s_case = picker.sample("two phenotypes written in different case and with spaces (one class)", two_rows)
    s_null_phenotype = picker.sample("one of two phenotypes missing", two_rows)
    s_gone = picker.sample("only ResFinder row is below the identity threshold (sample gone from the table)", single)
    s_three = picker.sample("three antimicrobial categories added (multi-resistant)", in_both)
    s_unknown = picker.sample("two categories and two unknown[...] values added (not multi-resistant)", in_both)
    s_not_in_table = picker.sample("a drug that is not in the reference table added", in_both)

    mrow = {r["sample_id"]: r for r in meta}
    mrow[s_country_missing]["Country"] = ""
    mrow[s_year_missing]["Year"] = ""
    mrow[s_key_missing]["sample_id"] = ""
    twin = dict(mrow[s_key_dup])
    twin["Source"] = "Layer" if twin["Source"] != "Layer" else "Broiler"
    twin["Country"] = "Germany" if twin["Country"] != "Germany" else "France"
    meta.append(twin)
    mrow[s_country_spaces]["Country"] = "  " + mrow[s_country_spaces]["Country"] + " "
    mrow[s_source_blank]["Source"] = "   "
    mrow[s_country_na]["Country"] = "NA"
    mrow[s_country_lower]["Country"] = "norway"

    # --- ResFinder
    log.append("")
    log.append("## Rows (line number in the written file, header is line 1)")
    taken: set[int] = set()
    protected = {s_case, s_null_phenotype, s_gone, s_three, s_unknown, s_not_in_table}
    pick = row_picker(picker.rng, amr, taken, log, "ResFinder")
    free = lambda r: r["sample_id"] not in protected  # noqa: E731
    for index, row in enumerate(amr):
        if row["sample_id"] == s_gone:
            row["%Identity"] = "80"
            taken.add(index)
            log.append(f"- ResFinder row {index + 2} of the file (the only row of the sample, identity 80): sample `{s_gone}`")
    case_rows = [i for i, r in enumerate(amr) if r["sample_id"] == s_case]
    amr[case_rows[0]]["Predicted Phenotype"] = "Kanamycin"
    amr[case_rows[1]]["Predicted Phenotype"] = " kanamycin "
    taken.update(case_rows[:2])
    log.append(f"- ResFinder rows {case_rows[0] + 2} and {case_rows[1] + 2}: phenotype `Kanamycin` and ` kanamycin ` (one class)")
    null_rows = [i for i, r in enumerate(amr) if r["sample_id"] == s_null_phenotype]
    amr[null_rows[0]]["Predicted Phenotype"] = "tetracycline"
    amr[null_rows[1]]["Predicted Phenotype"] = ""
    taken.update(null_rows[:2])
    log.append(f"- ResFinder rows {null_rows[0] + 2} and {null_rows[1] + 2}: phenotype `tetracycline` and an empty one")
    for role, column, value in (
        ("identity exactly 90 (tie at the threshold)", "%Identity", "90"),
        ("identity exactly 90 (second tie)", "%Identity", "90"),
        ("identity just below 90", "%Identity", "89.9999"),
        ("identity just above 90", "%Identity", "90.0001"),
        ("overlap exactly 80 (tie)", "%Overlap", "80"),
        ("overlap exactly 80 (second tie)", "%Overlap", "80"),
        ("overlap just below 80", "%Overlap", "79.9999"),
        ("overlap just above 80", "%Overlap", "80.0001"),
        ("identity missing", "%Identity", ""),
        ("overlap missing", "%Overlap", ""),
        ("identity is NaN", "%Identity", "nan"),
        ("overlap is NaN", "%Overlap", "NaN"),
        ("identity with spaces", "%Identity", " 95.5 "),
    ):
        row = pick(role, free)
        row[column] = value
        if role == "identity is NaN":
            # the computer counts a NaN as larger than every number; the overlap is set above 80 so that only the rule about a NaN identity can remove the row (D-0113)
            row["%Overlap"] = "95"
    pick("sample_id missing (left key of the join)", free)["sample_id"] = ""
    pick("gene missing", free)["Gene"] = ""
    pick("phenotype in capitals", free)["Predicted Phenotype"] = "SULFISOXAZOLE"
    for _ in range(2):
        amr.append({"sample_id": "99999991", "Gene": "sul1", "Predicted Phenotype": "ampicillin",
                    "%Identity": "95", "%Overlap": "85", "Accession": "AF024602"})
    log.append("- ResFinder: 2 rows appended for sample `99999991`, which is not in the metadata")
    # the multi-resistance rule (at least 3 antimicrobial categories, Magiorakos 2012) needs cases of its own
    for gene, phenotype in (("blaTEM-1B", "ampicillin"), ("tet(A)", "Tetracycline"), ("aac(3)-VIa", " GENTAMICIN ")):
        amr.append({"sample_id": s_three, "Gene": gene, "Predicted Phenotype": phenotype, "%Identity": "96", "%Overlap": "90", "Accession": "AF024602"})
    log.append(f"- ResFinder: 3 rows appended for sample `{s_three}`: ampicillin, Tetracycline and ` GENTAMICIN ` (three categories, so multi-resistant; the case and the spaces of the drug name do not matter)")
    for gene, phenotype in (("sul1", "sulfisoxazole"), ("dfrA17", "trimethoprim"), ("qacE", "unknown[qacE_1_X68232]"), ("sitABCD", "unknown[sitABCD_1_AY598030]")):
        amr.append({"sample_id": s_unknown, "Gene": gene, "Predicted Phenotype": phenotype, "%Identity": "97", "%Overlap": "88", "Accession": "AF024602"})
    log.append(f"- ResFinder: 4 rows appended for sample `{s_unknown}`: sulfisoxazole, trimethoprim and two `unknown[...]` values (two categories and two non-detections: not multi-resistant)")
    for gene, phenotype in (("aph(3')-Ia", "kanamycin"), ("tet(B)", "tetracycline"), ("ant(2'')-Ia", "Amikacin")):
        amr.append({"sample_id": s_not_in_table, "Gene": gene, "Predicted Phenotype": phenotype, "%Identity": "94", "%Overlap": "86", "Accession": "AF024602"})
    log.append(f"- ResFinder: 3 rows appended for sample `{s_not_in_table}`: kanamycin, tetracycline and Amikacin (a drug that is not in the reference table: two categories, one hit with no category)")

    for row in amr:      # an appended line says nothing in the second phenotype column
        row.setdefault("CGE Predicted Phenotype", "")

    # --- PlasmidFinder
    taken = set()
    pick = row_picker(picker.rng, plasmid, taken, log, "PlasmidFinder")
    for role, column, value in (
        ("identity exactly 90 (tie)", "%Identity", "90"),
        ("identity exactly 90 (second tie)", "%Identity", "90"),
        ("identity just below 90", "%Identity", "89.9999"),
        ("identity just above 90", "%Identity", "90.0001"),
        ("overlap exactly 80 (tie)", "%Overlap", "80"),
        ("overlap just below 80", "%Overlap", "79.9999"),
        ("overlap just above 80", "%Overlap", "80.0001"),
        ("identity missing", "%Identity", ""),
        ("overlap missing", "%Overlap", ""),
        ("overlap is NaN", "%Overlap", "nan"),
    ):
        pick(role)[column] = value
    pick("plasmid name missing (fill column of the plot)")["Plasmid"] = ""
    pick("plasmid name with spaces")["Plasmid"] = " IncFII "
    pick("plasmid name in lower case")["Plasmid"] = "incfii"
    pick("sample_id missing (left key of the join)")["sample_id"] = ""
    index = picker.rng.choice([i for i in range(len(plasmid)) if i not in taken])
    plasmid.append(dict(plasmid[index]))
    log.append(f"- PlasmidFinder row {index + 2} copied as a last row (an exact repeated row)")
    for _ in range(2):
        plasmid.append({"sample_id": "99999992", "Plasmid": "IncFII", "%Identity": "96", "%Overlap": "88",
                        "Accession": "AP001918"})
    log.append("- PlasmidFinder: 2 rows appended for sample `99999992`, which is not in the metadata")
    log.append("")
    log.append("## Metadata-only samples (kept from the shipped data)")
    amr_ids = {r["sample_id"] for r in clean["amr"]}
    pl_ids = {r["sample_id"] for r in clean["plasmid"]}
    only = sorted(r["sample_id"] for r in clean["metadata"] if r["sample_id"] not in amr_ids)
    log.append(f"- in the metadata and not in ResFinder: {', '.join(only)}")
    only = sorted(r["sample_id"] for r in clean["metadata"] if r["sample_id"] not in pl_ids)
    log.append(f"- in the metadata and not in PlasmidFinder: {', '.join(only)}")
    return dirty, picker.log + log


def stage_recipe(repo: Path, out_dir: Path, new_id: str, data_folder: str, null_values: list, layout_root: Path | None = None) -> None:
    """Write the part of the shipped recipe that the equality check covers as ONE file, pointing at the staged data, with the tables' `null_values` as given.

    The shipped recipe says `null_values: []` (no text is missing). A missing cell in a number column cannot be read without a null text, so most staged recipes say that the
    empty text is a missing value (after the strip). Everything else is the shipped recipe: the `completion` blocks, the steps of every table, join and plot (fragments written in)."""
    layout = layout_root or repo      # the project root the written paths are computed against (the shipped recipe is always read from `repo`)
    from utils.recipe_loader import load_recipe
    shipped = repo / "testing/recipes" / f"{RECIPE_ID}.yaml"
    raw, problems = load_recipe(shipped)
    assert raw is not None and not problems, problems
    rel_data = (out_dir / "data" / data_folder).relative_to(layout).as_posix()
    staged = {k: copy.deepcopy(raw[k]) for k in ("spec_version", "data_engine", "plot_engine", "info", "plot_defaults")}
    staged = {"id": new_id, **staged}
    staged["info"]["ui_label"] = f"STAGED copy of {RECIPE_ID} for the equality check ({data_folder})"
    staged["data_schemas"] = {name: copy.deepcopy(raw["data_schemas"][name]) for name in KEEP_SCHEMAS}
    staged["additional_datasets_schemas"] = {name: copy.deepcopy(raw["additional_datasets_schemas"][name]) for name in KEEP_ADDITIONAL}
    staged["metadata_schema"] = copy.deepcopy(raw["metadata_schema"])
    staged["joins"] = {name: copy.deepcopy(raw["joins"][name]) for name in KEEP_JOINS}
    staged["analysis_groups"] = {name: copy.deepcopy(raw["analysis_groups"][name]) for name in KEEP_GROUPS}
    # W5 (D-0967, D-1022): a recipe names no data file; the files are listed in the example-data file next to it. The staged copy lists the staged data
    from utils.example_data import example_data_file_of, example_data_text, read_example_data
    shipped_files = {t: e.from_project for t, e in read_example_data(example_data_file_of(shipped), RECIPE_ID, None).entries.items()}      # from the project root
    target = out_dir / "recipes"
    listed = {}      # D-1148: relative to the folder of the staged recipe
    for name, table in (*staged["data_schemas"].items(), ("metadata_schema", staged["metadata_schema"])):
        old = SOURCE_DIR + "/"
        assert shipped_files[name].lstrip("./").startswith(old), shipped_files[name]
        listed[name] = Path(os.path.relpath(layout / rel_data / Path(shipped_files[name]).name, target)).as_posix()
        table["null_values"] = list(null_values)
    for name in staged["additional_datasets_schemas"]:
        listed[name] = Path(os.path.relpath(layout / shipped_files[name], target)).as_posix()
    target.mkdir(parents=True, exist_ok=True)
    example_data_file_of(target / f"{new_id}.yaml").write_text(example_data_text(new_id, listed), encoding="utf-8")
    header = (f"# STAGED COPY of the demo recipe {RECIPE_ID}.yaml (EQUALITY-CHECK-1): reads app/tests/equality/data/{data_folder}; null_values is {null_values}.\n"
              "# Only the tables, joins and plots the equality check covers; every step is the shipped one (fragments written in).\n"
              "# Made by app/tests/equality/make_dirty_data.py. Do not edit by hand.\n")
    (target / f"{new_id}.yaml").write_text(header + yaml.safe_dump(staged, sort_keys=False, allow_unicode=True, width=10000), encoding="utf-8")


def main() -> None:
    here = Path(__file__).resolve().parent
    repo = here.parents[2]
    parser = argparse.ArgumentParser(
        description="Write the dirty and emptied copies of the data of 1_test_data_ST22_dummy (ResFinder, PlasmidFinder, metadata) and the staged recipes "
                    "that read them (EQUALITY-CHECK-1). The shipped data and recipe are only read.",
        epilog="The result is committed; run again only to reproduce it (the same seed gives the same files).")
    parser.add_argument("--seed", type=int, default=20261115, help="seed of the random choice of rows (default 20261115)")
    parser.add_argument("--source-dir", default=str(repo / SOURCE_DIR), help="folder of the shipped data files")
    parser.add_argument("--out-dir", default=str(here), help="folder that receives data/ and recipes/ (default: this folder)")
    parser.add_argument("--layout-root", default=str(repo), help="project root that the example-data paths are computed against; --out-dir must be inside it "
                        "(default: this repository; a test gives a temporary folder laid out like the project, so that nothing is written in the repository)")
    args = parser.parse_args()
    out_dir = Path(args.out_dir).resolve()
    clean = {name: read_rows(Path(args.source_dir) / FILES[name], COLUMNS[name]) for name in FILES}

    dirty, log = make_dirty(clean, args.seed)
    for name, rows in dirty.items():
        write_rows(out_dir / "data/dirty" / FILES[name], COLUMNS[name], rows)
    (out_dir / "data/dirty/EDITS.md").write_text(
        "# Edits of the dirty data (generated by make_dirty_data.py, seed %d)\n\n" % args.seed
        + "\n".join(log) + "\n", encoding="utf-8")

    emptied = {name: [dict(r) for r in rows] for name, rows in clean.items()}
    for row in emptied["plasmid"]:
        row["%Identity"] = "50"
    for name, rows in emptied.items():
        write_rows(out_dir / "data/emptied" / FILES[name], COLUMNS[name], rows)
    (out_dir / "data/emptied/EDITS.md").write_text(
        "# Emptied data (generated by make_dirty_data.py)\n\nThe shipped values, declared columns only, except that\n"
        "every PlasmidFinder row has identity 50: the plasmid filter (identity > 90) leaves no hit: every sample keeps one line, empty, its sample line (D-0776, B1 of item 628).\n",
        encoding="utf-8")

    for new_id, folder, null_values in SCENARIOS.values():
        stage_recipe(repo, out_dir, new_id, folder, null_values, Path(args.layout_root).resolve())
    print(f"written under {out_dir}")


if __name__ == "__main__":
    main()
