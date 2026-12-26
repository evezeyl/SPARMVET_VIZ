"""The demo tables tell one story per sample (item 382): every fact that two tables state is the same.

Each check returns the problems it finds, so that the same checks are also run on tables that are broken on
purpose (the last part of the file).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_demo_tables_agree.py -q
"""
import copy
import re
from collections import Counter

import pytest

from app.tests.demo_data_files import by_sample, data_folder, read_tables, reference_tables

LOCI = ["adk", "fumC", "gyrB", "icd", "mdh", "purA", "recA"]


@pytest.fixture(scope="module")
def tables(tmp_path_factory):
    return read_tables(data_folder(tmp_path_factory))


@pytest.fixture(scope="module")
def reference():
    return reference_tables()


def _listed(text, empty):
    return [] if text == empty else text.split(", ")


def _unique(values):
    return list(dict.fromkeys(values))


def id_problems(tables, reference):
    problems = []
    metadata = [r["sample_id"] for r in tables["metadata"]]
    if len(metadata) != len(set(metadata)):
        problems.append("metadata repeats an id")
    for name, rows in tables.items():
        ids = {r["sample_id"] for r in rows}
        if ids - set(metadata):
            problems.append(f"{name}: ids that the metadata does not hold")
        if name not in ("ResFinder", "PlasmidFinder", "VirulenceFinder") and Counter(r["sample_id"] for r in rows) != Counter(metadata):
            problems.append(f"{name}: not one line per sample of the metadata")
    return problems


def type_problems(tables, reference):
    problems = []
    profiles = {r["sequence_type"]: r for r in reference["sequence_types"]}
    summary = {r["sample_id"]: r for r in tables["Summary"]}
    virulence = by_sample(tables["VirulenceFinder"])
    for row in tables["MLST"]:
        sample, st = row["sample_id"], row["Sequence Type"]
        if summary[sample]["Sequence Type"] != st:
            problems.append(f"{sample}: sequence type differs between MLST and Summary")
        if any(v["mlst_sequence_type"] != st for v in virulence.get(sample, [])):
            problems.append(f"{sample}: sequence type differs between MLST and VirulenceFinder")
        written = [row[f"Locus {i}"] for i in range(1, 8)]
        if st == "-":
            expected = ["-"] * 7
        elif st in profiles:
            expected = [f"{locus}({profiles[st][locus]})" for locus in LOCI]
        else:
            expected = None
        if written != expected:
            problems.append(f"{sample}: the alleles are not the profile of its sequence type")
    return problems


def resistance_problems(tables, reference):
    problems = []
    alleles = {(r["gene"], r["accession"]): r for r in reference["resistance_genes"]}
    hits = by_sample(tables["ResFinder"])
    for hit in tables["ResFinder"]:
        key = (hit["Gene"], hit["Accession"])
        if key not in alleles:
            problems.append(f"{hit['sample_id']}: {key} is not a pinned gene and accession")
            continue
        pinned = alleles[key]
        drug = hit["Predicted Phenotype"]
        if pinned["database"] == "disinfinder_db":
            allowed = [f"unknown[{pinned['allele_id']}]"]
        else:
            allowed = [d.lower() for d in pinned["phenotype"].split(", ")]
        if drug not in allowed:
            problems.append(f"{hit['sample_id']}: {hit['Gene']} does not predict {drug}")
        if hit["CGE Predicted Phenotype"] != pinned["phenotype"] or hit["CGE Notes"] != (pinned["notes"] or "-"):
            problems.append(f"{hit['sample_id']}: drug list or note of {hit['Gene']} differs from the database")
        hsp, length = (int(v) for v in hit["HSP Length/Total Length"].split("/"))
        identity, overlap = float(hit["%Identity"]), float(hit["%Overlap"])
        if not (80 <= identity <= 100 and 60 <= overlap <= 100):
            problems.append(f"{hit['sample_id']}: identity or overlap outside what the tool reports")
        if length != int(pinned["template_length"]) or abs(100 * hsp / length - overlap) > 0.006:
            problems.append(f"{hit['sample_id']}: overlap does not follow from the lengths")
        if int(hit["End"]) - int(hit["Start"]) + 1 != hsp:
            problems.append(f"{hit['sample_id']}: start and end do not give the hit length")
    for row in tables["Summary"]:
        sample = row["sample_id"]
        own = hits.get(sample, [])
        if Counter(_listed(row["Genotype"], "None")) != Counter(h["Gene"] for h in own):
            problems.append(f"{sample}: genes of Summary differ from ResFinder")
        drugs = _unique(h["Predicted Phenotype"] for h in own) or ["Susceptible"]
        if sorted(row["Predicted Phenotype"].split(", ")) != sorted(drugs):
            problems.append(f"{sample}: drugs of Summary differ from ResFinder")
        cge = _unique(d for h in own for d in h["CGE Predicted Phenotype"].split(", ")) or ["-"]
        if sorted(row["CGE Predicted Phenotype"].split(", ")) != sorted(cge):
            problems.append(f"{sample}: drug lists of Summary differ from ResFinder")
    return problems


