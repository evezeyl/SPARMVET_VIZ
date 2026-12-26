"""The limits on the size of a data file and of the table one step makes: one place for the numbers, so that a file or a step that is too large never fills the memory.

A file or a step that is too large would make the system stop the app, for everybody who has it open, with no message. So it is refused with a sentence
before it is read or made. The numbers are settings of the deployment file (`size_limits:`), because they depend on the computer. The key names are PROVISIONAL.

A library reads no deployment file (ADR-011): the app hands the numbers in once, with `use`, when it starts; a script that hands in nothing works with the
defaults below. The limits only refuse: no result is ever changed by them.

The default of the curved trend line is here with the other two numbers; its setting is in `plot_limits:` with the other limits of a plot.

# @deps
# provides: class:SizeLimits, constant:DEFAULT_TREND_LINE_ROWS, function:size_limits_from, function:use, function:using, function:current, function:file_refusal, function:lines_refusal, function:in_mb
# consumed_by: app/shared/file_check.py, app/shared/upload_limit.py, app/src/bootloader.py, app/src/server.py, libs/transformer/src/transformer/step_rows.py, libs/test_lab/src/test_lab/reading.py, libs/viz_factory/src/viz_factory/plot_size.py
# doc: docs/deployment/deployment_guide.qmd, config/deployment/templates/deployment_template.yaml, .claude/design/current_limits.md
# @end_deps
"""
from __future__ import annotations

import math
from contextlib import contextmanager
from dataclasses import dataclass, fields, replace

MB = 1024 * 1024
BLOCK = "size_limits"

# The most rows in one group of a curved trend line (loess, lowess).
DEFAULT_TREND_LINE_ROWS = 10_000


@dataclass(frozen=True)
class SizeLimits:
    max_data_file_mb: int = 200
    max_step_rows: int = 10_000_000

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if not _whole_above_0(value):
                raise ValueError(f"{BLOCK}.{field.name} must be a whole number above 0, not {value!r}.")

    @property
    def max_data_file_bytes(self) -> int:
        return self.max_data_file_mb * MB


_KEYS = ("max_data_file_mb", "max_step_rows")


def _whole_above_0(value) -> bool:
    return not isinstance(value, bool) and isinstance(value, int) and value > 0


_current = SizeLimits()


def size_limits_from(deployment_config: dict, deployment_path: str = "") -> SizeLimits:
    """`size_limits:` of the deployment file; a missing key keeps the default.

    Raises ValueError with one plain line for a value that is not a whole number above 0, or for a key that does not exist; nothing is corrected silently."""
    where = f"the deployment file {deployment_path}" if deployment_path else "the deployment file"
    block = (deployment_config or {}).get(BLOCK)
    if block is None:
        return SizeLimits()
    if not isinstance(block, dict):
        raise ValueError(f"{BLOCK} in {where} must be a block with {' and '.join(_KEYS)}.")
    for key, value in block.items():
        if key not in _KEYS:
            raise ValueError(f"{BLOCK}.{key} in {where} is not a known key; the keys are {' and '.join(f'{BLOCK}.{name}' for name in _KEYS)}.")
        if not _whole_above_0(value):
            raise ValueError(f"{BLOCK}.{key} in {where} must be a whole number above 0, not {value!r}.")
    return SizeLimits(**block)


def current() -> SizeLimits:
    return _current


def use(limits: SizeLimits) -> None:
    """The app hands in the limits of its deployment; they hold for the whole process (one process serves one deployment)."""
    global _current
    if not isinstance(limits, SizeLimits):      # a wrong value would sit here until a file or a step is judged by it
        raise TypeError(f"The size limits must be a SizeLimits, not {limits!r}.")
    _current = limits


@contextmanager
def using(**changes):
    """The current limits with `changes`, for the length of the block."""
    before = current()
    use(replace(before, **changes))
    try:
        yield current()
    finally:
        use(before)


def in_mb(size: int) -> str:
    """A size in megabytes with one decimal, rounded up, so that a file just above a limit never reads as the limit itself."""
    return f"{math.ceil(size / MB * 10) / 10:,.1f} MB"


# PROVISIONAL words
def who_changes(key: str) -> str:
    return f"Whoever set up the app can change the limit: `{key}` in the deployment file."


# PROVISIONAL words
def lines_refusal(name: str, lines: int) -> tuple[str, str] | None:
    """(what is too large, what to do) for a Parquet data file that holds more lines than the limit of one step, else None: a small file can hold very many lines."""
    most = current().max_step_rows
    if lines <= most:
        return None
    return (f"The file '{name}' is too large: it holds {lines:,} lines, and the app reads a Parquet file of at most {most:,} lines.",
            f"Split the file, or keep only the lines you need. {who_changes(f'{BLOCK}.max_step_rows')}")


# PROVISIONAL words
def file_refusal(name: str, size: int) -> tuple[str, str] | None:
    """(what is too large, what to do) for a data file of `size` bytes above the limit, else None."""
    most = current().max_data_file_bytes
    if size <= most:
        return None
    return (f"The file '{name}' is too large: it is {in_mb(size)}, and the app reads a data file of at most {in_mb(most)}.",
            f"Split the file, or keep only the rows and columns you need. {who_changes(f'{BLOCK}.max_data_file_mb')}")
