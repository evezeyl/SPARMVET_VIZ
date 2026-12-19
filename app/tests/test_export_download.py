"""A real export download from the running app (EXPORT-CHECK-1, partly automated).

Opens the app (qa app features), loads the dummy data analysis recipe, clicks the export button, unzips the bundle
and checks what the user is promised: the keys are recorded, the data files exist, and nothing
is refused. The refusal path (a file changed after the view was opened) is tested here too, by
changing a data file on disk after the view is open and restoring it afterwards.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_export_download.py -v
"""
import io
import re
import zipfile
from pathlib import Path

from PIL import Image, ImageChops

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests import gate_stage
from app.tests.browser_view import set_mode, set_view
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.listed_data import copy_recipes
from app.tests.test_shiny_smoke import (
    _load_data_analysis_recipe, _navigate_to_mlst_plot, _navigate_to_phenotype_plot, _open_filters_panel, _wait_shiny,
)

DATA_DIR = Path("testing/data/1_test_data_ST22_dummy")


def _download(page: Page) -> zipfile.ZipFile:
    page.locator("#export_user_name").fill("autotest")
    with page.expect_download(timeout=120_000) as info:
        page.locator("#export_bundle_download").click()
    path = info.value.path()
    return zipfile.ZipFile(io.BytesIO(Path(path).read_bytes()))


def _open_export_panel(page: Page) -> None:
    if not page.locator("#export_bundle_download").is_visible():
        page.locator("#nav_accordion").get_by_text("Reproducibility bundle", exact=True).first.click()
        _wait_shiny(page)


def _data_copy_folder(user_data) -> Path:
    """Where the test's copy of the example data lies: in the user data folder of the deployment, a folder it names in `locations` (D-1596)."""
    return Path(user_data) / "test_data_copy" / DATA_DIR.name


def _point_dummy_listing_at_a_data_copy(recipes: Path, data_copy: Path) -> None:
    """TEST-DATA-IN-PLACE-1: the example data of the dummy recipe is copied under the tmp folder and the copied listing names the copy, so that a test that edits the
    data files of the template (below) never writes the shipped `testing/data`."""
    import os
    import shutil
    shutil.rmtree(data_copy, ignore_errors=True)    # the user data folder outlives a run
    shutil.copytree(DATA_DIR, data_copy)
    listing = recipes / "1_test_data_ST22_dummy.data.yaml"
    lines = []
    for line in listing.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\s+path: )(\S.*)$", line)
        parts = Path(m.group(2)).parts if m else ()
        if DATA_DIR.name in parts:       # the file lies in the shipped data folder, or in a folder inside it
            tail = parts[len(parts) - parts[::-1].index(DATA_DIR.name):]
            line = m.group(1) + Path(os.path.relpath(data_copy.joinpath(*tail), recipes)).as_posix()
        lines.append(line)
    listing.write_text("\n".join(lines) + "\n", encoding="utf-8")


@pytest.fixture(scope="module", autouse=True)
def _app_has_its_own_recipes_folder(tmp_path_factory):
    """TEST-ISOLATION-CONFTEST-RECIPES: the app of this module reads a tmp COPY of the recipes folder, so the bundle import below (which writes the imported
    recipe where the app keeps recipes) never writes into the tracked `testing/recipes`. `data_analysis_recipes` and `user_data` of the process's deployment change
    (the rest stays); the copy is made before `shiny_app` starts the app, which inherits the variable."""
    import os
    import shutil
    import yaml
    from app.tests.conftest import REPO
    source = Path(os.environ["SPARMVET_DEPLOYMENT"])
    config = yaml.safe_load(source.read_text(encoding="utf-8"))
    work = tmp_path_factory.mktemp("export_download_recipes")
    recipes = work / "recipes"
    copy_recipes(REPO / config["locations"]["data_analysis_recipes"], recipes)
    # the app reads data only in the project folder and the folders of `locations` (D-1596): the copy lies in the user data folder of the deployment. That folder is the test's own
    # (a tmp folder named in the deployment this fixture writes): the user data folder of the deployment the process was started with can be the owner's (`USER_DIRECTORY`),
    # where no test writes, and the copy would stay after the run.
    config["locations"]["user_data"] = str(work / "user")
    _point_dummy_listing_at_a_data_copy(recipes, _data_copy_folder(config["locations"]["user_data"]))
    config["locations"]["data_analysis_recipes"] = str(recipes)
    deployment = work / "deployment.yaml"
    deployment.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    mp = pytest.MonkeyPatch()
    mp.setenv("SPARMVET_DEPLOYMENT", str(deployment))
    yield recipes
    mp.undo()


