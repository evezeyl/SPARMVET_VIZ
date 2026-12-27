"""The tables of the demo recipe `1_test_data_ST22_dummy` that the equality check covers, written BY HAND in plain Polars and plotnine (EQUALITY-CHECK-1).

PROVISIONAL (Eve's rule of 2026-11-15; re-pointed on 2026-11-29 from the dropped recipe `2_test_data_ST22_dummy` to the demo recipe that took its steps, RECIPES-CONSOLIDATE-ST22).

Covered: the tables metadata_schema, ResFinder, PlasmidFinder, AMR_phenotype_reference, the joins ResFinder_genes (the kind of each gene: antimicrobial, biocide, both or not in the
drug table, with its two named T2 and the two heatmap T3), ResFinder_with_metadata (with the flag predicted MDR: at least 3 antimicrobial categories, Magiorakos et al. 2012; biocides
never counted) and PlasmidFinder_with_metadata, and the tables and pictures of the three plots that count samples (predicted_mdr_by_country, predicted_mdr_by_source,
plasmid_by_country; the counting is the plot's own tier 3).

Independence rule: this file was written from the MEANING of the recipe (the recipe files, the format spec, the user documentation of the actions, the Polars
documentation), not copied from the engine's code. It imports only `polars`, `plotnine` and the standard library: nothing from `libs/` or `app/`. Do not "fix" it to
match the engine: a difference between this file and the engine is a finding (`FINDINGS.md`).
NOTE (2026-11-29): the builder who re-pointed this file had read the engine's code and the new recipe fragments while building the recipe; a reviewer who has not should
read the meaning of each step again (every step quotes, in a comment, the recipe line it implements).

Where the recipe is silent, the comment says "recipe silent" and what was chosen.
"""
import math
from pathlib import Path

import plotnine as p9
import polars as pl

# recipe: input_fields/*.yaml -- slug: type, original_name (the exact header in the file)
METADATA_FIELDS = {"sample_id": ("sample_id", pl.String), "source": ("Source", pl.String),
                   "year": ("Year", pl.Float64), "country": ("Country", pl.String)}
# recipe: metadata_schema_input_fields.yaml: the field sample_id has `null_values: ["", "-"]` of its own
FIELD_NULLS = {"metadata_schema": {"sample_id": ["", "-"]}}
AMR_FIELDS = {"sample_id": ("sample_id", pl.String), "gene": ("Gene", pl.String),
              "predicted_phenotype": ("Predicted Phenotype", pl.String),
              "cge_predicted_phenotype": ("CGE Predicted Phenotype", pl.String), "identity": ("%Identity", pl.Float64),
              "overlap": ("%Overlap", pl.Float64), "accession": ("Accession", pl.String)}
PLASMID_FIELDS = {"sample_id": ("sample_id", pl.String), "plasmid_name": ("Plasmid", pl.String),
                  "identity": ("%Identity", pl.Float64), "overlap": ("%Overlap", pl.Float64),
                  "accession": ("Accession", pl.String)}
REFERENCE_FIELDS = {"phenotype_name": ("Predicted Phenotype", pl.String), "amr_class": ("AMR Category (Class)", pl.String), "drug_kind": ("Kind", pl.String)}
REFERENCE_FILE = Path("config/references/amr_phenotypes/test_amr_categories_phenotype.tsv")


def read_schema(path: Path, fields: dict, null_values: list[str], strip: bool = True, field_nulls: dict | None = None) -> pl.DataFrame:
    """Read one data file as the recipe says: read text, strip it, make the null texts missing, then give the types.

    recipe: `strip: true` (before the null texts), `null_values: [...]` (exact texts that mean missing; a field may add its own list),
    `input_fields` (only the declared columns are read, named by their slug, typed as declared).
    """
    # Everything is read as text; an empty cell stays "" (the recipe, not the reader, says what is missing).
    text = pl.read_csv(path, separator="\t", infer_schema=False, missing_utf8_is_empty_string=True, quote_char=None)
    out = {}
    for slug, (original_name, dtype) in fields.items():
        col = pl.col(original_name)
        if strip:
            col = col.str.strip_chars()
        nulls = list(null_values) + list((field_nulls or {}).get(slug, []))
        col = pl.when(col.is_in(nulls)).then(None).otherwise(col)
        out[slug] = col.cast(dtype)
    return text.select(**out)


# recipe: the table MLST is only the list of samples of the two joins below; of its columns the hand-written side needs the sample id
MLST_FIELDS = {"sample_id": ("sample_id", pl.String)}
SCHEMA_READS = {"metadata_schema": ("metadata", METADATA_FIELDS), "ResFinder": ("amr", AMR_FIELDS), "PlasmidFinder": ("plasmid", PLASMID_FIELDS), "MLST": ("mlst", MLST_FIELDS)}


