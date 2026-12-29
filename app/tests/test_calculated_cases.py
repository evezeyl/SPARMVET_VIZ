"""Calculated values after a removal, case by case (`calculated_run`, the engine on a written recipe): recipe, step, the true answer counted by hand, the line expected.

The order of what is worst: a false "did not follow", a stale value with no line, false words. When the app is not sure it says that it cannot tell.
The names are invented. Metadata, unless a case says otherwise: NO: Ola, Kari, Per; SE: Jane.

# @deps
# consumes: app/modules/calculated_run.py, app/modules/calculated_values.py
# @end_deps
"""
import contextlib
import datetime
import io

import pytest
import yaml

from app.modules import calculated_run as CR, calculated_values as CV
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import make_audit_step
from app.shared.build import tier1_path_for
from utils.table_keys import clear_data_analysis_recipe_cache

OLA, KARI, PER, JANE = "Ola", "Kari", "Per", "Jane"
META = (["sample_id", "country"], [(OLA, "NO"), (KARI, "NO"), (PER, "NO"), (JANE, "SE")])
HITS = (["sample_id", "gene", "x"], [(OLA, "g1", 10), (KARI, "g1", 2), (KARI, "g2", 4), (PER, "g2", 6), (JANE, "g1", 8)])
PAIRS = (["sample_id", "other_id", "x"], [(OLA, KARI, 1), (KARI, OLA, 2), (PER, OLA, 3), (JANE, PER, 4)])
INT = {"x": "Int64"}


def W(**exprs):
    return {"action": "polars_with_columns", "named_exprs": exprs}


def GB(by, **aggs):
    return {"action": "polars_group_by", "by": by, "maintain_order": True, "named_aggs": aggs}


COUNT_BY_COUNTRY = {"c": [GB(["country"], n="pl.len()")]}
OVER_COUNTRY = W(n="pl.len().over('country')")


def not_followed(columns):
    return f"Calculated values in this figure did not follow your audit steps ({columns}): they still count what was removed."


def cannot(why):
    return f"The app cannot tell whether calculated values in this figure followed your audit steps: {why}."


def still_counted(who, their, columns):
    return f"Calculated values in this figure still count {who} you removed at one table ({columns}). If you removed only {their} lines of that table, this can be right."


def still_one_of(columns):
    return (f"Calculated values in this figure still count at least one of the entities you removed at one table ({columns}). "
            "If you removed only their lines of that table, this can be right.")


AFTER = "The values the recipe works out after your audit steps are worked out from what is left."


def case(steps, figures, *, hits=HITS, meta=META, join_steps=(), places=None, hits_steps=(), meta_steps=(), types=INT, ids=("sample_id",), other=None):
    return dict(steps=steps, figures=figures, hits=hits, meta=meta, join_steps=join_steps, places=places, hits_steps=hits_steps, meta_steps=meta_steps, types=types, ids=ids, other=other)


def J(column, op, value):
    return ("T1:J", column, op, value)


# Jane alone has the gene g3, so a condition on the gene takes all her lines
G3 = (["sample_id", "gene"], [(OLA, "g1"), (KARI, "g1"), (KARI, "g2"), (PER, "g2"), (JANE, "g3")])


def H(column, op, value):
    return ("T1:hits", column, op, value)


def counted_by_the_metadata(steps, line, **kwargs):
    """The count of each country is made in the metadata, before any step; the figure draws it beside the lines of the data table."""
    kwargs = {"hits": G3, "types": {}, **kwargs}
    return case(steps, {"p": ("J", {"x": "gene", "y": "n"}, line)}, meta_steps=[OVER_COUNTRY], **kwargs)


HX = (["sample_id", "gene"], [(OLA, "g1_a"), (KARI, "g1"), (KARI, "g2"), (PER, "g2_b"), (JANE, "g1")])

