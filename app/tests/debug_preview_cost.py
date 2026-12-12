"""Measure the cost of BLUEPRINT's preview (design of BLUEPRINT round 2, sections 4 and 6.1; slice S13; the budget proposed in the brief: 1 s).

Imports a recipe into a draft session in a scratch folder (the original is only read) and times, for every join (tier 1) and every plot (the data of the
plot, tier 3) of the recipe:
  - cold, stored on disk: a new service (its folder empty), the place previewed once: the whole chain is built by the shared build and each tier is stored
    in `<session>/preview/` (what `app/blueprint/preview_service.py` does);
  - warm, stored on disk: the same place previewed again by the same service: the stored table is read under its key;
  - cold, kept in memory: the same chain built with the store replaced by a collect into memory (no file written): the cost a memory cache would pay at its
    first look; a memory cache's second look costs about nothing, and its price is the memory the table takes (`estimated_size`, printed);
  - a prefix (the table after the step before the last one) of the same place, never stored.
Each number is the median of `--repeat` runs. The 1-minute load of the machine is printed with every line: numbers taken under load are slower.

Run (from the project root):
  PYTHONPATH=<root and every lib's src> ./.venv/bin/python app/tests/debug_preview_cost.py --help
"""
from __future__ import annotations

import argparse
import contextlib
import io
import os
import shutil
import statistics
import time
from pathlib import Path

import app.blueprint.preview_service as preview_module
from app.blueprint.preview_service import Place, Preview, PreviewService
from blueprint_arch.draft_session import DraftStore


def _timed(service: PreviewService, place: Place) -> tuple:
    """(seconds, the answer) of one preview."""
    with contextlib.redirect_stdout(io.StringIO()):
        start = time.perf_counter()
        result = service.preview(place)
        return time.perf_counter() - start, result


def _in_memory(lf, *args, **kwargs):
    """The store replaced by a collect into memory: what a memory cache pays at its first look."""
    return lf.collect().lazy()


def measure(session, places: list, repeat: int) -> list:
    lines = []
    for place in places:
        cold, warm, memory, prefix, rows, size = [], [], [], [], None, None
        for _ in range(repeat):
            service = PreviewService(session)
            dt, shown = _timed(service, place)
            if not isinstance(shown, Preview):
                lines.append((place, f"not shown: {getattr(shown, 'text', shown)}"))
                break
            cold.append(dt)
            rows = shown.rows
            warm.append(_timed(service, place)[0])
            if shown.steps > 1:
                prefix.append(_timed(service, Place(place.name, place.tier, shown.steps - 1))[0])
            original_store, original_read = preview_module.store_table, preview_module.read_anchor_if_key
            preview_module.store_table, preview_module.read_anchor_if_key = _in_memory, (lambda *a, **k: None)
            try:
                memory_service = PreviewService(session)
                memory.append(_timed(memory_service, place)[0])
                if size is None:
                    with contextlib.redirect_stdout(io.StringIO()):
                        loaded, keys = memory_service._state()
                        lf, _ = memory_service._tier(loaded, keys, place.name, place.tier).full()
                        size = lf.collect().estimated_size()
            finally:
                preview_module.store_table, preview_module.read_anchor_if_key = original_store, original_read
        else:
            def med(values):
                return f"{statistics.median(values):.3f}" if values else "-"
            lines.append((place, f"rows {rows}; cold disk {med(cold)} s; warm disk {med(warm)} s; cold memory {med(memory)} s; "
                                 f"prefix {med(prefix)} s; in memory {size / 1e6:.2f} MB; load {os.getloadavg()[0]:.2f}"))
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--recipe", default="testing/recipes/1_test_data_ST22_dummy.yaml", help="the recipe to measure (default: the demo recipe)")
    parser.add_argument("--work", default="tmpAI/preview_cost", help="a scratch folder; emptied first (default: tmpAI/preview_cost)")
    parser.add_argument("--repeat", type=int, default=3, help="runs per number; the median is printed (default: 3)")
    args = parser.parse_args()

    work = Path(args.work)
    shutil.rmtree(work, ignore_errors=True)
    with contextlib.redirect_stdout(io.StringIO()):
        session = DraftStore(work / "blueprint").import_recipe(args.recipe).session
    raw = session.recipe()[0]
    places = [Place(name, 1) for name in (raw.get("joins") or {})]
    places += [Place(plot, 3) for group in (raw.get("analysis_groups") or {}).values() for plot in (group.get("plots") or {})]
    print(f"recipe {args.recipe}; {len(places)} places; load at start {os.getloadavg()[0]:.2f}")
    for place, line in measure(session, places, args.repeat):
        print(f"{place.name} (tier {place.tier}): {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