def _usable(ids: pl.Series) -> pl.Series:
    """The ids that can name an entity: not missing, not empty, not only spaces."""
    ids = ids.drop_nulls()
    return ids.filter(ids.str.strip_chars() != "")


def read_completed(name: str, files: dict[str, Path], null_values: list[str], complete: bool) -> pl.DataFrame:
    """One table as read from its file; when the recipe has a `completion` block, with the lines the table lacks.

    recipe: `completion: {marker: <table>_not_in_original_data}` on each of these tables, all with `is_entity_id`
    on sample_id. Meaning written here from the recipe, not from the engine: the entity ids that these tables name
    are put together (a line with no usable id names nobody and takes no part); each table gets one line for every id it
    lacks (the id; every other value missing); a yes/no column named by the recipe, true on an added line, false on
    the table's own lines, is the last column. Nothing is removed or changed. Recipe silent: where the added lines go
    (chosen: after the table's own lines, ascending by id).
    """
    own = {n: read_schema(files[f], fields, null_values, field_nulls=FIELD_NULLS.get(n)) for n, (f, fields) in SCHEMA_READS.items()}
    if not complete:
        return own[name]
    union = pl.concat([_usable(t["sample_id"]) for t in own.values()]).unique().sort()
    table = own[name]
    lacking = union.filter(~union.is_in(_usable(table["sample_id"]).implode()))
    marker = f"{name}_not_in_original_data"
    added = pl.DataFrame({"sample_id": lacking}).join(table.clear(), on="sample_id", how="left").select(table.columns)
    return pl.concat([table.with_columns(pl.lit(False).alias(marker)),
                      added.with_columns(pl.lit(True).alias(marker))])


def _greater(value, threshold) -> bool:
    """`value > threshold`: a missing value does not pass. A NaN was made missing before (`best_hits`)."""
    return value is not None and value > threshold


def best_hits(table: pl.DataFrame, name: str, gene: str, emptied: list[str]) -> pl.DataFrame:
    """The tier 1 of ResFinder and PlasmidFinder (wrangling/ResFinder_wrangling_tier1.yaml, PlasmidFinder_wrangling_tier1.yaml), step by step in plain Python and Polars.

    recipe: an identity or overlap that is NaN is made empty first, so it is never a hit (D-0113).
    recipe: status is "sample line" on a line the app added (the marker is true), else "Detected"; a line passes when it is an added line or has identity above 90 AND overlap above 80
    (strictly greater; a missing value does not pass, `na: remove`); a sample whose lines ALL fail keeps ONE line, its first in the file, and that line is emptied
    (gene, phenotype, identity, overlap, accession) with the status "sample line" (D-0776, D-0777); the kept lines are sorted best first (identity, then overlap, both from the highest, then accession from the lowest, an empty one last, D-0111;
    file order among ties) and one line per sample and gene is kept, the first (the best hit, D-0757).
    recipe: at the end every sample has exactly one "sample line" (item 628): a sample with hits gets one more line, just before its first hit, that is that line with the values of
    the hit emptied; a line with no sample id gets none.
    """
    marker = f"{name}_not_in_original_data"
    table = table.with_columns(pl.col("identity").fill_nan(None), pl.col("overlap").fill_nan(None))
    rows = table.to_dicts()
    passes = [bool(r[marker]) or (_greater(r["identity"], 90) and _greater(r["overlap"], 80)) for r in rows]
    # a sample is a group of lines by sample_id; a missing sample_id is one group of its own
    passing, first = {}, {}
    for index, (r, p) in enumerate(zip(rows, passes)):
        passing[r["sample_id"]] = passing.get(r["sample_id"], False) or p
        first.setdefault(r["sample_id"], index)
    failing = [s for s, ok in passing.items() if not ok]
    keep = [p or (not passing[r["sample_id"]] and index == first[r["sample_id"]]) for index, (r, p) in enumerate(zip(rows, passes))]
    kept = table.filter(pl.Series(keep, dtype=pl.Boolean))
    # recipe: polars_sort by [identity, overlap, accession], maintain_order: true; then polars_unique subset [sample_id, gene], keep first, maintain_order: true.
    #   Meaning: Polars puts (default) a missing identity or overlap first.
    # recipe: before the sort, an accession of only spaces or "-" is no accession.
    kept = kept.with_columns(pl.Series("accession", [None if a is None or a.strip() in ("", "-") else a for a in kept["accession"].to_list()], dtype=pl.String))
    kept = kept.sort(["identity", "overlap", "accession"], descending=[True, True, False], nulls_last=[False, False, True], maintain_order=True)
    kept = kept.unique(subset=["sample_id", gene], keep="first", maintain_order=True)
    is_failing = pl.col("sample_id").is_in(failing, nulls_equal=True)
    status = pl.when(pl.col(marker)).then(pl.lit("sample line")).otherwise(pl.lit("Detected"))
    kept = kept.with_columns(status=pl.when(is_failing).then(pl.lit("sample line")).otherwise(status))
    kept = kept.with_columns([pl.when(is_failing).then(None).otherwise(pl.col(c)).alias(c) for c in emptied])
    lines, seen = [], set()
    for r in kept.to_dicts():
        sample = r["sample_id"]
        if sample is not None and sample not in seen and r["status"] != "sample line":
            lines.append({**r, **dict.fromkeys(emptied), "status": "sample line"})
        seen.add(sample)
        lines.append(r)
    return pl.DataFrame(lines, schema=kept.schema, orient="row")


