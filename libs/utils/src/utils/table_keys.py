# engine: python-polars (puts the installed polars version into every key of a stored table)
"""
@deps
provides: function:audit_steps_hash (D-1330), function:load_data_analysis_recipe, function:load_error_text, function:tier1_material, function:tier1_engines, function:place_data_engine, function:place_key, function:tier3_key, function:tier1_key, function:tier2_key, function:table_key_parts, function:table_definition_for_key, function:dataset_file_hashes, function:batch_hash_of, constant:ENGINE_CACHE_VERSION, constant:CACHE_VERSION_META, constant:STORED_TABLES_CHANGES, function:stored_tables_rebuilt_notice, function:data_analysis_recipe_fileset_hash, function:fileset_hash_of, function:data_analysis_recipe_keys, class:LoadedDataAnalysisRecipe, class:DataAnalysisRecipeKeys, class:TableKeyParts, class:ResolvedRecipe, function:loaded_from_resolved, class:SourceFilteredRecipe, function:loaded_for_source_removal, function:tier1_audit_part, function:audit_part, function:audit_operations
consumes: libs/utils/src/utils/id_completion.py (plan_material: what the completion of the ids reads of the recipe, part of the key of a table that reads a table that takes part), libs/utils/src/utils/config_loader.py, libs/utils/src/utils/recipe_tiers.py, libs/utils/src/utils/engines.py (tier_engine: the one reading of the engine of a tier), libs/utils/src/utils/recipe_graph.py (build_graph: lineage_back, source_tables, parents: which definitions and which data files a table depends on, ADR-101), libs/utils/src/utils/audit_copy.py (audit_operation), libs/utils/src/utils/recipe_tiers.py (named_place_index, place_parts, plot_from, without_named_places, audit_steps_of, without_audit_steps, is_audit_step: the audit steps of a copy are the audit parts of a key, not its definition)
consumed_by: app/modules/data_analysis_recipe_validator.py, app/modules/orchestrator.py, app/modules/session_manager.py, app/src/server.py, app/src/bootloader.py, app/handlers/export_handlers.py, app/tests/test_cache_keys.py, app/tests/test_engine_keys.py, app/tests/test_table_keys.py, app/tests/test_audit_keys.py, app/modules/audit_run.py
doc: .claude/knowledge/architecture_decisions.md#adr-089, .claude/knowledge/architecture_decisions.md#adr-101, docs/foundations/reproducibility_hash_schema.qmd
@end_deps
Cache keys of the stored tables (ADR-089 as amended by ADR-101), headless, no Shiny.

The key of a stored table is a SERIES OF LABELLED PARTS joined with dots in execution order, never hashed again (ADR-101 point 2).
Each part is 128 bits (32 hex characters); a part that is empty is left out:

    T1 key = E-<32> . rC-<32> . dC-<32> . [a1-<32>]
    named T2 key = <the T1 key of its table> . [s2-<32>] . [a2-<32>]     (a place with no step holds no part: its key IS the key of the place it reads)
    named T3 key = <the key of the named T2 it reads> . [s3-<32>] . [a3-<32>]
    a plot has no key: it takes the key of the place its `from:` names (a table, a named T2 or a named T3, D-1425)

    E   the data engine(s) that build THIS table, with the versions of the engine libraries and the cache version
    rC  the definition of THIS table: its own and that of everything upstream of it (a join: its ingredients), from the recipe graph
    dC  the content of the data files THIS table reads (the source tables of the graph), not those of the whole recipe
    s2  the steps of ONE named T2 and the data engine that runs them (a table may hold several named T2s: one key each, from its own steps)
    s3  the steps of ONE named T3 and the data engine that runs them (PROVISIONAL name of the label `s3`: ADR-101 names the part, not the spelling)
    a1 a2 a3  the AUDIT steps of a copy of the recipe (`utils.audit_copy`): the steps of a tier that carry an audit id (D-1280: they stand in `steps` like any step),
        of the tier-1 list of the table and of everything upstream of it (a1), of one named T2 (a2) and of one named T3 (a3), as the
        operations without their `id` and `comment` ("without reasons, dates or initials"), in list order; a2 and a3 also hold the engine that runs the tier. The audit
        steps are NOT part of rC, s2 and s3 (those hold the recipe's own steps only), so a copy with no audit step has exactly the keys of its original, and an
        audit step reaches the keys downstream of it the way an upstream definition does (a1 is the audit part of the whole lineage, like rC is its definition).
        No position is in a part: every audit step stands after every one of the recipe's own steps of its tier (ST16 refuses a file where one does not, D-1294). The part is left out when there is no audit step.
        PROVISIONAL: the spelling of the labels a1 a2 a3 is ADR-101's.

A change in one place therefore moves the key of that place and of the places built from it, and no other (D-1473; the fail-safe is below): a change of a table moves
the table, its places and the joined tables that read it; a change of a named T2 moves it and the named T3s that read it, never a sibling named T2 and never a joined table
(a join reads the Tier 1 of its tables, D-0344); a change of a named T3 moves only that T3. The named places are written inside their table but are NOT part of its
definition (`table_definition_for_key`, `tier1_material`).
The first part that differs between two keys says where two builds diverge.

The engine rule (D-0240): a key holds the engine of what it stores, and nothing else. The ENGINE of a tier is its own
`data_engine`, else the recipe's (`utils.engines.tier_engine`, the value the orchestrator runs). It is an argument of the key,
not a part of the recipe text, so the same engine written on the tier or inherited gives the same key, and no text change can
forget it. A later stage's engine never moves an earlier key. The PLOT engine is in no table key: it is downstream (the plots),
a picture has no stored key. The tier-3 engine of a plot entry is an argument of its `s3` part and of no other key.

Fail-safe rule (ADR-101 point 3): a part is NARROW only when the recipe graph (`utils.recipe_graph`) can say what the table depends
on. When it cannot (the recipe is not a graph: an unknown ingredient, a cycle, ...), or a table reads no source table, the parts of
that table are COARSE: the definition is the whole resolved recipe minus the downstream-only parts and the data is every data file.
A wrong guess can then only cause an extra rebuild, never a stale result. A part of the recipe that belongs to no table (an unknown
or shared top-level section) enters the definition of every table.

Two identity hashes, two purposes; they say "is this the same project state" and NEVER decide what to rebuild:
  - data_analysis_recipe_sha256 (provenance, the register's record of the recipe, export key check): hash of the FILE SET (entry file and
    every included file). Independently verifiable with sha256sum.
  - data_batch_hash (the register's main data hash, export key check): hash of the content of ALL data files.
The keys of the tables use the RESOLVED content of the recipe, so comments, spacing and how the data analysis recipe is
split into files do not force a rebuild.

The loaded data analysis recipe is kept in memory and revalidated against the content of its files.
"""
import contextlib
import copy
import functools
import hashlib
import io
import json
import os
import threading
from dataclasses import dataclass, field
from importlib import metadata
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Union

