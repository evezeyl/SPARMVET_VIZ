# engine: python-plotnine+python-polars (builds the tables and pictures of every shipped recipe for the baseline; sets the matplotlib backend)
"""Golden baseline of the shipped data analysis recipes (GOLDEN-BASELINE-1, P0).

Records, for every recipe, what the engine produces today: the Tier 1 table, the Tier 2 table and the
table each plot is drawn from (after the plot's own filters), as row count, ordered columns with
their types, and a content hash. A later change that must be "result-identical" (the recipe
migration, run A) is checked against this file: the hashes must not move. A recipe that fails to
load or build is recorded with its error, so the same failure must stay the same failure.

The hash is the SHA-256 of the table written as CSV (header included, row order kept). It
depends on the Polars version, which is recorded in the file; regenerate the baseline when
Polars changes, and say why in the commit.

S0 of the `from:` keyword study (`.claude/design/studies/from_keyword_2026-12/DESIGN.md` 7.4 and 12) adds, per plot, the table it reads today
(`reads`: the place its `from:` names, T3 own, T2 or T1, and that place's id as `table`; rows, columns, hash), several recipe folders as sets and the Gallery
(`--gallery`: table read and decoded picture pixels). A table hash keeps the row order, so a changed row order (D-1441, figshare) is a difference.

S0b (picture baseline, `--pictures`): the decoded RGBA pixels (size and sha256) of the picture of every plot of the shipped recipe sets, drawn by the
app's own path (`PlotEngines().render`, saved at the standard preview size, 960 x 600) and of the picture of the `yaml_example` of every registered
plot component (the recipe and table of `libs/viz_factory/tests/test_every_yaml_example_renders.py`). Each picture is drawn twice and a difference is
recorded as not deterministic. A rename of a plot component that changes a default changes a picture without changing a table; this is its guard.

Usage:
  PYTHONPATH=. ./.venv/bin/python assets/scripts/golden_baseline.py --pictures --out app/tests/golden/from_s0b_pictures.json
  PYTHONPATH=. ./.venv/bin/python assets/scripts/golden_baseline.py --pictures --check app/tests/golden/from_s0b_pictures.json
  PYTHONPATH=. ./.venv/bin/python assets/scripts/golden_baseline.py --set testing/recipes/retest --set app/tests/equality/recipes --set app/tests/fixtures --gallery --out app/tests/golden/from_s0_golden.json
  PYTHONPATH=. ./.venv/bin/python assets/scripts/golden_baseline.py --set <folder> --out tmpAI/golden_private/x.json   (private recipes: never in git)
  PYTHONPATH=. ./.venv/bin/python assets/scripts/golden_baseline.py --out tmpAI/golden_baseline.json
  PYTHONPATH=. ./.venv/bin/python assets/scripts/golden_baseline.py --check app/tests/golden/baseline.json
"""
import argparse
import contextlib
import hashlib
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

import polars as pl

DEFAULT_RECIPES_DIR = "testing/recipes"
SECTION_KEYS = ("t1", "t2", "plots", "reads")
DEFAULT_GALLERY_DIR = "assets/gallery_data"
# the sets of recipe folders whose plot pictures S0b records (the Gallery pictures are in the S0 file)
PICTURE_SETS = ["testing/recipes", "testing/recipes/retest", "app/tests/equality/recipes", "app/tests/fixtures"]
COMPONENT_EXAMPLES_TEST = "libs/viz_factory/tests/test_every_yaml_example_renders.py"


def table_record(frame: pl.DataFrame) -> dict:
    """Row count, ordered columns with types and the content hash of one table."""
    csv_bytes = frame.write_csv().encode("utf-8")
    return {
        "rows": frame.height,
        "columns": [f"{name}:{dtype}" for name, dtype in frame.schema.items()],
        "sha256": hashlib.sha256(csv_bytes).hexdigest(),
    }


def error_record(exc: BaseException) -> dict:
    return {"error": f"{type(exc).__name__}: {str(exc)[:160]}"}