def schema_table(name: str, files: dict[str, Path], null_values: list[str], complete: bool = True) -> pl.DataFrame:
    """The table of one data schema at tier 1 (no schema of this check has a tier 2)."""
    if name == "metadata_schema":
        # recipe: tier1: steps []
        return read_completed(name, files, null_values, complete)
    if name == "ResFinder":
        return best_hits(read_completed(name, files, null_values, complete), name, "gene", ["gene", "predicted_phenotype", "cge_predicted_phenotype", "identity", "overlap", "accession"])
    if name == "PlasmidFinder":
        return best_hits(read_completed(name, files, null_values, complete), name, "plasmid_name", ["plasmid_name", "identity", "overlap", "accession"])
    raise KeyError(name)


def reference_lookup() -> pl.DataFrame:
    """recipe: AMR_phenotype_reference: the three declared columns of the reference file, plus phenotype_key = the drug name without spaces around it, in lower case (its tier 1)."""
    table = read_schema(REFERENCE_FILE, REFERENCE_FIELDS, [])
    return table.with_columns(phenotype_key=pl.col("phenotype_name").str.strip_chars().str.to_lowercase())


def drugs_of(cell: str) -> list[str]:
    """recipe: one cell may name several drugs, separated by a comma with or without spaces; no other separator is split. A cell with no name at all stays one empty name."""
    return [part.strip() for part in cell.split(",") if part.strip()] or [""]


def gene_kinds(resfinder: pl.DataFrame, metadata: pl.DataFrame) -> pl.DataFrame:
    """recipe: joins.ResFinder_genes (wrangling/ResFinder_gene_kinds.yaml): a left join with the metadata, then the kind of the gene of each line. The drugs of a line are the predicted
    drug, or for unknown[...] the compounds of the second phenotype column (split by drugs_of); each is looked up in the drug table (no spaces around it, lower case). No gene: no kind. A gene
    with an antimicrobial and a biocide drug is both; with one of them, that kind; with neither (also with no drug at all) "not in the drug table". One line per hit, the order of the table."""
    t = resfinder.join(metadata, on="sample_id", how="left", maintain_order="left_right")
    known: dict = {}
    for r in reference_lookup().to_dicts():
        known.setdefault(r["phenotype_key"], set()).add(r["drug_kind"])
    kinds = []
    for r in t.to_dicts():
        predicted = r["predicted_phenotype"]
        drugs = r["cge_predicted_phenotype"] if predicted is not None and predicted.startswith("unknown[") else predicted
        found = set().union(*[known.get(d.strip().lower(), set()) for d in drugs_of(drugs)]) if drugs is not None else set()
        if r["gene"] is None:
            kinds.append(None)
        elif {"antimicrobial", "biocide"} <= found:
            kinds.append("antimicrobial and biocide")
        elif found & {"antimicrobial", "biocide"}:
            kinds.append("antimicrobial" if "antimicrobial" in found else "biocide")
        else:
            kinds.append("not in the drug table")
    return t.with_columns(pl.Series("gene_kind", kinds, dtype=pl.String))


def _genes_of_kind(genes: pl.DataFrame, shown: list[bool]) -> pl.DataFrame:
    """recipe (both named T2 of ResFinder_genes): the lines that are shown stay; a sample with no such line keeps its first line, so that every sample stays. That kept line is not a hit:
    status "no reported result" and the values of the hit emptied."""
    rows = genes.to_dicts()
    has = {r["sample_id"] for r, s in zip(rows, shown) if s}
    seen: set = set()
    keep = []
    for r, s in zip(rows, shown):
        keep.append(s or (r["sample_id"] not in has and r["sample_id"] not in seen))
        seen.add(r["sample_id"])
    mark = pl.lit(pl.Series("_shown", shown))
    out = genes.with_columns(status=pl.when(mark).then(pl.col("status")).otherwise(pl.lit("no reported result")))
    emptied = ["gene", "gene_kind", "predicted_phenotype", "cge_predicted_phenotype", "identity", "overlap", "accession"]
    out = out.with_columns([pl.when(mark).then(pl.col(c)).otherwise(None).alias(c) for c in emptied])
    return out.filter(pl.Series(keep))


