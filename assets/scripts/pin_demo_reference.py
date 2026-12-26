#!/usr/bin/env python3
# @deps
# provides: script:pin_demo_reference
# consumes: ResFinder and DisinFinder databases (Bitbucket), PubMLST REST API (online)
# consumed_by: assets/demo_reference/resistance_genes.tsv, assets/demo_reference/sequence_types.tsv
# doc: assets/demo_reference/README.md
# @end_deps
"""
pin_demo_reference.py
---------------------
Recomputes the two pinned reference tables of the demo data from a fresh download, and says whether the
files in the repository still equal them (online; not part of the test suite).

  resistance_genes.tsv  chosen allele entries of the ResFinder and DisinFinder databases
  sequence_types.tsv    chosen profiles of PubMLST scheme 1 (E. coli, Achtman), entered 2024-12-31 or earlier

The other two tables of the folder (plasmid_replicons.tsv, virulence_genes.tsv) are written by hand and are
not checked here: see the README of the folder.

Usage:
  ./.venv/bin/python assets/scripts/pin_demo_reference.py            # compare, exit 1 on a difference
  ./.venv/bin/python assets/scripts/pin_demo_reference.py --write    # write the two tables again
"""
import argparse
import json
import sys
import urllib.request
from pathlib import Path

REFERENCE_DIR = Path(__file__).resolve().parents[1] / "demo_reference"
BITBUCKET = "https://bitbucket.org/genomicepidemiology"
PROFILE_URL = "https://rest.pubmlst.org/db/pubmlst_escherichia_seqdef/schemes/1/profiles/{}"  # audit:allow-old-word (an address of PubMLST, not our word)
LAST_FREE_DATE = "2024-12-31"
LOCI = ["adk", "fumC", "gyrB", "icd", "mdh", "purA", "recA"]
SEQUENCE_TYPES = [10, 22, 57, 69, 88, 93, 95, 101, 117, 131, 135, 141, 154, 355, 371, 428, 429]
# allele entries: gene_number_accession as written in the databases
ALLELES = {
    "resfinder_db": [
        "blaTEM-1B_1_AY458016", "blaTEM-1C_1_FJ560503", "sul1_2_U12338", "sul2_1_AF542061",
        "aac(3)-VIa_1_M88012", "aadA5_1_AF137361", "tet(A)_1_AJ313332", "tet(A)_2_X00006",
        "dfrA17_1_FJ460238", "aph(3'')-Ib_2_AF024602", "aph(6)-Id_1_M28829", "ant(3'')-Ia_1_X02340",
    ],
    "disinfinder_db": ["qacE_1_X68232", "sitABCD_1_AY598030"],
}
FASTA = {
    "resfinder_db": ["aminoglycoside", "beta-lactam", "sulphonamide", "tetracycline", "trimethoprim"],
    "disinfinder_db": ["disinfectants"],
}
GENE_COLUMNS = ["gene", "allele_id", "accession", "template_length", "drug_class", "phenotype", "notes", "database"]


def fetch(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read().decode("utf-8", errors="replace")


def gene_rows():
    rows = []
    for database, alleles in ALLELES.items():
        base = f"{BITBUCKET}/{database}/raw/master/"
        phenotypes = {}
        for line in fetch(base + "phenotypes.txt").splitlines()[1:]:
            cells = line.split("\t")
            phenotypes[cells[0]] = cells
        lengths, name = {}, None
        for fasta in FASTA[database]:
            for line in fetch(base + fasta + ".fsa").splitlines():
                if line.startswith(">"):
                    name = line[1:].split()[0]
                    lengths[name] = 0
                elif name:
                    lengths[name] += len(line.strip())
        for allele in alleles:
            cells = phenotypes[allele] + [""] * 7
            gene, _number, accession = allele.split("_", 2)
            rows.append([gene, allele, accession, str(lengths[allele]), cells[1].strip(),
                         " ".join(cells[2].split()), cells[5].strip(), database])
    return [GENE_COLUMNS] + rows


def type_rows():
    rows = [["sequence_type"] + LOCI + ["date_entered"]]
    for number in SEQUENCE_TYPES:
        profile = json.loads(fetch(PROFILE_URL.format(number)))
        if profile["date_entered"] > LAST_FREE_DATE:
            raise ValueError(f"ST {number} was entered {profile['date_entered']}, after {LAST_FREE_DATE}")
        alleles = dict((url.split("/")[-3], url.split("/")[-1]) for url in profile["alleles"])
        rows.append([str(number)] + [alleles[locus] for locus in LOCI] + [profile["date_entered"]])
    return rows


def as_text(rows):
    return "".join("\t".join(row) + "\n" for row in rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="Write the two tables instead of comparing them")
    parser.add_argument("--reference-dir", type=Path, default=REFERENCE_DIR,
                        help="Folder of the pinned tables (default: assets/demo_reference)")
    args = parser.parse_args(argv)
    different = 0
    for filename, rows in (("resistance_genes.tsv", gene_rows()), ("sequence_types.tsv", type_rows())):
        path, text = args.reference_dir / filename, as_text(rows)
        if args.write:
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path}")
        elif path.read_text(encoding="utf-8") == text:
            print(f"same as a fresh download: {filename}")
        else:
            different = 1
            print(f"DIFFERENT from a fresh download: {filename}", file=sys.stderr)
    return different


if __name__ == "__main__":
    sys.exit(main())