def recipe_ids(recipes_dir: Path) -> list[str]:
    """The recipes a default run records: the recipe files of the folder that git TRACKS. An untracked or git-excluded recipe (a private one) is never
    drawn or recorded by default; one line says HOW MANY were skipped, never which. A recipe named on the command line (`--recipe-ids`) is not listed here.
    Outside a git repository nothing can be told tracked, so the run stops and asks for the names."""
    import subprocess
    from utils.example_data import is_example_data_file
    files = sorted(p for p in recipes_dir.glob("*.yaml") if not is_example_data_file(p))      # an example-data file (D-1022) is not a recipe
    done = subprocess.run(["git", "-C", str(recipes_dir), "ls-files", "-z", "--", "."], capture_output=True, text=True, encoding="utf-8")
    if done.returncode != 0:
        raise SystemExit(f"{recipes_dir} is not in a git repository, so the recipes that git tracks cannot be told: name the recipes with --recipe-ids")
    tracked = {name for name in done.stdout.split("\0") if name and "/" not in name}
    kept = [p.stem for p in files if p.name in tracked]
    if len(files) > len(kept):
        print(f"{len(files) - len(kept)} recipe file(s) of {recipes_dir} are not tracked by git and were skipped")
    return kept


def _places(raw: dict) -> dict:
    from utils.recipe_tiers import named_place_index
    return named_place_index(raw)


def table_of_place(raw: dict, source: str) -> str:
    """The table a place belongs to: a named T2 or T3 belongs to the table it is written in, a table or a join is its own table."""
    held = _places(raw).get(source)
    return held[1] if held else source


def collections_of(raw: dict) -> list[str]:
    """Every table whose Tier 1 is recorded: every declared join, the table of every place a plot reads and the table of every named place, in a fixed order."""
    from utils.recipe_tiers import plot_from
    found = set((raw.get("joins") or {}).keys())
    for group in (raw.get("analysis_groups") or {}).values():
        for entry in (group.get("plots") or {}).values():
            source = plot_from(entry)
            if isinstance(source, str) and source:
                found.add(table_of_place(raw, source))
    found |= {table for _, table, _ in _places(raw).values()}
    return sorted(found)


def plots_of(raw: dict) -> list[tuple[str, str]]:
    """(plot id, the place its `from:` names) for every plot, in a fixed order."""
    from utils.recipe_tiers import plot_from
    found = []
    for group in (raw.get("analysis_groups") or {}).values():
        for plot_id, entry in (group.get("plots") or {}).items():
            found.append((plot_id, plot_from(entry)))
    return sorted(found)


def read_place(raw: dict, plot_id: str, source: str) -> str:
    """Where a plot reads its table: "T3 own" (a named T3, the steps that were the plot's own), "T2" (a named T2) or "T1" (a table), the word S0 gave these places."""
    held = _places(raw).get(source)
    if held is None:
        return "T1"
    return "T3 own" if held[0] == "tier3" else "T2"


def rgba_record(path: Path) -> dict:
    """The decoded pixels of a picture (RGBA, row by row): size and sha256. It does not depend on the PNG encoder or its metadata, only on what is drawn."""
    from PIL import Image
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
        return {"width": rgba.width, "height": rgba.height, "rgba_sha256": hashlib.sha256(rgba.tobytes()).hexdigest()}


def draw_twice(draw, work: Path, name: str, drawings: int = 2) -> dict:
    """Draw a plot twice at the standard size (`draw()` returns the plot) and record its pixels; two drawings that differ are recorded as not deterministic.
    `drawings=1` (the check) draws once: the comparison with the baseline then also fails when the drawing is not stable."""
    first = rgba_record(_saved(draw, work / f"{name}_1.png"))
    if drawings < 2:
        return first
    second = rgba_record(_saved(draw, work / f"{name}_2.png"))
    return first if first == second else {**first, "deterministic": False, "second_rgba_sha256": second["rgba_sha256"]}


def _saved(draw, path: Path) -> Path:
    from app.modules.gallery_examples import PREVIEW_SIZE
    with contextlib.redirect_stdout(io.StringIO()):
        draw().save(path, verbose=False, **PREVIEW_SIZE)
    return path