from utils.step_texts import without_field_texts, without_recipe_step_texts, without_step_texts
from utils import action_names
from utils.audit_copy import audit_operation, integrity_errors
from utils.errors import IngestionError, RecipeLoadError
from utils.config_loader import ConfigManager
from utils.engines import effective_engine, tier_engine
from utils.id_completion import plan_material
from utils.recipe_graph import RecipeGraphError, build_graph
# The one reading of the tiers and the places of a recipe (issue #77): `utils.recipe_tiers`.
from utils.recipe_tiers import (
    NAMED_TIERS, PLOT_STEPS, is_audit_step, METADATA_SCHEMA, SCHEMA_SECTIONS, audit_steps_of, collection_bodies, named_place_index, place_kind, place_parts, plot_entries, plot_from, plot_steps_places,
    without_audit_steps, without_data_engines, without_named_places)

# Bump when an action's behaviour or these key rules change: it invalidates every stored stage.
# What the user is told when stored tables are removed (`stored_tables_rebuilt_notice`, below) names what each version changed: add the line of the new version to
# `STORED_TABLES_CHANGES` at every bump (a test fails until it is there).
ENGINE_CACHE_VERSION = "10"   # 10: a Parquet column that already has its type is read by the declared type: a value it cannot keep is refused (a fraction was cut off when declared Int), a column of numbers is not taken as text, a value listed in null_values is "no value"; a number declared Float32 is rounded, as in a text file: a table stored before may hold another value; 9: an empty cell is "no value" only when the recipe names "" (D-1855): a table stored before may hold no value where it is an empty text now; 8: the read and the run got stricter (a Decimal keeps its written scale, a number too large is refused, a date is read only with its written format): a table stored before may hold what is refused now (items 409, 417, 418); 7: the `from:` form: a key per named T2 and per named T3, each from its own steps and the key of the place it reads, no tier 2 or tier 3 in the definition of a table (D-1473, D-1472); 6: a key per stored table, a series of labelled parts (ADR-101); 5: the engine of a tier is an argument of the key of that tier, the plot engine is in no table key (D-0240); 4: recipe format 1 (the published columns are a polars_select step, no final_contract; new actions and ingestion); 3: the key order of final_contract (issue #86); 2: deterministic row order (ADR-090)

# Length of one part of a key, in hex characters (128 bits, ADR-101 point 2).
KEY_PART_LENGTH = 32

# Top-level data analysis recipe sections that only matter after Tier 2 (the plots). Everything else,
# including sections this code has never heard of, belongs to Tier 1 (fail-safe rule). The recipe's `plot_engine` is one of
# them: it draws, it builds no table (D-0240); the `plot_engine` of a plot entry is inside `analysis_groups`.
_DOWNSTREAM_TOP_LEVEL = ("info", "analysis_groups", "plot_defaults", "plots", "plot_engine")

# The top-level sections that hold the tables: each table is read on its own, from the graph. Every other top-level part is shared.
_TABLE_SECTIONS = (*SCHEMA_SECTIONS, METADATA_SCHEMA, "joins")

# Parquet metadata key holding the cache version that wrote a stored table: the start of the app removes every stored table that
# does not carry the current one (`transformer.anchor.remove_tables_of_other_version`). The version is also in the key, so a table
# of another version is never served; the mark lets the sweep find such a table without knowing its recipe (D-0240).
CACHE_VERSION_META = "sparmvet_cache_version"

# What the user is told when stored tables of another cache version were removed at the start of the app: every change since the oldest version that was stored,
# because an update can pass over several versions. One line per version that changed what a result can be: add the line at every bump (a test fails until then).
# PROVISIONAL: the wording is NOT approved by Eve (the first sentence is the review session's proposal, ledger D-0240).
STORED_TABLES_CHANGES = {
    8: "numbers and dates are read more strictly (a number too large and a date without the written format are refused)",
    9: 'an empty cell is "no value" only when the recipe says so',
    10: "in a Parquet file, a column is read by the declared type: a value that the type cannot keep is refused, numbers are not taken as text, "
        "and a value the recipe lists as missing is \"no value\"",
}


