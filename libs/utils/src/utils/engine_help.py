"""The documentation of the engine function that a registry entry wraps (`wraps`: `lib`, `attr_path`; ADR-075, D-1154).

Why in `utils`: the transformer (Polars) and the viz_factory (plotnine) each give the help of their own entries (BLUEPRINT design 8.3)
and both resolve `wraps` the same way, so the resolution is written once. Each library calls it with the `wraps` of its entry and the
library itself imports the engine it wraps (it already does); this function only imports the module named in `wraps`.

Consumed by: `transformer.actions.texts`, `viz_factory.summaries`.
If deleted: the "?" of an action or component shows no engine help.

# @deps
# provides: function:wrapped_doc
# consumes: -
# consumed_by: libs/transformer/src/transformer/actions/texts.py, libs/viz_factory/src/viz_factory/summaries.py, libs/utils/tests/test_engine_help.py
# doc: .claude/knowledge/decision_ledger.md (D-1154), .claude/design/studies/blueprint_2026-12/round2/design.md (8.3)
# @end_deps
"""
import importlib
import inspect
from typing import Any, Dict, List


def wrapped_doc(wraps: List[Dict[str, Any]]) -> str:
    """The documentation text of the first wrapped function, or an empty string when the entry wraps nothing or the function has none.

    A name that cannot be resolved raises: a `wraps` that points nowhere is a defect of the registry, not something to hide (a test
    resolves every entry).
    """
    if not wraps:
        return ""
    entry = wraps[0]
    obj = importlib.import_module(entry["lib"])
    for attribute in entry.get("attr_path", []):
        obj = getattr(obj, attribute)
    return inspect.cleandoc(getattr(obj, "__doc__", "") or "")