def build_recipe(recipe_id: str, recipes_dir: Path, with_plots: bool, with_reads: bool = False, with_pictures: bool = False, drawings: int = 2) -> dict:
    """The record of one recipe: T1 and T2 per collection, and the table of every plot. The data files are those the example-data file of the recipe lists
    (W5: a recipe names no data file, D-0967, D-1022), relative to the recipe's own folder (D-1148)."""
    from utils.table_keys import clear_data_analysis_recipe_cache
    from app.modules.orchestrator import DataOrchestrator
    from app.shared.build import tier1_path_for
    from utils.config_loader import ConfigManager
    from app.shared.engines import PlotEngines

    record: dict = {"t1": {}, "t2": {}, "plots": {}}
    if with_reads:          # off by default: join_identity.json and the older callers hold records without it
        record["reads"] = {}
    if with_pictures:       # off by default, the same reason (S0b)
        record["pictures"] = {}
    clear_data_analysis_recipe_cache()
    work = Path(tempfile.mkdtemp(prefix="golden_baseline_"))
    try:
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                raw = ConfigManager(str(recipes_dir / f"{recipe_id}.yaml")).raw_config
        except BaseException as exc:  # noqa: BLE001 - a recipe that cannot load is part of the baseline
            return {"load": error_record(exc)}
        orchestrator = DataOrchestrator(recipes_dir)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                keys = orchestrator.compute_data_analysis_recipe_keys(recipe_id)
        except BaseException as exc:  # noqa: BLE001
            return {"load": error_record(exc)}
        built: set[str] = set()
        places = _places(raw)
        for collection in collections_of(raw):
            anchor = tier1_path_for(work, recipe_id, collection)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    t1 = orchestrator.materialize_tier1(recipe_id, collection, anchor, keys=keys).collect()
                record["t1"][collection] = table_record(t1)
                built.add(collection)
            except BaseException as exc:  # noqa: BLE001
                record["t1"][collection] = error_record(exc)
        for place_id, (tier, owner, _) in places.items():
            if tier != "tier2" or owner not in built:
                continue
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    t2 = orchestrator.materialize_tier2(recipe_id, place_id, tier1_path_for(work, recipe_id, owner), keys=keys).collect()
                record["t2"][place_id] = table_record(t2)
            except BaseException as exc:  # noqa: BLE001
                record["t2"][place_id] = error_record(exc)
        if not with_plots:
            return record
        import matplotlib
        matplotlib.use("Agg")
        for plot_id, target in plots_of(raw):
            if not isinstance(target, str) or table_of_place(raw, target) not in built:
                record["plots"][plot_id] = {"error": f"no table for collection {table_of_place(raw, target) if isinstance(target, str) else target!r}"}
                if with_pictures:
                    record["pictures"][plot_id] = dict(record["plots"][plot_id])
                if with_reads:
                    record["reads"][plot_id] = dict(record["plots"][plot_id])
                continue
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    # the table the plot reads: the one reader of a plot's data (the place its `from:` names)
                    plot_table = orchestrator.materialize_plot_table(recipe_id, plot_id, work, keys=keys)
                    if with_reads:
                        record["reads"][plot_id] = {"place": read_place(raw, plot_id, target), "table": target, **table_record(plot_table.collect())}
                    plot = PlotEngines().render(plot_table, raw, plot_id)
                    plotted = pl.from_pandas(plot.data)
                    if with_pictures:
                        record["pictures"][plot_id] = draw_twice(lambda table=plot_table, pid=plot_id: PlotEngines().render(table, raw, pid), work, plot_id, drawings)
                record["plots"][plot_id] = table_record(plotted)
            except BaseException as exc:  # noqa: BLE001
                record["plots"][plot_id] = error_record(exc)
                if with_pictures:
                    record["pictures"].setdefault(plot_id, error_record(exc))
                if with_reads:
                    record["reads"].setdefault(plot_id, error_record(exc))
        return record
    finally:
        shutil.rmtree(work, ignore_errors=True)


def build(recipes_dir: Path, ids: list[str], with_plots: bool, with_reads: bool = True) -> dict:
    return {
        "polars": pl.__version__,
        "recipes_dir": str(recipes_dir),
        "recipes": {rid: build_recipe(rid, recipes_dir, with_plots, with_reads) for rid in ids},
    }