@pytest.fixture(scope="module")
def loaded(page: Page, shiny_app: ShinyAppProc):
    _load_data_analysis_recipe(page, shiny_app.url)
    _open_export_panel(page)
    return page


def test_the_bundle_records_the_keys_and_has_the_data(loaded):
    """ADR-097/#45 corrected split: Mode 1 alone never includes the recipe or raw data
    — effective_run.yaml (the shared, machine-comparable verification record) is what
    carries the hashes instead, written unconditionally."""
    import yaml as _yaml

    z = _download(loaded)
    names = z.namelist()
    assert not any(n.endswith("EXPORT_NOT_CREATED.txt") for n in names), "the export was refused"
    readme = next(z.read(n).decode() for n in names if n.endswith("README.txt"))
    # Mode 1 alone never contains the recipe (ADR-091: not steps/, not audit_steps/ either)
    assert not any("data_analysis_recipes_reproducibility/" in n for n in names)
    assert not any("/audit_steps/" in n or "/steps/" in n for n in names)
    assert "effective_run.yaml" in readme
    assert re.search(r"tier1_key=E-[0-9a-f]{32}\.rC-[0-9a-f]{32}\.dC-[0-9a-f]{32}", readme)
    assert re.search(r"tier2_key=(E-[0-9a-f]{32}\.rC-[0-9a-f]{32}\.dC-[0-9a-f]{32}\.s2-[0-9a-f]{32}|none)", readme)

    run_entry = next(n for n in names if n.endswith("effective_run.yaml"))
    run = _yaml.safe_load(z.read(run_entry).decode())
    assert len(run["data_analysis_recipe_sha256"]) == 64
    assert len(run["data_batch_hash"]) == 64
    assert len(run["audit_steps_sha256"]) == 64
    assert run["git_commit"]
    assert "contact" in run and "contact_source" in run
    # S10: the bundle names the session it was made from (ids and versions of the register)
    assert run["session"]["session_id"] and "audit_id" in run["session"] and "metadata_version" in run["session"] and isinstance(run["session"]["events"], list)
    assert len([ln for ln in readme.splitlines() if ln.startswith("Contact")]) == 1
    assert "t3_translation_skipped" not in run   # the fork of a join per plot, and its record of skipped plots, are gone: every audit step is written at its place
    # D-0248: the engine of each tier and plot, the theme as applied and the library versions are in the record
    record = run["engines"]
    assert record["tables"] and all(t["tier1"] == "python-polars" for t in record["tables"].values())
    assert record["plots"] and all(p["plot_engine"] == "python-plotnine" and p["drawn"] for p in record["plots"].values())
    assert set(record["library_versions"]) == {"python-polars", "python-plotnine"}

    # D-0292, D-0294: no scope choice, every plot is exported, as SVG when the user did not choose a format
    pictures = {m.group(1): m.group(2) for n in names if (m := re.search(r"/plots/([^/]+)\.(png|svg|pdf)$", n))}
    assert set(pictures) == set(record["plots"]) and len(pictures) > 1, "the bundle holds every plot of the recipe"
    assert set(pictures.values()) == {"svg"}, pictures
    assert "export_scope" not in readme and "export_scope" not in run
    print(f"EXPORT_PLOTS={len(pictures)} FORMATS={sorted(set(pictures.values()))}")

    assert any(n.endswith("T1_data.tsv") for n in names)
    assert any("/plots/" in n and not n.endswith("_ERROR.txt") for n in names)
    errors = {n: z.read(n).decode() for n in names if n.endswith("_ERROR.txt")}
    assert not errors, errors


