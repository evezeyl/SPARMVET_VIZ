"""The export record `effective_run.yaml` names the engines that were used (D-0248).

It holds, under the key `engines`: the engine per table and per join and per tier, the engine per plot, the theme as it was applied
per plot, and the versions of the libraries behind the engines used. The Publication export carries no recipe, so this record is
the only place the engine is written.

One source: the record is made from the values the run used. The engine of a tier is `utils.engines.tier_engine` (the function the
orchestrator chooses the entry with), the engine of a plot is `plot_entry` (the dispatcher's own function), the theme is read from
the plot that was drawn, the versions from the installed libraries.

The real generator of `export_bundle_download` runs without a browser (the harness of `test_export_download_path.py`) on a real
orchestrator and a real tiny recipe; the pure builder and the dispatcher's record are tested on their own too.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_engine_record.py -q
"""
from utils.component_names import is_family
import io
import zipfile

import pytest
import yaml

from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.engine_record import NOT_RUN, engine_record, failed_plot_record
from app.shared.engines import REGISTRY, PlotEngines, data_entry, plot_entry
from app.tests.test_cache_chain import FILTER_A, World
from app.tests.test_export_download_path import _download_function, _fresh_cache, _run  # noqa: F401  (the autouse fixture too)
from utils import engines
from utils.engines import PlotEngineEntry

OLD_KEYS = {
    "_about", "generated", "data_analysis_recipe_sha256", "data_batch_hash", "audit_steps_sha256", "engine_fingerprint",
    "containerized", "image_ref", "uv_lock_sha256", "git_commit", "release_version", "contact", "contact_source",
    "software_versions", "data_source_paths", "seeds_per_plot", "seed_source_per_plot", "seeds_per_layer",
    "plot_warnings", "plot_warnings_unreadable",   # the last two: D-0269, dev
    "data_files",      # S5: the data files read, by original name, date and hash (test_data_store.py)
    "audit_log",       # D-0681: the hash of the last record of the audit log, a block of its own
    "session",         # S10: what the bundle says about the session it was made from
    "recipe_run",      # S6b: the recipe the figures ran on (a kept copy or the recipe on disk)
    "session_part", "fingerprints",   # ES-2: where the session part is and the fingerprint of every file (D-1317, D-1324)
    "app_version",     # W1: the app version, read from pyproject.toml (D-0961)
}


def effective_run(tmp_path, monkeypatch, edit=None, steps_tier2=(), world_hook=None):
    world = World(tmp_path)
    if steps_tier2:
        world.write_data_analysis_recipe(steps_tier2=list(steps_tier2))
    if edit:
        recipe = world.data_analysis_recipes_dir / "tiny.yaml"
        text = recipe.read_text()
        changed = edit(text)
        assert changed != text, "the edit changed nothing: the test would prove nothing"
        recipe.write_text(changed)
        clear_data_analysis_recipe_cache()
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    name = next(n for n in archive.namelist() if n.endswith("/effective_run.yaml"))
    return yaml.safe_load(archive.read(name).decode())


def add_plot(text: str, plot_id: str, extra: str = "") -> str:
    """A second plot `plot_id` in the group, reading the same join; `extra` is more lines of its entry."""
    return text.rstrip("\n") + f"\n      {plot_id}:\n        ui_label: {plot_id}\n        from: C\n{extra}        mapping: {{x: group}}\n        layers:\n          - name: plotnine_geom_bar\n            params: {{}}\n"


# --- what the real export writes ------------------------------------------------------------------------------------------------


def test_the_record_of_a_run_names_the_engine_of_each_tier_of_each_table_and_join_and_of_each_plot(tmp_path, monkeypatch):
    run = effective_run(tmp_path, monkeypatch)
    record = run["engines"]
    assert record["recipe_default"] == {"data_engine": "python-polars", "plot_engine": "python-plotnine"}
    assert record["tables"]["C"] == {"kind": "join", "tier1": "python-polars"}          # a plot reads C itself: no named place on its way
    assert record["tables"]["T"] == {"kind": "table", "tier1": "python-polars"}          # the ingredient of the join: its tier 1 ran
    assert record["plots"]["p"]["plot_engine"] == "python-plotnine" and record["plots"]["p"]["drawn"] is True


def test_the_tier2_engine_is_recorded_when_the_join_has_tier2_steps(tmp_path, monkeypatch):
    run = effective_run(tmp_path, monkeypatch, steps_tier2=[FILTER_A])
    assert run["engines"]["tables"]["C"]["places"] == {"C_t2": {"kind": "T2", "reads": "C", "engine": "python-polars"}}