def describe_change(expected: dict | None, found: dict | None) -> str:
    """A short sentence about what moved between two table records."""
    if expected is None or found is None:
        return "present only in the baseline" if found is None else "present only now"
    if "error" in expected or "error" in found:
        return f"{expected.get('error', 'built')} -> {found.get('error', 'built')}"
    parts = []
    for key in ("place", "table"):
        if expected.get(key) != found.get(key):
            parts.append(f"{key} {expected.get(key)} -> {found.get(key)}")
    if expected["rows"] != found["rows"]:
        parts.append(f"rows {expected['rows']} -> {found['rows']}")
    if expected["columns"] != found["columns"]:
        parts.append("columns or types differ")
    if expected["sha256"] != found["sha256"]:
        parts.append("content hash differs")
    return ", ".join(parts)


def pixels_record(path: Path) -> dict:
    """The decoded pixels of a picture (RGB, row by row): size and sha256. It does not depend on the PNG encoder or its metadata, only on what is drawn."""
    from PIL import Image
    with Image.open(path) as image:
        rgb = image.convert("RGB")
        return {"width": rgb.width, "height": rgb.height, "pixels_sha256": hashlib.sha256(rgb.tobytes()).hexdigest()}


def build_gallery(gallery_dir: Path, only: list[str] | None = None) -> dict:
    """Per Gallery example: the place and the table its plot reads, the pixels of the picture drawn now, and the pixels of the committed `preview_plot.png`.

    Drawn by the app's own path (`app.modules.gallery_examples.render_example`, the standard size). `same_as_committed` says whether the
    drawing of today equals the committed picture pixel for pixel (it depends on the plotnine and matplotlib versions, recorded in the file)."""
    from app.modules.gallery_examples import check_gallery, render_example, _build
    from viz_gallery.gallery_manager import PREVIEW_FILE
    examples = check_gallery(gallery_dir)
    out: dict = {}
    for name in sorted(set(examples.accepted) | set(examples.rejected)):
        if only and name not in only:
            continue
        if name in examples.rejected:
            out[name] = {"error": "rejected by the gallery check: " + " | ".join(examples.rejected[name])[:160]}
            continue
        folder = Path(gallery_dir) / name
        work = Path(tempfile.mkdtemp(prefix="golden_gallery_"))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                raw, plot_id, table = _build(folder, work / "table")
                frame = table.collect()
            target = next(entry["from"] for group in raw.get("analysis_groups", {}).values()
                          for pid, entry in group.get("plots", {}).items() if pid == plot_id)
            record = {"plot": plot_id, "place": read_place(raw, plot_id, target), "table": target, **table_record(frame)}
            picture = render_example(folder, work / "picture", work / f"{name}.png")
            record["picture"] = pixels_record(picture)
            committed = folder / PREVIEW_FILE
            record["committed"] = pixels_record(committed) if committed.is_file() else None
            record["same_as_committed"] = record["committed"] == record["picture"]
            out[name] = record
        except BaseException as exc:  # noqa: BLE001 - an example that cannot be drawn is part of the baseline
            out[name] = error_record(exc)
        finally:
            shutil.rmtree(work, ignore_errors=True)
    return out


def library_versions() -> dict:
    import matplotlib
    import plotnine
    import PIL
    from importlib.metadata import version
    return {"polars": pl.__version__, "plotnine": plotnine.__version__, "matplotlib": matplotlib.__version__, "pillow": PIL.__version__,
            "scikit-misc": version("scikit-misc")}      # plotnine's loess (the default of geom_smooth) is drawn by it


def build_sets(recipe_dirs: list[Path], gallery_dir: Path | None, with_plots: bool = True) -> dict:
    """The record of S0: the recipes of several folders (each a set) and, when asked, the Gallery."""
    found: dict = {"versions": library_versions(), "polars": pl.__version__, "sets": {}}
    for folder in recipe_dirs:
        found["sets"][str(folder)] = {"recipes": {rid: build_recipe(rid, folder, with_plots, True) for rid in recipe_ids(folder)}}
    if gallery_dir is not None:
        found["gallery"] = build_gallery(gallery_dir)
    return found