def plasmid_problems(tables, reference):
    problems = []
    replicons = {r["name"]: r for r in reference["plasmid_replicons"]}
    hits = by_sample(tables["PlasmidFinder"])
    for hit in tables["PlasmidFinder"]:
        pinned = replicons.get(hit["Plasmid"])
        if pinned is None or hit["Accession"] not in (pinned["accession"], pinned["second_accession"]):
            problems.append(f"{hit['sample_id']}: plasmid name and accession are not a pinned pair")
            continue
        hsp, length = (int(v) for v in hit["HSP Length/Total Length"].split("/"))
        identity, overlap = float(hit["%Identity"]), float(hit["%Overlap"])
        if not (90 <= identity <= 100 and 60 <= overlap <= 100):
            problems.append(f"{hit['sample_id']}: plasmid identity or overlap outside what the tool reports")
        if length != int(pinned["template_length_invented"]) or abs(100 * hsp / length - overlap) > 0.006:
            problems.append(f"{hit['sample_id']}: plasmid overlap does not follow from the lengths")
        if int(hit["End"]) - int(hit["Start"]) + 1 != hsp:
            problems.append(f"{hit['sample_id']}: plasmid start and end do not give the hit length")
    for row in tables["Summary"]:
        if Counter(_listed(row["Plasmid"], "None")) != Counter(h["Plasmid"] for h in hits.get(row["sample_id"], [])):
            problems.append(f"{row['sample_id']}: plasmids of Summary differ from PlasmidFinder")
    return problems


def virulence_problems(tables, reference):
    problems = []
    texts = {r["gene"]: r["our_text"] for r in reference["virulence_genes"]}
    resfinder = by_sample(tables["ResFinder"])
    disinfectant = {r["gene"] for r in reference["resistance_genes"] if r["database"] == "disinfinder_db"}
    source = {r["sample_id"]: r["Source"].lower() for r in tables["metadata"]}
    for sample, rows in by_sample(tables["VirulenceFinder"]).items():
        genes = []
        for row in rows:
            gene, _, text = row["virulence_finder_virulencegenes_proteinname"].partition(": ")
            genes.append(gene)
            if texts.get(gene) != text:
                problems.append(f"{sample}: {gene} does not carry our own text")
        if len(genes) != len(set(genes)):
            problems.append(f"{sample}: a virulence gene twice")
        if len({row["serotypefinder_serotype"] for row in rows}) != 1:
            problems.append(f"{sample}: more than one serotype")
        first = rows[0]
        if first["metadata_source"] != source[sample]:
            problems.append(f"{sample}: source differs from the metadata")
        own = [h["Gene"] for h in resfinder.get(sample, [])]
        expected = {
            "resfinder_genes": _unique(g for g in own if g not in disinfectant),
            "disinfinder_genes": _unique(g for g in own if g in disinfectant),
        }
        for column, separator in (("rpf2403_resfinder_genes", ","), ("rpf2305_resfinder_genes", ","),
                                  ("respointfinder_resfinder_genes", ","), ("rpf2403_disinfinder_genes", ";")):
            kind = "disinfinder_genes" if "disin" in column else "resfinder_genes"
            if first[column].split(separator) != (expected[kind] or ["NIL"]):
                problems.append(f"{sample}: {column} differs from ResFinder")
    return problems


