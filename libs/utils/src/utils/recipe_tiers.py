"""The one reading of the tiers and the places of a recipe (RECIPE-DATASET-TIER2-1, issue #77, DEC16; the `from:` form, D-1424 to D-1426, D-1452 to D-1455).

THE PLACES (the `from:` form, study `.claude/design/studies/from_keyword_2026-12/DESIGN.md` sections 2 and 3). A table (an entry of `data_schemas`,
`additional_datasets_schemas`, `metadata_schema`) or a joined table (an entry of `joins`) writes its tier 1 as `tier1: {data_engine?, steps}`. Its
`tier2` and `tier3` hold NAMED places, written inside the table (D-1452): `tier2: {<id>: {ui_label, why?, description?, data_engine?, steps}}` (a named T2
reads the tier 1 of its table and writes `from: <its table>`, D-1515) and `tier3: {<id>: {ui_label, from: <named T2 of the same table>, ...}}` (D-1470). A joined
table reads the tier 1 of the tables of its `from: [A, B]`, the first is the base (D-1454). A plot reads the place its `from:` names (a table, a named T2 or a
named T3, D-1425) and holds no steps (D-1426). Tables, joined tables, named T2s and named T3s share ONE name space (D-1463). `named_places`, `join_from`,
`plot_from`, `named_place_index`, `place_steps` and `place_parts` read this form.

THE NODE "steps for this plot" (D-1514, D-1612; only the audit writes it). One more kind of named place, written under `tier3` beside the named T3 it reads: its id is that of an audit place
(`utils.audit_place_id`), its `from:` names a named T3 of the same table, and one plot reads it. `plot_steps_places` is the ONE reading that tells it from a named T3 and `place_kind` gives the
kind of any named place (`T2`, `T3`, `PS`). Whether a recipe may hold one is the checker's (F12, AU05).

DEPRECATED (FROM-KEYWORD-FORMAT, 2026-12-18): `tier2_steps`, `tier2_parts`, `tier3_steps`, `tier3_parts` and `plot_targets` read the form
before `from:` (a single `tier2.steps` per table, a plot's own `tier3`, `target_dataset`), which the checker refuses (F02, F06). They stay only until their
callers in `app/` move to the readers of the places (the keys of `table_keys` and the build of `app/shared/build.py` already read the places, S2). Removal task: FROM-KEYWORD-FORMAT slices S5, S6 (HOME, export).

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
# provides: constant:NAMED_TIERS, constant:RESERVED_PLACE_NAMES, constant:RESERVED_PLACE_ENDINGS, function:is_old_tier_form, function:named_places, function:join_from, function:plot_from, function:named_place_index, function:collection_bodies_in_order, constant:PLOT_STEPS, constant:NAMED_KINDS, constant:PLACE_KINDS, constant:TIER_OF_KIND, constant:TIER_OF_HOLDER, function:plot_steps_places, function:place_kind, function:place_node, function:tier_number, function:place_steps, function:place_parts, constant:AUDIT_ID, constant:OLD_AUDIT_LIST, constant:OLD_AUDIT_REASON, constant:TWO_LIST_REMOVED, function:is_audit_step, function:author_steps, function:audit_steps_of, function:audit_before_own, function:old_form_places, function:tier2_parts, function:tier3_parts, function:without_audit_steps, function:audit_step_places, function:collection_body, function:tier2_steps, function:step_list, function:plot_entries, function:plot_entry, function:tier3_steps, function:plot_targets, function:without_named_places, function:without_data_engines, function:collection_bodies, function:schema_bodies, function:joins_reading, function:tier2_unseen_words, function:tables_hidden_from_joins
# consumed_by: libs/utils/src/utils/table_keys.py, app/modules/engine_record.py (collection_body, step_list), app/modules/orchestrator.py (plot_entry, tier3_steps; collection_body), libs/utils/src/utils/recipe_check.py, libs/utils/tests/test_recipe_tiers.py, app/tests/test_schema_tier2.py, app/tests/test_tier2_unseen_by_joins.py, app/blueprint/screen_model.py (joins_reading, tier2_unseen_words)
# doc: .claude/design/recipe_format_spec.md (DEC16, D-1365, X4), .claude/design/studies/from_keyword_2026-12/DESIGN.md (sections 2, 3), .claude/knowledge/architecture_decisions.md#adr-089
# @end_deps
"""
import copy
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from utils.audit_place_id import is_audit_place_id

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


