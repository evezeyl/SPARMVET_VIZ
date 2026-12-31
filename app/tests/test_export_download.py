"""A real export download from the running app (EXPORT-CHECK-1, partly automated).

Opens the app (qa app features), loads the dummy data analysis recipe, clicks the export button, unzips the bundle
and checks what the user is promised: the keys are recorded, the data files exist, and nothing
is refused. The refusal path (a file changed after the view was opened) is tested here too, by
changing a data file on disk after the view is open and restoring it afterwards.

The table files are those of the `from:` form: a `T1.tsv` for every table and a `T2_<id>.tsv` or `T3_<id>.tsv` for every named place with steps (`.claude/design/export_specification.md`); a plot has none.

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

from app.tests.browser_view import clear_notices, notices_said, open_export_panel, set_mode, set_view, wait_notice_said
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


RECIPE_ID = "1_test_data_ST22_dummy"
KEY = r"E-[0-9a-f]{32}\.rC-[0-9a-f]{32}\.dC-[0-9a-f]{32}"


def _recipe_graph():
    """The graph of the recipe the export is made from (read from the file, not from the app): its tables and its named places."""
    from utils.recipe_graph import build_graph
    from utils.recipe_loader import load_recipe
    raw, _ = load_recipe(str(Path("testing/recipes") / f"{RECIPE_ID}.yaml"))
    return build_graph(raw)


def _place_named(graph, node_id: str) -> str:
    """The name the export must give a place (D-1766), made from the recipe file: "T1: <table>", "T2: <ui_label> (of <table>)", "T3: <ui_label> (of <table>)"."""
    from utils.recipe_loader import load_recipe
    node = graph.node(node_id)
    if node.kind == "T1":
        raw, _ = load_recipe(str(Path("testing/recipes") / f"{RECIPE_ID}.yaml"))
        body = {**raw.get("data_schemas", {}), **raw.get("joins", {}), **raw.get("additional_datasets_schemas", {})}.get(node.table) or raw.get(node.table) or {}
        label = body.get("ui_label") or node.table
        plot_labels = {str(plot.get("ui_label")).casefold() for group in raw.get("analysis_groups", {}).values() for plot in (group.get("plots") or {}).values()}
        return f"T1: {label} (table)" if label.casefold() in plot_labels else f"T1: {label}"      # a plot of the same name: HOME says the kind
    return f"{node.kind}: {graph.place_entry(node_id).get('ui_label') or node.name} (of {node.table})"


def _written_places(graph=None) -> dict:
    """{place id: (table, kind)} of every named place the recipe writes with steps: only these have a file (D-1424: a place no recipe writes does not exist, and one with no steps equals the place it reads)."""
    graph = graph or _recipe_graph()
    return {graph.node(n).name: (graph.node(n).table, graph.node(n).kind) for n in graph.nodes() if graph.node(n).kind in ("T2", "T3") and graph.node(n).steps}


def _expected_table_files(graph=None) -> set[str]:
    """The table files the bundle must hold, as `<table>/<file>` (the bundle folder removed): a T1 for every table and join, and one file per named place with steps, named after the place."""
    graph = graph or _recipe_graph()
    files = {f"{table}/T1.tsv" for table in graph.collections()}
    files |= {f"{table}/{kind}_{place}.tsv" for place, (table, kind) in _written_places(graph).items()}
    return files


def _table_files(z: zipfile.ZipFile) -> dict:
    """{`<table>/<file>`: bytes} of every TSV table file of the bundle (the plots, the session part and the other files are not tables of the recipe)."""
    found = {}
    for n in z.namelist():
        parts = n.split("/", 2)
        if len(parts) == 3 and re.fullmatch(r"T[123](_[^/]+)?\.tsv", parts[2]) and not parts[1] == "session":
            found[f"{parts[1]}/{parts[2]}"] = z.read(n)
    return found


def _same_table(exported: bytes, table) -> None:
    """The exported file holds the table: the same columns, the same rows in the same order, compared as text (a TSV holds text)."""
    import polars as pl
    got = pl.read_csv(io.BytesIO(exported), separator="\t", infer_schema_length=0)
    want = pl.read_csv(io.BytesIO(table.write_csv(separator="\t").encode()), separator="\t", infer_schema_length=0)
    assert got.columns == want.columns, (got.columns, want.columns)
    assert got.equals(want), "the exported file is not the table of the app"


def _app_tables(places: list[str]):
    """The tables the app builds for a table's T1 and for named places, from the template of the recipe, by the orchestrator (what HOME shows): {name: collected frame}."""
    import shutil
    import tempfile
    from app.modules.orchestrator import DataOrchestrator
    from app.src.bootloader import bootloader as _bl
    from app.shared.build import tier1_path_for
    graph = _recipe_graph()
    work = Path(tempfile.mkdtemp(prefix="export_tables_"))
    try:
        orch = DataOrchestrator(Path(_bl.data_analysis_recipes_dir))
        keys = orch.compute_data_analysis_recipe_keys(RECIPE_ID)
        out = {}
        for place in places:
            node = next(n for n in graph.nodes() if graph.node(n).name == place and graph.node(n).kind in ("T1", "T2", "T3"))
            kind, table = graph.node(node).kind, graph.node(node).table
            orch.materialize_tier1(RECIPE_ID, table, tier1_path_for(work, RECIPE_ID, table), keys=keys)
            if kind == "T1":
                out[place] = orch.materialize_tier1(RECIPE_ID, table, tier1_path_for(work, RECIPE_ID, table), keys=keys).collect()
            elif kind == "T2":
                out[place] = orch.materialize_tier2(RECIPE_ID, place, tier1_path_for(work, RECIPE_ID, table), keys=keys).collect()
            else:
                out[place] = orch.materialize_tier3(RECIPE_ID, place, work, keys=keys).collect()
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)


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
    open_export_panel(page)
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
    graph = _recipe_graph()
    # the keys are those of the tables shown: a tier 1 key for every table, and the key of every named place the recipe writes (the key of the place it reads, then its own part:
    # s2 for a named T2, s2 and s3 for a named T3 on it); a place has no key of the old form `tier2_key`, and no key for a table that has no named place
    for table in graph.collections():
        assert re.search(rf"^  {re.escape(table)}: tier1_key={KEY}$", readme, re.M), f"no tier 1 key of {table} in the README"
    keys = {}
    for place, (table, kind) in _written_places(graph).items():
        found = re.search(rf"^  {re.escape(table)}: place {re.escape(place)}: key=({KEY}\.s2-[0-9a-f]{{32}}(\.s3-[0-9a-f]{{32}})?)$", readme, re.M)
        assert found, f"no key of the named place {place} of {table} in the README"
        assert (kind == "T3") == (found.group(2) is not None), f"the key of {place} has the parts of another tier"
        keys[place] = found.group(1)
    assert not re.search(r"tier2_key", readme), "the old key line `tier2_key` is gone: a key belongs to a named place"
    assert len(set(keys.values())) == len(keys), "two places with different steps share a key"
    assert len(re.findall(r": place [A-Za-z0-9_-]+: key=", readme)) == len(keys), "the README lists a place the recipe does not write"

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

    assert any(n.endswith("T1.tsv") for n in names)
    assert any("/plots/" in n and not n.endswith("_ERROR.txt") for n in names)
    errors = {n: z.read(n).decode() for n in names if n.endswith("_ERROR.txt")}
    assert not errors, errors


