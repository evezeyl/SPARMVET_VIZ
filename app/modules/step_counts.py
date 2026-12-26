"""Rows and entities beside each headed group of recipe steps in the right panel of HOME in Audit mode (item 579, slice S3; words PROVISIONAL).

The steps of the place are run on the table the place reads, with the build's own parts (`app/shared/build.py`), and the table is looked at where a group begins and where it ends:
its rows, and the different values of the recipe's entity id column. In Audit mode the table read is the audited one, so audit steps written upstream are counted. A count that cannot
be taken is said as "not counted" (a step fails, a table cannot be read) or "not known" (the entity id column is not in the table there): no number is made up. This module stores nothing; the
table of another place that it reads is asked of the view, which builds and stores one that is not stored yet, as when the user looks at it.

Pure: no Shiny, no file of its own.

# @deps
# provides: function:counts_at, function:step_counts, function:count_words, class:GroupCount
# consumes: app/shared/build.py (ingredient_parts, join_parts, tier2_parts, tier3_parts, schemas_of), app/modules/place_samples.py (distinct_count), libs/utils/src/utils/recipe_tiers.py
# consumed_by: app/handlers/home_theater.py, app/handlers/audit_stack.py, app/tests/test_step_counts.py
# doc: .claude/design/spaces/HOME.md section 13
# @end_deps
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, Optional, Sequence, Tuple

from app.modules.place_samples import distinct_count
from app.shared.build import ingredient_parts, join_parts, schemas_of, tier2_parts, tier3_parts
from utils import recipe_tiers
from utils.entity_words import EntityWords
from utils.step_texts import Group

NOT_COUNTED = "not counted"
BEFORE_AUDIT_STEPS = "The counts are of the recipe steps, before the audit steps of this place."      # PROVISIONAL words


def not_counted_line(place: str) -> str:
    """The line of the Alerts panel when a step of the recipe or a table keeps the counts from being given (PROVISIONAL words)."""
    return f"The counts beside the Recipe steps of {place} are not all given: a step could not be run or a table could not be read."


@dataclass(frozen=True)
class GroupCount:
    """The table where a group begins and where it ends: rows and different entity ids. None: not counted (rows) or not known (ids)."""
    rows_before: Optional[int]
    rows_after: Optional[int]
    ids_before: Optional[int]
    ids_after: Optional[int]


def step_counts(groups: Iterable[Group], table_at: Callable[[int], Any], id_columns: Sequence[str]) -> Tuple[Dict[int, GroupCount], Optional[Exception]]:
    """({start of a headed group: its counts}, the first fault or None). `table_at(k)`: the lazy table after the first k recipe steps; it is asked with k in increasing order, once each.
    After a fault nothing further is counted."""
    headed = [g for g in groups if g.heading]
    seen: Dict[int, Tuple[int, Optional[int]]] = {}
    column, fault = None, None
    for k in sorted({edge for g in headed for edge in (g.start, g.end)}):
        try:
            frame = table_at(k).collect()
            if column is None:
                column = next((c for c in id_columns if c in frame.columns), None)
            seen[k] = (frame.height, distinct_count(frame.lazy(), column) if column in frame.columns else None)
        except Exception as error:      # any fault of a step or a read: said as not counted, and told by the caller
            fault = error
            break
    nothing = (None, None)
    return {g.start: GroupCount(seen.get(g.start, nothing)[0], seen.get(g.end, nothing)[0], seen.get(g.start, nothing)[1], seen.get(g.end, nothing)[1]) for g in headed}, fault


def counts_at(place: str, groups: Iterable[Group], raw: dict, recipe_id: str, orchestrator: Any, table_of: Callable[[str], Any],
              id_columns: Sequence[str]) -> Tuple[Dict[int, GroupCount], Optional[Exception]]:
    """The counts of the headed groups of the place `place` (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`). `table_of(node)`: the table of another place as the view shows it."""
    try:
        table_at = _runner(place, raw, recipe_id, orchestrator, table_of)
    except Exception as error:
        def table_at(_k, _error=error):
            raise _error
    return step_counts(groups, table_at, id_columns)


def _runner(place: str, raw: dict, recipe_id: str, orchestrator: Any, table_of: Callable[[str], Any]) -> Callable[[int], Any]:
    kind, _, name = place.partition(":")
    if kind == "T1":
        schemas = schemas_of(raw)
        if name not in schemas:      # a joined table: each stretch of its steps is assembled on the table the stretch before gave
            ingredients = {t: table_of(f"T1:{t}") for t in recipe_tiers.join_from(recipe_tiers.collection_body(raw, name))}
            parts = join_parts(recipe_id, raw, name, recipe_tiers.collection_body(raw, name), ingredients, schemas)
            return _stretches(ingredients[parts.ingredient_ids[0]],
                              lambda table, i, k: parts.new_assembler(table if i else None).assemble(copy.deepcopy(parts.steps[i:k])))
        start, engine, steps = ingredient_parts(name, schemas[name], raw, orchestrator.locator(recipe_id), orchestrator.read_memo)
    else:
        if kind == "T2":
            engine, steps = tier2_parts(raw, name)
            source = recipe_tiers.named_place_index(raw)[name][2].get("from")
        else:
            _, source, engine, steps = tier3_parts(recipe_id, raw, name)
        held = recipe_tiers.named_place_index(raw).get(source)
        start = table_of(f"{'T2' if held[0] == 'tier2' else 'T3'}:{source}" if held else f"T1:{source}")
    return _stretches(start, lambda table, i, k: engine.wrangler().run(table, copy.deepcopy(steps[i:k])))


def _stretches(start: Any, run: Callable[[Any, int, int], Any]) -> Callable[[int], Any]:
    """`table_at` for `step_counts`: the steps i to k of a place run on the table after step i, which is held in memory, so that each step and the read of the source run once.
    `run(table, i, k)`: the lazy table after the steps i to k."""
    done = {"k": 0, "table": None}

    def table_at(k: int):
        if done["table"] is None or k > done["k"]:
            table = run(start if done["table"] is None else done["table"], done["k"], k) if k > done["k"] else start
            done.update(k=k, table=table.collect().lazy())
        return done["table"]

    return table_at


def count_words(count: GroupCount, entity: EntityWords, has_ids: bool) -> str:
    """"95 -> 92 rows, 42 samples", in the recipe's word for what is counted (PROVISIONAL words). `has_ids`: the recipe declares an entity id column."""
    before, after = count.rows_before, count.rows_after
    if before is None or after is None:
        return NOT_COUNTED
    rows = f"{before} -> {after} rows" if before != after else f"{after} row{'' if after == 1 else 's'}"
    if not has_ids:
        return rows
    before, after = count.ids_before, count.ids_after
    if after is None:
        return f"{rows}, {entity.plural} not known"
    if before is None:
        return f"{rows}, {entity.counted(after)} (before: not known)"
    return f"{rows}, {before} -> {entity.counted(after)}" if before != after else f"{rows}, {entity.counted(after)}"
