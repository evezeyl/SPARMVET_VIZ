"""`DataOrchestrator.recipe_file` is the ONE authority for which recipe file a view runs (slice W2; D-0954, D-0975; it was S6b's for a restored session).

Every view of HOME runs the session's flat copy of its template, so no reader may open the template on disk: only the opener of the copy (`recipe_copy.CopyOpener`) reads it, to import it. This test reads the source of `app/` (no import, no run) and
fails when a file other than the ones listed builds the path of a recipe by itself or loads a recipe from a path that did not come from `recipe_file`.

Why a reading of the source and not only behaviour tests: a reader that was missed gives a right answer while no session runs on a copy, so only a test that looks at the source can see it.
BLUEPRINT (`app/blueprint/`): a load is accepted only from the draft session's `recipe_file` attribute (the draft session is the authority for the draft's file, D-1137; `app/blueprint` cannot reach the orchestrator, import boundary rule 1).
Each allowed place has its reason; adding a place here is a decision to be argued in the review, not a way to make the test pass.

Mutation index: M9 `audit_view.py` builds the path from `data_analysis_recipes_dir` again -> test_no_reader_builds_the_path_of_a_recipe_itself;
M10 a reader asks `recipe_disk_file` (the template) -> test_only_the_opener_reads_the_template_on_disk;
M11 `recipe_file` returns the template while the view has an opener -> test_every_reader_of_a_view_reads_the_sessions_copy;
M12 `session_handlers.py` builds `session_manager.root / session_id` again -> test_no_reader_builds_the_folder_of_a_session_itself (W4a)

W4a (D-1034): the files of a session (its copy of the template, its data copies) are in its own folder; `SessionManager.folder_of` is the ONE place that names it, and `session_data`
the one place that names a copy inside it (`path_in`, `copy_rel`). No reader builds a session's folder itself, and the shared store `data_hashed/` and the run folder `recipe_copies/` are
named nowhere any more.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_file_authority.py -q
"""
from __future__ import annotations

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[1]

# files that may name the recipes folder, with the reason
FOLDER_ALLOWED = {
    "modules/orchestrator.py": "defines recipe_file and recipe_disk_file",
    "src/bootloader.py": "finds the recipes on disk at start (the gate of the recipes on disk)",
    "src/server.py": "hands the folder to the orchestrator it makes",
}
# `get_location("data_analysis_recipes")` is the same folder: allowed where the folder (not a recipe file of a view) is the point
LOCATION_ALLOWED = {
    "src/bootloader.py", "src/server.py", "handlers/home_theater.py",
}
# `load_data_analysis_recipe(<argument>)`: the argument must come from `recipe_file` / `run`, except in these places (the recipe on disk is the point there)
LOAD_ALLOWED = {
    "handlers/home_theater.py": "the slots of the plots at start, from every recipe on disk (the copy's own plots are added by `_plot_slots_follow_recipe`)",
    "modules/recipe_copy.py": "imports the template ONCE into a session (the opener of the copy, W2), and reads the signature of its files",
    "modules/session_manager.py": "the hash of a recipe path it is handed",
    "modules/data_analysis_recipe_validator.py": "validates a path it is handed (BLUEPRINT's Validate and the gate)",
    "src/bootloader.py": "the gate of the recipes on disk",
    "handlers/recipe_gate_handlers.py": "`load` is a parameter: it loads `orchestrator.recipe_file` (the session's copy)",
    "modules/gallery_examples.py": "the Gallery examples are not recipes of a view",
}


def _sources():
    for path in sorted(APP.rglob("*.py")):
        rel = path.relative_to(APP).as_posix()
        if rel.startswith("tests/") or "/tests/" in rel:
            continue
        yield rel, path.read_text(encoding="utf-8").splitlines()


def _code(line: str) -> str:
    return line.split("#", 1)[0]


def test_no_reader_builds_the_path_of_a_recipe_itself():
    bad = []
    for rel, lines in _sources():
        if rel in FOLDER_ALLOWED:
            continue
        for number, line in enumerate(lines, 1):
            code = _code(line)
            if "data_analysis_recipes_dir" in code:                       # MUTATION M9 fails here
                bad.append(f"app/{rel}:{number}: {line.strip()}")
    assert not bad, "a reader opens the recipe on disk while a session may run on its copy; ask `orchestrator.recipe_file(recipe_id)`:\n" + "\n".join(bad)