def audit_step_places(raw: Any) -> List[str]:
    """Where a recipe holds an audit step, as the path of each tier 1 body and of each named place (`data_schemas.A.tier1`, `joins.J.tier2.<id>`), in the order of the recipe:
    tables, the metadata, then joined tables. Empty for a recipe the audit has not touched. It is a guard, so it also finds an audit step written where nothing reads it any
    more: a tier in the form before named places (`joins.J.tier2`, refused by the check, F02) and any tier of a plot entry (`plot p.tier3`; a plot holds no steps, D-1426, F06)."""
    return _places_where(raw, lambda body, tier: bool(audit_steps_of(body, tier)))


def old_form_places(raw: Any) -> List[str]:
    """Where a recipe holds the key of the removed two-list form (`audit_steps` in a tier 1 body, a named place, an old-form tier or a tier of a plot entry, even empty), as the path
    of each body (D-1280: refused, never read)."""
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
    for path, body in owners:
        if isinstance(body, dict):
            if held(body, "tier1"):
                found.append(f"{path}.tier1")
            for tier in NAMED_TIERS:
                if is_old_tier_form(body.get(tier)):   # found, never read: the check refuses the form (F02)
                    if held(body, tier):
                        found.append(f"{path}.{tier}")
                    continue
                found.extend(f"{path}.{tier}.{name}" for name, place in named_places(body, tier).items() if held({"place": place}, "place"))
    for pid, entry in plot_entries(raw).items():   # found, never read: a plot holds no steps (D-1426, F06)
        found.extend(f"plot {pid}.{tier}" for tier in ("tier1", "tier2", "tier3") if held(entry, tier))
    return found


def without_audit_steps(raw: Any) -> Any:
    """A deep copy of the recipe without any audit step (a step with an audit id): the recipe as the author wrote it (an audit recipe minus its audit steps is its original, D-0040).
    A tier body that holds nothing else is kept (`{steps: [...]}`); the recipe given is not changed."""
    stripped = copy.deepcopy(raw)
    if not isinstance(stripped, dict):
        return stripped
    for body in collection_bodies(stripped).values():
        if not isinstance(body, dict):
            continue
        held_bodies = [body.get("tier1")] + [place for tier in NAMED_TIERS for place in named_places(body, tier).values()]
        for held in held_bodies:
            if isinstance(held, dict) and isinstance(held.get("steps"), list):
                held["steps"] = [step for step in held["steps"] if not is_audit_step(step)]
    return stripped


# The tiers of a table that hold named places, with the kind of place each holds (D-1452); `steps` and `data_engine` are not names of places (F09).
NAMED_TIERS = ("tier2", "tier3")
RESERVED_PLACE_NAMES = ("steps", "data_engine")
# The export writes the audited file of a place as `<file of the place>_audited.tsv` and its error file as `..._audited_ERROR.txt`: a place whose id ends so would get the same file as the audited
# file of another place (`c_t2` and `c_t2_audited`). Compared in small letters (a Windows file system does not tell capitals apart). PROVISIONAL (the one small choice of S6; `_ERROR` needs no reserving:
# its extension differs from the original file's).
RESERVED_PLACE_ENDINGS = ("_audited",)


def is_old_tier_form(held: Any) -> bool:
    """True for a `tier2` or `tier3` written in the form before named places: a mapping that holds `steps` as a list or `data_engine` as a value that is
    not a mapping (`tier2: {steps: [...]}`), or a list (F02). A mapping whose key `steps` holds a mapping is a place named `steps` (F09)."""
    if isinstance(held, list):
        return True
    if not isinstance(held, dict):
        return False
    return ("steps" in held and not isinstance(held["steps"], dict)) or ("data_engine" in held and not isinstance(held["data_engine"], dict))


def named_places(body: Any, tier: str) -> Dict[str, dict]:
    """{place id: place} of the named places of one tier (`tier2` or `tier3`) of a table or a joined table, in the order written. Only the form of named
    places is read: a tier in the old form, a reserved name and a place that is not a mapping give nothing (the checker refuses them: F02, F09)."""
    held = body.get(tier) if isinstance(body, dict) else None
    if not isinstance(held, dict) or is_old_tier_form(held):
        return {}
    return {name: place for name, place in held.items() if isinstance(name, str) and name not in RESERVED_PLACE_NAMES and isinstance(place, dict)}


def join_from(body: Any) -> List[str]:
    """The table ids of a joined table's `from:` that are text, in the order written (the first is the base, D-1454); empty when `from:` is not a list."""
    listed = body.get("from") if isinstance(body, dict) else None
    return [name for name in listed if isinstance(name, str)] if isinstance(listed, list) else []


def plot_from(entry: Any) -> Any:
    """The place a plot entry reads (`from:`, D-1425), or None when it writes none; a value that is not text is returned as written (the checker refuses it, F03)."""
    return entry.get("from") if isinstance(entry, dict) else None


