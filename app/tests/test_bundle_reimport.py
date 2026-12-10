"""A bundle exported from a session (which runs its own flat copy of the template, W2) is re-imported without a recipe mismatch.

The real download generator is run headless with the reproducibility part ticked on a world whose orchestrator has the real `CopyOpener` (as `server.py` makes it), so the
recorded recipe hash is the hash of the session's flat copy. The import then looks for the template by id on the importing machine and compares the CONTENT (the template
flattened, comments and `!include` layout ignored, the id ignored: D-0979), never the hash of the template's file set.

Mutation index (each seen failing): MUTATION R1 `_verify` compares the file-set hash of the local template again.

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\n' ':') ./.venv/bin/python -m pytest app/tests/test_bundle_reimport.py -q
"""
import io
import zipfile

import pytest
import yaml

from app.modules.bundle_importer import import_bundle
from app.modules.cache_keys import clear_data_analysis_recipe_cache
from app.modules import example_data_use as edu
from app.modules.orchestrator import DataOrchestrator
from app.modules.recipe_copy import CopyOpener
from app.modules.session_data import session_intake
from app.modules.session_manager import SessionManager, data_source_of, files_now
from app.tests.test_bundle_importer import _FakeBootloader, _rewrite_effective_run
from app.tests.test_cache_chain import World
from app.tests.test_export_download_path import _download_function, _run


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _bundle(root, monkeypatch):
    world = World(root)
    manager = SessionManager(world.root / "user")
    view = DataOrchestrator(world.data_analysis_recipes_dir, copy_opener=CopyOpener(manager), intake_dir=manager.new_intake_dir(), example_base=world.data_dir)
    edu.take_example_data(view, "tiny")                    # "Continue" on the example data: the session's own copies
    register = manager.ensure_register("tiny", files_now(view, "tiny"), copy=view.recipe_run("tiny"), source=data_source_of(view, "tiny"),
                                       intake=session_intake(view.session_files("tiny")) or None)
    manager.follow_session_data(view, "tiny", register)
    view.set_recipe_run("tiny", manager.run_of_session(register))      # as HOME's sync does
    world.orch = view
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, extra_values={"export_include_reproducibility": True}))
    assert len(yielded) == 1
    names = zipfile.ZipFile(io.BytesIO(yielded[0])).namelist()
    assert "EXPORT_NOT_CREATED.txt" not in names, names
    assert any("data_analysis_recipes_reproducibility/" in n and n.endswith(".yaml") for n in names)
    return world, yielded[0]


def _importer(tmp_path, world, available=True, name="importer"):
    root = tmp_path / name
    (root / "raw").mkdir(parents=True)
    (root / "recipes").mkdir()
    return _FakeBootloader(recipes_dir=root / "recipes", user_data_dir=root / "user",
                           available={"tiny": world.data_analysis_recipes_dir / "tiny.yaml"} if available else {})


def test_the_export_of_a_session_reimports_with_the_recipe_leg_matching(tmp_path, monkeypatch):
    world, zb = _bundle(tmp_path / "w", monkeypatch)
    result = import_bundle(zb, bootloader=_importer(tmp_path, world))
    assert result.legs["recipe"].status == "match", result.legs["recipe"]
    assert result.legs["data"].status == "match"


def test_the_same_bundle_reimports_twice_into_the_same_user_folder(tmp_path, monkeypatch):
    world, zb = _bundle(tmp_path / "w", monkeypatch)
    bl = _importer(tmp_path, world)
    first = import_bundle(zb, bootloader=bl)
    second = import_bundle(zb, bootloader=bl)
    assert first.legs["recipe"].status == second.legs["recipe"].status == "match"


def test_a_comment_only_difference_in_the_local_template_still_matches(tmp_path, monkeypatch):
    world, zb = _bundle(tmp_path / "w", monkeypatch)
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    path.write_text("# a comment that changes the bytes, not the recipe\n" + path.read_text())
    clear_data_analysis_recipe_cache()
    assert import_bundle(zb, bootloader=_importer(tmp_path, world)).legs["recipe"].status == "match"


