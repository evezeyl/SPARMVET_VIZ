# engine: python-plotnine (reads and completes the limits of a plotnine scale before the plot is built)
"""The limits that a recipe writes for a scale, when one end is left free (`limits: [0, null]`).

# @deps
# provides: function:let_free_ends_follow, function:in_words, class:OneEnd
# consumes: plotnine
# consumed_by: libs/viz_factory/src/viz_factory/plot_size.py (GuardedPlot), libs/viz_factory/src/viz_factory/false_plot.py
# doc: .claude/design/current_limits.md, .claude/design/plot_config_cascade.md
# @end_deps

A free end follows the data. plotnine 0.15.4 does this on a plain axis only: `scale_continuous.final_limits` transforms the free end a second time, although the
range of the data is transformed already. On a log axis `[null, 100]` then goes down to 1e-246, `[3, null]` cannot be drawn, and on a square root axis a free top
cuts off most of the data. `OneEnd` stands in the place of the two limits and gives plotnine the end of the data as it is.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Optional

import numpy as np


class OneEnd(Sequence):
    """Two limits, one written and one that follows the data, both on the transformed axis. A copy of the scale takes this along, and it reads the range of its own scale."""

    def __init__(self, scale):
        self.written, self._range, self._trans = tuple(scale.limits), scale._range, scale._trans

    def __len__(self) -> int:
        return 2

    def __getitem__(self, index):
        return self._ends()[index]

    def _ends(self) -> tuple:
        low, high = self.written
        if self._range.is_empty():
            end = low if high is None else high
            return end, end
        first, last = self._range.range
        if self._turned_round(first, last):   # a reversed axis: the smallest value, which the recipe writes first, is the last one there
            return (first, low) if high is None else (high, last)
        return (first, high) if low is None else (low, last)

    def _turned_round(self, first, last) -> bool:
        low, high = self._trans.inverse(np.asarray([first, last if last > first else first + 1]))
        return low > high


def _numbers(scale) -> Optional[tuple]:
    """The two limits of a number, date or time scale, on the transformed axis; None for no limits, a function or a list of categories."""
    from plotnine.scales.scale_continuous import scale_continuous
    limits = getattr(scale, "limits", None)
    if not isinstance(scale, scale_continuous) or limits is None or isinstance(limits, bool) or callable(limits):
        return None
    return limits.written if isinstance(limits, OneEnd) else tuple(limits)


def let_free_ends_follow(plot) -> None:
    for scale in plot.scales:
        limits = _numbers(scale)
        if limits is not None and len(limits) == 2 and (limits[0] is None) != (limits[1] is None):
            scale.limits = OneEnd(scale)


def without_a_place(scale) -> list:
    """The written ends that the scale has no place for, as the recipe writes them (0 on a log axis; not a number where that cannot be told any more)."""
    ends = [end for end in _numbers(scale) or () if isinstance(end, (int, float, np.number)) and not math.isfinite(end)]
    return [value for end in ends for value in np.asarray(scale.inverse(np.asarray([end], dtype=float))).tolist()]


def in_words(scale, shown) -> str:
    """'0 to 10', or 'from 3' and 'up to 6' when the other end follows the data. `shown` writes one value."""
    low, high = _numbers(scale) or scale.final_limits
    ends = [None if end is None else shown(scale.inverse(np.asarray([end]))[0]) for end in (low, high)]
    if None not in ends:
        return " to ".join(ends)
    return f"from {ends[0]}" if ends[1] is None else f"up to {ends[1]}"