def quality_problems(tables, reference):
    problems = []
    fastp, quast, bracken, quality, summary = ({r["sample_id"]: r for r in tables[n]}
                                               for n in ("FastP", "Quast", "Bracken", "Quality_metrics", "Summary"))
    for sample, q in quast.items():
        f, b, m, s = fastp[sample], bracken[sample], quality[sample], summary[sample]
        total, n50, largest, l50 = (int(q[k]) for k in ("Total_length", "N50", "Largest_contig", "L50"))
        if not (n50 <= largest <= total and (l50 - 1) * n50 < total / 2 <= n50 + (l50 - 1) * largest):
            problems.append(f"{sample}: N50, L50, largest contig and total length cannot all be true")
        contigs = [int(q[k]) for k in ("num_contigs_1000bp", "num_contigs_500bp", "num_contigs_0bp")]
        lengths = [int(q[k]) for k in ("Total_length_>=_1000_bp", "Total_length", "Total_length_>=_0_bp")]
        if contigs != sorted(contigs) or lengths != sorted(lengths) or float(q["Mapped"]) > 100:
            problems.append(f"{sample}: contig numbers, lengths or mapped share impossible")
        if not (int(q["L90"]) >= l50 and int(q["N90"]) <= n50):
            problems.append(f"{sample}: N90 or L90 impossible")
        reads, after, passed, low = (int(f[k]) for k in ("total_reads", "total_reads_after", "passed_filter_reads", "low_quality_reads"))
        if not (after <= passed <= reads and passed + low == reads and abs(after / reads - float(f["ratio_reads_after"])) < 1e-5):
            problems.append(f"{sample}: read numbers impossible")
        if int(q["total_reads"]) != after or int(f["total_bases_after"]) > int(f["total_bases"]):
            problems.append(f"{sample}: reads or bases differ between FastP and Quast")
        counts = [int(b[f"count_{i}"]) for i in range(1, 6)]
        taxa = [b[f"taxon_{i}"] for i in range(1, 6)]
        if counts != sorted(counts, reverse=True) or len(set(taxa)) != 5 or sum(counts) > after:
            problems.append(f"{sample}: Bracken counts or taxa impossible")
        if any(abs(float(b[f"proportion_{i}"]) - 100 * counts[i - 1] / after) > 1e-3 for i in range(1, 6)):
            problems.append(f"{sample}: Bracken percent does not follow from the counts")
        if s["Genome Length"] != q["Total_length"] or s["N50 value"] != q["N50"]:
            problems.append(f"{sample}: Summary and Quast differ")
        same = [("total_reads_after", f), ("ratio_reads_after", f), ("N50", q), ("Total_length", q),
                ("Largest_contig", q), ("num_contigs_500bp", q), ("num_contigs_0bp", q)]
        if any(m[k] != other[k] for k, other in same) or m["reads_gc_content"] != f["gc_content_after"]:
            problems.append(f"{sample}: Quality_metrics differs from FastP or Quast")
        if (m["bracken_main_taxon"], m["proportion_of_main_taxon"]) != (b["taxon_1"], b["proportion_1"]) or s["Detected main taxon"] != b["taxon_1"]:
            problems.append(f"{sample}: main taxon differs from Bracken")
        verdict = (("Warning", "Low Bracken main taxon proportion (<90)") if float(b["proportion_1"]) < 90
                   else ("Passed", "All tests passed"))
        if (m["Quality_Module"], m["Quality_Feedback"]) != verdict or (s["Quality Module"], s["Quality Module Feedback"]) != verdict:
            problems.append(f"{sample}: quality verdict does not follow from the main taxon share")
    return problems


def nan_problems(tables, reference):
    return [f"{name}: a NaN is written" for name, rows in tables.items()
            if any(v.strip().lower() == "nan" for r in rows for v in r.values())]


CHECKS = [id_problems, type_problems, resistance_problems, plasmid_problems, virulence_problems, quality_problems,
          nan_problems]


@pytest.mark.parametrize("check", CHECKS, ids=lambda c: c.__name__)
def test_the_tables_agree(check, tables, reference):
    problems = check(tables, reference)
    assert not problems, f"{len(problems)} problems, first: {problems[:5]}"


