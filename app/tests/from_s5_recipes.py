"""Small recipes in the `from:` form for the HOME slice S5 (FROM-KEYWORD-FORMAT): no data file, only the structure the readers of HOME read.

`raw()` has two source tables (T, U), a join J of both, on T two named T2 (t2a, t2b) and two named T3 (t3a from t2a, t3b from t2b), and plots on every kind of place:
p_t reads the table T, p_a the named T2 t2a, p_3 and p_3b BOTH read the named T3 t3a (a shared place, D-1466), p_b reads t3b alone, p_j reads the join J.
"""
from __future__ import annotations

import copy

STEP_A = {"action": "modif_filter", "column": "group", "op": "eq", "value": "A", "na": "remove"}
STEP_B = {"action": "polars_sort", "by": ["group"], "descending": [False], "maintain_order": True}
STEP_C = {"action": "polars_head", "n": 3}


def table(**extra) -> dict:
    return {"ui_label": "x", "source": {"type": "local_tsv"}, "input_fields": {"sample_id": {"type": "Categorical", "is_entity_id": True}, "group": {"type": "Categorical"}},
            "tier1": {"steps": []}, **extra}


def raw() -> dict:
    return {
        "id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine",
        "data_schemas": {
            "T": table(ui_label="Table T",
                       tier2={"t2a": {"ui_label": "Group A only", "from": "T", "steps": [copy.deepcopy(STEP_A)]},
                              "t2b": {"ui_label": "Sorted", "from": "T", "steps": [copy.deepcopy(STEP_B)]}},
                       tier3={"t3a": {"ui_label": "First three of A", "from": "t2a", "steps": [copy.deepcopy(STEP_C)]},
                              "t3b": {"ui_label": "First three sorted", "from": "t2b", "steps": [copy.deepcopy(STEP_C)]}}),
            "U": table(ui_label="Table U"),
        },
        "joins": {"J": {"ui_label": "Join J", "from": ["T", "U"], "tier1": {"steps": []}}},
        "analysis_groups": {"g": {"ui_label": "G", "plots": {
            "p_t": {"ui_label": "Plot on T", "from": "T"},
            "p_a": {"ui_label": "Plot on A", "from": "t2a"},
            "p_3": {"ui_label": "Plot three", "from": "t3a"},
            "p_3b": {"ui_label": "Plot three, second", "from": "t3a"},
            "p_b": {"ui_label": "Plot on B", "from": "t3b"},
            "p_j": {"ui_label": "Plot on J", "from": "J"},
        }}},
    }
