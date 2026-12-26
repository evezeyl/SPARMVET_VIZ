"""The odd cases the demo data is meant to hold are there (section 4 of the plan of item 382, O1 to O14), and
nothing of the earlier files was copied. Read from the raw files with its own code.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_demo_odd_cases_present.py -q
"""
from collections import Counter

import pytest

from app.tests.demo_data_files import (LOOKUP, SHIPPED, SHIPPED_FILES_REPLACED, by_sample, data_folder, passes,
                                       read_tables, read_tsv, reference_tables, FILES)

GENES = {"blaTEM-1B", "blaTEM-1C", "sul1", "sul2", "qacE", "aac(3)-VIa", "aadA5", "tet(A)", "sitABCD", "dfrA17",
         "aph(3'')-Ib", "aph(6)-Id", "ant(3'')-Ia"}


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    return data_folder(tmp_path_factory)


@pytest.fixture(scope="module")
def tables(folder):
    return read_tables(folder)


def _ids(tables, name):
    return {r["sample_id"] for r in tables[name]}


def _weak_only(rows):
    return {sample for sample, hits in by_sample(rows).items() if not any(passes(h) for h in hits)}


def test_42_new_ids(tables):
    assert len(_ids(tables, "metadata")) == 42
    assert all(len(i) == 8 and i.isdigit() for i in _ids(tables, "metadata"))


def test_the_metadata_numbers_the_titles_state(tables):
    rows = tables["metadata"]
    assert Counter(r["Source"] for r in rows) == {"Layer": 19, "Broiler": 13, "Parent": 10}
    joint = Counter((r["Country"], r["Year"]) for r in rows)
    expected = {"France": (1, 1, 2), "Germany": (1, 5, 4), "Norway": (7, 2, 19)}
    assert joint == {(c, str(y)): n for c, counts in expected.items() for y, n in zip((2022, 2023, 2024), counts)}


def test_o1_samples_with_no_line(tables):
    absent_res = _ids(tables, "metadata") - _ids(tables, "ResFinder")
    absent_plasmid = _ids(tables, "metadata") - _ids(tables, "PlasmidFinder")
    assert len(absent_res) == 4 and len(absent_plasmid) == 1
    for row in tables["Summary"]:
        if row["sample_id"] in absent_res:
            assert (row["Genotype"], row["Predicted Phenotype"], row["CGE Predicted Phenotype"]) == ("None", "Susceptible", "-")
        if row["sample_id"] in absent_plasmid:
            assert row["Plasmid"] == "None"


def test_o3_samples_whose_hits_are_all_below_the_limits(tables):
    assert len(_weak_only(tables["ResFinder"])) == 12
    assert len(_weak_only(tables["PlasmidFinder"])) == 4
    weak = [h for h in tables["ResFinder"] if not passes(h)]
    assert any(float(h["%Identity"]) <= 90 for h in weak), "none weak by identity"
    assert any(float(h["%Overlap"]) <= 80 for h in weak), "none weak by overlap"


@pytest.mark.parametrize("table, name, at_least", [("ResFinder", "Gene", 5), ("PlasmidFinder", "Plasmid", 10)])
def test_o4_and_o5_two_hits_of_one_name_and_exactly_one_tie(tables, table, name, at_least):
    groups = {}
    for hit in tables[table]:
        if passes(hit):
            groups.setdefault((hit["sample_id"], hit[name]), []).append(hit)
    pairs = {key: hits for key, hits in groups.items() if len(hits) > 1}
    assert len(pairs) >= at_least
    ties = [hits for hits in pairs.values()
            if len({(float(h["%Identity"]), float(h["%Overlap"])) for h in hits}) < len(hits)]
    assert len(ties) == 1, "exactly one exact tie"
    assert len({h["Accession"] for h in ties[0]}) == len(ties[0]) == 2
    assert all(h["Accession"].strip() not in ("", "-") for h in tables[table]), "a blank accession"


def test_o6_hits_with_no_antibiotic(tables):
    genes = {h["Gene"] for h in tables["ResFinder"] if passes(h) and h["Predicted Phenotype"].startswith("unknown[")}
    assert genes == {"qacE", "sitABCD"}


def test_all_genes_of_today_and_no_other(tables):
    assert {h["Gene"] for h in tables["ResFinder"]} == GENES


def test_o8_o11_sequence_types(tables):
    types = Counter(r["Sequence Type"] for r in tables["MLST"])
    assert types["-"] == 2
    assert types["101"] == 1
    assert types["22"] >= 2


def test_o9_o10_virulence(tables):
    listed = {r["gene"] for r in reference_tables()["virulence_genes"] if r["on_recipe_list"] == "yes"}
    assert len(listed) == 11
    rows = by_sample(tables["VirulenceFinder"])
    assert len(_ids(tables, "metadata") - set(rows)) == 1
    genes = {sample: {r["virulence_finder_virulencegenes_proteinname"].split(": ")[0] for r in r_} for sample, r_ in rows.items()}
    assert len([s for s, g in genes.items() if not g & listed]) == 2
    assert all(15 <= len(g) <= 30 for g in genes.values())
    colv = {"iutA", "iucC", "ompT", "hlyF", "iroN"}
    carriers = [s for s, g in genes.items() if colv & g]
    assert all(colv <= genes[s] for s in carriers), "the ColV genes come together"
    plasmids = by_sample(tables["PlasmidFinder"])
    assert all(any(h["Plasmid"].startswith("IncF") and passes(h) for h in plasmids.get(s, [])) for s in carriers)
    cvac = [s for s, g in genes.items() if "cvaC" in g]
    assert cvac and set(cvac) <= set(carriers), "cvaC goes only with a plasmid (the ColV samples)"


def test_about_a_quarter_multi_resistant(tables):
    """At least 3 categories of the lookup table among the drugs of the hits above the limits (Magiorakos 2012),
    the drug column only (item 432)."""
    category = {r["Predicted Phenotype"].lower(): r["AMR Category (Class)"] for r in read_tsv(LOOKUP)}
    flagged = [s for s, hits in by_sample(tables["ResFinder"]).items()
               if len({category[h["Predicted Phenotype"]] for h in hits
                       if passes(h) and h["Predicted Phenotype"] in category}) >= 3]
    assert len(flagged) == 11


def test_o13_the_l50_numbers_the_title_states(tables):
    l50 = Counter(int(r["L50"]) for r in tables["Quast"])
    assert l50 == {4: 3, 5: 2, 6: 3, 7: 6, 8: 5, 9: 6, 10: 2, 11: 3, 12: 4, 13: 4, 14: 4}


@pytest.mark.skipif(SHIPPED_FILES_REPLACED, reason="the earlier files are gone; the bytes of the new ones are pinned")
def test_nothing_of_the_earlier_files_is_copied(folder, tables):
    """No id of today's files appears anywhere in the new ones, and no line is a line of today's files."""
    if folder == SHIPPED:
        pytest.fail("the folder read is today's folder")
    earlier = {r["sample_id"] for r in read_tsv(SHIPPED / FILES["metadata"])}
    for name, filename in FILES.items():
        text = (folder / filename).read_text(encoding="utf-8")
        assert not [i for i in earlier if i in text], f"{filename}: an id of today's files"
        old = {line.split("\t", 1)[1] for line in (SHIPPED / filename).read_text(encoding="utf-8").rstrip("\n").split("\n")[1:]}
        new = {line.split("\t", 1)[1] for line in text.rstrip("\n").split("\n")[1:]}
        assert not (old & new) or name == "metadata", f"{filename}: a line of today's file"
