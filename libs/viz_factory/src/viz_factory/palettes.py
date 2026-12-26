# engine: python-plotnine (ColorBrewer palettes of mizani, and the names a recipe can write)
"""The palettes a recipe can name, with the number of colours of each (item 676).

# @deps
# provides: const:VIRIDIS_NAMES, function:offered_palettes
# consumes: libs/viz_factory/src/viz_factory/false_plot.py (brewer_type)
# consumed_by: libs/viz_factory/src/viz_factory/viz_factory.py, app/shared/engines.py, libs/viz_factory/tests/test_offered_palettes.py
# doc: .claude/design/plot_config_cascade.md#52-palettes
# @end_deps

The three kinds `VizFactory._apply_palette` draws: the registry (the deployment's palettes and the built-in one), the viridis family and
ColorBrewer. The number of a ColorBrewer palette is asked of mizani, which draws it.
"""
from __future__ import annotations

import warnings
from typing import List, Optional, Tuple

from mizani.palettes import brewer_pal

VIRIDIS_NAMES = ("viridis", "plasma", "magma", "inferno", "cividis")   # continuous: no fixed number of colours
BREWER_NAMES = ("Accent", "Dark2", "Paired", "Pastel1", "Pastel2", "Set1", "Set2", "Set3",
                "Blues", "BuGn", "BuPu", "GnBu", "Greens", "Greys", "OrRd", "Oranges", "PuBu", "PuBuGn", "PuRd", "Purples", "RdPu", "Reds",
                "YlGn", "YlGnBu", "YlOrBr", "YlOrRd",
                "BrBG", "PRGn", "PiYG", "PuOr", "RdBu", "RdGy", "RdYlBu", "RdYlGn", "Spectral")


def _brewer_colours(name: str) -> int:
    from viz_factory.false_plot import brewer_type
    with warnings.catch_warnings():   # asking for more than the palette has is how its number is found
        warnings.simplefilter("ignore")
        return sum(isinstance(colour, str) for colour in brewer_pal(brewer_type(name), name)(30))


def offered_palettes(registry: Optional[dict] = None) -> List[Tuple[str, Optional[int]]]:
    """(name, number of colours) of every palette a recipe can name; None for a continuous one. The registry first (a registry name wins
    over another palette of the same name, as when it is drawn)."""
    from viz_factory.viz_factory import VizFactory
    merged = {**VizFactory._BUILTIN_PALETTES, **(registry or {})}
    found = [(str(name), len(colours)) for name, colours in merged.items()]
    found += [(name, _brewer_colours(name)) for name in BREWER_NAMES if name not in merged]
    found += [(name, None) for name in VIRIDIS_NAMES if name not in merged]
    return found