def test_no_reader_names_the_recipes_folder_by_location():
    bad = []
    for rel, lines in _sources():
        if rel in LOCATION_ALLOWED:
            continue
        for number, line in enumerate(lines, 1):
            if re.search(r'get_location\("data_analysis_recipes"\)', _code(line)):
                bad.append(f"app/{rel}:{number}: {line.strip()}")
    assert not bad, "\n".join(bad)


# the path may be followed by `require_plot=False`: a draft with no plot yet is loaded for the preview (BP-S18, design 4); the path still comes from the draft session
BLUEPRINT_SESSION_FILE = re.compile(r"^(self\.)?session\.recipe_file(\s*,\s*require_plot=(True|False))?$")


def _bad_loads(sources):
    bad = []
    pattern = re.compile(r"(?<![A-Za-z_])load_data_analysis_recipe\(([^)]*)\)")
    for rel, lines in sources:
        if rel in LOAD_ALLOWED:
            continue
        for number, line in enumerate(lines, 1):
            code = _code(line)
            if "def load_data_analysis_recipe" in code or "import " in code:
                continue
            for argument in pattern.findall(code):
                if rel.startswith("blueprint/"):
                    came_from_recipe_file = bool(BLUEPRINT_SESSION_FILE.match(argument.strip()))
                else:
                    came_from_recipe_file = "recipe_file(" in argument or (rel == "modules/orchestrator.py" and argument.strip() in {"data_analysis_recipe_path", "path"})
                if not came_from_recipe_file:
                    bad.append(f"app/{rel}:{number}: {line.strip()}")
    return bad


def test_every_load_of_a_recipe_takes_its_path_from_recipe_file():
    bad = _bad_loads(_sources())
    assert not bad, "\n".join(bad)


def test_blueprint_loads_only_from_its_session_recipe_file():
    ok = [("blueprint/x.py", ["loaded = load_data_analysis_recipe(self.session.recipe_file)", "a = load_data_analysis_recipe(session.recipe_file)",
                                 "b = load_data_analysis_recipe(self.session.recipe_file, require_plot=False)"])]
    assert _bad_loads(ok) == []
    for planted in ("load_data_analysis_recipe(some_path)", "load_data_analysis_recipe(self.recipe_file)", "load_data_analysis_recipe(recipe_file(rid))",
                    "load_data_analysis_recipe(some_path, require_plot=False)"):
        assert len(_bad_loads([("blueprint/x.py", [planted])])) == 1, planted
    assert len(_bad_loads([("handlers/x.py", ["load_data_analysis_recipe(self.session.recipe_file)"])])) == 1


def test_the_orchestrator_has_no_other_way_to_a_recipe_file():
    text = (APP / "modules" / "orchestrator.py").read_text(encoding="utf-8")
    assert text.count("data_analysis_recipes_dir /") == 2, "only recipe_file and recipe_disk_file build the path"


def test_only_the_opener_reads_the_template_on_disk():
    """W2: `recipe_disk_file` (the template) is asked only by the opener of the session's copy; every other reader asks `recipe_file` (the copy)."""
    bad = []
    for rel, lines in _sources():
        if rel in {"modules/orchestrator.py", "modules/recipe_copy.py"}:
            continue
        for number, line in enumerate(lines, 1):
            if "recipe_disk_file(" in _code(line):                                                  # MUTATION M10 fails here
                bad.append(f"app/{rel}:{number}: {line.strip()}")
    assert not bad, "a reader opens the template while the view runs the session's copy:\n" + "\n".join(bad)


def test_every_reader_of_a_view_reads_the_sessions_copy(tmp_path):
    """Behaviour (e): a view with the opener (as `server.py` makes it) names the copy to every reader: the recipe file, the keys, the schemas, the files it reads."""
    import shutil
    from app.modules import recipe_copy as rc
    from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe
    from app.modules.orchestrator import DataOrchestrator
    from app.shared.build import schemas_of
    from app.modules.session_manager import SessionManager
    root = APP.parent
    recipes = tmp_path / "recipes"
    recipes.mkdir()
    demo = "1_test_data_ST22_dummy"
    shutil.copy(root / "testing" / "recipes" / f"{demo}.yaml", recipes / f"{demo}.yaml")
    shutil.copytree(root / "testing" / "recipes" / demo, recipes / demo)
    clear_data_analysis_recipe_cache()
    view = DataOrchestrator(recipes, copy_opener=rc.CopyOpener(SessionManager(tmp_path / "user")))
    path = view.recipe_file(demo)
    assert path != recipes / f"{demo}.yaml" and path == view.recipe_run(demo).path                    # MUTATION M11 fails here
    assert view.run_path(demo) == str(path)
    assert view.compute_data_analysis_recipe_keys(demo).data_analysis_recipe_sha256 == view.recipe_run(demo).sha256
    assert view.dataset_schemas(demo) == schemas_of(load_data_analysis_recipe(path).raw)
    assert view.get_source_files(demo) == view.source_files_of_raw(demo, load_data_analysis_recipe(recipes / f"{demo}.yaml").raw)
    clear_data_analysis_recipe_cache()