def _change(table, column, value, pick=lambda row: True):
    def mutate(tables):
        row = next(r for r in tables[table] if pick(r))
        row[column] = value(row[column]) if callable(value) else value
    return mutate


# One changed value in a copy of the tables: the named check must see it (a check that cannot fail proves nothing).
MUTANTS = [
    (resistance_problems, _change("ResFinder", "Predicted Phenotype", "colistin")),
    (resistance_problems, _change("ResFinder", "Accession", "X00000")),
    (resistance_problems, _change("Summary", "Genotype", "sul1, sul1, sul1")),
    (type_problems, _change("MLST", "Sequence Type", "999", lambda r: r["Sequence Type"] != "-")),
    (type_problems, _change("MLST", "Locus 3", "gyrB(9999)", lambda r: r["Sequence Type"] != "-")),
    (plasmid_problems, _change("PlasmidFinder", "Accession", "X00000")),
    (virulence_problems, _change("VirulenceFinder", "virulence_finder_virulencegenes_proteinname", "iss: another text")),
    (virulence_problems, _change("VirulenceFinder", "metadata_source", "duck")),
    (quality_problems, _change("Quast", "N50", "9000000")),
    (quality_problems, _change("Bracken", "proportion_1", "12.5")),
    (id_problems, _change("MLST", "sample_id", "00000000")),
    (nan_problems, _change("Quast", "N50", "NaN")),
]


@pytest.mark.parametrize("check, mutate", MUTANTS, ids=[f"{c.__name__}-{i}" for i, (c, _) in enumerate(MUTANTS)])
def test_each_check_sees_a_changed_value(check, mutate, tables, reference):
    broken = copy.deepcopy(tables)
    mutate(broken)
    assert check(broken, reference), "the changed value was not seen"


def test_every_replicon_accession_says_where_it_comes_from(reference):
    """An accession is a GenBank number with its record link and what the record says."""
    for row in reference["plasmid_replicons"]:
        for number, link, says in (("accession", "source_link", "record_says"),
                                   ("second_accession", "second_source_link", "second_record_says")):
            value = row[number]
            if value:
                assert re.fullmatch(r"[A-Z]{1,2}\d{5,8}", value), f"{row['name']}: {value}"
                assert row[link] == f"https://www.ncbi.nlm.nih.gov/nuccore/{value}", f"{row['name']}: link"
                assert row[says] and row["date_read"], f"{row['name']}: what the record says, and the date"
            else:
                assert number == "second_accession", f"{row['name']}: no accession"


def serotype_problems(tables, reference):
    """A sample carries one of the serotypes listed for its sequence type (459)."""
    allowed = {}
    for row in reference["serotypes"]:
        allowed.setdefault(row["sequence_type"], set()).add(row["serotype"])
    types = {r["sample_id"]: r["Sequence Type"] for r in tables["MLST"]}
    return [f"{sample}: {rows[0]['serotypefinder_serotype']} is not a serotype of ST {types[sample]}"
            for sample, rows in by_sample(tables["VirulenceFinder"]).items()
            if rows[0]["serotypefinder_serotype"] not in allowed.get(types[sample], set())]


def test_samples_of_one_type_carry_only_its_serotypes(tables, reference):
    assert serotype_problems(tables, reference) == []


def test_a_serotype_of_another_type_is_seen(tables, reference):
    broken = copy.deepcopy(tables)
    broken["VirulenceFinder"][0]["serotypefinder_serotype"] = "O999:H99"
    broken["VirulenceFinder"] = [r for r in broken["VirulenceFinder"]
                                 if r["sample_id"] != broken["VirulenceFinder"][0]["sample_id"]] + [broken["VirulenceFinder"][0]]
    assert serotype_problems(broken, reference), "the changed serotype was not seen"


def test_every_serotype_says_where_it_comes_from(reference):
    """A published serotype has its DOI and the sentence that says it; an invented one is marked."""
    for row in reference["serotypes"]:
        assert row["status"] in ("published", "invented"), row
        if row["status"] == "published":
            assert row["doi"].startswith("10.") and row["sentence"], row
        else:
            assert not row["doi"] and not row["sentence"], row
    assert {r["sequence_type"] for r in reference["sequence_types"]} <= {r["sequence_type"] for r in reference["serotypes"]}
