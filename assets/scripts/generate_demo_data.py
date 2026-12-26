#!/usr/bin/env python3
# @deps
# provides: script:generate_demo_data
# consumes: assets/demo_reference/*.tsv, config/references/amr_phenotypes/test_amr_categories_phenotype.tsv
# consumed_by: app/tests/demo_data_files.py, app/tests/test_demo_data_generator.py
# doc: assets/demo_reference/README.md
# @end_deps
"""
generate_demo_data.py
---------------------
Writes the ten invented tables of the demo recipe 1_test_data_ST22_dummy (42 samples). One list of facts per
sample is made first and every table is written from that list, so that the tables agree. Nothing of an earlier
data file is read: gene, type and replicon names come from `assets/demo_reference/`, everything else is made
here. The same seed gives the same files, byte for byte.

Rules (the plan of item 382; "assumed" means a microbiologist has not checked it):

  R1  42 new 8-digit sample ids.
  R2  Source Layer 19, Broiler 13, Parent 10; country by year as the figure titles state (fixed numbers).
  R3  One sequence type per sample, 2 samples unknown ("-"), one type with a single sample (ST101). The O:H
      serotype is one of those listed for the type in serotypes.tsv (published, or invented and marked so).
  R4  The seven alleles are the PubMLST profile of the type.
  R5  Resistance genes come as fixed sets per sample; {dfrA17, aadA5, qacE, sul1} and
      {blaTEM-1B or -1C, aph(3'')-Ib, aph(6)-Id, sul2} stay together (assumed). 4 samples have no hit, 12 only
      hits below the limits of the recipe, 11 carry genes against 3 or more antimicrobial categories when sulfonamides and
      trimethoprim count as two (the recipe counts them as one: 5 of 42 are predicted multidrug-resistant).
  R6  A hit is a pinned allele; "Predicted Phenotype" is the first drug of its list that is in the lookup table,
      for the DisinFinder genes unknown[allele]; "CGE Predicted Phenotype" is the whole list.
  R8  Identity >= 80 and overlap >= 60 (ResFinder), identity >= 90 and overlap >= 60 (PlasmidFinder), at most
      100; the overlap follows from the hit and template lengths.
  R10 1 to 5 replicons per sample; a sample with the ColV virulence genes has an IncF replicon (assumed).
  R11 15 to 30 virulence genes per sample; the ColV genes iutA, iucC, ompT, hlyF, iroN come together (assumed), and
      cvaC occurs only in such a sample (on a plasmid, from the gene list of the demo folder);
      2 samples have none of the 11 genes of the recipe, 1 sample has no VirulenceFinder line.
  R12 Assembly numbers that can all be true together (N50, L50, largest contig, total length, contig numbers).
  R13 Read numbers, Bracken counts and percent, and the quality verdict follow from each other.
  R14 The Summary line is the report of the hits before the limits of the recipe.

> REMOVED (382, 2026-12-24): the earlier mode that wrote 27 `SYN_` samples in three tables from random rows of
> the shipped files, with its options. Tombstone expires: 2026-12-31

Usage:
  ./.venv/bin/python assets/scripts/generate_demo_data.py --out tmpAI/demo_data
"""
import argparse
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_DIR = ROOT / "assets" / "demo_reference"
LOOKUP = ROOT / "config" / "references" / "amr_phenotypes" / "test_amr_categories_phenotype.tsv"
DEFAULT_SEED = 20261224
SUFFIX = "_20260307_105756.tsv"

SOURCES = {"Layer": 19, "Broiler": 13, "Parent": 10}
# samples per country in 2022, 2023, 2024
COUNTRY_YEARS = {"France": (1, 1, 2), "Germany": (1, 5, 4), "Norway": (7, 2, 19)}
# samples per sequence type; "-" is unknown
SEQUENCE_TYPE_SIZES = {
    "117": 5, "95": 4, "131": 4, "22": 3, "428": 3, "57": 3, "10": 2, "69": 2, "88": 2, "93": 2, "355": 2,
    "429": 2, "154": 2, "101": 1, "135": 1, "141": 1, "371": 1, "-": 2,
}
L50_SIZES = {4: 3, 5: 2, 6: 3, 7: 6, 8: 5, 9: 6, 10: 2, 11: 3, 12: 4, 13: 4, 14: 4}