def plot_table_of(raw: Any, entry: Any) -> Any:
    """The TABLE whose place a plot entry reads: the table itself when its `from:` names a table, the table a named place is written in when it names a named T2 or named T3
    (D-1425, D-1455); None when the plot writes no `from:`."""
    source = plot_from(entry)
    if not isinstance(source, str) or not source:
        return None
    held = named_place_index(raw).get(source)
    return held[1] if held else source


def named_place_index(raw: Any) -> Dict[str, Tuple[str, str, dict]]:
    """{place id: (tier, table id, place)} of every named place of the recipe (tier `tier2` or `tier3`), in the order of the recipe: tables, the metadata,
    then joined tables, tier 2 before tier 3 within a table. An id written twice keeps its first place (the checker refuses the second, N02)."""
    found: Dict[str, Tuple[str, str, dict]] = {}
    for table_id, body in collection_bodies_in_order(raw).items():
        for tier in NAMED_TIERS:
            for name, place in named_places(body, tier).items():
                found.setdefault(name, (tier, table_id, place))
    return found


def collection_bodies_in_order(raw: Any) -> Dict[str, Any]:
    """{id: body} of every table and joined table in the order of the recipe: `data_schemas`, `additional_datasets_schemas`, the metadata, then `joins`."""
    found: Dict[str, Any] = {}
    if not isinstance(raw, dict):
        return found
    for table_id, body in schema_bodies(raw).items():
        found.setdefault(table_id, body)
    joins = raw.get("joins")
    for join_id, body in (joins.items() if isinstance(joins, dict) else []):
        found.setdefault(join_id, body)
    return found


# The kinds of place as the recipe graph names them (the prefix of a node id): the tier 1 of a table, a named T2, a named T3, and the place "steps for this plot" (PROVISIONAL prefix `PS`).
PLOT_STEPS = "PS"
NAMED_KINDS = ("T2", "T3", PLOT_STEPS)
PLACE_KINDS = ("T1",) + NAMED_KINDS
TIER_OF_KIND = {"T1": "tier1", "T2": "tier2", "T3": "tier3", PLOT_STEPS: "tier3"}     # the key of the table the steps of a place are written under
TIER_OF_HOLDER = {f"named_{kind.lower()}": TIER_OF_KIND[kind] for kind in ("T2", "T3")}     # derived: the word of a form selection (its `holder`) for a named place -> its key (BLUEPRINT)


def plot_steps_places(body: Any) -> Dict[str, str]:
    """{place id: the named T3 it reads} of the places "steps for this plot" of one table (D-1612): a place under `tier3` whose id is that of an audit place and whose `from:` names a named T3 of
    the same table. A named T3 the audit made for one plot (it reads a named T2) is a named T3, not one of these; neither is a place that reads another audit place (never nested)."""
    tier3 = named_places(body, "tier3")
    return {name: place["from"] for name, place in tier3.items()
            if is_audit_place_id(name) and isinstance(place.get("from"), str) and place["from"] in tier3 and not is_audit_place_id(place["from"])}


def place_kind(raw: Any, place_id: str) -> Optional[str]:
    """The kind of a named place: `T2`, `T3` or `PS` (the place "steps for this plot"); None when the recipe has no such named place."""
    held = named_place_index(raw).get(place_id)
    if held is None:
        return None
    if held[0] == "tier2":
        return "T2"
    return PLOT_STEPS if place_id in plot_steps_places(collection_bodies_in_order(raw).get(held[1])) else "T3"


def place_node(raw: Any, source: str) -> str:
    """The graph node a `from:` value names: `T2:`, `T3:` or `PS:` and the id for a named place, `T1:` and the id for anything else (a table)."""
    return f"{place_kind(raw, source) or 'T1'}:{source}"


def tier_number(kind: str) -> int:
    """The tier a kind of node is written in, as a number for the words the user reads: 1, 2 or 3 (a place "steps for this plot" is of tier 3)."""
    return int(TIER_OF_KIND[kind][-1])


def place_steps(raw: Any, place_id: str) -> list:
    """The steps a named place RUNS (its own and its audit steps, in the order written); empty when the recipe has no such named place."""
    held = named_place_index(raw).get(place_id)
    steps = held[2].get("steps") if held else None
    return list(steps) if isinstance(steps, list) else []


def place_parts(raw: Any, place_id: str) -> Tuple[list, list]:
    """(the recipe's own steps, the audit steps) of one named place, apart (the cache keys hold them in two parts)."""
    steps = place_steps(raw, place_id)
    return [step for step in steps if not is_audit_step(step)], [step for step in steps if is_audit_step(step)]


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
    """The ids of the joined tables whose `from:` names the table (a joined table reads the TIER 1 of each table of its `from:`, D-0344, D-1454)."""
    joins = raw.get("joins") if isinstance(raw, dict) else None
    return [join_id for join_id, body in (joins.items() if isinstance(joins, dict) else []) if table_id in join_from(body)]