def test_a_table_plotted_directly_has_its_t2_table_and_a_real_tier2_key(loaded):
    """RECIPE-DATASET-TIER2-1 (issue 77): ResFinder is read by a plot directly (it is not a join) and has
    tier-2 steps of its own: the bundle holds its T2 table, and its tier2_key is a hash, never `none`."""
    z = _download(loaded)
    names = z.namelist()
    assert any(n.endswith("/ResFinder/T2_data.tsv") for n in names), names
    readme = next(z.read(n).decode() for n in names if n.endswith("README.txt"))
    assert re.search(r"^Tiers +: T1, T2", readme, re.M), "the Tiers line names T2 when T2 files are in the bundle (HOME-WALK F)"
    assert re.search(r"ResFinder: tier2_key=E-[0-9a-f]{32}\.rC-[0-9a-f]{32}\.dC-[0-9a-f]{32}\.s2-[0-9a-f]{32}\n", readme), readme
    qmd = next(z.read(n).decode() for n in names if n.endswith("report.qmd"))
    assert re.search(r"Tier 2 key \(ResFinder\) \| `E-[0-9a-f]{32}\.rC-[0-9a-f]{32}\.dC-[0-9a-f]{32}\.s2-[0-9a-f]{32}`", qmd)


def test_the_rerun_of_a_directly_plotted_table_equals_the_result_table_of_home(loaded, tmp_path, monkeypatch):
    """Export, import it (the re-run) and compare the re-run's tier-2 table of
    ResFinder with the Result table that HOME shows for the original recipe."""
    import shutil
    import polars as pl
    from app.modules.orchestrator import DataOrchestrator
    from app.src.bootloader import bootloader as _bl

    z = _download(loaded)      # every bundle holds the session part (ADR-108): there is no switch for it any more
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as out:
        for name in z.namelist():
            out.writestr(name, z.read(name))
    original_id = "1_test_data_ST22_dummy"
    # D-1053: the import makes a SESSION in the user folder of this process's bootloader (no recipe file is written); the re-run reads the session's own copy and data.
    # The user folder is a scratch one, so the app of `loaded` (another process) and the tracked folders are not touched.
    from app.modules.recipe_copy import CopyOpener
    from app.modules.session_manager import SessionImportLimits, SessionManager
    recipes_dir = Path(_bl.data_analysis_recipes_dir)
    before = sorted(p.name for p in recipes_dir.rglob("*"))
    sm = SessionManager(tmp_path / "user")
    session_id = sm.import_session_zip(buf.getvalue(), limits=SessionImportLimits.default())      # ES-3: the ONE reader (the session part of the bundle)
    assert sorted(p.name for p in recipes_dir.rglob("*")) == before, "the import wrote into the templates folder"
    assert (sm.read_register(session_id) or {}).get("data_analysis_recipe_id") == original_id
    work = Path(__import__("tempfile").mkdtemp(prefix="rerun_t2_"))
    try:
        home_orch = DataOrchestrator(recipes_dir)
        home_keys = home_orch.compute_data_analysis_recipe_keys(original_id)
        home_t2 = home_orch.materialize_tier2(original_id, "ResFinder", work / "home.parquet",
                                              keys=home_keys) if home_orch.materialize_tier1(
            original_id, "ResFinder", work / "home.parquet", keys=home_keys) is not None else None
        home_df = home_t2.collect()
        register = sm.read_register(session_id)
        re_orch = DataOrchestrator(recipes_dir, copy_opener=CopyOpener(sm), intake_dir=sm.new_intake_dir())
        sm.follow_session_data(re_orch, original_id, register)
        re_orch.set_recipe_run(original_id, sm.run_of_session(register))      # the order HOME's sync uses
        re_keys = re_orch.compute_data_analysis_recipe_keys(original_id)
        re_orch.materialize_tier1(original_id, "ResFinder", work / "re.parquet", keys=re_keys)
        re_df = re_orch.materialize_tier2(original_id, "ResFinder", work / "re.parquet", keys=re_keys).collect()
        assert "total_gene_count" in home_df.columns
        assert re_df.columns == home_df.columns
        assert re_df.equals(home_df), "the re-run's tier-2 table differs from HOME's Result table"
    finally:
        shutil.rmtree(work, ignore_errors=True)