INTEGRON = ["dfrA17", "aadA5", "qacE", "sul1"]
TRANSPOSON = ["blaTEM-1B", "aph(3'')-Ib", "aph(6)-Id", "sul2"]
TRANSPOSON_1C = ["blaTEM-1C"] + TRANSPOSON[1:]
# gene sets with at least one hit above the limits: the first 11 carry genes against 3 or more categories (sulfonamides and trimethoprim counted as two), the other 15 do not
RESISTANCE_STRONG = [
    INTEGRON, INTEGRON, INTEGRON, INTEGRON + ["tet(A)"], INTEGRON + ["tet(A)"], TRANSPOSON, TRANSPOSON,
    TRANSPOSON + ["tet(A)"], INTEGRON + TRANSPOSON, TRANSPOSON_1C + ["sitABCD"], ["blaTEM-1B", "tet(A)", "aac(3)-VIa"],
    ["tet(A)"], ["tet(A)"], ["tet(A)"], ["blaTEM-1B"], ["blaTEM-1B"], ["aac(3)-VIa"], ["aac(3)-VIa"], ["sitABCD"],
    ["sitABCD"], ["ant(3'')-Ia", "sitABCD"], ["ant(3'')-Ia", "sitABCD"], ["blaTEM-1C", "tet(A)"],
    ["aac(3)-VIa", "sitABCD"], ["tet(A)", "sitABCD"], ["ant(3'')-Ia"],
]
# gene sets whose hits are all below the limits
RESISTANCE_WEAK = [
    ["sul1"], ["tet(A)"], ["sitABCD"], ["blaTEM-1B"], ["aac(3)-VIa"], ["dfrA17"], ["sul2"], ["ant(3'')-Ia"],
    ["qacE", "sul1"], ["blaTEM-1C", "tet(A)"], ["aadA5"], ["aph(3'')-Ib", "aph(6)-Id"],
]
RESISTANCE_NONE = 4
# gene and strong-sample number of the second hits; the last one is the exact tie (two alleles of tet(A))
SECOND_HITS = [("sitABCD", 9), ("tet(A)", 3), ("blaTEM-1B", 14), ("sul1", 1)]
TIE_HIT = ("tet(A)", 11)

COLV_GENES = ["iutA", "iucC", "ompT", "hlyF", "iroN"]
COLV_SAMPLES = 24
NO_LISTED_SAMPLES = 2
# share of the other samples that carry each of the other listed genes (all assumed, for a varied figure)
LISTED_SHARES = {"iss": 0.8, "papC": 0.4, "tsh": 0.55, "irp2": 0.6, "astA": 0.2, "cvaC": 0.35}
TAXA = ["Shigella_sonnei", "Escherichia_fergusonii", "Klebsiella_pneumoniae", "Klebsiella_grimontii",
        "Citrobacter_freundii", "Salmonella_enterica", "Enterobacter_cloacae", "Escherichia_albertii"]
PLASMIDS_WEAK = 4
PLASMIDS_NONE = 1
PLASMID_SECOND_HITS = 11

RESFINDER_COLUMNS = ["sample_id", "Gene", "Predicted Phenotype", "CGE Predicted Phenotype", "%Identity",
                     "%Overlap", "HSP Length/Total Length", "Contig", "Start", "End", "Accession", "CGE Notes"]
PLASMID_COLUMNS = ["sample_id", "Plasmid", "%Identity", "%Overlap", "HSP Length/Total Length", "Contig", "Start",
                   "End", "Accession"]
QUAST_COLUMNS = ["sample_id", "N50", "Total_length", "Largest_contig", "num_contigs_500bp", "GC_percent", "Assembly",
                 "Avg._coverage_depth", "Coverage_>=_1x", "L50", "L90", "Mapped", "N's_per_100_kbp", "N90",
                 "Properly_paired", "Total_length_>=_0_bp", "Total_length_>=_1000_bp", "auN", "left",
                 "num_contigs_0bp", "num_contigs_1000bp", "right", "total_reads"]
VIRULENCE_CONSTANT = [
    "modified_date", "created_date", "metadata_healthy_diseased", "metadata_hensikt", "metadata_isolation_method",
    "metadata_research_project", "metadata_sample_material", "metadata_sequencer"]
VIRULENCE_READSQC = ["coverage", "gc_content", "mean_phredscore", "proportionofmappedreads", "readlength",
                     "speciesname"]