def stored_tables_rebuilt_notice(stored_versions: Iterable[Any]) -> str:
    """The sentence for the user when stored tables were removed: `stored_versions` are the version marks they carried (None: no mark, the oldest)."""
    oldest = min((int(v) if str(v).isdigit() else 0 for v in stored_versions), default=0)
    changes = [text for version, text in sorted(STORED_TABLES_CHANGES.items()) if version > oldest]
    listed = ": " + "; ".join(changes) if changes else ""
    return (f"The tables of your recipes are rebuilt once because the app changed how it reads data files{listed}. "
            "A result can differ from before, and a file that was read before can be refused.")


def hash_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_hash(obj: Any) -> str:
    """SHA256 of a JSON form with sorted keys: independent of key order and YAML formatting."""
    return hash_text(json.dumps(obj, sort_keys=True, default=str, separators=(",", ":")))


def audit_steps_hash(audit_pipeline: list | None, plot_overrides: dict | None) -> str:
    """The ONE hash of the audit steps of a session (D-1330): the audit steps plus the Reshuffle seed pins, both as the session file stores them
    (`audit_pipeline` and `plot_overrides`, unfiltered). Save, export and restore all call this; no other code computes it.
    The stored value of an old session stays valid because the content hashed is the one the save always hashed."""
    return canonical_hash({"audit_pipeline": audit_pipeline or [], "plot_overrides": plot_overrides or {}})


def key_part(label: str, *material: str) -> str:
    """One labelled part of a key: `label-` and 128 bits (32 hex characters) of the material."""
    return f"{label}-{hash_text(chr(10).join(material))[:KEY_PART_LENGTH]}"


@functools.lru_cache(maxsize=None)
def _package_version(name: str) -> str:
    """The installed version of a package. Remembered for the life of the process: the engine a process runs is the one it imported, and installing another
    version needs a restart. Without this every key (one per table, several per opening) read the package files again: it was nine tenths of the time
    of `compute_data_analysis_recipe_keys`."""
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return "unknown"


def engine_fingerprint() -> str:
    """The code that produces the data: cache version constant plus the installed engine versions."""
    return f"{ENGINE_CACHE_VERSION}|polars={_package_version('polars')}|transformer={_package_version('transformer')}"


# ---------------------------------------------------------------------------
# The data files: content hashes, once per session
# ---------------------------------------------------------------------------


def dataset_file_hashes(source_files: Mapping[str, Union[str, Path]]) -> dict[str, str]:
    """{dataset id: sha256 of its file content}, in sorted order; `MISSING:<id>` for a path that does not exist.

    The one reading of the data files for the keys: the batch hash and the `dC` part of every table are made from these."""
    hashes: dict[str, str] = {}
    for dataset_id in sorted(source_files):
        path = Path(source_files[dataset_id])
        hashes[dataset_id] = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else f"MISSING:{dataset_id}"
    return hashes


def batch_hash_of(file_hashes: Mapping[str, str]) -> str:
    """The hash of ALL data files (the identity hash `data_batch_hash`): the `id:hash` lines in sorted id order, hashed once more."""
    return hash_text("\n".join(f"{dataset_id}:{file_hashes[dataset_id]}" for dataset_id in sorted(file_hashes)))


# ---------------------------------------------------------------------------
# Which parts of the resolved data analysis recipe belong to which stage
# ---------------------------------------------------------------------------


def tier1_material(raw: dict) -> dict:
    """The resolved data analysis recipe without the downstream-only parts (fail-safe: unknown parts stay in).

    This is the COARSE definition of a table (the fallback when the graph cannot say what a table depends on).
    The named places of every collection (`tier2` and `tier3` of a table, a metadata or a joined table, with their `ui_label`, `why` and `data_engine`) are downstream of
    Tier 1: each goes into the `s2` or `s3` part of its own key instead (D-1473, `utils.recipe_tiers.without_named_places`). The written data engines are
    left out too: their effect on Tier 1 is `tier1_engines`, an argument of the key (D-0240). The audit steps of a copy (the steps with an audit id) are left out as well:
    they are the audit part `a1` (`tier1_audit_part`), never the definition."""
    return without_recipe_step_texts(without_data_engines(without_named_places(without_audit_steps({k: v for k, v in raw.items() if k not in _DOWNSTREAM_TOP_LEVEL}))))


def tier1_engines(raw: dict) -> dict:
    """{id of every table and join: the effective data engine of its tier 1}, the value `DataOrchestrator` runs it with.

    The tier's own `data_engine`, else the recipe's (`utils.engines.tier_engine`). None for a block that has no engine at all
    (the checker refuses such a recipe, T04; the key never invents a default engine)."""
    return {cid: tier_engine(raw, body, "tier1") for cid, body in collection_bodies(raw).items()}


def place_data_engine(raw: dict, place_id: str):
    """The effective data engine of one named place (a named T2 or a named T3): its own `data_engine`, else the recipe's (D-0219, D-0240). None when the recipe has no such
    place (a table's tier 1 is `tier1_engines`)."""
    held = named_place_index(raw).get(place_id)
    return effective_engine("data_engine", held[2], raw) if held else None