# W4a (D-1034): files that may build the folder of a session from the sessions folder (`<sessions>/<session id>`), with the reason
SESSION_FOLDER_ALLOWED = {
    "modules/session_manager.py": "defines folder_of (and session_dir, the folder made for a new register or a zip)",
    "modules/session_import.py": "the writer of an import: it stores a zip under the key the zip names, which folder_of refuses when the key is not a session id (a zip of an older kind)",
}


def test_no_reader_builds_the_folder_of_a_session_itself():
    bad = []
    for rel, lines in _sources():
        if rel in SESSION_FOLDER_ALLOWED:
            continue
        for number, line in enumerate(lines, 1):
            code = _code(line)
            if re.search(r"\.root\s*/", code) or re.search(r'app_folder\([^)]*"sessions"\)', code):          # MUTATION M12 fails here
                bad.append(f"app/{rel}:{number}: {line.strip()}")
    assert not bad, "a reader builds the folder of a session itself; ask `session_manager.folder_of(session_id)`:\n" + "\n".join(bad)


def test_the_shared_store_and_the_run_folder_are_named_nowhere():
    bad = []
    for rel, lines in _sources():
        for number, line in enumerate(lines, 1):
            if re.search(r'["\'](data_hashed|recipe_copies)["\'/]', _code(line)):
                bad.append(f"app/{rel}:{number}: {line.strip()}")
    assert not bad, "the shared store and the run folder are gone (D-1034):\n" + "\n".join(bad)


# D-1548: the recipe upload handler is deleted (no control reached it). Only these files may read an uploaded file's `datapath`; each is a decided way in.
UPLOAD_READERS_ALLOWED = {
    "blueprint/screen.py": "BLUEPRINT's own uploads (a draft's files)",
    "handlers/session_handlers.py": "the import of a session zip or an export bundle (ONE reader: session_import)",
    "handlers/data_import_handlers.py": "HOME's Data Import (data and metadata files of the open recipe)",
    "handlers/test_lab_handlers.py": "TEST_LAB tools (read the user's files, write only downloads)",
    "testlab/outdated.py": "TEST_LAB: the path of an upload is compared as text to see whether a setting changed since the download was made; no file is opened",
    "testlab/choices.py": "TEST_LAB tools: the right panel reads the header of a file the user added to name its columns; nothing is written",
    "testlab/screen.py": "TEST_LAB's screen 'Prepare and check files': it reads the files the user adds and writes working copies into its own folder (testlab_work) and the downloads; the shared file check (app/shared/file_check.py check_file) needs a recipe, so it does not fit here (the same kind as handlers/test_lab_handlers.py)",
}


def test_no_code_reads_an_upload_outside_the_decided_ways():
    """A new upload handler (the kind that copied a recipe into the recipe folder) must be argued here, not slip in."""
    bad = []
    for rel, lines in _sources():
        if rel in UPLOAD_READERS_ALLOWED:
            continue
        for number, line in enumerate(lines, 1):
            if re.search(r"""\[\s*["']datapath["']\s*\]""", _code(line)):
                bad.append(f"app/{rel}:{number}: {line.strip()}")
    assert not bad, "an upload is read outside the decided ways (D-1548); decide it first:\n" + "\n".join(bad)


def test_the_deleted_recipe_upload_handler_stays_deleted():
    assert not (APP / "handlers" / "ingestion_handlers.py").exists()
    for rel, lines in _sources():
        for number, line in enumerate(lines, 1):
            assert not re.search(r"\b(btn_ingest|file_ingest)\b", _code(line)), f"app/{rel}:{number}"