class Draw:
    """All randomness, made from `random()` alone: the other methods of Random changed between Python versions."""

    def __init__(self, seed):
        self._random = random.Random(seed).random

    def number(self, low, high):
        return low + self._random() * (high - low)

    def integer(self, low, high):
        """A whole number from low to high, both included."""
        return low + int(self._random() * (high - low + 1))

    def chance(self, share):
        return self._random() < share

    def shuffled(self, items):
        keyed = [(self._random(), position, item) for position, item in enumerate(items)]
        return [item for _, _, item in sorted(keyed, key=lambda entry: entry[:2])]

    def pick(self, items):
        return items[int(self._random() * len(items))]


def read_tsv(path):
    lines = Path(path).read_text(encoding="utf-8").rstrip("\n").split("\n")
    header = lines[0].split("\t")
    return [dict(zip(header, line.split("\t"))) for line in lines[1:]]


def load_reference(folder, lookup):
    genes = {}
    for row in read_tsv(Path(folder) / "resistance_genes.tsv"):
        genes.setdefault(row["gene"], []).append(row)
    known = {row["Predicted Phenotype"].lower() for row in read_tsv(lookup)}
    for alleles in genes.values():
        for allele in alleles:
            if allele["database"] == "disinfinder_db":
                allele["drug"] = f"unknown[{allele['allele_id']}]"
            else:
                drugs = [d.lower() for d in allele["phenotype"].split(", ")]
                listed = [d for d in drugs if d in known]
                if not listed:
                    raise ValueError(f"{allele['gene']}: none of its drugs is in the lookup table")
                allele["drug"] = listed[0]
    return {
        "genes": genes,
        "types": {r["sequence_type"]: r for r in read_tsv(Path(folder) / "sequence_types.tsv")},
        "plasmids": {r["name"]: r for r in read_tsv(Path(folder) / "plasmid_replicons.tsv")},
        "virulence": {r["gene"]: r for r in read_tsv(Path(folder) / "virulence_genes.tsv")},
        "serotypes": _serotypes(read_tsv(Path(folder) / "serotypes.tsv")),
    }


def _serotypes(rows):
    by_type = {}
    for row in rows:
        by_type.setdefault(row["sequence_type"], []).append(row["serotype"])
    return by_type


def _shares(draw, limits):
    """(identity, overlap share) of one hit: "strong" passes the recipe's limits, the others do not."""
    if limits == "strong":
        identity = draw.number(97, 100) if draw.chance(0.85) else draw.number(90.5, 97)
        overlap = 1.0 if draw.chance(0.8) else draw.number(0.81, 0.999)
    elif limits == "weak identity":
        identity, overlap = draw.number(80, 89.9), draw.number(0.85, 1.0)
    else:
        identity, overlap = draw.number(92, 100), draw.number(0.61, 0.795)
    return round(identity, 2), overlap


def _place(draw, length, overlap_share, contigs):
    """The hit length, contig and position of one hit."""
    hsp = max(1, min(length, int(length * overlap_share) if overlap_share < 1 else length))
    start = draw.integer(1, 40000)
    return {"hsp": hsp, "length": length, "overlap": round(100 * hsp / length, 2), "contig": draw.integer(1, contigs),
            "start": start, "end": start + hsp - 1}


def resistance_hits(draw, reference, samples):
    """Fills sample["resistance"] for every sample."""
    order = draw.shuffled(range(len(samples)))
    profiles = ([("strong", i, genes) for i, genes in enumerate(RESISTANCE_STRONG)]
                + [("weak", i, genes) for i, genes in enumerate(RESISTANCE_WEAK)]
                + [("none", i, []) for i in range(RESISTANCE_NONE)])
    if len(profiles) != len(samples):
        raise ValueError("the resistance sets do not add up to the number of samples")
    for position, (kind, number, genes) in zip(order, profiles):
        sample = samples[position]
        hits = []
        if kind == "strong":
            wanted = [(g, 0) for g in genes] + [(g, 0) for g, n in SECOND_HITS if n == number]
            if number == TIE_HIT[1]:
                wanted.append((TIE_HIT[0], 1))
        else:
            wanted = [(g, 0) for g in genes]
        for index, (gene, allele_number) in enumerate(wanted):
            allele = reference["genes"][gene][allele_number]
            limits = "strong"
            if kind == "weak":
                limits = "weak identity" if (number + index) % 2 == 0 else "weak overlap"
            identity, share = _shares(draw, limits)
            if allele_number == 1:  # the exact tie: the same identity and overlap as the first allele
                first = next(h for h in hits if h["gene"] == gene)
                identity, share = first["identity"], first["hsp"] / first["length"]
            elif any(h["gene"] == gene and h["identity"] == identity for h in hits):
                identity = round(identity - 0.11, 2)
            hit = {"gene": gene, "identity": identity, "allele": allele}
            hit.update(_place(draw, int(allele["template_length"]), share, sample["contigs_500"]))
            if allele_number == 1:
                hit["overlap"] = first["overlap"]
            hits.append(hit)
        sample["resistance"] = hits