def table_definition_for_key(body: Any) -> Any:
    """What of the definition of one table or join enters the key of every table that is built from it.

    Today: everything written under it, except the headings and sentences of its steps and the explanations of its columns (words for the reader, D-2050, D-2063, item 649), its named places (`tier2` and `tier3`: each is the `s2` or `s3` part of its own key, never of T1 or of a joined table that
    reads this table, D-1473) and the data engine written on its tier 1 (the effective engine is an argument of the key, D-0240), and the audit steps of its tier 1
    (the audit part `a1`, never the definition: a copy with no audit step has the keys of its original). The description of a table
    or join stays IN: this is the owner's open point (a change of it rebuilds the table, which is safe and wasteful). To take it
    out, remove it HERE and nowhere else; the property test of `app/tests/test_table_keys.py` then has to learn that they are
    not an input. It waits for the owner's decision."""
    if not isinstance(body, dict):
        return body
    kept = {k: (without_field_texts(v) if k == "input_fields" else v) for k, v in body.items() if k not in NAMED_TIERS}
    tier1 = kept.get("tier1")
    if isinstance(tier1, dict):
        kept["tier1"] = {k: (v if k != "steps" or not isinstance(v, list) else without_step_texts([step for step in v if not is_audit_step(step)]))
                         for k, v in tier1.items() if k != "data_engine"}
    return kept


@dataclass(frozen=True)
class TableKeyParts:
    """What a table's tier-1 key is made of, except the content of the data files and the engine versions (no disk, no version).

    engines: canonical hash of {table: effective tier-1 data engine} of the table and everything upstream of it.
    definition: the finished `rC` part. datasets: the source tables whose files the table reads (empty when `coarse`).
    coarse: the fail-safe form: the definition is the whole recipe and the data is every file.
    audit: the finished `a1` part (the marked audit steps at tier 1 of the table and of everything upstream of it), or "" when there is none."""
    table: str
    engines: str
    definition: str
    datasets: tuple = ()
    coarse: bool = False
    audit: str = ""


def audit_operations(body: Any, tier: str) -> list:
    """The audit steps of one tier of a table, a join or a plot as the key reads them, in list order: each step without its `id` and its `comment`. Every audit step stands after every
    one of the recipe's own steps (the app writes it so; a file that holds one before an own step is refused, ST16, D-1294), so the list holds the operations alone."""
    return [audit_operation(step) for step in audit_steps_of(body, tier) if isinstance(step, dict)]


def tier1_audit_part(bodies: dict, names) -> str:
    """The finished `a1` part of the tables `names` (a table and everything upstream of it; the whole recipe when coarse), or "" when none of them has an
    audit step in its tier 1. Per table the operations of its audit steps (`audit_operations`), in list order: the step without `id` and `comment`. A table with no audit step
    is not in the part, so a copy with nothing to add has the part left out."""
    held = {name: audit_operations(bodies[name], "tier1") for name in names}
    held = {name: operations for name, operations in held.items() if operations}
    return key_part("a1", canonical_hash(held)) if held else ""


def audit_part(label: str, operations: list, engine) -> str:
    """The finished `a2` or `a3` part of the audit operations of a tier (`label` says which; `audit_operations` makes the list), with the data engine that runs the tier, or ""
    when the list holds no step. Each audit operation enters in list order, without its id and its reason."""
    if not operations:
        return ""
    return key_part(label, canonical_hash(operations), canonical_hash(engine))


def _coarse_parts(raw: dict, table: str = "") -> TableKeyParts:
    bodies = collection_bodies(raw)
    return TableKeyParts(table, canonical_hash(tier1_engines(raw)), key_part("rC", canonical_hash(tier1_material(raw))), (), True,
                         tier1_audit_part(bodies, bodies))


def table_key_parts(raw: dict) -> tuple[dict[str, TableKeyParts], TableKeyParts]:
    """({table: its parts}, the coarse parts of the whole recipe).

    The recipe graph says, for each table, which definitions (its own and everything upstream) and which source tables it depends
    on. When the graph cannot be drawn every table is coarse; so is a table that reads no source table (fail-safe, ADR-101 point 3).
    The coarse parts of the whole recipe also serve a table id the recipe does not name (nothing is stored under it)."""
    coarse = _coarse_parts(raw)
    try:
        graph = build_graph(raw)
    except RecipeGraphError:
        return {table: _coarse_parts(raw, table) for table in collection_bodies(raw)}, coarse
    bodies = collection_bodies(raw)
    shared = canonical_hash({k: v for k, v in raw.items()
                             if k not in _TABLE_SECTIONS and k not in _DOWNSTREAM_TOP_LEVEL and k != "data_engine"})
    # The completion of the ids (utils.id_completion, D-0613): a table that takes part gets a line for every id of the union of all the tables that take part,
    # so a table that reads one of them depends on the data files and on the id declarations of ALL of them (the metadata among them).
    completion = plan_material(raw)
    parts: dict[str, TableKeyParts] = {}
    for table in graph.collections():
        node = f"T1:{table}"
        upstream = [graph.node(n).name for n in graph.lineage_back(node) if graph.node(n).kind == "T1"] + [table]
        datasets = tuple(sorted({graph.node(n).name for n in graph.source_tables(node)}))
        if not datasets:
            parts[table] = _coarse_parts(raw, table)
            continue
        completion_material: tuple = ()
        if completion and set(datasets) & set(completion):
            datasets = tuple(sorted(set(datasets) | set(completion)))
            completion_material = (canonical_hash(completion),)
        definition = {name: {"path": graph.node(f"T1:{name}").path,
                             "reads": [graph.node(p).name for p in graph.parents(f"T1:{name}")],
                             "definition": table_definition_for_key(bodies[name])} for name in upstream}
        engines = {name: tier_engine(raw, bodies[name], "tier1") for name in upstream}
        parts[table] = TableKeyParts(table, canonical_hash(engines), key_part("rC", shared, canonical_hash(definition), *completion_material), datasets,
                                     audit=tier1_audit_part(bodies, upstream))
    return parts, coarse