def tier2_unseen_words(table_id: str) -> str:
    """The one information line (D-1367, D-1380; words PROVISIONAL) of a table whose own tier 2 a join does not read; BLUEPRINT's form and HOME's check (advice S12) both show it."""
    return f"This step changes table {table_id}'s own result. Joins that use table {table_id} read its T1, so they will not see it."


def tables_hidden_from_joins(raw: dict) -> List[str]:
    """The ids of the tables that have a named place of tier 2 with steps AND are read by at least one joined table: those steps change the table's own places
    only, a joined table reads the tier 1 (once per table, however many joins read it)."""
    if not isinstance(raw, dict):
        return []
    return [table_id for table_id, body in schema_bodies(raw).items()
            if isinstance(body, dict) and any(isinstance(place.get("steps"), list) and place["steps"] for place in named_places(body, "tier2").values())
            and joins_reading(raw, table_id)]


def collection_body(raw: dict, collection_id: str) -> Any:
    """The join or the schema a collection id names (a join first, the order the engine resolves it in), else None."""
    joins = raw.get("joins") if isinstance(raw, dict) else None
    if isinstance(joins, dict) and collection_id in joins:
        return joins[collection_id]
    return schema_bodies(raw).get(collection_id) if isinstance(raw, dict) else None


# DEPRECATED (FROM-KEYWORD-FORMAT, 2026-12-18): reads the form before `from:`. Removal: FROM-KEYWORD-FORMAT S2, S5, S6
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


# DEPRECATED (FROM-KEYWORD-FORMAT, 2026-12-18): reads the form before `from:`. Removal: FROM-KEYWORD-FORMAT S2, S5, S6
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


# DEPRECATED (FROM-KEYWORD-FORMAT, 2026-12-18): reads the form before `from:`. Removal: FROM-KEYWORD-FORMAT S2, S5, S6
def tier3_steps(raw: dict, plot_id: str) -> list:
    """The tier-3 steps of one plot entry that RUN (`tier3.steps`, DEC17, D-0250, the audit steps among them); an empty list means the plot reads its table as it is.

    The same reading as the other tiers (`step_list`): only the mapping form is read, the checker refuses any other (P04)."""
    return step_list(plot_entry(raw, plot_id), "tier3")


# DEPRECATED (FROM-KEYWORD-FORMAT, 2026-12-18): reads the form before `from:`. Removal: FROM-KEYWORD-FORMAT S2, S5, S6
def tier3_parts(raw: dict, plot_id: str) -> Tuple[list, list]:
    """(the recipe's own tier-3 steps, the audit tier-3 steps) of one plot entry, apart."""
    entry = plot_entry(raw, plot_id)
    return author_steps(entry, "tier3"), audit_steps_of(entry, "tier3")


# DEPRECATED (FROM-KEYWORD-FORMAT, 2026-12-18): reads the form before `from:`. Removal: FROM-KEYWORD-FORMAT S2, S5, S6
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


def without_named_places(raw: dict) -> dict:
    """A shallow copy of the recipe without the named places of any collection: no `tier2` and no `tier3` of a table, a metadata or a joined table
    (what Tier 1 depends on, ADR-089 point 3, D-1473).

    A named place is downstream of the tier 1 of its table: it is the part `s2` or `s3` of its own key, and its `ui_label`, `why`, `description` and `data_engine`
    leave with it. A change of a place therefore never enters the definition of its table or of a joined table that reads it. The recipe itself is not changed.
    Every other part stays, so an unknown part is part of Tier 1 (fail-safe rule)."""
    material = dict(raw)
    joins = material.get("joins")
    if isinstance(joins, dict):
        material["joins"] = {jid: _drop_named_places(join) for jid, join in joins.items()}
    for section in SCHEMA_SECTIONS:
        if isinstance(material.get(section), dict):
            material[section] = {sid: _drop_named_places(schema) for sid, schema in material[section].items()}
    if METADATA_SCHEMA in material:
        material[METADATA_SCHEMA] = _drop_named_places(material[METADATA_SCHEMA])
    return material


def _drop_named_places(body: Any) -> Any:
    if not (isinstance(body, dict) and any(tier in body for tier in NAMED_TIERS)):
        return body
    return {k: v for k, v in body.items() if k not in NAMED_TIERS}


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
    that writes nothing. The `data_engine` of a tier 2 leaves with the tier-2 list (`without_named_places`). The recipe itself is not changed."""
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
