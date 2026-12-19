"""CATEGORICAL-MIGRATION-1 (Eve, 2026-11-15): the shipped recipes declare `String` for a nominal field and `Enum` for an
ordered one; one `Categorical` field is kept as the documented example.

What must hold: the counts per category of every plot are the ones recorded before the change
(`golden/categorical_counts_before.json`), no value is lost or null (the content hash of every table equals the one before,
`golden/categorical_content_before.json`; only the type text may differ), the `Enum` order is the written one, no join key
has a different type on its two sides, the stress `value` is a number, and no other `Categorical` is declared.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_categorical_migration.py -q
"""
import contextlib
import importlib.util
import io
import json
import re
import shutil
import tempfile
from pathlib import Path

import matplotlib
import polars as pl
import pytest
import yaml

matplotlib.use("Agg")

from utils.table_keys import clear_data_analysis_recipe_cache  # noqa: E402
from utils.recipe_tiers import named_place_index, named_places  # noqa: E402
from app.modules.orchestrator import DataOrchestrator  # noqa: E402
from app.shared.build import tier1_path_for  # noqa: E402
from app.tests.listed_data import copy_template  # noqa: E402
from utils.config_loader import ConfigManager  # noqa: E402
from viz_factory.viz_factory import VizFactory  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PIPELINES = ROOT / "testing" / "recipes"
RETEST = PIPELINES / "retest"
RAW = ROOT / "testing" / "data"
GOLDEN = ROOT / "app" / "tests" / "golden"
COUNTS_BEFORE = json.loads((GOLDEN / "categorical_counts_before.json").read_text())
CONTENT_BEFORE = json.loads((GOLDEN / "categorical_content_before.json").read_text())["recipes"]
SUBDIR = {"retest_tier2": "retest", "retest_top_n_other": "retest"}

# Every `Categorical` that a shipped recipe may still declare: (file name, field), with the reason.
ALLOWED_CATEGORICAL = {
    ("fg_phenotypes_input_fields.yaml", "breakpoint"): "the documented Categorical example (Eve, 2026-11-15)",
    ("Stress_Source_input_fields.yaml", "collection_date"): "date: waits for Eve's answer (list Q5)",
}