def antimicrobial_hits(genes: pl.DataFrame) -> pl.DataFrame:
    """recipe place `hits_by_gene_count` (wrangling/ResFinder_wrangling_tier2.yaml): every gene that is not a biocide gene (also one that is both, and one not in the drug table);
    total_gene_count = the lines of the sample that are not added and have a gene; sorted by total_gene_count from the highest, then sample_id (a missing value sorts first)."""
    shown = [r["gene"] is not None and r["gene_kind"] != "biocide" for r in genes.to_dicts()]
    t = _genes_of_kind(genes, shown)
    counts: dict = {}
    for r in t.to_dicts():
        counts[r["sample_id"]] = counts.get(r["sample_id"], 0) + int((not r["ResFinder_not_in_original_data"]) and r["gene"] is not None)
    total = pl.Series("total_gene_count", [counts[s] for s in t["sample_id"].to_list()], dtype=pl.UInt32)
    return t.with_columns(total).sort(["total_gene_count", "sample_id"], descending=[True, False], maintain_order=True)


def disinfectant_hits(genes: pl.DataFrame) -> pl.DataFrame:
    """recipe place `disinfectant_hits` (wrangling/ResFinder_disinfectant_tier2.yaml): the biocide genes (a gene that is both is here too)."""
    return _genes_of_kind(genes, [r["gene"] is not None and r["gene_kind"] in ("biocide", "antimicrobial and biocide") for r in genes.to_dicts()])


def samples_with_hits(mlst: pl.DataFrame, hits: pl.DataFrame, metadata: pl.DataFrame) -> pl.DataFrame:
    """recipe (the first steps of both joins with metadata): the list of samples is the MLST table, one line per sample (a line with no sample id names nobody and is left out;
    the first line of a sample is kept), with its mark of an added line. The hits of a sample come in by a left join, so every sample stays; a sample with no line left has the status
    "sample line" and nothing else of a hit (not even the mark of the hit table). Then the metadata, by a left join: a sample the metadata does not know keeps empty metadata; a repeated
    metadata key repeats the line."""
    named = mlst.filter(pl.col("sample_id").is_not_null()).unique(subset=["sample_id"], keep="first", maintain_order=True)
    lines = named.select("sample_id", "MLST_not_in_original_data").join(hits, on="sample_id", how="left", maintain_order="left_right")
    lines = lines.with_columns(pl.col("status").fill_null("sample line"))
    return lines.join(metadata, on="sample_id", how="left", maintain_order="left_right")


def resfinder_join(mlst: pl.DataFrame, resfinder: pl.DataFrame, metadata: pl.DataFrame) -> pl.DataFrame:
    """recipe: joins.ResFinder_with_metadata (wrangling/ResFinder_Metadata_wrangling.yaml), tier1 steps in order; the join reads the tier 1 of its ingredients."""
    t = samples_with_hits(mlst, resfinder, metadata)
    # Step 2-3: a cell may name several drugs (drugs_of): each drug is looked up in the drug table by itself (no spaces around it, lower case); a drug that is not in
    # the table has no category. The table keeps one line per hit: its columns hold every category and kind of the drugs of the cell, each written once, in the order of the cell.
    known = {r["phenotype_key"]: (r["amr_class"], r["drug_kind"]) for r in reference_lookup().to_dicts()}
    rows = t.to_dicts()
    drugs = [drugs_of(r["predicted_phenotype"]) if r["predicted_phenotype"] is not None else [None] for r in rows]
    found = [[known.get(d.strip().lower(), (None, None)) if d is not None else (None, None) for d in cell] for cell in drugs]

    def once(values) -> str | None:
        kept = list(dict.fromkeys(v for v in values if v is not None))
        return ", ".join(kept) if kept else None

    # Step 5: category_note, only for a detected hit: a drug that is not in the table (and is not unknown[...]) is told and named; a hit with no
    # category at all whose values are unknown[...] is a "non-detection"; a hit with no drug at all and no category is "not in the reference table".
    notes = []
    for r, cell, looked_up in zip(rows, drugs, found):
        unlisted = [d.strip() for d, (category, _) in zip(cell, looked_up) if category is None and d is not None and not d.startswith("unknown[")]
        if r["status"] != "Detected":
            notes.append(None)
        elif unlisted:
            notes.append("not in the reference table: " + ", ".join(unlisted))
        elif any(category is not None for category, _ in looked_up):
            notes.append(None)
        else:
            notes.append("non-detection" if cell[0] is not None and cell[0].startswith("unknown[") else "not in the reference table")
    t = t.with_columns(pl.Series("amr_category", [once(c for c, _ in looked_up) for looked_up in found], dtype=pl.String),
                       pl.Series("drug_kind", [once(k for _, k in looked_up) for looked_up in found], dtype=pl.String))
    # The categories of the hit that can be counted: a biocide is not an antimicrobial (Eve's item 518); each written once, joined by "|"; a hit with none holds "", a sample line no value.
    countable = ["|".join(dict.fromkeys(c for c, kind in looked_up if c is not None and kind != "biocide")) if r["status"] == "Detected" else None
                 for r, looked_up in zip(rows, found)]
    return t.with_columns(pl.Series("category_note", notes, dtype=pl.String), pl.Series("countable", countable, dtype=pl.String))