def test_the_bundle_has_no_audited_content_when_no_step_was_audited(loaded):
    """The mode starts on Exploration and the data choice on T3. Every plot has a T3 file (D-1269); amr_heatmap is the plot whose recipe writes its own tier-3 steps (D-0623):
    it is the Result, said so in the README, and nothing is audited: no audited table file, no filter trace, no audit step in the record."""
    archive = _download(loaded)
    names = archive.namelist()
    t3_files = sorted(n.rsplit("/", 1)[-1] for n in names if "T3_data" in n)
    every = [f"T3_data_{plot}.tsv" for plot in gate_stage.shipped_plot_ids()]      # D-1269: a file for EVERY plot
    assert "T3_data_amr_heatmap.tsv" in every and t3_files == sorted(every), (t3_files, every)
    assert not any("_audited" in n or "audit_recipe/" in n for n in names)
    assert not any(n.endswith("FILTERS.txt") for n in names)
    readme = archive.read(next(n for n in names if n.endswith("/README.txt"))).decode()
    sentence = next(l for l in readme.splitlines() if "T3_data_amr_heatmap.tsv:" in l)
    assert "after its own steps of the recipe" in sentence and "no audit step reaches this plot" in sentence
    assert "Audit steps, each at the place it is written" not in readme


def _plots(z: zipfile.ZipFile) -> dict:
    return {n.split("/plots/")[-1]: z.read(n) for n in z.namelist() if "/plots/" in n and n.endswith(".png")}


def test_exploration_filters_are_never_exported(loaded):
    """A filter tried while exploring (not sent to audit) must not change the bundle, from any view.

    The filter removes every row of the plot's dataset (year < 1900). If it leaked into the export, the
    plot of that dataset would be empty and differ from the export made without the filter.
    """
    # the pictures are compared as images: PNG (the default plot format is SVG, D-0294)
    loaded.locator("input[name=export_plot_format][value=png]").check(force=True)
    _wait_shiny(loaded)
    before = _download(loaded)
    _open_filters_panel(loaded)
    _navigate_to_mlst_plot(loaded)
    loaded.wait_for_function("() => Array.from(document.querySelectorAll('#fb_col option')).some(o => o.value === 'year')",
                             timeout=30_000)
    loaded.locator("#fb_col").select_option("year"); _wait_shiny(loaded)
    loaded.wait_for_function("() => Array.from(document.querySelectorAll('#fb_op option')).some(o => o.value === 'lt')", timeout=20_000)
    loaded.locator("#fb_op").select_option("lt"); _wait_shiny(loaded)
    loaded.locator("#fb_value").fill("1900"); loaded.wait_for_timeout(200)
    loaded.locator("#filter_add_row").click(); _wait_shiny(loaded)
    loaded.locator("#filter_apply").click(); loaded.wait_for_timeout(1_500); _wait_shiny(loaded)
    for view in ("T3", "T2", "T1", "audit"):               # looking at T3, T2 and T1 in Exploration, then Audit mode (the filters are cleared there)
        if view == "audit":
            set_mode(loaded, "audit")
        else:
            set_view(loaded, view)
        _open_export_panel(loaded)
        after = _download(loaded)
        names = after.namelist()
        assert not any(n.endswith("FILTERS.txt") for n in names), "exploration filters were written to the bundle"
        assert sorted(n.rsplit("/", 1)[-1] for n in names if "T3_data" in n) == sorted(f"T3_data_{p}.tsv" for p in gate_stage.shipped_plot_ids()), "the T3 files are not one per plot"
        old, new = _plots(before), _plots(after)
        assert old.keys() == new.keys() and old
        for name in old:
            diff = ImageChops.difference(Image.open(io.BytesIO(old[name])).convert("RGB"),
                                         Image.open(io.BytesIO(new[name])).convert("RGB")).getbbox()
            assert diff is None, f"plot {name} changed by an exploration filter (view {view})"


