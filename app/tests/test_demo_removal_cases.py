"""Item 628: after a removal in the audit, no figure of the demo says something false.

One hit, the only hit of a sample, all hits of a sample, a gene, a sample and a limit are removed, and one or two genes are kept alone ("equals", "any of"), at every
place where the user can write such a condition, with the box "Keep the rows with no value in this column" ticked and unticked. Each figure
built from that place is compared with numbers worked out HERE from the hits of the raw files (not by the recipe): a removed single result counts as "the sample does not
have it" and the sample stays in n; a removed sample leaves n.

`KNOWN_FALSE` lists the uses that stay false, each with the line of "Do not do" of the guide that names it. The list is exact: a new false figure fails the test, and so
does a listed one that has become true (then take it off the list and off the guide).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_demo_removal_cases.py -q
"""
import contextlib
import csv
import io
import re
from collections import defaultdict
from pathlib import Path

import polars as pl
import pytest

import transformer.actions  # noqa: F401
from app.modules.audit_view import PlaceAudit
from app.modules.orchestrator import DataOrchestrator
from app.modules.plan_composer import compose_plan_book
from app.modules.session_manager import make_audit_step
from utils.recipe_graph import build_graph
from utils.table_keys import load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
DEMO = "1_test_data_ST22_dummy"
GUIDE = RECIPES / f"{DEMO}_readme.md"
DATA = ROOT / "testing/data/1_test_data_ST22_dummy"
DRUG_TABLE = ROOT / "config/references/amr_phenotypes/test_amr_categories_phenotype.tsv"
NEUTRAL = "no reported result"
FOLATE = {"Sulfonamides", "Trimethoprim (Diaminopyrimidines)"}