def plasmid_join(mlst: pl.DataFrame, plasmid: pl.DataFrame, metadata: pl.DataFrame) -> pl.DataFrame:
    """recipe: joins.PlasmidFinder_with_metadata (wrangling/PlasmidFinder_Metadata_wrangling.yaml)."""
    return samples_with_hits(mlst, plasmid, metadata)


def reference_table(name: str, files: dict[str, Path], null_values: list[str], complete: bool = True) -> pl.DataFrame:
    """One table of the recipe by name at tier 1 (the named T2 are `reference_table_t2`).

    Raises when the data cannot be read or cast as the recipe says (an input of a join that cannot be built makes the join impossible)."""
    if name == "AMR_phenotype_reference":
        return reference_lookup()
    if name in ("metadata_schema", "ResFinder", "PlasmidFinder"):
        return schema_table(name, files, null_values, complete)
    metadata = schema_table("metadata_schema", files, null_values, complete)
    if name == "ResFinder_genes":
        return gene_kinds(schema_table("ResFinder", files, null_values, complete), metadata)
    if name == "ResFinder_with_metadata":
        return resfinder_join(read_completed("MLST", files, null_values, complete), schema_table("ResFinder", files, null_values, complete), metadata)
    if name == "PlasmidFinder_with_metadata":
        return plasmid_join(read_completed("MLST", files, null_values, complete), schema_table("PlasmidFinder", files, null_values, complete), metadata)
    raise KeyError(name)


# table -> the id of its named T2 that is also compared as "the T2 of the table" (ResFinder_genes has two; both are places below). The other covered tables have no named T2
# that this file writes by hand (the named T2 of the two other joins are steps of the plot tables below).
NAMED_T2 = {"ResFinder_genes": "hits_by_gene_count"}


def reference_table_t2(name: str, files: dict[str, Path], null_values: list[str], complete: bool = True) -> pl.DataFrame:
    """The named T2 of `NAMED_T2` of a table; a table with none is its tier 1."""
    base = reference_table(name, files, null_values, complete)
    return antimicrobial_hits(base) if name == "ResFinder_genes" else base


# ---- the plots -------------------------------------------------------------------------------------------------

# recipe: analysis_groups -> plot id -> target table (the table the plot's own tier 3 starts from)
PLOT_TARGETS = {
    "predicted_mdr_by_country": "ResFinder_with_metadata",
    "predicted_mdr_by_source": "ResFinder_with_metadata",
    "plasmid_by_country": "PlasmidFinder_with_metadata",
}
GROUP_COLUMN = {"predicted_mdr_by_country": "country", "predicted_mdr_by_source": "source"}


def _one_decimal(x: float) -> float:
    """recipe: `.round(1, mode='half_away_from_zero')`: one decimal, an exact half away from zero (the values here are not negative, so up). The rule is written in the recipe because
    Polars' own default is an exact half to the even number, and Python's `round` is the same."""
    return math.floor(x * 10 + 0.5) / 10


def sample_counts_table(plot_id: str, table: pl.DataFrame) -> pl.DataFrame:
    """The table a plot draws from: the tier 3 of the plot written by hand (plots/predicted_mdr_by_*.yaml, plots/plasmid_counts_by_country.yaml).

    The predicted MDR plots: a sample with no country (source) is its own group "no country" ("no source"); ONE row per sample (`one_row_per_sample`); the samples counted by group and flag; n = the samples of the group, k = those that are predicted multidrug-resistant; the 95% Wilson interval of k/n (z = 1.96);
    the text of the bar "<group>\\n<k> of <n> predicted MDR\\n<share>%\\n(95% CI <low>-<high>%)", shares with one decimal (an exact half up); sorted by group, then No before Yes.
    The plasmid plot: `plasmid_share`.
    """
    rows = table.to_dicts()
    if plot_id in GROUP_COLUMN:
        column = GROUP_COLUMN[plot_id]
        fill = f"no {column}"
        counts: dict = {}
        # a table that already holds the answer (the rounding test makes one) is one row per sample
        for r in (table if "predicted_mdr" in table.columns else one_row_per_sample(table)).to_dicts():
            key = (r[column] if r[column] is not None else fill, r["predicted_mdr"])
            counts[key] = counts.get(key, 0) + 1
        group_n: dict = {}
        group_k: dict = {}
        for (group, flag), n in counts.items():
            group_n[group] = group_n.get(group, 0) + n
            group_k[group] = group_k.get(group, 0) + (n if flag == "Yes" else 0)
        z2 = 1.96 ** 2
        out = []
        for (group, flag), n in sorted(counts.items()):
            size, k = group_n[group], group_k[group]
            p = k / size
            spread = 1.96 * math.sqrt(p * (1 - p) / size + z2 / (4 * size ** 2))
            low = ((p + z2 / (2 * size) - spread) / (1 + z2 / size)) * 100
            high = ((p + z2 / (2 * size) + spread) / (1 + z2 / size)) * 100
            label = f"{group}\n{k} of {size} predicted MDR\n{_one_decimal(k * 100 / size)}%\n(95% CI {_one_decimal(low)}-{_one_decimal(high)}%)"
            out.append((group, flag, n, size, k, low, high, label))
        schema = {column: pl.String, "predicted_mdr": pl.String, "n_samples": pl.UInt32, "group_n": pl.UInt32, "group_k": pl.UInt32,
                  "share_low": pl.Float64, "share_high": pl.Float64, "group_label": pl.String}
        return pl.DataFrame(out, schema=schema, orient="row")
    if plot_id == "plasmid_by_country":
        return plasmid_share(table)
    raise KeyError(plot_id)