def test_a_real_change_of_the_local_template_is_a_mismatch(tmp_path, monkeypatch):
    world, zb = _bundle(tmp_path / "w", monkeypatch)
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    path.write_text(path.read_text().replace("ui_label: Tiny", "ui_label: Tiny changed"))
    clear_data_analysis_recipe_cache()
    assert import_bundle(zb, bootloader=_importer(tmp_path, world)).legs["recipe"].status == "mismatch"


def test_a_recorded_hash_that_was_changed_is_a_mismatch(tmp_path, monkeypatch):
    world, zb = _bundle(tmp_path / "w", monkeypatch)
    with zipfile.ZipFile(io.BytesIO(zb)) as z:
        run = yaml.safe_load(z.read(next(n for n in z.namelist() if n.endswith("effective_run.yaml"))))
    run["recipe_run"]["copy_content_sha256"] = "0" * 64
    result = import_bundle(_rewrite_effective_run(zb, run), bootloader=_importer(tmp_path, world))
    assert result.legs["recipe"].status == "mismatch"


def test_the_bundle_of_a_template_with_another_id_but_the_same_content_matches(tmp_path, monkeypatch):
    world, zb = _bundle(tmp_path / "w", monkeypatch)
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    path.write_text(path.read_text().replace("id: tiny", "id: tiny_other", 1))
    clear_data_analysis_recipe_cache()
    assert import_bundle(zb, bootloader=_importer(tmp_path, world)).legs["recipe"].status == "match"


def test_no_local_template_is_not_checked(tmp_path, monkeypatch):
    world, zb = _bundle(tmp_path / "w", monkeypatch)
    assert import_bundle(zb, bootloader=_importer(tmp_path, world, available=False)).legs["recipe"].status == "not_checked"


# -- the shipped demo recipes, on their real example data -------------------------------------------------------------------------

import os
import shutil
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
DEMO_DATA = Path("/home/evezeyl/Documents/Insync/gdrive/OBSWORK/20_GITS/SPARMVET_VIZ/USER_DIRECTORY/demo_data/converted")


def _real_world(tmp_path, recipe_id, listing, base):
    """A copy of a shipped template (and its folder) with the example-data file `listing` ({table: absolute path}); the same real parts as `_bundle`."""
    recipes = tmp_path / "recipes"
    recipes.mkdir(parents=True)
    shutil.copy(ROOT / "testing" / "recipes" / f"{recipe_id}.yaml", recipes / f"{recipe_id}.yaml")
    if (ROOT / "testing" / "recipes" / recipe_id).is_dir():
        shutil.copytree(ROOT / "testing" / "recipes" / recipe_id, recipes / recipe_id)
    (recipes / f"{recipe_id}.data.yaml").write_text(
        yaml.safe_dump({"recipe_id": recipe_id, "tables": {t: {"path": os.path.relpath(p, base)} for t, p in listing.items()}}), encoding="utf-8")
    return recipes