def virulence_and_plasmids(draw, reference, samples):
    order = draw.shuffled(range(len(samples)))
    colv = set(order[:COLV_SAMPLES])
    rest = order[COLV_SAMPLES:]
    no_listed, no_virulence = set(rest[:NO_LISTED_SAMPLES]), rest[NO_LISTED_SAMPLES]
    no_plasmid = set(rest[NO_LISTED_SAMPLES + 1:][:PLASMIDS_NONE])
    weak_plasmid = set(rest[NO_LISTED_SAMPLES + 1 + PLASMIDS_NONE:][:PLASMIDS_WEAK])

    listed = {g for g, r in reference["virulence"].items() if r["on_recipe_list"] == "yes"}
    others = sorted(g for g in reference["virulence"] if g not in listed)
    for position, sample in enumerate(samples):
        sample["serotype"] = draw.pick(reference["serotypes"][sample["st"]])
        genes = []
        if position != no_virulence:
            if position in colv:
                genes += COLV_GENES
            if position not in no_listed:
                for gene, share in LISTED_SHARES.items():
                    if draw.chance(share if gene != "cvaC" or position in colv else 0):  # cvaC only with a plasmid
                        genes.append(gene)
                if not genes:
                    genes.append("iss")
            wanted = draw.integer(max(15, len(genes) + 8), 30)
            extra = (["gad", "terC"] + (["fyuA"] if "irp2" in genes else []))
            extra += [g for g in draw.shuffled(others) if g not in extra and (g != "fyuA" or "irp2" in genes)]
            genes += extra[:wanted - len(genes)]
        sample["virulence"] = sorted(genes, key=str.lower)

    names = sorted(reference["plasmids"])
    incf = [n for n in names if n.startswith("IncF")]
    for position, sample in enumerate(samples):
        chosen = []
        if position not in no_plasmid:
            if position in colv:
                chosen.append("IncFIB(AP001918)")
            chosen += [n for n in draw.shuffled(names) if n not in chosen][:draw.integer(1, 5) - len(chosen)]
            if not chosen:
                chosen.append(draw.pick(incf))
        limits = "weak overlap" if position in weak_plasmid else "strong"
        hits = []
        for name in chosen:
            pinned = reference["plasmids"][name]
            identity, share = _shares(draw, limits)
            hit = {"name": name, "identity": identity, "accession": pinned["accession"]}
            hit.update(_place(draw, int(pinned["template_length_invented"]), share, sample["contigs_500"]))
            hits.append(hit)
        sample["plasmids"] = hits

    # second hits of one replicon on another contig; the first one made is the exact tie
    carriers = [p for p in draw.shuffled(range(len(samples))) if p not in weak_plasmid and samples[p]["plasmids"]]
    tie_position = next(p for p in carriers if p in colv)
    carriers = [tie_position] + [p for p in carriers if p != tie_position][:PLASMID_SECOND_HITS - 1]
    for number, position in enumerate(carriers):
        sample = samples[position]
        first = sample["plasmids"][0]
        pinned = reference["plasmids"][first["name"]]
        second = dict(first)
        second.update(_place(draw, first["length"], first["hsp"] / first["length"], sample["contigs_500"]))
        second["overlap"], second["hsp"] = first["overlap"], first["hsp"]
        second["end"] = second["start"] + second["hsp"] - 1
        if number == 0:
            second["accession"] = pinned["second_accession"]
        else:
            second["identity"] = round(first["identity"] - 0.3, 2)
        sample["plasmids"].append(second)