def test_the_versions_of_the_libraries_of_the_engines_used_are_recorded_as_installed(tmp_path, monkeypatch):
    run = effective_run(tmp_path, monkeypatch)
    versions = run["engines"]["library_versions"]
    assert versions == {"python-polars": engines.engine_versions("python-polars"),
                        "python-plotnine": engines.engine_versions("python-plotnine")}
    assert set(versions["python-polars"]) == {"polars", "transformer"} and versions["python-polars"]["polars"] != "unknown"


def test_a_plot_with_its_own_engine_and_one_with_its_own_theme_are_recorded_as_such(tmp_path, monkeypatch):
    def edit(text):
        text = add_plot(text, "q", "        plot_engine: python-plotnine\n")
        return text.replace("          - name: plotnine_geom_bar\n            params: {}\n      q:",
                            "          - name: plotnine_geom_bar\n            params: {}\n          - name: modif_theme_bw\n            params: {base_size: 14}\n      q:")
    run = effective_run(tmp_path, monkeypatch, edit)
    plots = run["engines"]["plots"]
    assert plots["q"]["plot_engine"] == "python-plotnine"
    assert {"component": "modif_theme_bw", "params": {"base_size": 14}, "from": "the plot entry"} in plots["p"]["theme"]["components"]
    assert plots["p"]["theme"]["plotnine_default"]["applies"] is False
    assert plots["q"]["theme"]["components"] == [] or all(not is_family(c["component"], "theme") for c in plots["q"]["theme"]["components"])


def test_a_plot_with_no_theme_records_the_default_of_plotnine_honestly(tmp_path, monkeypatch):
    run = effective_run(tmp_path, monkeypatch)
    theme = run["engines"]["plots"]["p"]["theme"]
    assert theme["plotnine_default"] == {"applies": True, "name": "theme_gray"}
    assert [c for c in theme["components"] if is_family(c["component"], "theme")] == []


def test_a_plot_that_failed_is_recorded_without_a_theme_and_the_record_is_still_written(tmp_path, monkeypatch):
    def edit(text):
        return text.rstrip("\n") + ("\n      bad:\n        ui_label: bad\n        from: C\n        mapping: {x: group}\n"
                                    "        layers:\n          - name: geom_not_a_component\n            params: {}\n")
    run = effective_run(tmp_path, monkeypatch, edit)
    plots = run["engines"]["plots"]
    assert plots["bad"]["drawn"] is False and plots["bad"]["theme"] is None
    assert plots["bad"]["plot_engine"] == "python-plotnine" and "geom_not_a_component" in plots["bad"]["not_drawn_because"]
    assert plots["p"]["drawn"] is True and plots["p"]["theme"] is not None      # the plot next to it is untouched


def test_a_plot_engine_the_app_has_no_library_for_is_recorded_as_written_and_not_drawn_and_has_no_versions(tmp_path, monkeypatch):
    run = effective_run(tmp_path, monkeypatch, lambda text: text.replace("        from: C\n", "        plot_engine: r-ggplot2\n        from: C\n"))
    record = run["engines"]
    assert record["plots"]["p"]["plot_engine"] == "r-ggplot2" and record["plots"]["p"]["drawn"] is False
    assert "r-ggplot2" not in record["library_versions"], "versions of an engine the app does not have are not invented"
    assert "python-plotnine" not in record["library_versions"], "no plot was drawn by it, so it is not an engine used"


def test_the_record_adds_one_key_and_changes_none_of_the_others(tmp_path, monkeypatch):
    run = effective_run(tmp_path, monkeypatch)
    # this harness renders no report, and a part that is not written is listed
    assert [item["part"] for item in run["not_written"]] == ["the rendered report (report.html)"]
    assert OLD_KEYS <= set(run) and set(run) - OLD_KEYS == {"engines", "not_written"}


def test_the_record_is_the_same_when_the_same_export_is_made_twice(tmp_path, monkeypatch):
    first = effective_run(tmp_path / "one", monkeypatch)
    second = effective_run(tmp_path / "two", monkeypatch)
    assert first["engines"] == second["engines"]


# --- the pure builder -----------------------------------------------------------------------------------------------------------


def _place(place_from, engine=None, steps=(FILTER_A,)):
    return {"ui_label": "x", "from": place_from, **({"data_engine": engine} if engine else {}), "steps": list(steps)}


RAW = {
    "data_engine": "python-polars", "plot_engine": "python-plotnine",
    "data_schemas": {"A": {"tier1": {"steps": []}}, "B": {"tier1": {"data_engine": "engine-x", "steps": []}}},
    "joins": {"J": {"from": ["A", "B"], "tier1": {"steps": []},
                    "tier2": {"j2": _place("J", "engine-y")},
                    "tier3": {"j3": _place("j2", None), "j3_empty": _place("j2", "engine-z", steps=())}}},
}
DRAWN = {"plot_engine": "python-plotnine", "drawn": True, "theme": None}