# ---------------------------------------------------------------------------
# Keys
# ---------------------------------------------------------------------------


class TableWithoutFile(IngestionError):
    """W5 (D-0970): a table one of whose source tables has no data file has NO key: every table has a file while the app runs, and a table whose file is not there
    yet waits for it (D-0764); nothing is built or stored for it. Asking its key raises this (PROVISIONAL wording)."""

    def __init__(self, table: str, datasets):
        self.table, self.datasets = table, tuple(datasets)
        super().__init__(f"The table '{table}' has no key: {', '.join(self.datasets)} has no data file yet.",
                         tip="Provide the data file of every table it reads, then build it.")


def tier1_key(parts: TableKeyParts, file_hashes: Mapping[str, str]) -> str:
    """The key of the stored Tier 1 table: `E . rC . dC`, then `a1` when the table or something upstream of it has a marked audit step. `file_hashes`
    is `dataset_file_hashes(...)`. A source table the table reads with no file raises `TableWithoutFile`: there is no "no file" state in a key (D-0970)."""
    missing = [ds for ds in parts.datasets if ds not in file_hashes] if not parts.coarse else []
    if missing:
        raise TableWithoutFile(parts.table, missing)
    wanted = dict(file_hashes) if parts.coarse else {ds: file_hashes[ds] for ds in parts.datasets}
    held = [key_part("E", engine_fingerprint(), parts.engines), parts.definition, key_part("dC", canonical_hash(wanted))]
    return ".".join(held + [parts.audit] if parts.audit else held)


def tier2_key(tier1_key_value: str, steps: list, engine) -> str:
    """The key of a Tier 2 table: the Tier 1 key it is computed from, then the `s2` part (its steps and the data engine that runs them, D-0240)."""
    return f"{tier1_key_value}.{key_part('s2', canonical_hash(steps), canonical_hash(engine))}"


def tier3_key(tier2_key_value: str, steps: list, engine) -> str:
    """The key of a named T3's table: the key of the named T2 it is computed from, then the `s3` part (its steps and the data
    engine that runs them). A series of labelled parts like the other tiers (ADR-101 point 2); the audit part `a3` follows it (`place_key`)."""
    return f"{tier2_key_value}.{key_part('s3', canonical_hash(steps), canonical_hash(engine))}"


def place_key(raw: dict, place_id: str, parent_key: str) -> str:
    """The key of one named place (D-1473), under `parent_key`, the key of the place it reads.

    A named T2 reads the tier 1 of its table: `parent_key` is that Tier 1 key. A named T3 reads a named T2 of its table: `parent_key` is the key of that named T2.
    The key is the parent key and the own part: `s2` for a named T2, `s3` for a named T3, from its own steps (comments included) and the data engine that runs them
    (`place_data_engine`). A place "steps for this plot" reads a named T3 of its table: `parent_key` is the key of that named T3 and its own part is `ap` (its steps are audit steps; its own
    label, so a step for every plot of the named T3, `a3`, and the same step for one plot never have the same key text). Nothing else of the place is in it: its id, `ui_label`, `why` and `description` are not (two places with the same steps and engine have the same key
    and are stored under their own names, `tier2_path_for`, `tier3_path_for`).

    The audit steps of the place (the steps with an audit id) are not in `s2` or `s3`: they are the part `a2` or `a3`, after it (and alone when the author wrote no step). A place
    with no step at all (the app makes one so for an audit step, and the check refuses an author's, F08) holds no part: it equals the place it reads, so its key IS `parent_key`
    (ADR-101 point 2). A name that is not a named place of the recipe raises `KeyError`."""
    held = named_place_index(raw).get(place_id)
    if held is None:
        raise KeyError(f"The recipe has no named place '{place_id}'.")
    tier = held[0]
    own_label, audit_label = ("s2", "a2") if tier == "tier2" else ("s3", "a3")
    if place_kind(raw, place_id) == PLOT_STEPS:
        own_label, audit_label = "sp", "ap"      # `sp` only when a step is no audit step, which the checker refuses (F12): never the key of something else
    plain, audit_steps = place_parts(raw, place_id)
    plain = without_step_texts(plain)
    if not (plain or audit_steps):
        return parent_key
    engine = place_data_engine(raw, place_id)
    key = f"{parent_key}.{key_part(own_label, canonical_hash(plain), canonical_hash(engine))}" if plain else parent_key
    audit = [audit_operation(step) for step in audit_steps if isinstance(step, dict)]
    return f"{key}.{audit_part(audit_label, audit, engine)}" if audit else key