def gallery_differences(expected: dict, found: dict) -> list[str]:
    out: list[str] = []
    for name in sorted(set(expected) | set(found)):
        exp, got = expected.get(name), found.get(name)
        if exp == got:
            continue
        if exp is None or got is None:
            out.append(f"gallery {name}: " + ("present only now" if exp is None else "not built now"))
            continue
        if "error" in exp or "error" in got:
            out.append(f"gallery {name}: {exp.get('error', 'built')} -> {got.get('error', 'built')}")
            continue
        parts = [describe_change(exp, got)] if {k: exp[k] for k in ("rows", "columns", "sha256", "place", "table")} != {k: got[k] for k in ("rows", "columns", "sha256", "place", "table")} else []
        if exp.get("picture") != got.get("picture"):
            parts.append("picture pixels differ")
        if exp.get("committed") != got.get("committed"):
            parts.append("committed picture differs")
        out.append(f"gallery {name}: " + (", ".join(parts) or "record differs"))
    return out


def differences_sets(expected: dict, found: dict) -> list[str]:
    """One line per difference between two S0 records (`build_sets`); an empty list means result-identical."""
    out: list[str] = []
    for key in ("polars", "plotnine", "matplotlib", "pillow"):
        if expected.get("versions", {}).get(key) != found.get("versions", {}).get(key):
            out.append(f"{key} version differs: baseline {expected.get('versions', {}).get(key)}, now {found.get('versions', {}).get(key)} (hashes and pixels may move)")
    for folder in sorted(set(expected.get("sets", {})) | set(found.get("sets", {}))):
        exp, got = expected.get("sets", {}).get(folder), found.get("sets", {}).get(folder)
        if exp is None or got is None:
            out.append(f"{folder}: " + ("not in the baseline" if exp is None else "not built now"))
            continue
        out += [f"{folder}: {line}" for line in differences({"polars": expected.get("polars"), **exp}, {"polars": found.get("polars"), **got})
                if not line.startswith("Polars version differs")]
    if "gallery" in expected:
        out += gallery_differences(expected["gallery"], found.get("gallery", {}))
    return out


def has_no_example_data(record: dict) -> bool:
    """True when the recipe could not be built because it has no example-data file (the engine's own sentence names it)."""
    return "no example-data file" in str(record.get("load", {}).get("error", ""))


def differences(expected: dict, found: dict) -> list[str]:
    """One line per table whose record is not the same; an empty list means result-identical."""
    out: list[str] = []
    if expected.get("polars") != found.get("polars"):
        out.append(f"Polars version differs: baseline {expected.get('polars')}, now {found.get('polars')} (hashes may move)")
    for rid, exp in sorted(expected["recipes"].items()):
        got = found["recipes"].get(rid)
        if got is None:
            out.append(f"{rid}: not built now")
            continue
        if "load" in exp or "load" in got:
            if exp.get("load") != got.get("load"):
                out.append(f"{rid}: load outcome differs: {exp.get('load')} -> {got.get('load')}")
            continue
        for section in SECTION_KEYS:
            names = sorted(set(exp.get(section, {})) | set(got.get(section, {})))
            for name in names:
                if exp.get(section, {}).get(name) != got.get(section, {}).get(name):
                    out.append(f"{rid}: {section} {name}: {describe_change(exp.get(section, {}).get(name), got.get(section, {}).get(name))}")
    for rid in sorted(set(found["recipes"]) - set(expected["recipes"])):
        if has_no_example_data(found["recipes"][rid]):
            out.append(f"{rid}: no example data, not covered")      # D-1203: a recipe with no data cannot be in the baseline; say so, do not call it new
        else:
            out.append(f"{rid}: new in this run, not in the baseline")
    return out