def record_of(raw, plots, drawn=None):
    """The record for plots `{plot id: from or entry}` written into the recipe's `analysis_groups`, as the export reads them (the entries come from the recipe)."""
    entries = {pid: (value if isinstance(value, dict) else {"from": value}) for pid, value in plots.items()}
    raw = {**raw, "analysis_groups": {"g": {"ui_label": "G", "plots": {pid: {"ui_label": pid, **entry} for pid, entry in entries.items()}}}}
    found = {pid: raw["analysis_groups"]["g"]["plots"][pid] for pid in entries}
    return engine_record(raw, list(found.items()), DRAWN_ALL(found) if drawn is None else drawn)


def DRAWN_ALL(found):
    return {pid: DRAWN for pid in found}


def test_every_named_place_on_the_way_to_a_plot_has_its_engine_under_the_id_the_recipe_writes():
    record = record_of(RAW, {"p": "j3"})
    assert record["tables"]["J"] == {"kind": "join", "tier1": "python-polars", "places": {
        "j2": {"kind": "T2", "reads": "J", "engine": "engine-y"},
        "j3": {"kind": "T3", "reads": "j2", "engine": "python-polars"}}}      # j3 writes no engine: the recipe's; j2 writes its own
    assert record["tables"]["B"] == {"kind": "table", "tier1": "engine-x"} and record["tables"]["A"]["tier1"] == "python-polars"
    assert "tier3" not in record["plots"]["p"], "a plot holds no steps"


def test_the_engine_of_every_place_is_the_one_the_build_chooses_the_entry_with():
    """One source: the record never reads the recipe text a second time; it asks `place_engine`, as the build's `data_entry` does with the same place."""
    record = record_of(RAW, {"p": "j3"})
    j2 = RAW["joins"]["J"]["tier2"]["j2"]
    assert record["tables"]["J"]["places"]["j2"]["engine"] == engines.place_engine(RAW, j2) == "engine-y"
    j3 = RAW["joins"]["J"]["tier3"]["j3"]            # writes no engine: the recipe's
    assert record["tables"]["J"]["places"]["j3"]["engine"] == engines.place_engine(RAW, j3) == data_entry(RAW, {"tier3": j3}, "tier3", where="x").engine
    assert data_entry(RAW, RAW["data_schemas"]["A"], "tier1", where="x").engine == record["tables"]["A"]["tier1"]


def test_a_place_with_no_steps_is_recorded_as_not_run_and_a_place_no_plot_reads_is_not_recorded():
    record = record_of(RAW, {"p": "j3_empty"})
    assert record["tables"]["J"]["places"]["j3_empty"]["engine"] == NOT_RUN
    assert "j3" not in record["tables"]["J"]["places"]
    assert "engine-z" not in record["library_versions"] and "engine-z" not in str(record["tables"])


def test_the_place_the_audit_made_for_one_plot_is_recorded_like_any_other_place():
    raw = {**RAW, "joins": {"J": {**RAW["joins"]["J"], "tier3": {**RAW["joins"]["J"]["tier3"], "audit_for_p": _place("j3", "engine-w")}}}}
    record = record_of(raw, {"p": "audit_for_p"})
    assert record["tables"]["J"]["places"]["audit_for_p"] == {"kind": "PS", "reads": "j3", "engine": "engine-w"}
    assert set(record["tables"]["J"]["places"]) == {"j2", "j3", "audit_for_p"}


def test_a_place_whose_only_steps_are_audit_steps_is_recorded_with_its_engine_and_not_as_not_run():
    """The audit copy of a recipe puts the audit steps in the steps of the place (an `audit_` id, D-1280): the place then ran them, so the record names its engine. It was held by a test of the
    deleted tier 3 reader. MUTATION E1: `engine_record` leaves a step with an audit id out when it asks whether the place has steps."""
    audit_step = {**FILTER_A, "id": "audit_1a2b3c4d_1", "comment": "why"}
    raw = {"data_engine": "python-polars", "plot_engine": "python-plotnine",
           "data_schemas": {"A": {"tier1": {"steps": []}, "tier2": {"a2": _place("A", "engine-2", steps=(audit_step,)), "a_empty": _place("A", "engine-3", steps=())}}}}
    record = record_of(raw, {"p": "a2", "q": "a_empty"})
    assert record["tables"]["A"]["places"]["a2"] == {"kind": "T2", "reads": "A", "engine": "engine-2"}
    assert record["tables"]["A"]["places"]["a_empty"]["engine"] == NOT_RUN


def test_every_place_of_the_recipe_that_a_plot_reads_is_in_the_record_with_the_engine_written():
    """The set check: a recipe with a named T2 and a named T3 that each set their own engine, one plot on each of the two places."""
    raw = {"data_engine": "python-polars", "plot_engine": "python-plotnine",
           "data_schemas": {"A": {"tier1": {"steps": []}, "tier2": {"a2": _place("A", "engine-2")}, "tier3": {"a3": _place("a2", "engine-3")}}}}
    record = record_of(raw, {"p2": "a2", "p3": "a3"})
    assert record["tables"]["A"]["places"] == {"a2": {"kind": "T2", "reads": "A", "engine": "engine-2"}, "a3": {"kind": "T3", "reads": "a2", "engine": "engine-3"}}