def test_a_table_with_named_places_has_a_file_and_a_key_for_each_and_the_files_hold_the_tables(loaded):
    """RECIPE-DATASET-TIER2-1 (issue 77), in the `from:` form: the joined table ResFinder_genes writes a named T2 `hits_by_gene_count` and a named T3 `hits_no_hit_labelled` on it, and the plot `amr_heatmap` reads
    the T3. The bundle holds a file for each, named after the place; the README names the same files and gives each place its key (a hash, the key of the place it reads and its own part);
    the Tiers line names T2 and T3; the report gives the keys; and each file holds the table the app builds for the place (not only its name)."""
    z = _download(loaded)
    names = z.namelist()
    files = _table_files(z)
    assert "ResFinder_genes/T2_hits_by_gene_count.tsv" in files and "ResFinder_genes/T3_hits_no_hit_labelled.tsv" in files, sorted(files)
    assert not any(n.endswith("/ResFinder_genes/T2_data.tsv") or "T3_data" in n for n in names), "the old names of the files (T2_data, T3_data_<plot>) are gone"
    readme = next(z.read(n).decode() for n in names if n.endswith("README.txt"))
    assert re.search(r"^Tiers +: T1, T2, T3", readme, re.M), "the Tiers line names T2 and T3 when their files are in the bundle (HOME-WALK F)"
    t2 = re.search(rf"^  ResFinder_genes: place hits_by_gene_count: key=({KEY}\.s2-[0-9a-f]{{32}})$", readme, re.M)
    t3 = re.search(rf"^  ResFinder_genes: place hits_no_hit_labelled: key=({KEY}\.s2-[0-9a-f]{{32}}\.s3-[0-9a-f]{{32}})$", readme, re.M)
    assert t2 and t3 and t3.group(1).startswith(t2.group(1) + "."), "the key of the named T3 is the key of the named T2 it reads and its own part"
    # the README tells the same names as the files: each file of the bundle is a line of "Tables and plots", and a plot says the file of the place it reads
    for member in ("T2_hits_by_gene_count.tsv", "T3_hits_no_hit_labelled.tsv"):
        assert re.search(rf"^    {re.escape(member)}  T[23]: ", readme, re.M), f"the README does not tell {member}"
    assert re.search(r"plot amr_heatmap \(.*\): picture ResFinder_genes/plots/amr_heatmap\.svg; reads T3: [^;]*; its table is ResFinder_genes/T3_hits_no_hit_labelled\.tsv", readme)
    qmd = next(z.read(n).decode() for n in names if n.endswith("report.qmd"))
    assert t2.group(1) in qmd and t3.group(1) in qmd, "the report gives the keys of the places"
    # the content of a file is the table of the app, for a named T2, a named T3 on it, and the T1 of its table
    tables = _app_tables(["hits_by_gene_count", "hits_no_hit_labelled"])
    _same_table(files["ResFinder_genes/T2_hits_by_gene_count.tsv"], tables["hits_by_gene_count"])
    _same_table(files["ResFinder_genes/T3_hits_no_hit_labelled.tsv"], tables["hits_no_hit_labelled"])
    assert "no AMR gene reported" in files["ResFinder_genes/T3_hits_no_hit_labelled.tsv"].decode(), "the T3 holds its own step (an empty gene named), not the table of the T2"
    assert "no AMR gene reported" not in files["ResFinder_genes/T2_hits_by_gene_count.tsv"].decode()
    assert files["ResFinder_genes/T2_hits_by_gene_count.tsv"] != files["ResFinder_genes/T3_hits_no_hit_labelled.tsv"]