def test_every_bundle_is_whole_it_holds_the_session_part_and_the_fingerprints(loaded):
    """D-1315: no tick box; every bundle holds the session part, and effective_run.yaml records the hashes and a fingerprint of every file (D-1324)."""
    import yaml as _yaml

    after = _download(loaded)
    names = after.namelist()
    assert not any("reproducibility/" in n or "audit_recipe/" in n for n in names), names
    assert any("/session/" in n and n.endswith("/session.json") for n in names), names
    assert any("/session/" in n and "/data/" in n for n in names), "the data copies of the session"
    run_entries = [n for n in names if n.endswith("effective_run.yaml")]
    assert run_entries, names
    run = _yaml.safe_load(after.read(run_entries[0]).decode())
    assert len(run["data_analysis_recipe_sha256"]) == 64
    assert len(run["data_batch_hash"]) == 64
    assert len(run["audit_steps_sha256"]) == 64
    assert run["engine_fingerprint"]
    assert isinstance(run["containerized"], bool)
    assert isinstance(run["data_source_paths"], dict) and run["data_source_paths"]
    assert "seeds_per_plot" in run
    assert run["fingerprints"]["output_files"] and run["fingerprints"]["session_files"]
    has_steps_file = any(n.endswith("/audit_steps.yaml") for n in names)
    assert bool(run["fingerprints"]["audit_steps_yaml"]) == has_steps_file, "the steps file has a fingerprint when it is in the bundle (a bundle with no audit step may have none)"
    assert "t3_translation_skipped" not in run


def test_import_a_bundle_through_the_import_control_gives_one_line_and_never_opens_the_session(loaded, tmp_path, _app_has_its_own_recipes_folder):
    """ES-3 (D-1317, D-0950): round-trip a real bundle through the running app's Import control of the Export panel. The ONE reader checks the session part and stores a session:
    the user sees ONE line (a new session, or the session that is already there), nothing is written into the recipes folder and no recipe file of an import is made."""
    z = _download(loaded)
    bundle_path = tmp_path / "bundle.zip"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as out:
        for name in z.namelist():
            out.writestr(name, z.read(name))
    bundle_path.write_bytes(buf.getvalue())

    recipes_dir = Path(_app_has_its_own_recipes_folder)
    before = sorted(p.name for p in recipes_dir.rglob("*"))
    loaded.locator("#import_bundle_upload").set_input_files(str(bundle_path))
    loaded.wait_for_function(
        "() => Array.from(document.querySelectorAll('.shiny-notification')).some(n => n.textContent.includes('Imported as a session') || n.textContent.includes('already have a session') || n.textContent.includes('was refused'))",
        timeout=60_000,
    )
    _wait_shiny(loaded)
    text = " ".join(loaded.locator(".shiny-notification").all_inner_texts())
    assert "Imported as a session of" in text or "already have a session" in text, text      # PROVISIONAL words (DESIGN.md section 3)
    assert "was refused" not in text or "already have a session" in text, text      # a refusal is only the duplicate
    assert "reload" not in text.lower() and "F5" not in text, text
    assert sorted(p.name for p in recipes_dir.rglob("*")) == before, "the import wrote into the templates folder"
    assert not list(recipes_dir.glob("*_imported_*")), "no recipe file of an import"


def test_the_export_records_the_seed_the_recipe_writes(loaded):
    """SEED-HOLDS-1 (ADR-104, Eve 2026-11-15): the plot of the dummy recipe writes `random_state: 0` on its jitter
    layer. HOME draws no seed: the export draws the plot with that number and records it as `recipe` in effective_run.yaml.
    No recipe is baked with the seeds any more (D-1311): the recipe copy of the session part is the recipe as it is. The edge cases
    (no seed written, a pin, two sessions, the reference pane) are in test_shiny_seed_places.py, which runs its own apps."""
    import yaml as _yaml

    pid = "phenotype_genome_length_fragmentation"
    _navigate_to_phenotype_plot(loaded)
    _open_export_panel(loaded)
    try:
        z = _download(loaded)
    finally:
        qc_tab = loaded.locator(".nav-link:has-text('Quality Control')")
        if qc_tab.count() > 0:
            qc_tab.first.click()
            _wait_shiny(loaded)
    run = _yaml.safe_load(z.read(next(n for n in z.namelist() if n.endswith("effective_run.yaml"))).decode())
    assert run["seeds_per_plot"][pid] == 0 and run["seed_source_per_plot"][pid] == "recipe"
    assert [(r["seed"], r["source"]) for r in run["seeds_per_layer"][pid]] == [(0, "recipe")]
    assert "seeds_added_to_recipe" not in run
    assert not any("reproducibility/" in n or "audit_recipe/" in n for n in z.namelist())


