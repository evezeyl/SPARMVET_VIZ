"""A column tied to a look that no layer of a figure can show is refused (item 666, question 102 part 1; PROVISIONAL words).

The writer believes the figure shows the column, and nothing in it does. One rule for two readers: the recipe check (code
PS15) and the plot factory. Both say what the layers take as plotnine says it (the looks of the geom, the statistic and the
position); this module only judges.

Never refused here: `group` (it splits the rows), `weight` (its own rules: PS10, PS12), `facet_by` (the app's own key),
and `color` and `fill`, which have their own rule that also sees what a statistic leaves of them (`false_plot.lost_colour`,
item 559). A layer that does not take the mapping of the plot (`inherit_aes: false`) shows nothing of it.

# @deps
# provides: function:unshown_looks
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/viz_factory/src/viz_factory/false_plot.py
# doc: .claude/design/current_limits.md, .claude/design/recipe_format_spec.md
# @end_deps
"""
from __future__ import annotations

import difflib
from typing import Iterable, Iterator, Mapping, Tuple

ALWAYS_TAKEN = frozenset({"group", "weight", "facet_by", "color", "fill"})


def unshown_looks(mapping: Mapping, taken: Iterable[str], known: Iterable[str], shapes: str) -> Iterator[Tuple[str, str, str]]:
    """(look, what, fix) for every look of `mapping` that nothing takes.

    `taken`: the looks of all layers that take the mapping. `known`: every look plotnine has. `shapes`: the layers, in words."""
    taken = set(taken) | ALWAYS_TAKEN
    known = set(known)
    for look, column in mapping.items():
        name = "color" if look == "colour" else look
        if column is None or name in taken:
            continue
        if name not in known:
            meant = difflib.get_close_matches(str(look), sorted(known), n=1, cutoff=0.6)
            yield (look, f"'{look}' is not a look that a figure has, so nothing in the figure would show the column '{column}'",
                   f"write {meant[0]}" if meant else f"take {look} out of the mapping")
        else:
            yield (look, f"the column '{column}' is tied to {look}, and no layer of this figure shows {look} ({shapes}): the reader would not see the column",
                   f"take {look} out of the mapping, or add a layer that shows it")
