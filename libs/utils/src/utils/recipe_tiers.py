"""The one reading of which steps are the Tier 2 of a collection (RECIPE-DATASET-TIER2-1, issue #77, DEC16).

Every table has T1, T2 and T3, with or without a join; T2 and T3 can be empty (Eve, 2026-11-12). A *collection* is a
join, or a schema that a plot reads directly (`target_dataset`). Its Tier 2 is:
- for a join: `joins.<id>.tier2.steps`;
- for a schema plotted directly: its own `tier2.steps`.
A join reads the Tier 1 of its ingredients. Every table, plotted or not, may have a tier-2 list: a table at the end of a chain that no
plot reads is a result and is viewed at its tier 2 (D-1365; the checks S07 and J14 that refused such a list are removed).
An empty or absent list means T2 equals T1 (ADR-089: nothing is stored).

Pure functions on the resolved recipe (a dictionary); no engine, no disk. The engine (`DataOrchestrator`), the cache
keys, the export, HOME's badge, the checker and the Blueprint lineage all read the tiers through this module, so the
rule exists once.

AUDIT STEPS (D-1280, 2026-12-12: ONE form). An audit step is a PLAIN step in the `steps` list of its tier, marked by its audit id (`id: audit_<8 hex>_<k>`) and carrying
its reason in `comment`; the audit copy HOME runs is this form (the export writes no audit recipe, D-1311). There is no second list and no `audit_comment`. `is_audit_step`
tells an audit step from the recipe's own by the id. `step_list(body, tier)` is the ONE reading that RUNS a tier (every step of `steps`, in the order written); `author_steps` and
`audit_steps_of` give the recipe's own steps and the audit steps apart (the keys of the stored tables, the audit copy, the right panel and the Blueprint writer need them apart;
an audit step stands after every own step, `audit_before_own` finds one that does not (D-1294)). The old two-list keys are refused with a plain line that names the new form (`OLD_AUDIT_LIST`, `OLD_AUDIT_REASON`,
`TWO_LIST_REMOVED`).

# @deps
# provides: constant:AUDIT_ID, constant:OLD_AUDIT_LIST, constant:OLD_AUDIT_REASON, constant:TWO_LIST_REMOVED, function:is_audit_step, function:author_steps, function:audit_steps_of, function:audit_before_own, function:old_form_places, function:tier2_parts, function:tier3_parts, function:without_audit_steps, function:audit_step_places, function:collection_body, function:tier2_steps, function:step_list, function:plot_entries, function:plot_entry, function:tier3_steps, function:plot_targets, function:without_tier2, function:without_data_engines, function:collection_bodies, function:schema_bodies, function:joins_reading, function:tier2_unseen_words, function:tables_hidden_from_joins
# consumed_by: libs/utils/src/utils/table_keys.py, app/modules/engine_record.py (collection_body, step_list), app/modules/orchestrator.py (plot_entry, tier3_steps; collection_body), libs/utils/src/utils/recipe_check.py, libs/blueprint_arch/src/blueprint_arch/data_analysis_recipe_navigator.py, libs/utils/tests/test_recipe_tiers.py, app/tests/test_schema_tier2.py, app/tests/test_tier2_unseen_by_joins.py, app/blueprint/screen_model.py (joins_reading, tier2_unseen_words)
# doc: .claude/design/recipe_format_spec.md (DEC16, D-1365, X4), .claude/knowledge/architecture_decisions.md#adr-089
# @end_deps
"""
import copy
import re
from typing import Any, Dict, List, Set, Tuple

# The sections that hold schemas. They share one id space with the joins (S02, X1).
SCHEMA_SECTIONS = ("data_schemas", "additional_datasets_schemas")
METADATA_SCHEMA = "metadata_schema"
# D-0632 (PROVISIONAL words): one plain line for an audit step written at the metadata table, whatever the way it comes (the dialog, a stored session, a file).
METADATA_NOT_A_PLACE = ("The metadata table is not a place for an audit step: no audit operation is made on it (anonymise the data before it enters the app; "
                        "the recipe maker may tidy the metadata in its own tier 1).")


