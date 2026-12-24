# @deps
# provides: function:plot_limits_from, constant:BLOCK
# consumes: libs/viz_factory/src/viz_factory/plot_size.py (KINDS: the limits, their defaults and the names of those that are settings)
# consumed_by: app/src/bootloader.py (get_plot_limits), app/tests/test_plot_limits_setting.py
# doc: docs/deployment/deployment_guide.qmd, config/deployment/templates/deployment_template.yaml
# @end_deps
"""The limits of a plot that depend on the computer, read from `plot_limits:` of the deployment file (FOR_EVE item 429).

The defaults, and which limits may be set, are in `viz_factory.plot_size.KINDS` only: a limit becomes a setting when its `Kind` gets the name of a key. The
library reads no file (ADR-011): the app hands it the numbers of this function. The key names are PROVISIONAL. Pure and headless: no Shiny.
"""
from __future__ import annotations

from viz_factory.plot_size import KINDS

BLOCK = "plot_limits"


def plot_limits_from(deployment_config: dict, deployment_path: str = "") -> dict:
    """{kind of `KINDS`: number} of the keys that are written; a missing key keeps the default of the library.

    Raises ValueError with one plain line for a value that is not a whole number above 0, or for a key that does not exist; nothing is corrected silently."""
    where = f"the deployment file {deployment_path}" if deployment_path else "the deployment file"
    settable = {kind.setting: name for name, kind in KINDS.items() if kind.setting}
    block = (deployment_config or {}).get(BLOCK)
    if block is None:
        return {}
    if not isinstance(block, dict):
        raise ValueError(f"{BLOCK} in {where} must be a block with {', '.join(settable)}.")
    limits = {}
    for key, value in block.items():
        if key not in settable:
            raise ValueError(f"{BLOCK}.{key} in {where} is not a known key; the keys are {', '.join(f'{BLOCK}.{name}' for name in settable)}.")
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{BLOCK}.{key} in {where} must be a whole number above 0, not {value!r}.")
        limits[settable[key]] = value
    return limits