# ---- the named places that are tables of their own (T2_data_<place>.tsv in the export) -----------------------------------------------------
# place id -> (the table it is written in, its tier: 2 or 3). Written from the steps of the recipe, in plain Polars.
PLACES = {
    "hits_by_gene_count": ("ResFinder_genes", 2),
    "disinfectant_hits": ("ResFinder_genes", 2),
    "hits_no_hit_labelled": ("ResFinder_genes", 3),
    "disinfectant_genes_per_sample": ("ResFinder_genes", 3),
    "one_row_per_sample": ("ResFinder_with_metadata", 2),
    "predicted_mdr_per_country": ("ResFinder_with_metadata", 3),
    "predicted_mdr_per_source": ("ResFinder_with_metadata", 3),
    "plasmid_counts": ("PlasmidFinder_with_metadata", 2),
    "plasmid_share_by_country": ("PlasmidFinder_with_metadata", 3),
}


def one_row_per_sample(table: pl.DataFrame) -> pl.DataFrame:
    """recipe place `one_row_per_sample` (wrangling/one_row_per_sample.yaml): the answer of each sample, worked out from the lines that are there, and ONE row per sample: its first hit
    line, or its first line when it has no hit. A missing sample_id is one sample. Sulfonamides and trimethoprim are ONE category, "Folate pathway inhibitors", counted only when the
    sample has both (Eve's items 492, 499): alone, either counts for nothing. predicted_mdr = Yes from 3 categories (Magiorakos et al. 2012)."""
    rows = table.to_dicts()
    pair = {"Sulfonamides", "Trimethoprim (Diaminopyrimidines)"}
    categories: dict = {}
    without: dict = {}
    with_hit: set = set()
    for r in rows:
        categories.setdefault(r["sample_id"], set()).update(c for c in (r["countable"] or "").split("|") if c)
        without[r["sample_id"]] = without.get(r["sample_id"], 0) + (r["category_note"] is not None)
        if r["gene"] is not None:
            with_hit.add(r["sample_id"])
    both = {sample: pair <= of_sample for sample, of_sample in categories.items()}

    def counted(r) -> list[str]:
        out = []
        for c in (r["countable"] or "").split("|"):
            if c in pair:
                c = "Folate pathway inhibitors" if both[r["sample_id"]] else ""
            if c:
                out.append(c)
        return list(dict.fromkeys(out))

    per_sample: dict = {}
    for r in rows:
        per_sample.setdefault(r["sample_id"], set()).update(counted(r))
    seen: set = set()
    keep = []
    for r in rows:
        take = r["sample_id"] not in seen and (r["gene"] is not None or r["sample_id"] not in with_hit)
        if take:
            seen.add(r["sample_id"])
        keep.append(take)
    out = table.filter(pl.Series(keep, dtype=pl.Boolean))
    kept = out.to_dicts()
    samples = [r["sample_id"] for r in kept]
    return out.with_columns(
        pl.Series("hits_without_category", [without[s] for s in samples], dtype=pl.UInt32),
        pl.Series("sulfonamide_in_sample", ["Sulfonamides" in categories[s] for s in samples], dtype=pl.Boolean),
        pl.Series("trimethoprim_in_sample", ["Trimethoprim (Diaminopyrimidines)" in categories[s] for s in samples], dtype=pl.Boolean),
        pl.Series("counted_category", [", ".join(counted(r)) or None for r in kept], dtype=pl.String),
        pl.Series("categories_per_sample", [len(per_sample[s]) for s in samples], dtype=pl.UInt32),
        pl.Series("predicted_mdr", ["Yes" if len(per_sample[s]) >= 3 else "No" for s in samples], dtype=pl.String))