def test_the_rerun_of_a_named_t2_equals_the_table_of_home(loaded, tmp_path, monkeypatch):
    """Export, import it (the re-run) and compare the re-run's named T2 `hits_by_gene_count` of
    ResFinder_genes with the table that HOME shows for the original recipe, and with the file the bundle holds for it."""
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
        home_t2 = home_orch.materialize_tier2(original_id, "hits_by_gene_count", work / "home.parquet",
                                              keys=home_keys) if home_orch.materialize_tier1(
            original_id, "ResFinder_genes", work / "home.parquet", keys=home_keys) is not None else None
        home_df = home_t2.collect()
        register = sm.read_register(session_id)
        re_orch = DataOrchestrator(recipes_dir, copy_opener=CopyOpener(sm), intake_dir=sm.new_intake_dir())
        sm.follow_session_data(re_orch, original_id, register)
        re_orch.set_recipe_run(original_id, sm.run_of_session(register))      # the order HOME's sync uses
        re_keys = re_orch.compute_data_analysis_recipe_keys(original_id)
        re_orch.materialize_tier1(original_id, "ResFinder_genes", work / "re.parquet", keys=re_keys)
        re_df = re_orch.materialize_tier2(original_id, "hits_by_gene_count", work / "re.parquet", keys=re_keys).collect()
        assert "total_gene_count" in home_df.columns
        assert re_df.columns == home_df.columns
        assert re_df.equals(home_df), "the re-run's named T2 differs from HOME's table"
        _same_table(z.read(next(n for n in z.namelist() if n.endswith("/ResFinder_genes/T2_hits_by_gene_count.tsv"))), home_df)      # and the file of the bundle is that table
    finally:
        shutil.rmtree(work, ignore_errors=True)