def assembly_and_reads(draw, samples):
    l50_values = [value for value, count in L50_SIZES.items() for _ in range(count)]
    for sample, l50 in zip(samples, draw.shuffled(l50_values)):
        total = draw.integer(4700000, 5400000)
        half = total / 2
        n50 = int(draw.number(0.55, 0.92) * half / (l50 - 1))
        needed = int((half - n50) / (l50 - 1)) + 1
        largest = int(max(n50, needed) * draw.number(1.2, 1.9))
        c500 = draw.integer(40, 130)
        sample["contigs_500"] = c500
        reads = draw.integer(900000, 3400000)
        passed = int(reads * draw.number(0.91, 0.99))
        after = (passed - draw.integer(0, 3000)) // 2 * 2
        q30 = draw.number(0.76, 0.93)
        gc = draw.number(0.502, 0.509)
        bases = reads * draw.integer(230, 300)
        sample.update({
            "L50": l50, "L90": l50 + draw.integer(8, 30), "total": total, "n50": n50, "largest": largest,
            "n90": int(n50 * draw.number(0.18, 0.35)), "aun": round(draw.number(n50, (n50 + largest) / 2), 2),
            "contigs_1000": int(c500 * draw.number(0.65, 0.9)), "contigs_0": int(c500 * draw.number(1.3, 2.6)),
            "total_0": total + draw.integer(20000, 90000), "total_1000": total - draw.integer(5000, 40000),
            "coverage": draw.integer(45, 170), "mapped": draw.number(97.5, 100), "paired": draw.number(93, 99),
            "reads": reads, "passed": passed, "after": after, "bases": bases,
            "bases_after": int(bases * after / reads * draw.number(0.9, 0.98)), "q20": draw.number(q30 + 0.02, 0.96),
            "q30": q30, "q30_after": min(0.97, q30 + draw.number(0.005, 0.03)), "gc": gc,
            "gc_after": gc + draw.number(-0.001, 0.001), "duplication": draw.number(0.001, 0.022),
        })
        top = draw.number(91, 98.5) if draw.chance(0.75) else draw.number(85, 89.9)
        remaining, counts = 100 - top, [int(after * top / 100)]
        for _ in range(4):
            share = remaining * draw.number(0.3, 0.6)
            remaining -= share
            counts.append(int(after * share / 100))
        names = ["Escherichia_coli"] + draw.shuffled(TAXA)[:4]
        sample["bracken"] = [(name, count, f"{100 * count / after:.6f}")
                             for name, count in zip(names, sorted(counts, reverse=True))]


def build_truth(seed, reference):
    """One dict of facts per sample. Every table is written from these and from nothing else."""
    draw = Draw(seed)
    ids = []
    while len(ids) < sum(SOURCES.values()):
        new = str(draw.integer(10000000, 99999999))
        if new not in ids:
            ids.append(new)
    sources = draw.shuffled([s for s, n in SOURCES.items() for _ in range(n)])
    places = draw.shuffled([(c, 2022 + i) for c, counts in COUNTRY_YEARS.items()
                            for i, n in enumerate(counts) for _ in range(n)])
    types = draw.shuffled([t for t, n in SEQUENCE_TYPE_SIZES.items() for _ in range(n)])
    samples = [{"id": i, "source": s, "country": c, "year": y, "st": t}
               for i, s, (c, y), t in zip(ids, sources, places, types, strict=True)]
    assembly_and_reads(draw, samples)
    resistance_hits(draw, reference, samples)
    virulence_and_plasmids(draw, reference, samples)
    return samples


def _unique(values):
    return list(dict.fromkeys(values))


def _joined(values, empty, separator=", "):
    return separator.join(values) if values else empty


def _drug_lists(hits, genes):
    return _unique(d for h in hits if h["gene"] in genes for d in h["allele"]["phenotype"].split(", "))