def fileset_hash_of(pairs: Iterable[tuple[str, str]]) -> str:
    """Hash of a data analysis recipe file set from `(relative path, sha256 of the file)` pairs: the lines `relative_path:sha256`, sorted, joined, hashed again. The one formula: the hash
    of a recipe on disk (`data_analysis_recipe_fileset_hash`) and the hash of a session's flat copy (`recipe_copy.recipe_sha256_of`, a set of one file) use the same formula for the same files. A file
    listed twice counts twice, as it always did (the hashes already recorded in sessions and exports stay valid)."""
    return hash_text("\n".join(sorted(f"{rel}:{digest}" for rel, digest in pairs)))


def data_analysis_recipe_fileset_hash(files: Iterable[Union[str, Path]], base_dir: Union[str, Path]) -> str:
    """Hash of the data analysis recipe file set: `relative_path:sha256` lines, sorted, joined, hashed again (`fileset_hash_of`)."""
    base = os.path.abspath(str(base_dir))
    pairs = []
    for f in files:
        absolute = os.path.abspath(str(f))
        try:
            digest = hashlib.sha256(Path(absolute).read_bytes()).hexdigest()
        except OSError:
            digest = "MISSING"
        pairs.append((os.path.relpath(absolute, base), digest))
    return fileset_hash_of(pairs)


def files_signature(files: Iterable[Union[str, Path]]) -> tuple:
    """(path, content digest) per file, to see whether anything changed on disk.

    Content, not size and modification time: an edit that keeps the size and lands in the same
    clock tick (version 1 -> version 2) would otherwise be missed. Data analysis recipe files are small, so
    reading them is cheap. (The data files are large and are hashed once per session instead.)
    """
    signature = []
    for f in files:
        try:
            digest = hashlib.sha256(Path(f).read_bytes()).hexdigest()
        except OSError:
            digest = "MISSING"
        signature.append((str(f), digest))
    return tuple(signature)


# ---------------------------------------------------------------------------
# The loaded data analysis recipe, kept in memory and revalidated against the disk
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LoadedDataAnalysisRecipe:
    path: str
    config: ConfigManager
    files: tuple
    signature: tuple
    data_analysis_recipe_sha256: str  # file-set hash (provenance)
    table_parts: dict     # {table: TableKeyParts}: what the tier-1 key of each table is made of, apart from the data files (ADR-101)
    coarse_parts: TableKeyParts   # the fail-safe parts of the whole recipe, for a table id the recipe does not name

    @property
    def raw(self) -> dict:
        return self.config.raw_config

    @property
    def is_audit_copy(self) -> bool:
        """True for a recipe that is an audit copy handed in by the caller (`loaded_from_resolved`), not read from a file: the engine judges it against its original
        (`integrity_problems`) before it builds from it."""
        return isinstance(self.config, ResolvedRecipe)


@dataclass(frozen=True)
class ResolvedRecipe:
    """What the engine reads of a recipe that is not a file: the resolved dictionary (`raw_config`) and no file (`loaded_files`). It stands where
    the `ConfigManager` of a loaded file stands, for an audit copy (`loaded_from_resolved`)."""
    raw_config: dict
    loaded_files: tuple = ()
    # the recipe the copy was made from: the engine checks the copy against it before it runs one (`refuse_an_unsound_audit_form`);
    # None for a copy built without its original, which the engine refuses
    original_raw: Optional[dict] = None
    verdict: dict = field(default_factory=dict, compare=False, repr=False)   # the answer of `integrity_errors` and the content it judged
    plans: Optional[Any] = field(default=None, compare=False, repr=False)   # the engine's plan book of the ORIGINAL (`plan_composer`), for the rule of a key drop; None: the names the recipe declares

    def integrity_problems(self) -> list:
        """What `utils.audit_copy.integrity_errors` says of the copy against its original; None-original gives the one sentence that says why.

        The answer is kept with the hash of the content it judged (the copy and its original) and asked again when either differs: a copy changed by hand after it
        passed is judged again, never served from an old answer."""
        judged = (canonical_hash(self.raw_config), None if self.original_raw is None else canonical_hash(self.original_raw))
        if self.verdict.get("judged") != judged:
            self.verdict["problems"] = (["the copy was built without the recipe it was made from, so it cannot be checked"] if self.original_raw is None
                                        else integrity_errors(self.raw_config, self.original_raw, self.plans))
            self.verdict["judged"] = judged
        return self.verdict["problems"]


def loaded_from_resolved(original: LoadedDataAnalysisRecipe, raw: dict, plans: Optional[Any] = None) -> LoadedDataAnalysisRecipe:
    """The recipe `raw` (an audit copy of the original, `utils.audit_copy`) in the form the engine reads, with the key parts of that very dictionary.

    The path, the files and their signature are the original's: the copy has no file of its own, the original's names it (its id, its data
    location). `data_analysis_recipe_sha256` is the hash of the resolved dictionary, NOT of a file set (there is none): PROVISIONAL, the identity of
    an audit copy that is written to a file is not decided. The original is not changed.

    `plans`: the engine's plan book of the ORIGINAL recipe (`app/shared/plan_composer.compose_plan_book`), kept for the engine's own check of the copy (the rule of a key drop,
    `utils.key_drop`): without it that check reads only the names the recipe declares and a drop it cannot follow is refused with its own sentence (D-0460), and a key that a join reads behind a step it cannot read is named only when the plan is there."""
    table_parts, coarse_parts = table_key_parts(raw)
    return LoadedDataAnalysisRecipe(
        path=original.path, config=ResolvedRecipe(raw, original_raw=original.raw, plans=plans), files=original.files, signature=original.signature,
        data_analysis_recipe_sha256=canonical_hash(raw), table_parts=table_parts, coarse_parts=coarse_parts)