def plasmid_counts(table: pl.DataFrame) -> pl.DataFrame:
    """recipe place `plasmid_counts`: the line of a sample that is not a hit is left out where the sample has a hit; a missing plasmid name is "no plasmid reported", a missing country
    "no country"; for each country the number of its samples (a missing sample id counts as one sample); for each country and EVERY plasmid type the number of samples that have it
    (0 when none has it); the title of the panel "<country> (<n> samples)"; sorted by country, then plasmid type."""
    with_hit = set(table.filter(pl.col("plasmid_name").is_not_null())["sample_id"].to_list())
    needed = [r["plasmid_name"] is not None or r["sample_id"] not in with_hit for r in table.to_dicts()]
    filled = table.filter(pl.Series(needed, dtype=pl.Boolean)).with_columns(pl.col("plasmid_name").fill_null("no plasmid reported"), pl.col("country").fill_null("no country"))
    sizes = filled.group_by("country").agg(pl.col("sample_id").n_unique().alias("country_n"))
    counted = filled.group_by(["country", "plasmid_name"]).agg(pl.col("sample_id").n_unique().alias("n_samples"))
    every = sizes.join(filled.select("plasmid_name").unique(), how="cross")
    return (every.join(counted, on=["country", "plasmid_name"], how="left")
            .select("country", "country_n", "plasmid_name", pl.col("n_samples").fill_null(0))
            .with_columns((pl.col("country") + " (" + pl.col("country_n").cast(pl.String) + " samples)").alias("country_label"))
            .sort(["country", "plasmid_name"]))


SAMPLE_COLUMNS = ["source", "year", "country", "ResFinder_not_in_original_data", "metadata_schema_not_in_original_data", "total_gene_count"]


def _cells(hits: pl.DataFrame, none_column: str, value_name: str, value_of) -> pl.DataFrame:
    """One line for every sample and every GENE of the table, so that every cell of a gene is drawn, and every column of the table stays. A line with no gene gets the gene `none_column`;
    `value_of` says what a line of the table holds in the column `value_name`. The lines of the table come first; then one added line for each missing pair of a sample and a gene,
    by sample and then gene; the column `none_column` is no gene and gets no added line. An added line is empty except for what belongs to the sample (source, year, country, the two marks of added data, the number of genes) and the value
    "no reported result". `no_hit_column` is 1 in the column `none_column`. Rows: the white cells first, then the grey ones, then the other values from Z to A;
    within that by sample, then gene."""
    lines = hits.to_dicts()
    for r in lines:
        if r["gene"] is None:
            r["gene"] = none_column
        r[value_name] = value_of(r)
    columns = list(hits.columns) + ([value_name] if value_name not in hits.columns else [])
    have = {(r["sample_id"], r["gene"]) for r in lines}
    of_sample: dict = {}
    for r in lines:
        kept = of_sample.setdefault(r["sample_id"], {})
        for c in SAMPLE_COLUMNS:
            if c in columns and kept.get(c) is None:
                kept[c] = r[c]
    for sample in sorted(s for s in of_sample if s is not None):      # a line with no sample id stays as it is and makes no pair
        for gene in sorted({g for _, g in have} - {none_column}):      # the column of the samples with no such gene gets no added line
            if (sample, gene) not in have:
                added = dict.fromkeys(columns)
                added.update(of_sample[sample])
                added.update(sample_id=sample, gene=gene)
                added[value_name] = "no reported result"
                lines.append(added)
    schema = dict(hits.schema)
    schema[value_name] = pl.String
    for r in lines:
        r["no_hit_column"] = int(r["gene"] == none_column)
        r["_rank"] = {"no reported result": 0, none_column: 1}.get(r[value_name], 2)
    schema.update(no_hit_column=pl.Int8, _rank=pl.Int8)
    grid = pl.DataFrame(lines, schema=schema, orient="row")
    grid = grid.sort(["_rank", value_name, "sample_id", "gene"], descending=[False, True, False, False], maintain_order=True)
    return grid.drop("_rank").with_columns(pl.col(value_name).cast(pl.Categorical))


def hits_no_hit_labelled(hits_by_gene_count: pl.DataFrame) -> pl.DataFrame:
    """recipe place `hits_no_hit_labelled` (the resistance heatmap; Eve's items 460, 486 and 514): the lines of `_cells`; a line with no gene is the column "no AMR gene reported", whose cell says
    "no AMR gene reported". A gene's cell holds its predicted drug, "gene reported, no phenotype given" when the file gives none, with " (not in the drug table)" added to the predicted drug of such a gene (nothing is added when no drug is predicted)."""
    def value_of(r):
        if r["gene"] == "no AMR gene reported":
            return "no AMR gene reported"
        if r["predicted_phenotype"] is None:
            return "gene reported, no phenotype given"
        value = r["predicted_phenotype"]
        return f"{value} (not in the drug table)" if r["gene_kind"] == "not in the drug table" else value
    return _cells(hits_by_gene_count, "no AMR gene reported", "predicted_phenotype", value_of)


