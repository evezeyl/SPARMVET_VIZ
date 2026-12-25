# engine: python-plotnine (reads and completes the limits of a plotnine scale before the plot is built)
"""The limits that a recipe writes for a scale, when one end is left free (`limits: [0, null]`).

# @deps
# provides: function:let_free_ends_follow, function:in_words, function:on_limit_if_rounding, function:pieces_of_a_stack, class:OneEnd
# consumes: plotnine
# consumed_by: libs/viz_factory/src/viz_factory/plot_size.py (GuardedPlot), libs/viz_factory/src/viz_factory/false_plot.py
# doc: .claude/design/current_limits.md, .claude/design/plot_config_cascade.md
# @end_deps

A free end follows the data. plotnine 0.15.4 does this on a plain axis only: `scale_continuous.final_limits` transforms the free end a second time, although the
range of the data is transformed already. On a log axis `[null, 100]` then goes down to 1e-246, `[3, null]` cannot be drawn, and on a square root axis a free top
cuts off most of the data. `OneEnd` stands in the place of the two limits and gives plotnine the end of the data as it is.

A value that passes a written limit by computer rounding only (the pieces of a stack of percentages add up to 100.00000000000001 on an axis to 100) is on
the limit: plotnine would leave the piece out. It is set on the limit in the data that is drawn; the table is not touched.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Optional

import numpy as np
import pandas as pd

# The size of computer rounding past a limit: ROUNDING_STEPS x (number of pieces added) x machine epsilon x |limit|. A sum of n numbers of one sign, added one
# after the other, is off by at most (n - 1) half-epsilons of the sum (N. J. Higham, Accuracy and Stability of Numerical Algorithms, 2nd ed., SIAM 2002, section 4.2);
# the factor 4 leaves room for the rounding of the values themselves (a percentage is a division and a product) and of an axis transformation and back.
ROUNDING_STEPS = 4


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


def pieces_of_a_stack(lay) -> int:
    """The number of pieces in the longest stack of this layer: the number of values that are added up; 1 for a layer that stacks nothing."""
    from plotnine import position_stack
    if not isinstance(lay.position, position_stack) or not {"PANEL", "x"} <= set(lay.data) or not len(lay.data):
        return 1
    return int(lay.data.groupby(["PANEL", "x"], observed=True, dropna=False).size().max())


def on_limit_if_rounding(layers, scales, pieces: list) -> None:
    """Set each value that passes a written limit by rounding only (`ROUNDING_STEPS`) on the limit, in the data of the layers (on the transformed axis).
    `pieces`: for each layer, how many values were added up (`pieces_of_a_stack`)."""
    for scale in scales:
        limits = _numbers(scale)
        if limits is None or len(limits) != 2 or not all(end is None or isinstance(end, (int, float, np.number)) for end in limits):
            continue
        for index, lay in enumerate(layers):
            for ae in scale.aesthetics:
                if ae not in lay.data or lay.data[ae].dtype.kind != "f":
                    continue
                for place, limit in enumerate(limits):
                    if limit is not None:
                        _snap(lay.data, ae, scale, limit, limits[1 - place], pieces[index])


def _snap(data: pd.DataFrame, ae: str, scale, limit: float, other: Optional[float], pieces: int) -> None:
    values, low_end = data[ae].to_numpy(dtype=float), other is None or limit <= other
    with np.errstate(invalid="ignore"):
        past = values < limit if low_end else values > limit
        if not past.any():
            return
        written = np.asarray(scale.inverse(np.asarray([limit], dtype=float)))
        if written.dtype.kind not in "fiu":   # dates and times: a number of days or seconds is not added up
            return
        written = float(written[0])
        size = abs(written)
        if size == 0:   # a limit of 0 has no size of its own: that of the other end, else of the values
            ends = np.asarray(scale.inverse(np.asarray([other], dtype=float))) if other is not None else np.asarray(scale.inverse(values[np.isfinite(values)]))
            size = float(np.abs(ends).max()) if ends.size else 0.0
        found = np.asarray(scale.inverse(values[past]), dtype=float)
        rounding = np.abs(found - written) <= ROUNDING_STEPS * max(pieces, 1) * np.finfo(float).eps * size
    if rounding.any():
        where = np.flatnonzero(past)[rounding]
        data.iloc[where, data.columns.get_loc(ae)] = limit