CASES = {
    # a value worked out BEFORE the place is stale: by hand, the value at the start differs
    "mean before": case([J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "m"}, not_followed("m"))}, join_steps=[W(m="pl.col('x').mean().over('country')")]),
    "mean after": case([J("sample_id", "ne", OLA)], {"p": ("c", {"x": "country", "y": "m"}, AFTER)}, places={"c": [GB(["country"], m="pl.col('x').mean()")]}),
    "share before": case([J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "share"}, not_followed("share"))}, join_steps=[W(share="pl.col('x') / pl.col('x').sum()")]),
    "z-score before": case([J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "z"}, not_followed("z"))},
                           join_steps=[W(z="(pl.col('x') - pl.col('x').mean()) / pl.col('x').std()")]),
    "rank before": case([J("gene", "ne", "g2")], {"p": ("J", {"x": "gene", "y": "rk"}, not_followed("rk"))}, join_steps=[W(rk="pl.col('x').rank()")]),
    "count in a tier 1 before the join": case([J("gene", "ne", "g2")], {"p": ("J", {"x": "gene", "y": "nh"}, not_followed("nh"))}, hits_steps=[W(nh="pl.len().over('sample_id')")]),
    "pivot after the place": case([J("sample_id", "ne", OLA)], {"p": ("c", {"x": "country", "y": "g1", "color": "g2"}, None)},
                                  places={"c": [{"action": "polars_pivot", "on": ["gene"], "on_columns": ["g1", "g2"], "index": ["country"], "values": ["x"],
                                                 "aggregate_function": "sum", "maintain_order": True}]}),
    # Kari's empty x is filled with the mean 7 of all; without Ola the mean is 6
    "fill by the mean": case([J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "x"}, not_followed("x"))},
                             hits=(["sample_id", "gene", "x"], [(OLA, "g1", 10), (KARI, "g1", ""), (KARI, "g2", 4), (PER, "g2", 6), (JANE, "g1", 8)]),
                             join_steps=[{"action": "polars_fill_null", "columns": ["x"], "strategy": "mean"}], types={"x": "Float64"}),
    "two steps in two places": case([J("sample_id", "ne", OLA), ("T2:c", "country", "ne", "SE")],
                                    {"p": ("c", {"x": "country", "y": "m"}, None), "q": ("J", {"x": "gene", "y": "m0"}, not_followed("m0"))},
                                    join_steps=[W(m0="pl.col('x').mean()")], places={"c": [GB(["country"], m="pl.col('x').mean()")]}),
    "a whole entity": case([J("sample_id", "ne", KARI)], {"p": ("J", {"x": "gene", "y": "n"}, not_followed("n"))}, join_steps=[OVER_COUNTRY]),
    "one line of an entity": case([J("gene", "ne", "g2")], {"p": ("J", {"x": "gene", "y": "n"}, not_followed("n"))}, join_steps=[OVER_COUNTRY]),
    "count after a line removal": case([J("gene", "ne", "g2")], {"p": ("c", {"x": "country", "y": "n"}, AFTER)}, places=COUNT_BY_COUNTRY),
    # F1: the removal at the start would take other lines than the audit step
    "an empty id removed by a computed column": case(
        [J("up", "ne", "ZZ")], {"p": ("c", {"x": "country", "y": "n"}, cannot(CV.NO_ORIGIN))},
        hits=(["sample_id", "gene"], [(OLA, "g1"), (KARI, "g1"), ("", "zz"), (PER, "g2"), (JANE, "g1")]), join_steps=[W(up="pl.col('gene').str.to_uppercase()")],
        places=COUNT_BY_COUNTRY),
    "an empty id in a group with real ids": case(
        [J("big", "ne", "yes")], {"p": ("c", {"x": "gene", "y": "n"}, cannot(CV.NO_ORIGIN))},
        hits=(["sample_id", "gene", "x"], [(OLA, "g1", 1), (KARI, "g1", 2), ("", "g1", 99), (JANE, "g1", 4)]),
        join_steps=[W(big="pl.when(pl.col('x') > 50).then(pl.lit('yes')).otherwise(pl.lit('no'))")], places={"c": [GB(["gene"], n="pl.len()")]}),
    "str_extract rewrites the column": case([J("gene", "ne", "g1")], {"p": ("c", {"x": "country", "y": "n"}, cannot(CV.NO_ORIGIN))}, hits=HX, types={},
                                            hits_steps=[{"action": "polars_str_extract", "columns": ["gene"], "pattern": "^([a-z0-9]+)", "group_index": 1}],
                                            places=COUNT_BY_COUNTRY),
    "rank rewrites the column": case([J("x", "ne", 1)], {"p": ("c", {"x": "country", "y": "n"}, cannot(CV.NO_ORIGIN))},
                                     hits_steps=[{"action": "polars_rank", "columns": ["x"], "method": "dense"}], places=COUNT_BY_COUNTRY),
    # the running sum of Kari's first line is 12: she loses one of her two lines
    "cum_sum rewrites the column": case([J("x", "ne", 12)], {"p": ("c", {"x": "country", "y": "n"}, cannot(CV.NO_ORIGIN))},
                                        hits_steps=[{"action": "polars_cum_sum", "columns": ["x"], "reverse": False}], places=COUNT_BY_COUNTRY),
    # the month is what the step sees; taking "2020-01-01" out of the file would leave the line of the 15th, and a count made after would look stale
    "a date cut to its month": case(
        [J("d", "ne", datetime.date(2020, 1, 1))], {"p": ("c", {"x": "country", "y": "n"}, cannot(CV.NOT_SAME_ROWS))}, types={"d": "Date"}, places=COUNT_BY_COUNTRY,
        hits=(["sample_id", "d"], [(OLA, "2020-01-01"), (KARI, "2020-01-15"), (KARI, "2021-03-01"), (PER, "2021-03-01"), (JANE, "2022-05-01")]),
        hits_steps=[{"action": "polars_dt_truncate", "columns": ["d"], "every": "1mo"}]),
    "unique, an entity step and a line step": case(
        [J("sample_id", "ne", JANE), J("gene", "ne", "g1")], {"p": ("c", {"x": "country", "y": "n"}, cannot(CV.KEEPS_SOME))},
        hits_steps=[{"action": "polars_unique", "subset": ["sample_id"], "keep": "first", "maintain_order": True}], places=COUNT_BY_COUNTRY),
    "a row number": case([J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "i"}, cannot(CV.NOT_SAME_ROWS))},
                         join_steps=[{"action": "polars_with_row_index", "name": "i"}]),
    "missing combinations added before": case(
        [J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "sample_id"}, cannot(CV.NOT_SAME_ROWS))},
        hits=(["sample_id", "gene"], [(OLA, "g3"), (KARI, "g1"), (PER, "g2")]), join_steps=[{"action": "step_complete", "columns": ["sample_id", "gene"]}], types={}),
    # F2: a stale value must have its line
    "a column named inside a formula of the figure": case(
        [J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "x/m"}, not_followed("m"))}, join_steps=[W(m="pl.col('x').mean().over('country')")]),
    "large decimals that differ by 3": case(
        [J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "mx"}, not_followed("mx"))}, types={"x": "Float64"}, join_steps=[W(mx="pl.col('x').max()")],
        hits=(["sample_id", "gene", "x"], [(OLA, "g1", 1000000003.0), (KARI, "g1", 1000000000.0), (PER, "g2", 1000000000.0), (JANE, "g1", 1000000000.0)])),
    "large whole numbers that differ by 1": case(
        [J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "mx"}, not_followed("mx"))}, join_steps=[W(mx="pl.col('x').max()")],
        hits=(["sample_id", "gene", "x"], [(OLA, "g1", 10**17 + 1), (KARI, "g1", 10**17), (PER, "g2", 10**17), (JANE, "g1", 10**17)])),
    "an order and a date worked out over rows": case(
        [J("sample_id", "ne", OLA)], {"p": ("J", {"x": "lvl", "y": "first_d", "color": "top"}, not_followed("first_d, top"))},
        hits=(["sample_id", "lvl", "d"], [(OLA, "high", "2020-01-01"), (KARI, "low", "2021-01-01"), (PER, "mid", "2022-01-01")]),
        join_steps=[W(first_d="pl.col('d').min()", top="pl.col('lvl').max()")], types={"lvl": "Enum", "d": "Date"}),
    "a flag made from a stale mean": case([J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "flag"}, not_followed("flag"))},
                                          join_steps=[W(m="pl.col('x').mean()"), W(flag="pl.col('x') > pl.col('m')")]),
    # a removal at the table of another figure is no part of this one: taking it out here too would tell a count as stale that is right
    "a step at another figure's table": case(
        [J("sample_id", "ne", OLA), ("T2:c", "country", "ne", "SE")],
        {"p": ("J", {"x": "gene", "y": "n"}, not_followed("n")), "q": ("c", {"x": "country", "y": "m"}, None),
         "r": ("d", {"x": "gene", "y": "k"}, AFTER)},
        join_steps=[W(n="pl.len().over('gene')")], places={"c": [GB(["country"], m="pl.len()")], "d": [GB(["gene"], k="pl.len()")]}),
    # Ola is removed at the hits table alone; the metadata counted her before the join: NO says 3, two people are left in the figure
    "an entity removed at one table, counted in another": case(
        [("T1:hits", "sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "n"}, still_counted("an entity", "its", "n"))}, meta_steps=[OVER_COUNTRY]),
    "two entities removed at one table, counted in another": case(
        [("T1:hits", "sample_id", "ne", OLA), ("T1:hits", "sample_id", "ne", KARI)], {"p": ("J", {"x": "gene", "y": "n"}, still_one_of("n"))},
        meta_steps=[OVER_COUNTRY]),
    # the number is that of the entities the steps on the id column removed, never of those another step took out
    "an id step, and a gene step at the same place that takes all lines of Jane": counted_by_the_metadata(
        [H("sample_id", "ne", OLA), H("gene", "ne", "g3")], still_counted("an entity", "its", "n")),
    "the gene step written before the id step": counted_by_the_metadata(
        [H("gene", "ne", "g3"), H("sample_id", "ne", OLA)], still_counted("an entity", "its", "n")),
    "the gene step at a later place than the id step": counted_by_the_metadata(
        [H("sample_id", "ne", OLA), J("gene", "ne", "g3")], still_counted("an entity", "its", "n")),
    "the gene step at an earlier place than the id step": counted_by_the_metadata(
        [H("gene", "ne", "g3"), J("sample_id", "ne", OLA)], not_followed("n")),     # the id step is at a place built from the metadata: its count is stale there
    "an entity removed by the id step and by the gene step": counted_by_the_metadata(
        [H("sample_id", "ne", JANE), H("gene", "ne", "g3")], None),
    "one entity removed by both, counted": counted_by_the_metadata(
        [H("sample_id", "ne", OLA), H("gene", "ne", "g1")], still_counted("an entity", "its", "n"),
        hits=(G3[0], [(OLA, "g1"), (KARI, "g2"), (PER, "g2"), (JANE, "g3")])),
    "the same entity removed by two id steps at one place": counted_by_the_metadata(
        [H("sample_id", "ne", OLA), H("sample_id", "not_in", [OLA])], still_counted("an entity", "its", "n")),
    "the same entity removed by id steps at two places": counted_by_the_metadata(
        [H("sample_id", "ne", OLA), J("sample_id", "ne", OLA)], not_followed("n")),
    "a step that keeps (is one of)": counted_by_the_metadata(
        [H("sample_id", "in", [OLA, KARI, JANE])], still_counted("an entity", "its", "n")),
    # Jane is alone in SE and the figure shows no line of SE any more: only Ola changes what it shows, and the app does not measure which of the two it is
    "two entities removed, one of them in no count that is shown": counted_by_the_metadata(
        [H("sample_id", "ne", OLA), H("sample_id", "ne", JANE)], still_one_of("n")),
    # the metadata has a line with no id: it is no entity, and the steps did not remove it from the metadata
    "a metadata line with no id is no removed entity": counted_by_the_metadata(
        [H("sample_id", "ne", JANE)], None, meta=(META[0], META[1] + [("", "NO")])),
    # removal in the metadata (no audit step is written at the metadata table, D-0632): a condition on its column takes the entities out of every table
    "a column of the metadata": counted_by_the_metadata([J("country", "ne", "SE")], None),
    # the second table of data keeps Ola; grouping leaves no row of hers to be seen
    "an entity removed at one table, counted over another table": case(
        [("T1:hits", "sample_id", "ne", OLA)], {"p": ("c", {"x": "country", "y": "n"}, still_counted("an entity", "its", "n"))}, places=COUNT_BY_COUNTRY,
        other=(["sample_id", "seen"], [(OLA, "yes"), (KARI, "yes"), (PER, "yes"), (JANE, "yes")])),
    "an entity removed at one table, nothing counted in another": case(
        [("T1:hits", "sample_id", "ne", OLA)], {"p": ("c", {"x": "country", "y": "n"}, AFTER)}, places=COUNT_BY_COUNTRY),
    # the figure starts from another table of data that still holds Ola: she is still in it, so nothing can be said about the count that holds her
    "an entity removed at one table, still shown from another": case(
        [("T1:hits", "sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "n"}, cannot(CV.STILL_ELSEWHERE))}, meta_steps=[OVER_COUNTRY],
        other=(["sample_id", "seen"], [(OLA, "yes"), (KARI, "yes"), (PER, "yes"), (JANE, "yes")])),
    # a word of the plot is no column: after_stat(count) is plotnine's own count and stat: count names a statistic, while the recipe's `count` stays stale and is not drawn
    "a count of the figure's own, a stale column of that name": case(
        [J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "after_stat(count)"}, None)}, join_steps=[W(count="pl.len().over('gene')")]),
    "a statistic named like a stale column": case(
        [J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene"}, None, {"name": "plotnine_geom_bar", "params": {"stat": "count", "position": "count"}})},
        join_steps=[W(count="pl.len().over('gene')")]),
    "an axis title that is a column name": case(
        [J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene"}, None, {"name": "plotnine_labs", "params": {"x": "count", "y": "count"}})},
        join_steps=[W(count="pl.len().over('gene')")]),
    # a setting the app does not know may name a column or not
    "a setting that may name a stale column": case(
        [J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene"}, cannot(CV.NOT_SURE_READ), {"name": "plotnine_geom_point", "params": {"color": "count"}})},
        join_steps=[W(count="pl.len().over('gene')")]),
    # nothing to say, or a value that is right for what is left
    "equal by chance": case([J("sample_id", "ne", OLA)], {"p": ("J", {"x": "gene", "y": "m"}, None)}, join_steps=[W(m="pl.col('x').mean()")],
                            hits=(["sample_id", "gene", "x"], [(OLA, "g1", 5), (KARI, "g1", 5), (PER, "g2", 5), (JANE, "g1", 5)])),
    "a stale count that only orders the figure": case([J("sample_id", "ne", KARI)], {"p": ("J", {"x": "gene"}, None)},
                                                      join_steps=[W(n="pl.len().over('gene')"), {"action": "polars_sort", "by": ["n"], "maintain_order": True}]),
    "a largest value after": case([J("sample_id", "ne", OLA)], {"p": ("c", {"x": "country", "y": "m"}, AFTER)}, places={"c": [GB(["country"], m="pl.col('x').max()")]}),
    "a completed line, count after": case([J("gene", "ne", "g1")], {"p": ("c", {"x": "country", "y": "n"}, AFTER)}, places=COUNT_BY_COUNTRY,
                                          hits=(HITS[0], [HITS[1][0], HITS[1][1], HITS[1][2], HITS[1][4]])),
    "a completed line, count before": case([J("sample_id", "ne", PER)], {"p": ("J", {"x": "gene", "y": "n"}, not_followed("n"))}, join_steps=[OVER_COUNTRY],
                                           hits=(HITS[0], [HITS[1][0], HITS[1][1], HITS[1][2], HITS[1][4]])),
    "a repeated line": case([J("gene", "ne", "g2")], {"p": ("c", {"x": "country", "y": "n"}, AFTER)}, places=COUNT_BY_COUNTRY,
                            hits=(HITS[0], HITS[1] + [(KARI, "g1", 2), (KARI, "g1", 2)])),
    "pairs, a country removed, count after": case([J("country", "ne", "SE")], {"p": ("c", {"x": "other_id", "y": "n"}, AFTER)},
                                                  hits=PAIRS, ids=("sample_id", "other_id"), places={"c": [GB(["other_id"], n="pl.len()")]}),
    # Ola's one line as first id goes; her two lines as the other id stay, so the counts that are left are right
    "pairs, a first id removed, count before": case([J("sample_id", "ne", OLA)], {"p": ("J", {"x": "other_id", "y": "n"}, None)},
                                                    hits=PAIRS, ids=("sample_id", "other_id"), join_steps=[W(n="pl.len().over('other_id')")]),
}


def _schema(label, columns, steps, ids, types):
    fields = {}
    for name in columns:
        fields[name] = {"original_name": name, "type": types.get(name, "String"), **({"is_entity_id": True} if name in ids else {})}
        if types.get(name) == "Date":
            fields[name]["format"] = "%Y-%m-%d"
        if types.get(name) == "Enum":
            fields[name]["categories"] = ["low", "mid", "high"]
    return {"ui_label": label, "source": {"type": "local_tsv"}, "null_values": [""], "strip": True, "completion": {"marker": f"{label}_not_in_original_data", "meaning": "an added line"},
            "input_fields": fields, "tier1": {"steps": list(steps)}}


def write_case(root, spec):
    """The recipe `r` of a case and its two data files in `root`."""
    def joined_to(table):
        return {"action": "polars_join", "right_ingredient": table, "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}

    # the data table comes first and the metadata is joined onto it; with `other`, a second table of data is the base
    tables = ["hits", "metadata_schema"] if spec["other"] is None else ["other", "metadata_schema", "hits"]
    joined = {"ui_label": "J", "from": tables, "tier1": {"steps": [*(joined_to(t) for t in tables[1:]), *spec["join_steps"]]}}
    if spec["places"]:
        joined["tier2"] = {k: {"ui_label": k, "from": "J", "steps": v} for k, v in spec["places"].items()}
    plots = {k: {"ui_label": k, "from": t, "mapping": m, "layers": [{"name": "plotnine_geom_point", "params": {}}]} for k, (t, m, _, *extra) in spec["figures"].items()}
    for k, (_, _, _, *extra) in spec["figures"].items():
        plots[k]["layers"] += extra
    recipe = {"id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine", "info": {"ui_label": "r", "contact": "x", "version": "1.0"},
              "data_schemas": {"hits": _schema("hits", spec["hits"][0], spec["hits_steps"], spec["ids"], spec["types"])},
              "metadata_schema": _schema("meta", spec["meta"][0], spec["meta_steps"], ("sample_id",), {}),
              "joins": {"J": joined}, "analysis_groups": {"g": {"ui_label": "g", "plots": plots}}}
    files = {"hits": ("hits", spec["hits"]), "metadata_schema": ("meta", spec["meta"])}
    if spec["other"] is not None:
        recipe["data_schemas"]["other"] = _schema("other", spec["other"][0], (), spec["ids"], {})
        files["other"] = ("other", spec["other"])
    for name, (header, rows) in files.values():
        (root / f"{name}.tsv").write_text("\t".join(header) + "\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows))
    (root / "r.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False))
    (root / "r.data.yaml").write_text(yaml.safe_dump({"recipe_id": "r", "tables": {t: {"path": f"{name}.tsv"} for t, (name, _) in files.items()}}))
    clear_data_analysis_recipe_cache()


def run_case(root, spec):
    write_case(root, spec)
    orch = DataOrchestrator(root)
    with contextlib.redirect_stdout(io.StringIO()):
        orch.materialize_tier1("r", "J", tier1_path_for(root / "a", "r", "J")).collect()
    nodes = [make_audit_step("filter_row", {"column": c, "op": o, "value": v, "na": "remove"}, reason="r", place=p, started_from="x") for p, c, o, v in spec["steps"]]
    return CR.measure(orch, root / "a", root / "audit_trial", "r", nodes)


@pytest.mark.parametrize("name", list(CASES))
def test_case(name, tmp_path):
    spec = CASES[name]
    found = run_case(tmp_path, spec)
    said = {plot: (CV.sentence(found[plot]) if plot in found else None) for plot in spec["figures"]}
    assert said == {plot: line for plot, (_, _, line, *_layers) in spec["figures"].items()}
    clear_data_analysis_recipe_cache()