def main_sets(args) -> int:
    found = build_sets([Path(f) for f in args.sets], Path(args.gallery) if args.gallery else None, with_plots=not args.no_plots)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        reads = sum(len(r.get("reads", {})) for st in found["sets"].values() for r in st["recipes"].values())
        print(f"S0 baseline written: {args.out} ({sum(len(st['recipes']) for st in found['sets'].values())} recipes, {reads} plot read tables, {len(found.get('gallery', {}))} Gallery examples)")
    if args.check:
        problems = differences_sets(json.loads(Path(args.check).read_text(encoding="utf-8")), found)
        for line in problems:
            print(line)
        print("result-identical" if not problems else f"{len(problems)} difference(s)")
        return 1 if problems else 0
    return 0


def component_examples():
    """The examples of S0b's components section, from the test that already puts every `yaml_example` on a table it can draw (one source of the table and the mapping)."""
    import importlib.util
    path = Path(__file__).resolve().parents[2] / COMPONENT_EXAMPLES_TEST
    spec = importlib.util.spec_from_file_location("every_yaml_example_renders", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_component_pictures(drawings: int = 2, only: list[str] | None = None) -> dict:
    """Per registered plot component: the pixels of the picture of its `yaml_example`, drawn by the app's plot engines (`PlotEngines`) on the table of the examples test."""
    import warnings
    import matplotlib
    matplotlib.use("Agg")
    from viz_factory.registry import COMPONENT_SCHEMAS
    from app.shared.engines import PlotEngines
    module = component_examples()
    work = Path(tempfile.mkdtemp(prefix="golden_components_"))
    out: dict = {}
    try:
        for name in sorted(COMPONENT_SCHEMAS):
            if only and name not in only:
                continue
            if name in module.NOT_JUDGED:
                out[name] = {"not_judged": module.NOT_JUDGED[name]}
                continue
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    out[name] = draw_twice(lambda n=name: PlotEngines().render(module.TABLE, {**module.recipe_of(n), "plot_engine": "python-plotnine"}, "p"), work, name, drawings)
            except BaseException as exc:  # noqa: BLE001 - an example that cannot be drawn is part of the baseline
                out[name] = error_record(exc)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return out


def build_pictures(recipe_dirs: list[Path], drawings: int = 2) -> dict:
    """The record of S0b: the pictures of every plot of the recipe sets and of every registered component's example."""
    found: dict = {"versions": library_versions(), "sets": {}}
    for folder in recipe_dirs:
        recipes = {}
        for rid in recipe_ids(folder):
            record = build_recipe(rid, folder, True, False, True, drawings)
            recipes[rid] = {"load": record["load"]} if "load" in record else {"pictures": record["pictures"]}
        found["sets"][str(folder)] = {"recipes": recipes}
    found["components"] = build_component_pictures(drawings)
    return found


def picture_differences(expected: dict, found: dict) -> list[str]:
    """One line per picture whose record is not the same; an empty list means every picture is pixel-identical."""
    out: list[str] = []
    for key in ("polars", "plotnine", "matplotlib", "pillow", "scikit-misc"):
        if expected.get("versions", {}).get(key) != found.get("versions", {}).get(key):
            out.append(f"{key} version differs: baseline {expected.get('versions', {}).get(key)}, now {found.get('versions', {}).get(key)} (pixels may move)")

    def compare(label: str, exp: dict | None, got: dict | None) -> None:
        if exp == got:
            return
        if exp is None or got is None:
            out.append(f"{label}: " + ("new in this run, not in the baseline" if exp is None else "not drawn now"))
        elif "rgba_sha256" in exp and "rgba_sha256" in got:
            size = "" if (exp["width"], exp["height"]) == (got["width"], got["height"]) else f" (size {exp['width']}x{exp['height']} -> {got['width']}x{got['height']})"
            out.append(f"{label}: picture pixels differ{size}")
        else:
            out.append(f"{label}: {exp} -> {got}")

    for folder in sorted(set(expected.get("sets", {})) | set(found.get("sets", {}))):
        exp_set, got_set = expected.get("sets", {}).get(folder), found.get("sets", {}).get(folder)
        if exp_set is None or got_set is None:
            out.append(f"{folder}: " + ("not in the baseline" if exp_set is None else "not drawn now"))
            continue
        for rid in sorted(set(exp_set["recipes"]) | set(got_set["recipes"])):
            exp, got = exp_set["recipes"].get(rid), got_set["recipes"].get(rid)
            if exp is None or got is None or "load" in exp or "load" in got:
                compare(f"{folder} {rid}", exp, got)
                continue
            for plot_id in sorted(set(exp["pictures"]) | set(got["pictures"])):
                compare(f"{folder} {rid} plot {plot_id}", exp["pictures"].get(plot_id), got["pictures"].get(plot_id))
    for name in sorted(set(expected.get("components", {})) | set(found.get("components", {}))):
        compare(f"component {name}", expected.get("components", {}).get(name), found.get("components", {}).get(name))
    return out


def main_pictures(args) -> int:
    folders = [Path(f) for f in (args.sets or PICTURE_SETS)]
    found = build_pictures(folders, 1 if args.check and not args.out else 2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        counts = {folder: sum(len(r.get("pictures", {})) for r in st["recipes"].values()) for folder, st in found["sets"].items()}
        loose = [(f, rid, pid) for f, st in found["sets"].items() for rid, r in st["recipes"].items() for pid, p in r.get("pictures", {}).items() if p.get("deterministic") is False]
        print(f"S0b baseline written: {args.out} (plot pictures per set {counts}, {len(found['components'])} components, not deterministic: {loose or 'none'})")
    if args.check:
        problems = picture_differences(json.loads(Path(args.check).read_text(encoding="utf-8")), found)
        for line in problems:
            print(line)
        print("pixel-identical" if not problems else f"{len(problems)} difference(s)")
        return 1 if problems else 0
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Record or check the tables the engine builds from the shipped recipes (golden baseline).",
        epilog="Without --check the baseline is written to --out. With --check the tables are rebuilt and compared; the exit code is 1 on any difference.",
    )
    parser.add_argument("--recipes-dir", default=DEFAULT_RECIPES_DIR, help=f"folder of the recipe files (default {DEFAULT_RECIPES_DIR})")
    parser.add_argument("--recipe-ids", nargs="*", help="recipe ids (file names without .yaml); default every recipe of the folder")
    parser.add_argument("--no-plots", action="store_true", help="skip the table of each plot (faster)")
    parser.add_argument("--set", dest="sets", action="append", default=[], metavar="FOLDER",
                        help="S0 mode: a folder of recipe files to record as a set; repeat for several folders (with --out or --check; replaces --recipes-dir)")
    parser.add_argument("--gallery", nargs="?", const=DEFAULT_GALLERY_DIR, default=None, metavar="DIR",
                        help=f"S0 mode: also record the Gallery bundles of DIR (default {DEFAULT_GALLERY_DIR}): table read and decoded picture pixels")
    parser.add_argument("--pictures", action="store_true",
                        help=f"S0b mode: record or check the decoded pixels of the picture of every plot of the sets (default {', '.join(PICTURE_SETS)}; --set replaces them) and of every component's yaml_example")
    parser.add_argument("--out", help="write the baseline to this JSON file")
    parser.add_argument("--check", help="compare the tables built now with this baseline JSON file")
    args = parser.parse_args()
    if not args.out and not args.check:
        parser.error("give --out to record a baseline or --check to compare with one")
    if args.pictures:
        return main_pictures(args)
    if args.sets or args.gallery:
        return main_sets(args)
    recipes_dir = Path(args.recipes_dir)
    ids = args.recipe_ids or recipe_ids(recipes_dir)
    found = build(recipes_dir, ids, with_plots=not args.no_plots)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        tables = sum(len(r.get(s, {})) for r in found["recipes"].values() for s in SECTION_KEYS)
        print(f"baseline written: {args.out} ({len(found['recipes'])} recipes, {tables} table records)")
    if args.check:
        expected = json.loads(Path(args.check).read_text(encoding="utf-8"))
        if args.recipe_ids:
            expected["recipes"] = {k: v for k, v in expected["recipes"].items() if k in ids}
        problems = differences(expected, found)
        for line in problems:
            print(line)
        print("result-identical" if not problems else f"{len(problems)} difference(s)")
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