def _real_bundle(tmp_path, monkeypatch, recipe_id, listing, base=ROOT):
    recipes = _real_world(tmp_path / "w", recipe_id, listing, base)
    (tmp_path / "w" / "user").mkdir(exist_ok=True)
    manager = SessionManager(tmp_path / "w" / "user")
    view = DataOrchestrator(recipes, copy_opener=CopyOpener(manager), intake_dir=manager.new_intake_dir(), example_base=base)
    edu.take_example_data(view, recipe_id)
    register = manager.ensure_register(recipe_id, files_now(view, recipe_id), copy=view.recipe_run(recipe_id), source=data_source_of(view, recipe_id),
                                       intake=session_intake(view.session_files(recipe_id)) or None)
    manager.follow_session_data(view, recipe_id, register)
    view.set_recipe_run(recipe_id, manager.run_of_session(register))
    world = SimpleNamespace(root=tmp_path / "w", orch=view, data_analysis_recipes_dir=recipes)
    keys = view.compute_data_analysis_recipe_keys(recipe_id)
    from app.tests import test_export_download_path as dp

    class _Boot(dp._Bootloader):
        def __init__(self, w):
            super().__init__(w)
            self.available_data_analysis_recipes = {recipe_id: recipes / f"{recipe_id}.yaml"}
        def get_default_data_analysis_recipe(self):
            return recipe_id
    monkeypatch.setattr(dp, "_Bootloader", _Boot)
    from app.handlers import export_handlers
    from shiny import reactive, render, ui
    import polars as pl
    from app.shared.engines import PlotEngines
    from app.modules.cache_keys import load_data_analysis_recipe
    captured = {}
    monkeypatch.setattr(render, "download", lambda filename=None, **k: (lambda fn: captured.setdefault("fn", fn)))
    monkeypatch.setattr(reactive, "Effect", lambda fn: fn)
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(reactive, "effect", lambda fn=None, **k: fn if fn is not None else (lambda f: f))
    monkeypatch.setattr(ui, "notification_show", lambda *a, **k: None)
    cfg = load_data_analysis_recipe(view.recipe_file(recipe_id)).config
    values = {"export_user_name": "test", "export_preset": "web", "export_plot_format": "png", "export_include_reproducibility": True}
    export_handlers.define_export_server(
        SimpleNamespace(import_bundle_upload=None, export_field_change=None), lambda fn: fn, None,
        bootloader=_Boot(world), orchestrator=view, viz_factory=PlotEngines(), current_app_features=SimpleNamespace(get=lambda: "qa"),
        active_cfg=lambda: cfg, tier1_anchor=lambda: pl.DataFrame().lazy(), home_state=None, screen_view=lambda: "Exploration mode, data view T3",
        safe_input=lambda _i, key, default: default if values.get(key) is None else values[key], view_keys=lambda: keys)
    out = _run(captured["fn"])
    names = zipfile.ZipFile(io.BytesIO(out[0])).namelist()
    assert "EXPORT_NOT_CREATED.txt" not in names, names
    return world, out[0], recipes


def _real_import(tmp_path, recipe_id, recipes, zb):
    root = tmp_path / "importer"
    (root / "raw").mkdir(parents=True)
    (root / "recipes").mkdir()
    bl = _FakeBootloader(recipes_dir=root / "recipes", user_data_dir=root / "user",
                         available={recipe_id: recipes / f"{recipe_id}.yaml"})
    return import_bundle(zb, bootloader=bl)


def _cgmlst(size):
    files = sorted((DEMO_DATA / size).glob("*.tsv"))
    if len(files) != 2:
        pytest.skip(f"demo data {size} not present")
    return {"hamming": next(f for f in files if "hamming" in f.name), "additional_information": next(f for f in files if "additional" in f.name)}


@pytest.mark.parametrize("size", ["small", "large"])
def test_the_cgmlst_demo_bundle_reimports_with_every_leg_that_can_be_checked_matching(tmp_path, monkeypatch, size):
    world, zb, recipes = _real_bundle(tmp_path, monkeypatch, "cgmlst_hamming", _cgmlst(size), base=DEMO_DATA)
    result = _real_import(tmp_path, "cgmlst_hamming", recipes, zb)
    assert result.legs["recipe"].status == "match", result.legs["recipe"]
    assert result.legs["data"].status == "match", result.legs["data"]


def test_the_st22_demo_bundle_reimports_with_the_recipe_leg_matching(tmp_path, monkeypatch):
    from utils.example_data import read_example_data
    shipped = read_example_data(ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy.data.yaml", "1_test_data_ST22_dummy", base=ROOT)
    listing = {t: e.path for t, e in shipped.entries.items()}
    world, zb, recipes = _real_bundle(tmp_path, monkeypatch, "1_test_data_ST22_dummy", listing)
    result = _real_import(tmp_path, "1_test_data_ST22_dummy", recipes, zb)
    assert result.legs["recipe"].status == "match", result.legs["recipe"]
    assert result.legs["data"].status == "match", result.legs["data"]