# the actions that only take rows out: what a removal done at the start of the lineage is made of
_REMOVES_ROWS_ONLY = frozenset({action_names.FILTER, action_names.DROP_NULLS, action_names.DROP_NANS})


@dataclass
class SourceFilteredRecipe:
    """The original recipe with row filters as the FIRST steps of tier 1 of some source tables, to MEASURE whether a value followed a removal (D-2045). It is no audit copy (an audit step is
    appended, these come first) and no file: only `loaded_for_source_removal` makes it, from the original and those filters, so it cannot differ from the original in anything else."""
    raw_config: dict
    loaded_files: tuple = ()


def loaded_for_source_removal(original: LoadedDataAnalysisRecipe, prepend: dict) -> LoadedDataAnalysisRecipe:
    """`original` with `prepend` ({source table: steps}) run first on those tables. ValueError for a step that does more than take rows out, or a table that is no source table. The original is
    not changed."""
    raw = copy.deepcopy(original.raw)
    for table, steps in prepend.items():
        if table == "metadata_schema":
            body = raw.get("metadata_schema")
        else:
            body = next((raw[key][table] for key in ("data_schemas", "additional_datasets_schemas") if table in (raw.get(key) or {})), None)
        if body is None:
            raise ValueError(f"'{table}' is not a source table of the recipe.")
        if any(step.get("action") not in _REMOVES_ROWS_ONLY for step in steps):
            raise ValueError("Only steps that take rows out may be run before the steps of a recipe.")
        tier = dict(body.get("tier1") or {})
        tier["steps"] = [*copy.deepcopy(steps), *(tier.get("steps") or [])]
        body["tier1"] = tier
    table_parts, coarse_parts = table_key_parts(raw)
    return LoadedDataAnalysisRecipe(path=original.path, config=SourceFilteredRecipe(raw), files=original.files, signature=original.signature,
                                    data_analysis_recipe_sha256=canonical_hash(raw), table_parts=table_parts, coarse_parts=coarse_parts)


@dataclass(frozen=True)
class DataAnalysisRecipeKeys:
    """Everything the stored tables of one data analysis recipe depend on, computed once per session.

    The two identity hashes say whether the project state is the same (session, export key check); the key of each table decides
    what to rebuild. `tier1_keys` holds the Tier 1 key of every table and join of the recipe (ADR-101); `place_keys` the key of every named T2 and named T3
    (D-1473: the key of what it reads plus its own part). A plot has no key of its own: `plot_key_of` is the key of the place its `from:` names."""

    data_analysis_recipe_sha256: str   # file-set hash (provenance, the register's record of the recipe)
    data_batch_hash: str   # content hash of ALL the source data files (identity)
    tier1_keys: dict = field(hash=False)   # {table or join id: the key of its Tier 1 table}
    coarse_tier1_key: str = ""   # the key of a table id the recipe does not name: the whole recipe and every file (fail-safe)
    place_keys: dict = field(default_factory=dict, hash=False)   # {named T2 or named T3 id (one name space, D-1463): its key}
    plot_keys: dict = field(default_factory=dict, hash=False)   # {plot id: the key of the place its `from:` names (a table: its Tier 1 key)}
    place_tables: dict = field(default_factory=dict, hash=False)   # {named place id: the table it is written in}, so that a place whose table has no file says why it has no key
    plot_froms: dict = field(default_factory=dict, hash=False)   # {plot id: the name its `from:` writes}, so that a plot whose place has no key says why
    without_file: dict = field(default_factory=dict, hash=False)   # W5 (D-0970): {table: the source tables it reads that have no file}: such a table has no key

    def tier1_key_of(self, table: str) -> str:
        """The Tier 1 key of one table. A table the recipe does not name gets the coarse key (nothing is ever stored under it). A table whose file is not there yet
        has no key: `TableWithoutFile`."""
        if table in self.without_file:
            raise TableWithoutFile(table, self.without_file[table])
        return self.tier1_keys.get(table, self.coarse_tier1_key)

    def place_key_of(self, place_id: str) -> str:
        """The key of one named T2 or named T3: the key of what it reads and its own part (`place_key`). A place whose table has no file yet has none
        (`TableWithoutFile`); a name that is no named place of the recipe has none: the answer is an error, never another place's key."""
        try:
            return self.place_keys[place_id]
        except KeyError:
            table = self.place_tables.get(place_id)
            if table in self.without_file:
                raise TableWithoutFile(table, self.without_file[table]) from None
            raise KeyError(f"The recipe has no named place '{place_id}', so there is no key of its table.") from None

    def plot_key_of(self, plot_id: str) -> str:
        """The key of the table a plot reads: the one way to ask. The key of the place its `from:` names (a table: its Tier 1 key, a named T2 or a named T3: its key,
        ADR-101 point 2). A plot the recipe does not name has no key: the answer is an error, never another plot's key."""
        try:
            return self.plot_keys[plot_id]
        except KeyError:
            source = self.plot_froms.get(plot_id)
            table = self.place_tables.get(source, source)
            if table in self.without_file:
                raise TableWithoutFile(table, self.without_file[table]) from None
            raise KeyError(f"The recipe has no plot '{plot_id}', so there is no key of the table it reads.") from None