def test_the_bundle_has_no_audited_content_when_no_step_was_audited(loaded):
    """The mode starts on Exploration and the data choice on its first place. The bundle holds a T1 file for every table and a file for every named place that has steps, named after the
    place (D-1424, slice S6); no plot has a table file of its own. Nothing is audited: no audited table file, no filter trace, no audit step in the record. The README tells every
    file and the place each plot reads; a table no plot reads and a named T3 are told in the report with the plots that read them ("no plot" for none)."""
    archive = _download(loaded)
    names = archive.namelist()
    graph = _recipe_graph()
    files = _table_files(archive)
    assert set(files) == _expected_table_files(graph), (sorted(set(files) ^ _expected_table_files(graph)))
    assert not any(f.endswith("_audited.tsv") for f in files) and not any("_audited" in n or "audit_recipe/" in n for n in names)
    assert not any(n.endswith("FILTERS.txt") for n in names)
    readme = archive.read(next(n for n in names if n.endswith("/README.txt"))).decode()
    for member in files:                       # the README tells the same names as the files
        table, name = member.split("/")
        assert re.search(rf"^  {re.escape(table)}/$", readme, re.M) and re.search(rf"^    {re.escape(name)}  T[123]: ", readme, re.M), member
    for plot in graph.plots():                 # and each plot names the file of the place it reads (a plot has no file of its own)
        read = graph.plot_from(plot)
        kind, place = read.split(":", 1)
        table = graph.node(read).table
        member = f"{table}/T1.tsv" if kind == "T1" else f"{table}/{kind}_{place}.tsv"
        assert re.search(rf"plot {re.escape(plot)} \(.*\): picture .*; reads {re.escape(_place_named(graph, read))}; its table is {re.escape(member)}", readme), plot
    assert "Audit steps, each at the place it is written" not in readme
    # an unread place is told: every table no plot reads and every named T3 that has a file is a section of the report with its readers, "no plot" when there are none
    qmd = archive.read(next(n for n in names if n.endswith("report.qmd"))).decode()
    read_tables = {graph.plot_table(p) for p in graph.plots()}
    unread = [t for t in graph.collections() if t not in read_tables]
    assert unread, "the recipe has tables no plot reads"
    for table in unread:
        assert re.search(rf"\*Table file: `[^`]*{re.escape(table)}/T1\.tsv`[^\n]*\n\*Read by: no plot\*", qmd), f"the report does not say that no plot reads {table}"
    for place, (table, kind) in _written_places(graph).items():
        if kind == "T3":
            assert re.search(rf"\*Table file: `[^`]*{re.escape(table)}/T3_{re.escape(place)}\.tsv`[^\n]*\n(\*Why: [^\n]*\n)?\*Read by: [^\n]*\*", qmd), f"the report does not tell the named T3 {place}"
    assert len(re.findall(r"\*Read by: no plot\*", qmd)) == len(unread)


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
        open_export_panel(loaded)
        after = _download(loaded)
        names = after.namelist()
        assert not any(n.endswith("FILTERS.txt") for n in names), "exploration filters were written to the bundle"
        assert set(_table_files(after)) == _expected_table_files(), "the table files depend on the view or on an exploration filter"
        assert _table_files(after) == _table_files(before), "an exploration filter changed the content of a table file"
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
    clear_notices(loaded)       # the line stays 10 s and the app can work longer than that: what was said is read from a record, not from the screen
    loaded.locator("#import_bundle_upload").set_input_files(str(bundle_path))
    loaded.wait_for_function(
        "() => window.__seenNotices.some(t => t.includes('Imported as a session') || t.includes('already have a session') || t.includes('was refused'))",
        timeout=60_000,
    )
    _wait_shiny(loaded)
    text = " ".join(notices_said(loaded, ""))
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
    open_export_panel(loaded)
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
    clear_notices(loaded)       # the line about the copy stays 10 s: it is read from a record, so that a busy page cannot take it away before the test looks
    with loaded.expect_download(timeout=120_000) as info:
        loaded.locator("#export_bundle_download").click()
    downloaded = Path(info.value.path()).read_bytes()
    _wait_shiny(loaded)
    new = sorted(set(exports.glob("*_autotest_results*.zip")) - before)
    assert new, f"no copy of the export in {exports}"
    assert new[-1].read_bytes() == downloaded, "the copy on the server is not the file the browser got"
    assert zipfile.ZipFile(new[-1]).testzip() is None
    assert not list(exports.glob(".*.tmp")), "no half-written file is left behind"
    wait_notice_said(loaded, "A copy of this export was also written")