# The id of an audit step: `audit_<8 hex>_<k>`, `k` counting the order in which the steps were created in that audit (D-0321). It is the mark that tells an audit step from
# the recipe's own step (D-1280): the reason of an audit step is the step's own `comment`.
AUDIT_ID = re.compile(r"^audit_[0-9a-f]{8}_\d+$")
# The two keys of the removed two-list form (D-0329 and D-0332, replaced by D-1280): refused wherever they are written, with `TWO_LIST_REMOVED`.
OLD_AUDIT_LIST = "audit_steps"
OLD_AUDIT_REASON = "audit_comment"
TWO_LIST_REMOVED = (f"{OLD_AUDIT_LIST} and {OLD_AUDIT_REASON} are not used any more (D-1280): an audit step is a plain step in the steps of its tier, with "
                    "id: audit_<8 hex>_<k> and its reason in comment; the app writes it, and the audit steps of a session have this form. "
                    f"To fix a recipe that still has the old keys: move each step of {OLD_AUDIT_LIST} to the end of steps, write its {OLD_AUDIT_REASON} as comment and keep its id.")


def is_audit_step(step: Any) -> bool:
    """True for a step that carries an audit id (`audit_<8 hex>_<k>`): the mark of an audit step (D-1280)."""
    return isinstance(step, dict) and isinstance(step.get("id"), str) and bool(AUDIT_ID.match(step["id"]))


def _list_of(body: Any, tier: str, key: str) -> list:
    held = body.get(tier) if isinstance(body, dict) else None
    steps = held.get(key) if isinstance(held, dict) else None
    return list(steps) if isinstance(steps, list) else []


def author_steps(body: Any, tier: str) -> list:
    """The recipe's own steps of one tier of a schema or a join (`body[tier]["steps"]`, D-0250: the steps with no audit id) as a new list; empty when absent.

    Only the mapping form is read: a tier written as a list is refused by the checker (S06, J07). The audit steps are NOT here: whatever RUNS steps reads `step_list`."""
    return [step for step in _list_of(body, tier, "steps") if not is_audit_step(step)]


def audit_steps_of(body: Any, tier: str) -> list:
    """The audit steps of one tier (the steps of `body[tier]["steps"]` that carry an audit id) as a new list, in list order; empty when none (every recipe the audit has not touched)."""
    return [step for step in _list_of(body, tier, "steps") if is_audit_step(step)]


def audit_before_own(body: Any, tier: str) -> list:
    """The audit steps of one tier that stand before one of the recipe's own steps, in list order (D-1294: the app writes an audit step after every own step, so such a step is a hand-made
    file and is refused by the checker, ST16, and by `audit_copy.integrity_errors`); empty when every audit step is after every own step."""
    found: list = []
    pending: list = []
    for step in _list_of(body, tier, "steps"):
        if is_audit_step(step):
            pending.append(step)
        elif pending:
            found.extend(pending)
            pending = []
    return found


def step_list(body: Any, tier: str) -> list:
    """The steps one tier RUNS: every step of `steps`, the recipe's own and the audit steps, in the order written, as a new list (D-1280). THE one reading of a tier for whatever
    runs, counts or follows steps (the engine, the recipe map, the badge, the export); empty when the tier is absent."""
    return _list_of(body, tier, "steps")


# Every tier name: `audit_step_places` looks in all of them, also where no tier is read (a tier 3 of a table, a tier 1 of a plot): the key is found wherever it is written.
_ALL_TIERS = ("tier1", "tier2", "tier3")


def audit_step_places(raw: Any) -> List[str]:
    """Where a recipe holds an audit step at all (even where no tier reads it), as the path of each tier body, in the order of the recipe: tables, joins, then plots. Empty for a recipe
    the audit has not touched."""
    return _places_where(raw, lambda body, tier: bool(audit_steps_of(body, tier)))


def old_form_places(raw: Any) -> List[str]:
    """Where a recipe holds the key of the removed two-list form (`audit_steps` in a tier body, even empty), as the path of each tier body (D-1280: refused, never read)."""
    return _places_where(raw, lambda body, tier: isinstance(body.get(tier), dict) and OLD_AUDIT_LIST in body[tier])


def _places_where(raw: Any, held) -> List[str]:
    found: List[str] = []
    if not isinstance(raw, dict):
        return found
    owners: List[Tuple[str, Any]] = []
    for section in SCHEMA_SECTIONS:
        for sid, body in (raw.get(section) or {}).items() if isinstance(raw.get(section), dict) else []:
            owners.append((f"{section}.{sid}", body))
    if METADATA_SCHEMA in raw:
        owners.append((METADATA_SCHEMA, raw[METADATA_SCHEMA]))
    for jid, body in (raw.get("joins") or {}).items() if isinstance(raw.get("joins"), dict) else []:
        owners.append((f"joins.{jid}", body))
    for pid, entry in plot_entries(raw).items():
        owners.append((f"plot {pid}", entry))
    for path, body in owners:
        if isinstance(body, dict):
            found.extend(f"{path}.{tier}" for tier in _ALL_TIERS if held(body, tier))
    return found