def data_analysis_recipe_keys(loaded: "LoadedDataAnalysisRecipe", file_hashes: Mapping[str, str]) -> DataAnalysisRecipeKeys:
    """The keys of a loaded recipe over the content hashes of its data files (`dataset_file_hashes`); no file gives an empty batch hash.

    The key of every place is made from the key of the place it reads (D-1473): a named T2 from the Tier 1 key of its table, a named T3 from the key of the named T2 its
    `from:` names, a place "steps for this plot" from the key of the named T3 its `from:` names, a plot takes the key of the place its `from:` names. A place whose parent has no key, or whose `from:` names nothing a named T3 may read (the checker
    refuses it, F05), is left out; `place_key_of` and `plot_key_of` say why."""
    tier1_keys: dict = {}
    without_file: dict = {}
    for table, parts in loaded.table_parts.items():
        try:
            tier1_keys[table] = tier1_key(parts, file_hashes)
        except TableWithoutFile as none:
            without_file[table] = none.datasets      # D-0970: no key for a table whose file is not there yet; asking it says why

    coarse = tier1_key(loaded.coarse_parts, file_hashes)
    raw = loaded.raw
    index = named_place_index(raw)
    place_keys: dict = {}
    for place_id, (tier, table, _place) in index.items():           # the named T2s first: a named T3 reads one of them
        if tier == "tier2" and table in tier1_keys:
            place_keys[place_id] = place_key(raw, place_id, tier1_keys[table])
    for place_id, (tier, table, place) in index.items():
        parent = place.get("from")
        if tier == "tier3" and isinstance(parent, str) and index.get(parent, ("", "", None))[:2] == ("tier2", table) and parent in place_keys:
            place_keys[place_id] = place_key(raw, place_id, place_keys[parent])
    for body in collection_bodies(raw).values():                    # then the places "steps for this plot": each reads a named T3 of its table
        for place_id, parent in plot_steps_places(body).items():
            if place_id not in place_keys and parent in place_keys:
                place_keys[place_id] = place_key(raw, place_id, place_keys[parent])
    plot_froms = {plot_id: plot_from(entry) for plot_id, entry in plot_entries(raw).items()}
    # a plot whose `from:` names nothing, or a place that has no key, is left out: `plot_key_of` says why it has none
    plot_keys = {plot_id: (tier1_keys[source] if source in tier1_keys else place_keys[source])
                 for plot_id, source in plot_froms.items() if isinstance(source, str) and (source in tier1_keys or source in place_keys)}
    return DataAnalysisRecipeKeys(
        data_analysis_recipe_sha256=loaded.data_analysis_recipe_sha256,
        data_batch_hash=batch_hash_of(file_hashes) if file_hashes else "",
        tier1_keys=tier1_keys,
        coarse_tier1_key=coarse,
        place_keys=place_keys,
        plot_keys=plot_keys,
        place_tables={place_id: table for place_id, (_tier, table, _place) in index.items()},
        plot_froms=plot_froms,
        without_file=without_file,
    )


_CACHE: dict[tuple, LoadedDataAnalysisRecipe] = {}
_LOCK = threading.Lock()


def load_data_analysis_recipe(path: Union[str, Path], *, require_plot: bool = True) -> LoadedDataAnalysisRecipe:
    """Load a data analysis recipe, or return the one in memory when none of its files changed on disk.

    `require_plot=False` (BLUEPRINT's preview of a draft with no plot yet, design BLUEPRINT.md section 4) is kept in the memory apart from the strict load of the same path,
    so a strict reader never gets a recipe that was read without the plot rule.

    A failed load (a data analysis recipe error) is never cached.
    """
    key = os.path.abspath(str(path))
    cache_key = (key, require_plot)
    with _LOCK:
        entry = _CACHE.get(cache_key)
        if entry is not None and files_signature(entry.files) == entry.signature:
            return entry
        printed = io.StringIO()
        try:
            with contextlib.redirect_stderr(printed):   # ConfigManager prints its [FATAL] block to stderr before it exits
                config = ConfigManager(key, require_plot=require_plot)
        except SystemExit as stop:
            # ConfigManager ends the program on a contradictory file (ADR-077). A recipe broken on disk after the app
            # started (a save from Blueprint, GATE-GAP-1) must not end the session of every reader: an ordinary error.
            raise RecipeLoadError(f"{load_error_text(printed.getvalue(), stop)}; the data analysis recipe cannot be loaded ({key})") from None
        files = tuple(os.path.abspath(f) for f in config.loaded_files)
        table_parts, coarse_parts = table_key_parts(config.raw_config)
        loaded = LoadedDataAnalysisRecipe(
            path=key,
            config=config,
            files=files,
            signature=files_signature(files),
            data_analysis_recipe_sha256=data_analysis_recipe_fileset_hash(files, os.path.dirname(key)),
            table_parts=table_parts,
            coarse_parts=coarse_parts,
        )
        _CACHE[cache_key] = loaded
        return loaded


def clear_data_analysis_recipe_cache() -> None:
    with _LOCK:
        _CACHE.clear()


def load_error_text(stderr_text: str, exc: BaseException) -> str:
    """Prefer the first [FATAL] line printed by ConfigManager; fall back to the exception."""
    for line in stderr_text.splitlines():
        if line.startswith("[FATAL]"):
            return f"cannot load data analysis recipe: {line.removeprefix('[FATAL]').strip()}"
    return f"cannot load data analysis recipe (YAML or include error): {exc}"