def build_tables(samples, reference):
    """{file name: (columns, rows)} of the ten files, as text."""
    disinfectant = {g for g, alleles in reference["genes"].items() if alleles[0]["database"] == "disinfinder_db"}
    tables = {name: [] for name in ("meta", "mlst", "resfinder", "plasmid", "quast", "fastp", "bracken", "quality",
                                    "summary", "virulence")}
    loci = ["adk", "fumC", "gyrB", "icd", "mdh", "purA", "recA"]
    for s in samples:
        sid, st = s["id"], s["st"]
        tables["meta"].append([sid, s["source"], str(s["year"]), s["country"]])
        profile = ["-"] * 7 if st == "-" else [f"{locus}({reference['types'][st][locus]})" for locus in loci]
        tables["mlst"].append([sid, "ecoli_achtman_4", st] + profile)

        for h in s["resistance"]:
            a = h["allele"]
            tables["resfinder"].append([
                sid, h["gene"], a["drug"], a["phenotype"], f"{h['identity']:.2f}", f"{h['overlap']:.2f}",
                f"{h['hsp']}/{h['length']}", f"contig{h['contig']:05d}", str(h["start"]), str(h["end"]),
                a["accession"], a["notes"] or "-"])
        for h in s["plasmids"]:
            tables["plasmid"].append([
                sid, h["name"], f"{h['identity']:.2f}", f"{h['overlap']:.2f}", f"{h['hsp']}/{h['length']}",
                f"contig{h['contig']:05d}", str(h["start"]), str(h["end"]), h["accession"]])

        mapped, gc_percent = f"{s['mapped']:.2f}", f"{100 * s['gc_after']:.2f}"
        half_reads = str(s["after"] // 2)
        tables["quast"].append([
            sid, str(s["n50"]), str(s["total"]), str(s["largest"]), str(s["contigs_500"]), gc_percent,
            f"{sid}_demo_assembly", str(s["coverage"]), "100.0", str(s["L50"]), str(s["L90"]), mapped, "0.0",
            str(s["n90"]), f"{s['paired']:.2f}", str(s["total_0"]), str(s["total_1000"]), f"{s['aun']:.2f}",
            half_reads, str(s["contigs_0"]), str(s["contigs_1000"]), half_reads, str(s["after"])])
        ratio, gc_after = f"{s['after'] / s['reads']:.6f}", f"{s['gc_after']:.6f}"
        tables["fastp"].append([
            sid, str(s["reads"]), str(s["bases"]), f"{s['q20']:.6f}", f"{s['q30']:.6f}", f"{s['gc']:.6f}",
            f"{s['duplication']:.6f}", str(s["passed"]), str(s["reads"] - s["passed"]), str(s["after"]),
            str(s["bases_after"]), f"{s['q30_after']:.6f}", gc_after, ratio])
        tables["bracken"].append([sid] + [str(v) for taxon in s["bracken"] for v in taxon])
        taxon, share = s["bracken"][0][0], s["bracken"][0][2]
        module, feedback = (("Warning", "Low Bracken main taxon proportion (<90)") if float(share) < 90
                            else ("Passed", "All tests passed"))
        tables["quality"].append([
            sid, module, feedback, str(s["after"]), ratio, taxon, share, gc_after, str(s["n50"]), str(s["total"]),
            str(s["largest"]), str(s["contigs_500"]), str(s["contigs_0"])])

        genes = [h["gene"] for h in s["resistance"]]
        drugs = _unique(h["allele"]["drug"] for h in s["resistance"])
        drug_lists = _unique(d for h in s["resistance"] for d in h["allele"]["phenotype"].split(", "))
        replicons = [h["name"] for h in s["plasmids"]]
        tables["summary"].append([
            sid, module, taxon, _joined(genes, "None"), _joined(drugs, "Susceptible"), _joined(drug_lists, "-"),
            _joined(replicons, "None"), "ecoli_achtman_4", st, str(s["total"]), str(s["n50"]),
            str(s["contigs_500"] + 7), feedback])

        acquired = _unique(g for g in genes if g not in disinfectant)
        biocide = _unique(g for g in genes if g in disinfectant)

        hits = s["resistance"]
        results = [
            "NIL", "NIL", _joined(acquired, "NIL", ","), _joined(_drug_lists(hits, acquired), "NIL", ", "),
            "NIL", "NIL", _joined(acquired, "NIL", ","), _joined(_drug_lists(hits, acquired), "NIL", ", "),
            _joined(biocide, "NIL", ";"), _joined(_drug_lists(hits, biocide), "NIL", ", "), "NIL", "NIL",
            _joined(acquired, "NIL", ","), _joined(_drug_lists(hits, acquired), "NIL", ", ")]
        for gene in s["virulence"]:
            tables["virulence"].append(
                [sid] + ["NA"] * len(VIRULENCE_CONSTANT)
                + [s["source"].lower(), "ecoli_achtman_4", st, str(s["coverage"]), f"{100 * s['gc_after']:.3f}",
                   f"{30 + 6 * s['q30']:.2f}", mapped, "301", "Escherichia-coli"]
                + ["NA"] * len(VIRULENCE_READSQC) + results
                + [s["serotype"], f"{gene}: {reference['virulence'][gene]['our_text']}"])

    virulence_columns = (
        ["sample_id"] + VIRULENCE_CONSTANT + ["metadata_source", "mlst_scheme", "mlst_sequence_type"]
        + ["reads_qc_coverage", "reads_qc_gc_content", "reads_qc_mean_phredscore", "reads_qc_proportionofmappedreads",
           "reads_qc_readlength", "reads_qc_speciesname"]
        + [f"readsqc_1_0_0_{name}" for name in VIRULENCE_READSQC]
        + [f"{tool}_{kind}" for tool, kinds in (
            ("respointfinder", ("pointfinder_mutations", "pointfinder_phenotypes", "resfinder_genes", "resfinder_phenotypes")),
            ("rpf2305", ("pointfinder_mutations", "pointfinder_phenotypes", "resfinder_genes", "resfinder_phenotypes")),
            ("rpf2403", ("disinfinder_genes", "disinfinder_phenotypes", "pointfinder_mutations", "pointfinder_phenotypes",
                         "resfinder_genes", "resfinder_phenotypes"))) for kind in kinds]
        + ["serotypefinder_serotype", "virulence_finder_virulencegenes_proteinname"])
    bracken_columns = ["sample_id"] + [f"{k}_{i}" for i in range(1, 6) for k in ("taxon", "count", "proportion")]
    return {
        f"test_metadata{SUFFIX}": (["sample_id", "Source", "Year", "Country"], tables["meta"]),
        f"test_data_Summary{SUFFIX}": ([
            "sample_id", "Quality Module", "Detected main taxon", "Genotype", "Predicted Phenotype",
            "CGE Predicted Phenotype", "Plasmid", "Scheme", "Sequence Type", "Genome Length", "N50 value",
            "Number of Contigs Greater Than Or Equal To 300 bp", "Quality Module Feedback"], tables["summary"]),
        f"test_data_Quality_metrics{SUFFIX}": ([
            "sample_id", "Quality_Module", "Quality_Feedback", "total_reads_after", "ratio_reads_after",
            "bracken_main_taxon", "proportion_of_main_taxon", "reads_gc_content", "N50", "Total_length",
            "Largest_contig", "num_contigs_500bp", "num_contigs_0bp"], tables["quality"]),
        f"test_data_FastP{SUFFIX}": ([
            "sample_id", "total_reads", "total_bases", "q20_rate", "q30_rate", "gc_content", "duplication_rate",
            "passed_filter_reads", "low_quality_reads", "total_reads_after", "total_bases_after", "q30_rate_after",
            "gc_content_after", "ratio_reads_after"], tables["fastp"]),
        f"test_data_Quast{SUFFIX}": (QUAST_COLUMNS, tables["quast"]),
        f"test_data_Bracken{SUFFIX}": (bracken_columns, tables["bracken"]),
        f"test_data_ResFinder{SUFFIX}": (RESFINDER_COLUMNS, tables["resfinder"]),
        f"test_data_PlasmidFinder{SUFFIX}": (PLASMID_COLUMNS, tables["plasmid"]),
        f"test_data_MLST_results{SUFFIX}": (
            ["sample_id", "Scheme", "Sequence Type"] + [f"Locus {i}" for i in range(1, 8)], tables["mlst"]),
        f"test_data_VIGAS_VirulenceFinder{SUFFIX}": (virulence_columns, tables["virulence"]),
    }


def as_text(columns, rows):
    for row in rows:
        if len(row) != len(columns) or any("\t" in v or "\n" in v or not v for v in row):
            raise ValueError(f"a line that cannot be written: {row}")
    return "".join("\t".join(line) + "\n" for line in [columns] + rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True,
                        help="Folder to write the ten files into (no default: the script writes only where told)")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help=f"Seed (default: {DEFAULT_SEED})")
    parser.add_argument("--overwrite", action="store_true", help="Replace files that already exist in the folder")
    args = parser.parse_args(argv)

    reference = load_reference(REFERENCE_DIR, LOOKUP)
    tables = build_tables(build_truth(args.seed, reference), reference)
    existing = [name for name in tables if (args.out / name).exists()]
    if existing and not args.overwrite:
        parser.error(f"{args.out} already holds {', '.join(existing)}; add --overwrite to replace them")
    args.out.mkdir(parents=True, exist_ok=True)
    print(f"seed {args.seed}")
    for name, (columns, rows) in tables.items():
        with open(args.out / name, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(as_text(columns, rows))
        print(f"wrote {args.out / name}: {len(rows)} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