def _load_script():
    spec = importlib.util.spec_from_file_location("golden_baseline", ROOT / "assets" / "scripts" / "golden_baseline.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gb = _load_script()


def _recipes_dir(recipe_id, base=None):
    if base is not None:
        return base / "pipelines"      # a copy made by a test keeps its own folder name
    return {"retest": RETEST}.get(SUBDIR.get(recipe_id), PIPELINES)


# The plots whose recorded counts are those of the table the plot DRAWS (the table its `from:` names, the named T3 with its own steps); the other plots are recorded at the place that was
# their Tier 2 when the counts were recorded: the named T2 that holds the old tier 2 of their table, or the table itself (Tier 1) when the table had none. A plot that reads a named T3 is
# followed back through its `from:` to that named T2 (`_recorded_place`).
# `virulence_bar` (VIRULENCE-GENES-SHAPE, Eve 2026-12-01) has no column to draw at Tier 2: its y is made by its named T3.
PLOTS_RECORDED_AT_TIER_3 = {("1_test_data_ST22_dummy", "virulence_bar")}


def _recorded_place(raw, plot_id):
    """The place whose table the recorded counts of a plot are those of: the place its `from:` names, followed back through named T3s to the named T2 (or the table) they read."""
    index = named_place_index(raw)
    source = dict(gb.plots_of(raw))[plot_id]
    while index.get(source, ("", "", {}))[0] == "tier3":
        source = index[source][2]["from"]
    return source


def _render(recipe_id, plot_id, base=None):
    """The plotted table and the drawn figure of one plot."""
    clear_data_analysis_recipe_cache()
    rdir = _recipes_dir(recipe_id, base)
    work = Path(tempfile.mkdtemp(prefix="catmig_"))
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            raw = ConfigManager(str(rdir / f"{recipe_id}.yaml")).raw_config
            orch = DataOrchestrator(rdir, example_base=ROOT)
            keys = orch.compute_data_analysis_recipe_keys(recipe_id)
            if (recipe_id, plot_id) in PLOTS_RECORDED_AT_TIER_3:
                lf = orch.materialize_plot_table(recipe_id, plot_id, work, keys=keys)
            else:
                place = _recorded_place(raw, plot_id)
                held = named_place_index(raw).get(place)
                table = held[1] if held else place
                orch.materialize_tier1(recipe_id, table, tier1_path_for(work, recipe_id, table), keys=keys).collect()
                lf = (orch.materialize_tier2(recipe_id, place, tier1_path_for(work, recipe_id, table), keys=keys) if held
                      else orch.materialize_tier1(recipe_id, table, tier1_path_for(work, recipe_id, table), keys=keys))
            plot = VizFactory().render(lf, raw, plot_id)
            fig = plot.draw()
        return plot, fig
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _counts(data: pl.DataFrame, column: str):
    vc = data[column].cast(pl.String).value_counts()
    return sorted([[v if v is not None else "<null>", int(n)] for v, n in zip(vc[column].to_list(), vc["count"].to_list())])


# -- (1) counts per category, per plot, equal before and after --------------------------------

PLOTS = [(r, p) for r, plots in sorted(COUNTS_BEFORE.items()) for p in sorted(plots)]

# The plots whose counts the completion of the ids changed (D-0613) and that the recipe's own steps now treat (the one big move, D-0613; the ledger lines are in the changelog of 2026-11-24).
# ResFinder gets 4 lines for the entities of the metadata that it lacks (38 of 42). The recipe says what such a line means (the `completion` of ResFinder: the tool ran and found
# no resistance gene): its status is "no hit", not "Detected", and it counts as 0 genes. The expected numbers below are the counts recorded before the migration plus these changes, each
# explained; any other difference fails the test:
# - `amr_heatmap` draws 4 rows more: the 4 entities, with no gene and no phenotype (empty), status "no hit" (4 rows), one row each;
# - `virulence_bar` and `virulence_variants` read `status` through `ST22_Anchor`: the 31 rows of the 4 entities read "no hit" (they were empty before the completion).
EMPTY = "<null>"
ADDED_IDS = ["40503315", "52676003", "75442817", "87836481"]
CHANGES_BY_THE_COMPLETION = {
    ("1_test_data_ST22_dummy", "amr_heatmap"): {"rows": 74, "set": {"gene": {EMPTY: 4}, "predicted_phenotype": {EMPTY: 4}, "sample_id": {i: 1 for i in ADDED_IDS}, "status": {"no hit": 4}}},
    ("1_test_data_ST22_dummy", "virulence_bar"): {"rows": 617, "set": {"status": {EMPTY: None, "no hit": 31}}},
    ("1_test_data_ST22_dummy", "virulence_variants"): {"rows": 617, "set": {"status": {EMPTY: None, "no hit": 31}}},
}
# D-1327 (Eve, 2026-12-13): the figshare recipe names the missing values of the gene family in the tier 2 of its join: the 63283 rows with no family are 63017 rows of plasmid replicons (they have a
# gene identifier) and 266 rows of genes whose family the file does not state (the text NA); the counts of every other family are the ones recorded before.
FIGSHARE_FAMILY_NAMED = {"rows": 203146, "set": {"gene_name_family": {EMPTY: None, "plasmid replicon": 63017, "family not stated": 266}}}
for _plot in ("plot_a_phenotype_bar", "plot_b_genotype_bar", "plot_c_resistance_class"):
    CHANGES_BY_THE_COMPLETION[("figshare_integration", _plot)] = FIGSHARE_FAMILY_NAMED


# D-0757, D-0758, D-0759 (Eve, 2026-11-29): the hit tables keep only the best hit per sample and gene, with identity above 90 and overlap above 80, before they are joined. The plots that read
# ResFinder, PlasmidFinder or a table joined from them therefore have other rows; their expected counts are the ones recorded after this decided change (`golden/categorical_counts_after_best_hit.json`).
COUNTS_AFTER_BEST_HIT = json.loads((GOLDEN / "categorical_counts_after_best_hit.json").read_text())
# VIRULENCE-GENES-SHAPE (Eve, 2026-12-01; GitHub issue #67): `virulence_bar` counts virulence GENES, not table rows: its own tier 3 makes one row per sample with the number of different genes and the genes joined
# into one text, so its record in the same file is the one of that table (42 rows: one per sample), recorded after the change.


def _expected(recipe_id, plot_id):
    """(rows, {column: [[value, n], ...]}) recorded before the migration, with the changes of the completion applied (None removes a value); the plots changed by the best hit rule use their own record."""
    if plot_id in COUNTS_AFTER_BEST_HIT.get(recipe_id, {}):
        rec = COUNTS_AFTER_BEST_HIT[recipe_id][plot_id]
        return rec["rows"], rec["counts"]
    before = COUNTS_BEFORE[recipe_id][plot_id]
    change = CHANGES_BY_THE_COMPLETION.get((recipe_id, plot_id))
    if change is None:
        return before["rows"], before["counts"]
    counts = {c: {v: n for v, n in pairs} for c, pairs in before["counts"].items()}
    for column, edits in change["set"].items():
        table = counts.setdefault(column, {})
        for value, n in edits.items():
            if n is None:
                table.pop(value, None)
            else:
                table[value] = n
    return change["rows"], {c: sorted([v, n] for v, n in table.items()) for c, table in counts.items()}


@pytest.mark.parametrize("recipe_id,plot_id", PLOTS, ids=[f"{r}:{p}" for r, p in PLOTS])
def test_counts_per_category_equal_to_before(recipe_id, plot_id):
    plot, fig = _render(recipe_id, plot_id)
    data = pl.from_pandas(plot.data)
    rows, expected_counts = _expected(recipe_id, plot_id)
    assert data.height == rows
    for column, counts in expected_counts.items():
        assert column in data.columns, f"{plot_id}: column {column} vanished"
        assert _counts(data, column) == counts, f"{plot_id}: counts of {column} changed"


# -- (2) no value lost or null: the content of every table equals the one before --------------

# The tables whose content is NOT the one recorded before the migration. Two causes, both decided: the completion of the ids (D-0613: every table that takes part carries a marker column
# `<table>_not_in_original_data`; ResFinder has the 4 added lines and the status "no hit") and the one big move of the recipes (D-0586, D-0610, D-0613: a joined table starts from a data table, so
# its rows come in another order, the content being the same; the two QA tables made from the metadata alone carry their own marker; MLST keeps its own marker in `3_test_no_joins` too; the figshare join
# carries the three markers). Rows are never added or lost by the move: the row counts of every table of the list are the ones of the file (checked by `test_golden_baseline`). No other table moves.
CONTENT_CHANGED_BY_THE_COMPLETION = {
    f"{recipe}/{kind}/{name}" for (recipe, kind), names in {
        ("1_test_data_ST22_dummy", "t1"): ["Bracken_with_metadata", "FastP_with_metadata", "MLST_with_metadata", "QA_AMR_per_sample", "QA_aggregated_no_key", "QA_fanout_exhibit", "QA_year_types",
                                           "QC_Reads_Anchor", "ResFinder", "ResFinder_with_metadata", "ST22_Anchor"],
        ("1_test_data_ST22_dummy", "t2"): ["Bracken_with_metadata", "FastP_with_metadata", "MLST_with_metadata", "QA_AMR_per_sample", "QA_fanout_exhibit", "QA_year_types", "QC_Reads_Anchor", "ResFinder",
                                           "ResFinder_with_metadata", "ST22_Anchor"],
        ("1_test_data_ST22_dummy", "plots"): ["amr_heatmap", "mlst_bar", "qa_amr_genes_per_sample", "qa_facet_by_mapping", "qa_fanout_rows_per_sample", "qa_year_label", "qc_reads_horizontal_barplot",
                                              "virulence_bar", "virulence_variants", "year_distribution"],
        ("3_test_no_joins", "t1"): ["MLST"], ("3_test_no_joins", "t2"): ["MLST"], ("3_test_no_joins", "plots"): ["sequence_type_counts"],
        ("figshare_integration", "t1"): ["figshare_triple_join"], ("figshare_integration", "t2"): ["figshare_triple_join"],
        ("figshare_integration", "plots"): ["plot_a_phenotype_bar", "plot_b_genotype_bar", "plot_c_resistance_class"],
    }.items() for name in names} | {"stress_test_master/plots/stress_species_amr", "stress_test_master/t1/Master_Collection", "stress_test_master/t2/Master_Collection"}


# The recipes that the mapping of the rewrite lists; a recipe not in it (no named place) is unchanged by it.
MAPPED_RECIPES = {"1_test_data_ST22_dummy", "figshare_integration"}


def _named_t2_of_old_tier2(recipe_id):
    """{table: the named T2 that holds what was the tier 2 of that table}, from the reviewed mapping of the `from:` rewrite (`take: {tier2_of: <table>}`); a table not in it had no tier 2."""
    mapping = yaml.safe_load((GOLDEN / "from_migration_mapping.yaml").read_text())["recipes"][f"testing/recipes::{recipe_id}"]["places"]
    return {p["take"]["tier2_of"]: place_id for place_id, p in mapping.items() if (p.get("take") or {}).get("tier2_of")}


def test_every_table_has_the_content_it_had_before():
    """Rows, column names and the content hash of T1, T2 and every plotted table; the type text is not compared. The tables the completion of the ids changed are listed, no more.
    What was the tier 2 of a table is now read at the named T2 that holds its steps (the reviewed mapping names it), or at the table itself when it had none."""
    found = gb.build(PIPELINES, sorted(CONTENT_BEFORE), True)["recipes"]      # W5: the files are listed in the example-data files, relative to the project root
    problems = []
    for recipe_id, kinds in CONTENT_BEFORE.items():
        t2_of = _named_t2_of_old_tier2(recipe_id) if recipe_id in MAPPED_RECIPES else {}
        for kind, tables in kinds.items():
            for name, rec in tables.items():
                if kind == "t2":
                    now = found[recipe_id]["t2"][t2_of[name]] if name in t2_of else found[recipe_id]["t1"].get(name, {})
                else:
                    now = found[recipe_id][kind].get(name, {})
                got = {"rows": now.get("rows"), "names": [c.split(":")[0] for c in now.get("columns", [])], "sha256": now.get("sha256")}
                if got != rec:
                    problems.append(f"{recipe_id}/{kind}/{name}")
    assert set(problems) == CONTENT_CHANGED_BY_THE_COMPLETION, (sorted(set(problems) - CONTENT_CHANGED_BY_THE_COMPLETION), sorted(CONTENT_CHANGED_BY_THE_COMPLETION - set(problems)))


# -- (3) the Enum --------------------------------------------------------------------------

FG = PIPELINES / "figshare_integration" / "input_fields" / "fg_phenotypes_input_fields.yaml"


def test_the_enum_order_is_written_in_the_recipe():
    field = yaml.safe_load(FG.read_text())["predicted_phenotype"]
    assert field["type"] == "Enum"
    assert field["categories"] == ["S", "I", "R", "NI"]


def test_the_enum_order_is_the_order_of_the_plot_legend_and_levels():
    plot, fig = _render("figshare_integration", "plot_a_phenotype_bar")
    assert plot.data["predicted_phenotype"].cat.categories.tolist() == ["S", "I", "R", "NI"]
    drawn = [t.get_text() for t in fig.findobj(matplotlib.text.Text) if t.get_text() in {"S", "I", "R", "NI"}]
    assert drawn == ["S", "I", "R", "NI"]


def _figshare_copy_with_categories(categories, tmp_path):
    pipelines = tmp_path / "pipelines"
    pipelines.mkdir()
    src = PIPELINES
    copy_template(src, pipelines, "figshare_integration")      # with its example-data file (W5), relative to the project root
    path = pipelines / "figshare_integration" / "input_fields" / FG.name
    text = path.read_text()
    new = re.sub(r"categories: \[.*\]", f"categories: [{', '.join(categories)}]", text)
    assert new != text or categories == ["S", "I", "R", "NI"]
    path.write_text(new)
    return tmp_path


def test_a_value_outside_the_enum_list_is_refused_naming_column_and_value(tmp_path):
    base = _figshare_copy_with_categories(["S", "I", "R"], tmp_path)  # NI is in the data
    with pytest.raises(Exception) as exc:  # noqa: PT011 - the type is the engine's; the text is what the user reads
        _render("figshare_integration", "plot_a_phenotype_bar", base=base)
    message = str(exc.value)
    assert "The column 'predicted_phenotype' is declared as Enum with the values S, I, R" in message and "'NI'" in message
    assert "Suggestion: add the value to `categories`" in exc.value.tip


def test_a_changed_enum_order_changes_the_drawn_order(tmp_path):
    """The test above is not vacuous: another written order gives another drawn order."""
    base = _figshare_copy_with_categories(["NI", "R", "I", "S"], tmp_path)
    plot, _ = _render("figshare_integration", "plot_a_phenotype_bar", base=base)
    assert plot.data["predicted_phenotype"].cat.categories.tolist() == ["NI", "R", "I", "S"]


# -- (4) join keys: the same type on both sides -----------------------------------------------

def _declared_types(raw):
    tables = {}
    for section in ("data_schemas", "additional_datasets_schemas"):
        for name, table in (raw.get(section) or {}).items():
            tables[name] = {f: spec.get("type") for f, spec in (table.get("input_fields") or {}).items()}
    meta = raw.get("metadata_schema") or {}
    if meta.get("input_fields"):
        tables["metadata_schema"] = {f: spec.get("type") for f, spec in meta["input_fields"].items()}
    return tables


def _join_pairs():
    pairs = []
    for folder, rid in [(PIPELINES, r.stem) for r in sorted(PIPELINES.glob("*.yaml"))] + [(RETEST, r.stem) for r in sorted(RETEST.glob("*.yaml"))]:
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                raw = ConfigManager(str(folder / f"{rid}.yaml")).raw_config
        except BaseException:  # noqa: BLE001 - a recipe that is broken on purpose
            continue
        types = _declared_types(raw)
        for join_name, join in (raw.get("joins") or {}).items():
            ingredients = list(join.get("from") or [])      # the tables the joined table reads, in the order written (the first is the left side)
            steps = list((join.get("tier1") or {}).get("steps") or []) + [s for place in named_places(join, "tier2").values() for s in place.get("steps") or []]
            for step in steps:
                if step.get("action") != "polars_join":
                    continue
                left, right = ingredients[0], step.get("right_ingredient")
                on = step.get("on")
                lk = step.get("left_on", on)
                rk = step.get("right_on", on)
                lk = [lk] if isinstance(lk, str) else lk or []
                rk = [rk] if isinstance(rk, str) else rk or []
                for a, b in zip(lk, rk):
                    ta, tb = types.get(left, {}).get(a), types.get(right, {}).get(b)
                    if ta and tb:
                        pairs.append((rid, join_name, left, a, ta, right, b, tb))
    return pairs


def test_no_join_key_changes_type_on_one_side_only():
    pairs = _join_pairs()
    assert len(pairs) > 20  # the shipped recipes do have declared key pairs; the scan is not empty
    assert [p for p in pairs if p[4] != p[7]] == []


# -- (5) the stress value is a number ----------------------------------------------------------

def test_the_stress_value_is_numeric_downstream():
    clear_data_analysis_recipe_cache()
    rdir = PIPELINES
    work = Path(tempfile.mkdtemp(prefix="catmig_"))
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            orch = DataOrchestrator(rdir, example_base=ROOT)
            keys = orch.compute_data_analysis_recipe_keys("stress_test_master")
            t1 = orch.materialize_tier1("stress_test_master", "Master_Collection", work / "a.parquet", keys=keys).collect()
        assert t1.schema["value"] == pl.Float64
        assert t1["value"].null_count() == 0
        assert 50 < t1["value"].mean() < 51 and (t1["value"] > 50).sum() == 5051
    finally:
        shutil.rmtree(work, ignore_errors=True)


# -- (6) no other Categorical ------------------------------------------------------------------

def _declared_categoricals():
    found, lower = [], []
    roots = [ROOT / "config", ROOT / "testing", ROOT / "assets", ROOT / "app" / "tests" / "equality" / "recipes"]
    for root in roots:
        for path in root.rglob("*.yaml"):
            for lineno, line in enumerate(path.read_text().splitlines(), 1):
                m = re.search(r"\btype:\s*[\"']?(Categorical|categorical)\b", line)
                if m:
                    (found if m.group(1) == "Categorical" else lower).append((path, lineno))
    return found, lower


def _field_name(path, lineno):
    lines = path.read_text().splitlines()
    indent = len(lines[lineno - 1]) - len(lines[lineno - 1].lstrip())
    for i in range(lineno - 2, -1, -1):
        m = re.match(r"^(\s*)([\w]+):\s*$", lines[i])
        if m and len(m.group(1)) < indent:
            return m.group(2)
    return None


def test_no_shipped_recipe_declares_categorical_except_the_allow_list():
    found, _ = _declared_categoricals()
    names = {(p.name, _field_name(p, n)) for p, n in found}
    assert names == set(ALLOWED_CATEGORICAL), names ^ set(ALLOWED_CATEGORICAL)


def test_the_allow_list_has_a_reason_for_every_entry():
    assert all(ALLOWED_CATEGORICAL.values())