def _app_user_data() -> Path:
    """The user data folder of the app of this module: the one the fixture wrote in its deployment (this process's own bootloader reads the folder of the process's deployment)."""
    import os
    import yaml as _yaml
    return Path(_yaml.safe_load(Path(os.environ["SPARMVET_DEPLOYMENT"]).read_text(encoding="utf-8"))["locations"]["user_data"])


def _session_copies() -> list[Path]:
    """The data files the view reads: the copies its session holds in its own folder (W4b: the template's example data is copied in, D-0966, D-1034)."""
    from app.modules.app_root import app_folder
    return sorted(p for p in app_folder(_app_user_data(), "sessions").glob("s_*/data/*") if p.is_file())


def test_an_edit_of_the_template_data_after_the_session_was_made_does_not_block_the_export(loaded, _app_has_its_own_recipes_folder):
    """W4b (D-0966): the session reads its own copies of the example data, so an edit of the template's data files changes nothing of the session: the export is made."""
    data_copy = _data_copy_folder(_app_user_data())      # the listing of the app names this copy, never the shipped folder
    assert data_copy.is_dir() and data_copy != DATA_DIR.resolve()
    files = {f: f.read_bytes() for f in data_copy.rglob("*.tsv")}
    assert files and _session_copies(), "the session holds its copies of the example data"
    try:
        for f, original in files.items():
            f.write_bytes(original + b"\n")
        z = _download(loaded)
        assert "EXPORT_NOT_CREATED.txt" not in z.namelist()
    finally:
        for f, original in files.items():
            f.write_bytes(original)


def test_a_data_change_after_the_view_is_opened_blocks_the_export(loaded):
    """A file the view reads (a copy the session holds) changed after the view was opened: the export is refused (the key check, issue #10)."""
    files = {f: f.read_bytes() for f in _session_copies()}
    assert files, "no data file found to change"
    try:
        for f, original in files.items():
            f.write_bytes(original + b"\n")      # content changes, so the data hash changes
        z = _download(loaded)
        assert z.namelist() == ["EXPORT_NOT_CREATED.txt"]
        text = z.read("EXPORT_NOT_CREATED.txt").decode()
        assert "the data files" in text and "Reload the page" in text
    finally:
        for f, original in files.items():
            f.write_bytes(original)


def test_the_export_is_also_written_in_the_exports_folder_of_the_user_data_folder_and_is_the_file_of_the_download(loaded):
    """D-1095, D-1100: every export is also written to `<user data>/SPARMVET-VIZ_APP/exports/`, the browser download stays, and the two are the same bytes; the user is told where."""
    user_data = _app_user_data()
    exports = user_data / "SPARMVET-VIZ_APP" / "exports"
    before = set(exports.glob("*_autotest_results*.zip")) if exports.is_dir() else set()
    loaded.locator("#export_user_name").fill("autotest")
    with loaded.expect_download(timeout=120_000) as info:
        loaded.locator("#export_bundle_download").click()
    downloaded = Path(info.value.path()).read_bytes()
    _wait_shiny(loaded)
    new = sorted(set(exports.glob("*_autotest_results*.zip")) - before)
    assert new, f"no copy of the export in {exports}"
    assert new[-1].read_bytes() == downloaded, "the copy on the server is not the file the browser got"
    assert zipfile.ZipFile(new[-1]).testzip() is None
    assert not list(exports.glob(".*.tmp")), "no half-written file is left behind"
    expect(loaded.locator("#shiny-notification-panel")).to_contain_text("A copy of this export was also written", timeout=20_000)