def without_audit_steps(raw: Any) -> Any:
    """A deep copy of the recipe without any audit step (a step with an audit id): the recipe as the author wrote it (an audit recipe minus its audit steps is its original, D-0040).
    A tier body that holds nothing else is kept (`{steps: [...]}`); the recipe given is not changed."""
    stripped = copy.deepcopy(raw)
    if not isinstance(stripped, dict):
        return stripped
    bodies: List[Any] = list(collection_bodies(stripped).values()) + list(plot_entries(stripped).values())
    for body in bodies:
        if isinstance(body, dict):
            for tier in _ALL_TIERS:
                held = body.get(tier)
                if isinstance(held, dict) and isinstance(held.get("steps"), list):
                    held["steps"] = [step for step in held["steps"] if not is_audit_step(step)]
    return stripped


def schema_bodies(raw: dict) -> Dict[str, Any]:
    """{schema id: schema} of every schema of the recipe: data schemas, additional datasets and the metadata schema."""
    found: Dict[str, Any] = {}
    for section in SCHEMA_SECTIONS:
        if isinstance(raw.get(section), dict):
            found.update(raw[section])
    if METADATA_SCHEMA in raw:
        found[METADATA_SCHEMA] = raw[METADATA_SCHEMA]
    return found


def joins_reading(raw: dict, table_id: str) -> List[str]:
    """The ids of the joins that list the table among their ingredients (a join reads the TIER 1 of each ingredient)."""
    joins = raw.get("joins") if isinstance(raw, dict) else None
    found: List[str] = []
    for join_id, body in (joins.items() if isinstance(joins, dict) else []):
        ingredients = body.get("ingredients") if isinstance(body, dict) else None
        if any(isinstance(item, dict) and item.get("dataset_id") == table_id for item in (ingredients if isinstance(ingredients, list) else [])):
            found.append(join_id)
    return found


def tier2_unseen_words(table_id: str) -> str:
    """The one information line (D-1367, D-1380; words PROVISIONAL) of a table whose own tier 2 a join does not read; BLUEPRINT's form and HOME's check (advice S12) both show it."""
    return f"This step changes table {table_id}'s own result. Joins that use table {table_id} read its T1, so they will not see it."


def tables_hidden_from_joins(raw: dict) -> List[str]:
    """The ids of the tables that have tier-2 steps AND are read by at least one join: those steps change the table's own result only (once per table, however many joins read it)."""
    if not isinstance(raw, dict):
        return []
    return [table_id for table_id, body in schema_bodies(raw).items()
            if isinstance(body, dict) and step_list(body, "tier2") and joins_reading(raw, table_id)]


def collection_body(raw: dict, collection_id: str) -> Any:
    """The join or the schema a collection id names (a join first, the order the engine resolves it in), else None."""
    joins = raw.get("joins") if isinstance(raw, dict) else None
    if isinstance(joins, dict) and collection_id in joins:
        return joins[collection_id]
    return schema_bodies(raw).get(collection_id) if isinstance(raw, dict) else None


def tier2_steps(raw: dict, collection_id: str) -> list:
    """The tier-2 steps of one collection that RUN (the recipe's own and the audit steps, in the order written); an empty list means T2 equals T1.

    A join id is looked up first, then a schema id, the order the engine resolves a collection in
    (`DataOrchestrator.materialize_tier1`); one id naming both is refused by the checker (X1)."""
    joins = raw.get("joins") if isinstance(raw, dict) else None
    if isinstance(joins, dict) and collection_id in joins:
        join = joins[collection_id]
        return step_list(join, "tier2")
    schema = schema_bodies(raw).get(collection_id) if isinstance(raw, dict) else None
    if isinstance(schema, dict):
        return step_list(schema, "tier2")
    return []


def tier2_parts(raw: dict, collection_id: str) -> Tuple[list, list]:
    """(the recipe's own tier-2 steps, the audit tier-2 steps) of one collection, apart (the cache keys hold them in two parts)."""
    body = collection_body(raw, collection_id)
    return author_steps(body, "tier2"), audit_steps_of(body, "tier2")


def plot_entries(raw: dict) -> Dict[str, dict]:
    """{plot id: plot entry} of every plot of the recipe, in the order of the groups and of the plots in each group."""
    found: Dict[str, dict] = {}
    groups = raw.get("analysis_groups") if isinstance(raw, dict) else None
    for group in (groups or {}).values() if isinstance(groups, dict) else []:
        plots = group.get("plots") if isinstance(group, dict) else None
        for plot_id, plot in (plots or {}).items() if isinstance(plots, dict) else []:
            if isinstance(plot, dict):
                found[plot_id] = plot
    return found