def rows(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


# -- the truth, from the raw files ------------------------------------------------------------------------------------------

METADATA = {r["sample_id"]: r for r in rows(DATA / "test_metadata_20260307_105756.tsv")}
SAMPLES = frozenset(METADATA)
EMPTY = {"", "-", "NA", "N/A", "None", "null", "NaN", "unknown"}
TYPED = {r["sample_id"]: r["Sequence Type"].strip() for r in rows(DATA / "test_data_MLST_results_20260307_105756.tsv")}
SEQUENCE_TYPE = {s: "Non Determined" if TYPED.get(s, "") in EMPTY else TYPED[s] for s in SAMPLES}
COUNTRY = {s: METADATA[s]["Country"] or "no country" for s in SAMPLES}
SOURCE = {s: METADATA[s]["Source"] or "no source" for s in SAMPLES}
DRUGS = {r["Predicted Phenotype"].strip().lower(): r for r in rows(DRUG_TABLE)}


def _best(path: Path, name: str) -> list[dict]:
    """The hits of one tool above the thresholds, the best one of each sample and gene (identity, overlap, accession, line)."""
    hits = []
    for number, r in enumerate(rows(path)):
        identity, overlap = float(r["%Identity"]), float(r["%Overlap"])
        if identity > 90 and overlap > 80:
            accession = r.get("Accession", "").strip()
            accession = "" if accession == "-" else accession
            hits.append(((-identity, -overlap, accession == "", accession, number), r))
    best = {}
    for _key, r in sorted(hits, key=lambda h: h[0]):
        best.setdefault((r["sample_id"], r[name]), {"sample": r["sample_id"], "gene": r[name], "identity": float(r["%Identity"]), "raw": r})
    return list(best.values())


def _resistance(hit: dict) -> dict:
    """What a resistance hit is: its kinds (for the heatmaps), its panels in the figure by sequence type and the categories it counts for multidrug resistance."""
    predicted = hit["raw"]["Predicted Phenotype"]
    shown = hit["raw"]["CGE Predicted Phenotype"] if predicted.startswith("unknown[") else predicted
    kinds, headings, counted = set(), set(), set()
    for drug in shown.split(","):
        known = DRUGS.get(drug.strip().lower())
        kinds.add(known["Kind"] if known else "not in the table")
        if known and known["Kind"] == "biocide":
            continue
        headings.add(re.sub(r" \([^)]*\)", "", known["AMR Category (Class)"] if known else "not in the reference table").replace(" / ", " /\n"))
    for drug in predicted.split(","):
        known = DRUGS.get(drug.strip().lower())
        if known and known["Kind"] != "biocide" and not drug.strip().startswith("unknown["):
            counted.add(known["AMR Category (Class)"])
    # the category columns as the tables write them: each category of the drugs of the hit once, in the order of the drugs
    listed = [known for drug in predicted.split(",") if (known := DRUGS.get(drug.strip().lower()))]
    category = ", ".join(dict.fromkeys(k["AMR Category (Class)"] for k in listed))
    countable = "|".join(dict.fromkeys(k["AMR Category (Class)"] for k in listed if k["Kind"] != "biocide"))
    return dict(hit, kinds=kinds, headings=headings, counted=counted, drug=predicted, category=category, countable=countable, status="Detected")


LISTED = {r["Gene_name"] for r in rows(DATA / "Virulence_genes_APEC/Virulence_genes_APEC.tsv") if r["Gene_name"]}


def _virulence() -> list[dict]:
    found = set()
    for r in rows(DATA / "test_data_VIGAS_VirulenceFinder_20260307_105756.tsv"):
        for part in r["virulence_finder_virulencegenes_proteinname"].split(","):
            gene = part.strip().strip('"').split(":")[0].strip()
            if gene:
                found.add((r["sample_id"], gene))
    return [{"sample": s, "gene": g, "identity": None} for s, g in sorted(found)]


HITS = {"R": [_resistance(h) for h in _best(DATA / "test_data_ResFinder_20260307_105756.tsv", "Gene")],
        "Q": _best(DATA / "test_data_PlasmidFinder_20260307_105756.tsv", "Plasmid"),
        "V": _virulence()}


def predicted_mdr(hits: list[dict]) -> set:
    """The samples with resistance genes in at least 3 categories; sulfonamides and trimethoprim are one category, counted when the sample has both."""
    categories = defaultdict(set)
    for hit in hits:
        categories[hit["sample"]] |= hit["counted"]
    return {s for s, c in categories.items() if len(c - FOLATE) + (FOLATE <= c) >= 3}


# -- the cases --------------------------------------------------------------------------------------------------------------

def _cases(tool: str) -> list:
    """(name, [(column, operator, value, what happens to empty values), ...]) of one tool, chosen from its hits."""
    hits = HITS[tool]
    per_sample = defaultdict(list)
    per_gene = defaultdict(int)
    for h in hits:
        per_sample[h["sample"]].append(h)
        per_gene[h["gene"]] += 1
    column = {"R": "gene", "Q": "plasmid_name", "V": "VF_gene"}[tool]
    out = []
    if tool != "V":
        alone = defaultdict(int)
        for h in hits:
            alone[h["identity"]] += 1
        one = sorted((h for h in hits if alone[h["identity"]] == 1 and len(per_sample[h["sample"]]) > 1 and per_gene[h["gene"]] > 1), key=lambda h: (h["sample"], h["gene"]))[0]
        only = sorted((h for h in hits if alone[h["identity"]] == 1 and len(per_sample[h["sample"]]) == 1), key=lambda h: (-per_gene[h["gene"]], h["sample"]))[0]
        out.append(("one hit of several", [("identity", "ne", one["identity"], "keep")]))
        out.append(("the only hit of a sample", [("identity", "ne", only["identity"], "keep")]))
        whole = sorted((s for s, hs in per_sample.items() if len(hs) > 1 and all(alone[h["identity"]] == 1 for h in hs)), key=lambda s: (-len(per_sample[s]), s))[0]
        out.append(("all hits of a sample", [("identity", "ne", h["identity"], "keep") for h in per_sample[whole]]))
    else:
        listed = defaultdict(list)
        for h in hits:
            if h["gene"] in LISTED:
                listed[h["sample"]].append(h["gene"])
        single = sorted((s, genes[0]) for s, genes in listed.items() if len(genes) == 1)
        out.append(("the only listed gene of a sample", [(column, "ne", single[0][1], "keep")]))
    sample = sorted(per_sample, key=lambda s: (-len(per_sample[s]), s))[0]
    out.append(("a sample", [("sample_id", "ne", sample, "keep")]))
    common = sorted((g for g in per_gene if tool != "V" or g in LISTED), key=lambda g: (-per_gene[g], g))
    if tool == "R":
        out.append(("gene sul1", [(column, "ne", "sul1", "keep")]))
    out.append(("a common gene", [(column, "ne", common[1 if tool != "V" else 0], "keep")]))
    # keep only: the box starts unticked for these two operators
    kept = {"R": ["tet(A)", "sul1"], "Q": ["IncX1", "Col(MG828)"], "V": common[:2]}[tool]
    assert all(per_gene[g] for g in kept), kept
    for box, empty in (("ticked", "keep"), ("unticked", "remove")):
        out.append((f"keep only a gene (equals), box {box}", [(column, "eq", kept[0], empty)]))
        out.append((f"keep only two genes (any of), box {box}", [(column, "in", kept, empty)]))
    if tool == "R":
        out.append(("gene sul1, box unticked", [(column, "ne", "sul1", "remove")]))
        # a column that describes a drug is as empty on the sample lines as the gene is
        for box, empty in (("ticked", "keep"), ("unticked", "remove")):
            out.append((f"keep only a drug (equals), box {box}", [("predicted_phenotype", "eq", "doxycycline", empty)]))
            out.append((f"keep only a category (equals), box {box}", [("amr_category", "eq", "Tetracyclines", empty)]))
            out.append((f"keep only a category to count (equals), box {box}", [("countable", "eq", "Tetracyclines", empty)]))
        out.append(("keep only the hits (status equals Detected)", [("status", "eq", "Detected", "keep")]))
    if tool != "V":
        out.append(("identity 95 or more, empty values kept", [("identity", "ge", 95.0, "keep")]))
        out.append(("identity 95 or more, empty values removed", [("identity", "ge", 95.0, "remove")]))
    return out


def _kept(hit: dict, field: str, operator: str, value) -> bool:
    """Whether a hit stays under a condition, as the user means it."""
    held = hit[field]
    if operator == "in":
        return held in value
    if operator == "ge":
        return held >= value
    return {"ne": held != value, "eq": held == value}[operator]


def _removed(tool: str, steps: list) -> tuple[list, frozenset]:
    """(the hits that are left, the samples that are left) as the user means the condition: a removed hit leaves its sample; a removed sample leaves n."""
    key = {"gene": "gene", "plasmid_name": "gene", "VF_gene": "gene", "sample_id": "sample", "identity": "identity",
           "predicted_phenotype": "drug", "amr_category": "category", "countable": "countable", "status": "status"}
    left, samples = HITS[tool], SAMPLES
    for column, operator, value, _empty in steps:
        left = [h for h in left if _kept(h, key[column], operator, value)]
        if column == "sample_id":
            samples = samples - {value}
    return [h for h in left if h["sample"] in samples], samples


PLACES = {
    "R": {"T1:ResFinder": ["amr_heatmap", "disinfectant_heatmap", "predicted_mdr_by_country", "predicted_mdr_by_source", "resfinder_by_sequence_type"],
          "T1:ResFinder_genes": ["amr_heatmap", "disinfectant_heatmap"],
          "T1:ResFinder_with_metadata": ["predicted_mdr_by_country", "predicted_mdr_by_source"],
          "T1:ResFinder_by_ST": ["resfinder_by_sequence_type"],
          "T2:one_row_per_sample": ["predicted_mdr_by_country", "predicted_mdr_by_source"],
          "T2:hits_by_gene_count": ["amr_heatmap"],
          "T3:hits_no_hit_labelled": ["amr_heatmap"],
          "T2:disinfectant_hits": ["disinfectant_heatmap"],
          "T3:disinfectant_genes_per_sample": ["disinfectant_heatmap"]},
    "Q": {"T1:PlasmidFinder": ["plasmid_by_country"], "T1:PlasmidFinder_with_metadata": ["plasmid_by_country"]},
    "V": {"T1:VirulenceFinder": ["virulence_by_sequence_type"], "T1:Virulence_by_ST": ["virulence_by_sequence_type"]},
}
TOOL_TABLES = ["ResFinder", "PlasmidFinder", "VirulenceFinder", "MLST", "Summary", "Summary_quality", "Quality_metrics", "FastP", "Quast", "Bracken"]
NO_IDENTITY_COLUMN = "T1:ResFinder_by_ST"
# the places whose table holds the column; a column that is not named here is at every place of its tool (identity: see the line above)
CATEGORY_PLACES = ["T1:ResFinder_with_metadata", "T2:one_row_per_sample"]
PLACES_WITH = {"predicted_phenotype": [p for p in PLACES["R"] if p != "T1:ResFinder_by_ST"], "amr_category": [*CATEGORY_PLACES, "T1:ResFinder_by_ST"],
               "countable": CATEGORY_PLACES, "status": ["T1:ResFinder", "T1:ResFinder_genes", "T1:ResFinder_with_metadata"]}

# (case, place, figure): the line of "Do not do" in the guide that names the use. Every other figure is true.
ONE_TABLE = "Remove a bad sample at one table only"
LIMIT = "At a joined table, such as PlasmidFinder with metadata (T1)"
ONE_ROW = 'At "Samples, one row per sample, with predicted MDR" (T2)'
STATUS = "At ResFinder with metadata (T1), filter on the column `status`"
REMOVE_EMPTY = "identity 95 or more, empty values removed"
KNOWN_FALSE = {
    ("a sample", "T1:ResFinder", "predicted_mdr_by_country"): ONE_TABLE,
    ("a sample", "T1:ResFinder", "predicted_mdr_by_source"): ONE_TABLE,
    ("a sample", "T1:ResFinder", "resfinder_by_sequence_type"): ONE_TABLE,
    ("a sample", "T1:PlasmidFinder", "plasmid_by_country"): ONE_TABLE,
    ("a sample", "T1:VirulenceFinder", "virulence_by_sequence_type"): ONE_TABLE,
    (REMOVE_EMPTY, "T1:ResFinder_with_metadata", "predicted_mdr_by_country"): LIMIT,
    (REMOVE_EMPTY, "T1:ResFinder_with_metadata", "predicted_mdr_by_source"): LIMIT,
    (REMOVE_EMPTY, "T1:PlasmidFinder_with_metadata", "plasmid_by_country"): LIMIT,
    # the heatmaps are built from the tool's table alone: a sample whose lines are all removed has no row
    (REMOVE_EMPTY, "T1:ResFinder", "amr_heatmap"): LIMIT,
    (REMOVE_EMPTY, "T1:ResFinder", "disinfectant_heatmap"): LIMIT,
    (REMOVE_EMPTY, "T1:ResFinder_genes", "amr_heatmap"): LIMIT,
    (REMOVE_EMPTY, "T1:ResFinder_genes", "disinfectant_heatmap"): LIMIT,
}
# keeping one or two genes alone, or "not equal" with the box unticked by hand, at a table that feeds a figure without adding the samples again
MDR = ["predicted_mdr_by_country", "predicted_mdr_by_source"]
HEATMAPS = ["amr_heatmap", "disinfectant_heatmap"]
KEEP_ONE, KEEP_TWO = "keep only a gene (equals), box ", "keep only two genes (any of), box "
for _name in (KEEP_ONE + "unticked", KEEP_TWO + "unticked", "gene sul1, box unticked"):
    for _place, _figures in {"T1:ResFinder": HEATMAPS, "T1:ResFinder_genes": HEATMAPS, "T1:ResFinder_with_metadata": MDR,
                             "T1:ResFinder_by_ST": ["resfinder_by_sequence_type"]}.items():
        KNOWN_FALSE.update({(_name, _place, f): LIMIT for f in _figures})
for _name in (KEEP_ONE + "unticked", KEEP_TWO + "unticked"):
    KNOWN_FALSE[(_name, "T1:PlasmidFinder_with_metadata", "plasmid_by_country")] = LIMIT
    KNOWN_FALSE[(_name, "T1:Virulence_by_ST", "virulence_by_sequence_type")] = LIMIT
# at the table of one row per sample a condition on the first hit removes whole samples, ticked or not
for _name in ("one hit of several", "the only hit of a sample", "all hits of a sample", "gene sul1", "a common gene", "gene sul1, box unticked",
              KEEP_ONE + "ticked", KEEP_TWO + "ticked", KEEP_ONE + "unticked", KEEP_TWO + "unticked",
              "identity 95 or more, empty values kept", REMOVE_EMPTY):
    KNOWN_FALSE.update({(_name, "T2:one_row_per_sample", f): ONE_ROW for f in MDR})

# a condition on a drug or its category is one on a column that is empty on the sample lines, as the gene is
for _box in ("ticked", "unticked"):
    _drug, _category, _count = (f"keep only {what} (equals), box {_box}" for what in ("a drug", "a category", "a category to count"))
    for _name in (_drug, _category, _count):
        KNOWN_FALSE.update({(_name, "T2:one_row_per_sample", f): ONE_ROW for f in MDR})
for _place, _figures in {"T1:ResFinder": HEATMAPS, "T1:ResFinder_genes": HEATMAPS, "T1:ResFinder_with_metadata": MDR}.items():
    KNOWN_FALSE.update({("keep only a drug (equals), box unticked", _place, f): LIMIT for f in _figures})
    KNOWN_FALSE.update({("keep only the hits (status equals Detected)", _place, f): STATUS for f in _figures})
for _place, _figures in {"T1:ResFinder_with_metadata": MDR, "T1:ResFinder_by_ST": ["resfinder_by_sequence_type"]}.items():
    KNOWN_FALSE.update({("keep only a category (equals), box unticked", _place, f): LIMIT for f in _figures})
# `countable` has no value on a sample line, so the box keeps the line: true when ticked
KNOWN_FALSE.update({("keep only a category to count (equals), box unticked", "T1:ResFinder_with_metadata", f): LIMIT for f in MDR})


# -- what a figure says, against the truth ----------------------------------------------------------------------------------

def _share_faults(table: list, group: str, item: str, count: str, total: str, truth: set, samples: frozenset, group_of: dict, is_none) -> list:
    faults = []
    stated = {r[group]: r[total] for r in table if r[total] is not None}
    for g in set(group_of.values()):
        n = sum(1 for s in samples if group_of[s] == g)
        if stated.get(g, 0) != n:
            faults.append(f"n of {g}: {stated.get(g, 0)}, true {n}")
    shown = {(r[group], r[item]) for r in table}
    for r in table:
        if r[count] is None:
            continue
        if is_none(r[item]):
            have = {s for s, _ in truth}
            true = sum(1 for s in samples if group_of[s] == r[group] and s not in have)
        else:
            true = len({s for s, x in truth if x == r[item] and s in samples and group_of[s] == r[group]})
        if r[count] != true:
            faults.append(f"{r[item]!r} in {r[group]}: {r[count]}, true {true}")
    items = {x for _, x in shown}
    faults += [f"{x} of {group_of[s]} is not in the figure" for s, x in truth if s in samples and x in items and (group_of[s], x) not in shown]
    return faults


def faults_of(figure: str, frame: pl.DataFrame, hits: list, samples: frozenset, place: str) -> list:
    table = frame.with_columns(pl.col(pl.Categorical).cast(pl.String)).to_dicts()
    if figure in ("amr_heatmap", "disinfectant_heatmap"):
        value = "predicted_phenotype" if figure == "amr_heatmap" else "gene_finding"
        of_kind = (lambda h: h["kinds"] != {"biocide"}) if figure == "amr_heatmap" else (lambda h: "biocide" in h["kinds"])
        reported = {(h["sample"], h["gene"]) for h in hits if of_kind(h)}
        cells = {(r["sample_id"], r["gene"]): r[value] for r in table}
        faults = [f"{c} is shown as {v!r} though it is removed" for c, v in cells.items()
                  if not c[1].startswith("no ") and v is not None and v != NEUTRAL and c not in reported]
        faults += [f"{c} reads no result though it is reported" for c in reported if cells.get(c) == NEUTRAL]
        faults += [f"{s} is in {x!r} though it has a gene" for (s, x), v in cells.items() if x.startswith("no ") and v not in (None, "") and any(a == s for a, _ in reported)]
        in_figure = {s for s, _ in cells}
        faults += [f"{s} is removed and still has a row" for s in in_figure - samples]
        missing = samples - in_figure
        # a sample whose every line a step removed at a T2 or T3 place of the heatmap has no row: nothing false is said (the report, open point 3)
        if place.startswith("T1:"):
            faults += [f"{s} has no row" for s in missing]
        return faults
    if figure.startswith("predicted_mdr"):
        group, of = ("country", COUNTRY) if figure.endswith("country") else ("source", SOURCE)
        yes = predicted_mdr(hits)
        faults = []
        for g in set(of.values()):
            mine = [r for r in table if (r[group] or f"no {group}") == g]
            n, k = sum(1 for s in samples if of[s] == g), sum(1 for s in samples & yes if of[s] == g)
            said_n, said_k = sum(r["n_samples"] for r in mine), sum(r["n_samples"] for r in mine if r["predicted_mdr"] == "Yes")
            if (said_n, said_k) != (n, k):
                faults.append(f"{g}: {said_k} of {said_n}, true {k} of {n}")
        return faults
    if figure == "plasmid_by_country":
        return _share_faults(table, "country", "plasmid_name", "n_samples", "country_n", {(h["sample"], h["gene"]) for h in hits}, samples, COUNTRY,
                             lambda x: x.startswith("no plasmid"))
    if figure == "resfinder_by_sequence_type":
        truth = {(h["sample"], h["gene"]) for h in hits if h["kinds"] != {"biocide"}}
        return _share_faults(table, "sequence_type", "gene", "samples_with_gene", "samples_in_sequence_type", truth, samples, SEQUENCE_TYPE, lambda x: x.startswith("No AMR"))
    truth = {(h["sample"], h["gene"]) for h in hits if h["gene"] in LISTED}
    return _share_faults(table, "sequence_type", "Selected_Virulence_Genes", "samples_with_gene", "samples_in_sequence_type", truth, samples, SEQUENCE_TYPE,
                         lambda x: x.startswith("None of"))


# -- the run, through the app's own audit path ------------------------------------------------------------------------------

class App:
    def __init__(self, work: Path):
        with contextlib.redirect_stdout(io.StringIO()):
            self.orchestrator = DataOrchestrator(RECIPES)
            loaded = load_data_analysis_recipe(RECIPES / f"{DEMO}.yaml")
            self.plans = compose_plan_book(self.orchestrator, DEMO, loaded, build_graph(loaded.raw))
        self.work, self.number = work, 0

    def figures(self, steps_at: list, figures: list) -> dict:
        """The figure tables after the steps (`(place, column, operator, value, empty)` each). A figure that the steps do not reach is the original one."""
        nodes = [make_audit_step("filter_row", {"column": c, "op": o, "value": v, "na": e}, reason="test", place=p, started_from="subtab_amr_heatmap")
                 for p, c, o, v, e in steps_at]
        self.number += 1
        with contextlib.redirect_stdout(io.StringIO()):
            if not nodes:
                keys = self.orchestrator.compute_data_analysis_recipe_keys(DEMO)
                return {f: self.orchestrator.materialize_plot_table(DEMO, f, self.work / f"plain_{self.number}" / f, keys=keys).collect() for f in figures}
            run = PlaceAudit(self.orchestrator, self.work / "original", self.work / f"audit_{self.number}").run_of(DEMO, nodes, self.plans)
            out = {}
            for figure in figures:
                table = run.plot_table(figure)
                out[figure] = (run.original_plot_lazy(figure) if table is None else table).collect()
        return out


@pytest.fixture(scope="module")
def app(tmp_path_factory) -> App:
    return App(tmp_path_factory.mktemp("removal"))


def _column_at(place: str, column: str) -> str:
    return "Selected_Virulence_Genes" if column == "VF_gene" and place == "T1:Virulence_by_ST" else column


ALL_CASES = [(tool, name, steps, place) for tool in "RQV" for name, steps in _cases(tool) for place in PLACES[tool] if place in PLACES_WITH.get(steps[0][0], PLACES[tool])]


@pytest.mark.parametrize("tool", "RQV")
def test_without_a_step_every_figure_is_the_truth_of_the_hits(app, tool):
    figures = sorted({f for fs in PLACES[tool].values() for f in fs})
    tables = app.figures([], figures)
    assert {f: faults_of(f, t, HITS[tool], SAMPLES, "T1:") for f, t in tables.items()} == {f: [] for f in figures}


@pytest.mark.parametrize("tool,name,steps,place", ALL_CASES, ids=[f"{t}-{n}-{p}" for t, n, _s, p in ALL_CASES])
def test_after_the_removal_each_figure_is_true_or_is_a_use_the_guide_forbids(app, tool, name, steps, place):
    figures = PLACES[tool][place]
    steps_at = [(place, _column_at(place, c), o, v, e) for c, o, v, e in steps]
    if place == NO_IDENTITY_COLUMN and steps[0][0] == "identity":
        with pytest.raises(Exception, match="column 'identity' is not in the table"):
            app.figures(steps_at, figures)
        return
    tables = app.figures(steps_at, figures)
    hits, samples = _removed(tool, steps)
    false = {f: faults_of(f, t, hits, samples, place) for f, t in tables.items()}
    expected = {f for f in figures if (name, place, f) in KNOWN_FALSE}
    assert {f for f, faults in false.items() if faults} == expected, {f: faults[:5] for f, faults in false.items()}


@pytest.mark.parametrize("tool,figures", [("R", ["amr_heatmap", "disinfectant_heatmap", "predicted_mdr_by_country", "predicted_mdr_by_source", "resfinder_by_sequence_type"]),
                                          ("Q", ["plasmid_by_country"]), ("V", ["virulence_by_sequence_type"])])
def test_a_sample_removed_at_every_table_leaves_every_figure(app, tool, figures):
    """What the guide says to do in place of the use it forbids."""
    steps = dict(_cases(tool))["a sample"]
    column, operator, value, empty = steps[0]
    tables = app.figures([(f"T1:{t}", column, operator, value, empty) for t in TOOL_TABLES], figures)
    hits, samples = _removed(tool, steps)
    assert len(samples) == len(SAMPLES) - 1
    assert {f: faults_of(f, t, hits, samples, "T1:") for f, t in tables.items()} == {f: [] for f in figures}


# (the row of "Do" in the guide, the case that tries it, the place): each row was run and gives true figures (item 694). The removal of a sample and the choice of a country have their own tests.
DO_ROWS = [("remove a gene or plasmid type", "R", "gene sul1", "T1:ResFinder"),
           ("remove a gene or plasmid type", "Q", "a common gene", "T1:PlasmidFinder"),
           ("keep only one or two genes or plasmid types", "R", KEEP_ONE + "ticked", "T1:ResFinder"),
           ("keep only one or two genes or plasmid types", "R", KEEP_TWO + "ticked", "T1:ResFinder"),
           ("keep only one or two genes or plasmid types", "Q", KEEP_ONE + "ticked", "T1:PlasmidFinder"),
           ("use a stricter identity", "R", "identity 95 or more, empty values kept", "T1:ResFinder"),
           ("use a stricter identity", "Q", "identity 95 or more, empty values kept", "T1:PlasmidFinder")]


def test_every_row_of_do_is_a_case_that_gives_true_figures():
    table = GUIDE.read_text(encoding="utf-8").split("## Do\n")[1].split("## Do not do")[0]
    ran = {(tool, name, place) for tool, name, _steps, place in ALL_CASES}
    for row, tool, name, place in DO_ROWS:
        assert f"\n| {row} |" in table and (tool, name, place) in ran, (row, name, place)
        assert not [key for key in KNOWN_FALSE if key[:2] == (name, place)], (row, name, place)
    named = {row for row, *_ in DO_ROWS} | {"remove a sample (bad quality)", "keep one country"}
    assert {line.split("|")[1].strip() for line in table.splitlines() if line.startswith("| ") and not line.startswith("| To |")} == named


@pytest.mark.parametrize("tool,place,figures", [("R", "T1:ResFinder_with_metadata", ["predicted_mdr_by_country", "predicted_mdr_by_source"]),
                                                ("Q", "T1:PlasmidFinder_with_metadata", ["plasmid_by_country"])])
def test_one_country_kept_at_the_joined_table_gives_the_figures_of_that_country(app, tool, place, figures):
    there = frozenset(s for s in SAMPLES if COUNTRY[s] == "Germany")
    tables = app.figures([(place, "country", "eq", "Germany", "remove")], figures)
    hits = [h for h in HITS[tool] if h["sample"] in there]
    assert 0 < len(there) < len(SAMPLES)
    for figure, table in tables.items():
        if figure == "plasmid_by_country":
            assert set(table["country"]) == {"Germany"} and set(table["country_n"]) == {len(there)}
            for r in table.to_dicts():
                if r["n_samples"] is not None and not r["plasmid_name"].startswith("no plasmid"):
                    assert r["n_samples"] == len({h["sample"] for h in hits if h["gene"] == r["plasmid_name"]}), r
        else:
            group, of = ("country", COUNTRY) if figure.endswith("country") else ("source", SOURCE)
            yes = predicted_mdr(hits)
            said = defaultdict(lambda: [0, 0])
            for r in table.to_dicts():
                said[r[group]][0] += r["n_samples"]
                said[r[group]][1] += r["n_samples"] if r["predicted_mdr"] == "Yes" else 0
            true = {g: [sum(1 for s in there if of[s] == g), sum(1 for s in there & yes if of[s] == g)] for g in {of[s] for s in there}}
            assert dict(said) == true


def test_a_sample_removed_at_every_table_of_the_guide_is_in_no_figure_of_the_other_kinds(app):
    [(column, operator, value, empty)] = dict(_cases("R"))["a sample"]
    figures = ["qc_reads_horizontal_barplot", "assembly_quality_dotplot", "miaou", "virulence_bar", "mlst_bar", "year_distribution", "phenotype_genome_length_fragmentation"]
    before = app.figures([], figures)
    after = app.figures([(f"T1:{t}", column, operator, value, empty) for t in TOOL_TABLES], figures)
    assert [f for f in figures if value in set(before[f]["sample_id"])], "the sample is in figures before"
    assert not [f for f in figures if value in set(after[f]["sample_id"])]
    row = GUIDE.read_text(encoding="utf-8").split("| remove a sample (bad quality) |")[1].split("\n")[0]
    assert not [t for t in TOOL_TABLES if t.replace("_", " ") not in row]


def _row(start: str) -> str:
    [row] = [line for line in GUIDE.read_text(encoding="utf-8").split("**Warning.**")[0].splitlines() if line.startswith(f"| {start}")]
    return row


def test_the_box_row_is_true_of_the_place_and_condition_it_names_and_not_of_the_file_table(app):
    row = _row(LIMIT)
    assert "`plasmid_name` equals `IncX1`" in row and "100 % for France (n 1), not 25 % (n 4)" in row and "demo data" in row

    def france(place):
        table = app.figures([(place, "plasmid_name", "eq", "IncX1", "remove")], ["plasmid_by_country"])["plasmid_by_country"]
        [r] = table.filter((pl.col("country") == "France") & (pl.col("plasmid_name") == "IncX1")).to_dicts()
        return r["n_samples"], r["country_n"]
    assert france("T1:PlasmidFinder_with_metadata") == (1, 1)
    assert france("T1:PlasmidFinder") == (1, 4), "at the file table n stays"


@pytest.mark.parametrize("start,steps,figure,wrong", [
    (ONE_TABLE, [("T1:ResFinder", "sample")], "predicted_mdr_by_country", None),
    (STATUS, [("T1:ResFinder_with_metadata", "status", "eq", "Detected", "keep")], "predicted_mdr_by_country", {"France": 1, "Germany": 7, "Norway": 18}),
    (ONE_ROW, [("T2:one_row_per_sample", "gene", "ne", "sul1", "keep")], "predicted_mdr_by_country", {"Norway": 26}),
], ids=["one table", "status", "first hit"])
def test_each_other_row_of_do_not_do_is_false_at_the_place_it_names(app, start, steps, figure, wrong):
    assert _row(start)
    if wrong is None:      # the sample removed at this one table stays in n
        [(column, operator, value, empty)] = dict(_cases("R"))["a sample"]
        steps = [(steps[0][0], column, operator, value, empty)]
        wrong = {country: sum(1 for s in SAMPLES if COUNTRY[s] == country) for country in set(COUNTRY.values())}
    table = app.figures(steps, [figure])[figure]
    said = {r["country"]: r["n"] for r in table.group_by("country").agg(pl.col("n_samples").sum().alias("n")).to_dicts()}
    assert {c: said[c] for c in wrong} == wrong


def _columns_empty_on_the_sample_lines(app: App) -> tuple[set, set, set]:
    """Read from the built tables: the columns that are empty on every line that stands for a sample and filled on a line of a hit
    (all tables; those of the table of one row per sample; those that hold an empty text there, which is a value that the box does not keep)."""
    app.figures([], sorted({f for places in PLACES.values() for figures in places.values() for f in figures}))
    found, one_row, as_text = set(), set(), set()
    for path in sorted((app.work / f"plain_{app.number}").rglob(f"{DEMO}@*.parquet")):
        table, frame = path.stem.split("@")[1], pl.read_parquet(path)
        if "status" in frame.columns:
            stands = pl.col("status").cast(pl.String).fill_null("") == "sample line"
        elif table in ("ResFinder_by_ST", "Virulence_by_ST"):
            stands = pl.any_horizontal(pl.all().is_null())
        else:
            continue
        lines, hits = frame.filter(stands), frame.filter(~stands)
        for column in frame.columns:
            blank = pl.col(column).is_null() | (pl.col(column).cast(pl.String) == "")
            if lines.height and lines.filter(blank).height == lines.height and hits.filter(~blank.fill_null(True)).height:
                found.add(column)
                if table.endswith("one_row_per_sample"):
                    one_row.add(column)
                if lines[column].null_count() < lines.height:
                    as_text.add(column)
    return found, one_row, as_text


def test_the_guide_names_every_column_that_is_empty_on_the_sample_lines(app):
    found, one_row, as_text = _columns_empty_on_the_sample_lines(app)
    assert {"gene", "predicted_phenotype", "amr_category", "countable", "plasmid_name", "Selected_Virulence_Genes"} <= found and one_row
    assert not as_text, "a sample line holds no value in these columns, so that the box can keep it"
    lines = GUIDE.read_text(encoding="utf-8").splitlines()

    def warning(start: str) -> str:
        [line] = [x for x in lines if x.startswith(start)]
        return line

    # the quick guide names no column it need not (item 693): the columns stand once, in the details
    for start, columns in (("**Where to remove hits so that n stays.**", found), ("- **The first hit.**", one_row), ("- **`status`.**", {"status"})):
        missing = sorted(c for c in columns if f"`{c}`" not in warning(start))
        assert not missing, (start, missing)
    # the words of the operators are those of the screen
    assert not [x for x in lines if '"is one of"' in x or '"is not one of"' in x]


def test_every_known_false_use_is_a_line_of_the_guide_and_a_case_of_the_table():
    table = GUIDE.read_text(encoding="utf-8").split("## Do not do")[1].split("**Warning.**")[0]
    for line in set(KNOWN_FALSE.values()):
        assert f"\n| {line}" in table, line
    cases = {(name, place) for _t, name, _s, place in ALL_CASES}
    assert all((name, place) in cases for name, place, _f in KNOWN_FALSE)