def disinfectant_genes_per_sample(hits: pl.DataFrame) -> pl.DataFrame:
    """recipe place `disinfectant_genes_per_sample` (the disinfectant heatmap): the lines of `_cells`; a gene's cell says "gene reported", a line with no gene is "no disinfectant gene reported"."""
    return _cells(hits, "no disinfectant gene reported", "gene_finding", lambda r: "no disinfectant gene reported" if r["gene"] == "no disinfectant gene reported" else "gene reported")


def plasmid_share(table: pl.DataFrame) -> pl.DataFrame:
    """recipe place `plasmid_share_by_country` (Eve's item 460): the counts of `plasmid_counts` and the percentage of ALL samples of the country (also those with no reported plasmid),
    one decimal; the legend text is "<country> (n=<samples>)"; sorted by that text, then by plasmid type."""
    out = [(r["country"], r["country_n"], r["plasmid_name"], r["n_samples"], f"{r['country']} (n={r['country_n']})", _one_decimal(r["n_samples"] * 100 / r["country_n"]))
           for r in plasmid_counts(table).to_dicts()]
    schema = {"country": pl.String, "country_n": pl.UInt32, "plasmid_name": pl.String, "n_samples": pl.UInt32, "country_label": pl.String, "share_of_samples_pct": pl.Float64}
    return pl.DataFrame(out, schema=schema, orient="row").sort(["country_label", "plasmid_name"])


def reference_place(place: str, files: dict[str, Path], null_values: list[str], complete: bool = True) -> pl.DataFrame:
    """One named place of the recipe by id (the places of `PLACES`)."""
    table, _tier = PLACES[place]
    base = reference_table(table, files, null_values, complete)
    if place == "hits_by_gene_count":
        return antimicrobial_hits(base)
    if place == "disinfectant_hits":
        return disinfectant_hits(base)
    if place == "hits_no_hit_labelled":
        return hits_no_hit_labelled(antimicrobial_hits(base))
    if place == "disinfectant_genes_per_sample":
        return disinfectant_genes_per_sample(disinfectant_hits(base))
    if place == "one_row_per_sample":
        return one_row_per_sample(base)
    if place == "plasmid_counts":
        return plasmid_counts(base)
    if place == "plasmid_share_by_country":
        return plasmid_share(base)
    plot_id = {"predicted_mdr_per_country": "predicted_mdr_by_country", "predicted_mdr_per_source": "predicted_mdr_by_source"}[place]
    return sample_counts_table(plot_id, base)


CAPTION = ("Predicted MDR: genes predict resistance in at least 3 antimicrobial categories\n"
           "(rule adapted from Magiorakos et al. 2012; no susceptibility test was done).\n"
           "Sulfonamides + trimethoprim = one category, counted only with genes against both.\n"
           "Streptomycin and spectinomycin count.\n"
           "Acquired genes only (no point mutations). A gene predicts resistance, it does not prove it.\n"
           "n: the samples in the table behind the figure. A sample with no reported gene counts as No.\n"
           "Groups are not ranked.")


def reference_plot(plot_id: str, table: pl.DataFrame) -> p9.ggplot:
    """The plot written directly in plotnine from `plots/<file>.yaml`.

    recipe: layer geom_col; mapping x, y, fill (and facet_by -> one panel per value); labs title, caption, x, y, fill; theme theme_light. No filter is stated in any plot:
    it draws the whole table the tier 3 made.
    """
    data = table.to_pandas()
    if plot_id in GROUP_COLUMN:
        name = GROUP_COLUMN[plot_id].capitalize()
        return (p9.ggplot(data, p9.aes(x="group_label", y="n_samples", fill="predicted_mdr")) + p9.geom_col()
                + p9.labs(title=f"Predicted multidrug resistance (from genes) by {name}", caption=CAPTION, x=name, y="Number of samples", fill="Predicted MDR")
                + p9.theme_light())
    if plot_id == "plasmid_by_country":
        return (p9.ggplot(data, p9.aes(x="plasmid_name", y="share_of_samples_pct", fill="country_label")) + p9.geom_col(width=0.8, position="dodge")
                + p9.scale_fill_manual(values=["#0072B2", "#E69F00", "#333333", "#56B4E9", "#CC79A7", "#999999"])
                + p9.labs(title="Samples with each reported plasmid type, by Country",
                          caption="Percentage of the samples of the country (n), those with no reported plasmid included. No bar: no reported result.\nA sample can carry several plasmid types, so the bars of a country do not add up to 100 %.",
                          x="Plasmid type", y="Samples of the country (%)", fill="Country")
                + p9.theme_light())
    raise KeyError(plot_id)