def plot_entry(raw: dict, plot_id: str) -> Any:
    """The entry of one plot, or None when the recipe has no such plot."""
    return plot_entries(raw).get(plot_id)


def tier3_steps(raw: dict, plot_id: str) -> list:
    """The tier-3 steps of one plot entry that RUN (`tier3.steps`, DEC17, D-0250, the audit steps among them); an empty list means the plot reads its table as it is.

    The same reading as the other tiers (`step_list`): only the mapping form is read, the checker refuses any other (P04)."""
    return step_list(plot_entry(raw, plot_id), "tier3")


def tier3_parts(raw: dict, plot_id: str) -> Tuple[list, list]:
    """(the recipe's own tier-3 steps, the audit tier-3 steps) of one plot entry, apart."""
    entry = plot_entry(raw, plot_id)
    return author_steps(entry, "tier3"), audit_steps_of(entry, "tier3")


def plot_targets(raw: dict) -> Set[str]:
    """The collections the plots read (`target_dataset` of every plot entry)."""
    targets: Set[str] = set()
    groups = raw.get("analysis_groups") if isinstance(raw, dict) else None
    for group in (groups or {}).values() if isinstance(groups, dict) else []:
        plots = group.get("plots") if isinstance(group, dict) else None
        for plot in (plots or {}).values() if isinstance(plots, dict) else []:
            if isinstance(plot, dict):
                target = plot.get("target_dataset")
                if isinstance(target, str):  # a target that is not text is refused by the checker (PS02)
                    targets.add(target)
    return targets


def without_tier2(raw: dict) -> dict:
    """A shallow copy of the recipe without the tier-2 list of any collection (what Tier 1 depends on, ADR-089 point 3).

    The recipe itself is not changed. Every other part stays, so an unknown part is part of Tier 1 (fail-safe rule)."""
    material = dict(raw)
    joins = material.get("joins")
    if isinstance(joins, dict):
        material["joins"] = {jid: _drop_tier2(join) for jid, join in joins.items()}
    for section in SCHEMA_SECTIONS:
        if isinstance(material.get(section), dict):
            material[section] = {sid: _drop_tier2(schema) for sid, schema in material[section].items()}
    if METADATA_SCHEMA in material:
        material[METADATA_SCHEMA] = _drop_tier2(material[METADATA_SCHEMA])
    return material


def _drop_tier2(body: Any) -> Any:
    if not (isinstance(body, dict) and "tier2" in body):
        return body
    return {k: v for k, v in body.items() if k != "tier2"}


def collection_bodies(raw: dict) -> Dict[str, Any]:
    """{id: body} of every join and every schema of the recipe: the blocks that have a tier 1 (and may have a tier 2)."""
    found: Dict[str, Any] = dict(schema_bodies(raw)) if isinstance(raw, dict) else {}
    joins = raw.get("joins") if isinstance(raw, dict) else None
    if isinstance(joins, dict):
        found.update(joins)   # a join first, the order `collection_body` resolves an id in
    return found


def without_data_engines(raw: dict) -> dict:
    """A shallow copy of the recipe without the written data engines of Tier 1: the recipe's `data_engine` and the
    `data_engine` of the tier 1 of every table and join.

    The cache key holds the EFFECTIVE tier-1 engine of each table as its own argument (`table_keys.tier1_engines`, D-0240), so the
    text is left out of the material: a table whose tier 1 writes the engine it would inherit anyway has the same key as one
    that writes nothing. The `data_engine` of a tier 2 leaves with the tier-2 list (`without_tier2`). The recipe itself is not changed."""
    material = {k: v for k, v in raw.items() if k != "data_engine"}
    joins = material.get("joins")
    if isinstance(joins, dict):
        material["joins"] = {jid: _drop_tier1_engine(join) for jid, join in joins.items()}
    for section in SCHEMA_SECTIONS:
        if isinstance(material.get(section), dict):
            material[section] = {sid: _drop_tier1_engine(schema) for sid, schema in material[section].items()}
    if METADATA_SCHEMA in material:
        material[METADATA_SCHEMA] = _drop_tier1_engine(material[METADATA_SCHEMA])
    return material


def _drop_tier1_engine(body: Any) -> Any:
    tier1 = body.get("tier1") if isinstance(body, dict) else None
    if not (isinstance(tier1, dict) and "data_engine" in tier1):
        return body
    return {**body, "tier1": {k: v for k, v in tier1.items() if k != "data_engine"}}