def test_a_recipe_that_names_no_engine_records_none_never_a_default():
    raw = {"data_schemas": {"A": {"tier1": {"steps": []}}}}
    record = record_of(raw, {"p": "A"}, {"p": {"plot_engine": None, "drawn": False, "theme": None}})
    assert record["recipe_default"] == {"data_engine": None, "plot_engine": None}
    assert record["tables"]["A"]["tier1"] is None and record["library_versions"] == {}


def test_a_plot_with_no_from_reads_no_table_and_an_empty_export_has_an_empty_record():
    assert engine_record(RAW, [], {})["tables"] == {} and engine_record(RAW, [], {})["plots"] == {}
    assert engine_record(RAW, [("p", {})], {"p": DRAWN})["tables"] == {}


def test_a_plot_that_was_never_attempted_is_recorded_as_not_drawn_not_left_out():
    record = record_of(RAW, {"p": {"from": "J", "plot_engine": "engine-z"}}, {})
    assert record["plots"]["p"] == {"plot_engine": "engine-z", "drawn": False, "theme": None,
                                    "not_drawn_because": "it was not attempted in this export"}


def test_the_failed_plot_record_holds_the_engine_as_written_and_the_first_line_of_the_error():
    record = failed_plot_record(RAW, {"plot_engine": "python-plotnine"}, ValueError("first line\nsecond line"))
    assert record == {"plot_engine": "python-plotnine", "drawn": False, "theme": None, "not_drawn_because": "first line"}
    assert failed_plot_record(RAW, {}, ValueError("x"))["plot_engine"] == "python-plotnine"      # the recipe's, as the dispatcher reads it


def test_the_versions_are_those_of_the_engines_that_appear_in_the_record_only():
    record = record_of(RAW, {"p": "j3"})
    assert set(record["library_versions"]) == {"python-polars", "python-plotnine"}      # engine-x and engine-y have no row: no invented versions


# --- the dispatcher gives the record of a plot it drew --------------------------------------------------------------------------


def test_the_dispatcher_records_the_engine_it_used_and_the_theme_of_the_plot_it_drew():
    import polars as pl
    recipe = {"plot_engine": "python-plotnine", "plots": {"p": {"mapping": {"x": "x"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}}}
    dispatcher = PlotEngines()
    plot = dispatcher.render(pl.DataFrame({"x": ["a", "b"]}), recipe, "p")
    record = dispatcher.record_of(plot, recipe, "p")
    assert record["plot_engine"] == plot_entry(None, recipe, "p").engine and record["drawn"] is True
    assert record["theme"]["plotnine_default"]["applies"] is True


def test_the_record_of_an_engine_that_says_nothing_of_its_theme_says_so(monkeypatch):
    monkeypatch.setitem(REGISTRY, "python-recorder", PlotEngineEntry(engine="python-recorder", factory=dict))
    recipe = {"plot_engine": "python-recorder", "plots": {"p": {}}}
    record = PlotEngines().record_of(object(), recipe, "p")
    assert record == {"plot_engine": "python-recorder", "drawn": True,
                      "theme": {"recorded": False, "reason": "the engine python-recorder does not say which theme it applied"}}


def test_a_theme_that_cannot_be_read_from_a_drawn_plot_is_told_in_the_record_and_the_plot_stays_drawn(monkeypatch):
    def broken(plot):
        raise RuntimeError("no steps")
    monkeypatch.setitem(REGISTRY, "python-recorder", PlotEngineEntry(engine="python-recorder", factory=dict, applied_theme=broken))
    record = PlotEngines().record_of(object(), {"plot_engine": "python-recorder", "plots": {"p": {}}}, "p")
    assert record["drawn"] is True and record["theme"]["recorded"] is False and "RuntimeError: no steps" in record["theme"]["reason"]


def test_a_table_plotted_directly_records_the_engine_its_own_tier1_names_not_the_recipes():
    record = record_of(RAW, {"pb": "B"})
    assert record["tables"]["B"] == {"kind": "table", "tier1": "engine-x"}


def test_the_dispatcher_records_the_engine_of_the_plot_entry_not_the_recipes(monkeypatch):
    monkeypatch.setitem(REGISTRY, "python-recorder", PlotEngineEntry(engine="python-recorder", factory=dict))
    recipe = {"plot_engine": "python-plotnine", "plots": {"p": {"plot_engine": "python-recorder"}}}
    assert PlotEngines().record_of(object(), recipe, "p")["plot_engine"] == "python-recorder"
