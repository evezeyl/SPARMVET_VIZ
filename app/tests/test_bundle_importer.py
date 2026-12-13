"""Tests for app/modules/bundle_importer.py (ADR-097, #48/REPRO-IMPORT-1).

Builds a tiny, real recipe on disk (same minimal shape test_cache_keys.py uses), runs it
through the real bake_place_steps() recipe baking, zips it exactly as export_handlers.py
does, then feeds that zip into import_bundle() against a fake bootloader pointed at a
temp "deployment". No Shiny involved — bundle_importer.py is pure (Two-Category Law).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_bundle_importer.py -q
"""
import io
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

from app.modules.app_root import app_folder
from app.modules.bundle_importer import BundleImportError, import_bundle, read_effective_run
from utils.table_keys import clear_data_analysis_recipe_cache, engine_fingerprint, load_data_analysis_recipe
from app.modules.session_manager import SessionManager
from app.modules.audit_places import bake_place_steps
from utils.declared_plans import declared_plan_book
from utils.recipe_graph import build_graph


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _make_recipe(root: Path, recipe_id: str, data_path: Path) -> Path:
    """A minimal, real recipe — same shape as test_cache_keys.py's make_data_analysis_recipe."""
    entry = root / f"{recipe_id}.yaml"
    entry.write_text(f"""id: {recipe_id}
spec_version: 1
info: {{ui_label: Tiny}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  T:
    ui_label: T
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: T_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: Categorical, ui_label: Sample, is_entity_id: true}}
      group: {{original_name: group, type: Categorical, ui_label: Group}}
    tier1: {{steps: []}}
    tier2: {{steps: []}}
joins:
  C:
    ui_label: C
    ingredients:
      - dataset_id: T
    tier1: {{steps: []}}
    tier2: {{steps: []}}
analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P
        target_dataset: C
        mapping: {{x: group}}
        layers:
          - name: geom_bar
            params: {{}}
""")
    return entry


from app.modules.app_versions import current_versions


class _FakeBootloader:
    def __init__(self, *, recipes_dir: Path, user_data_dir: Path,
                 available: dict[str, Path] | None = None):
        self.data_analysis_recipes_dir = recipes_dir
        self._user_data_dir = user_data_dir
        self.available_data_analysis_recipes = available or {}

    def get_session_import_limits(self):
        from app.modules.session_manager import SessionImportLimits
        return SessionImportLimits.default()

    def get_location(self, key: str) -> Path:
        return {"user_data": self._user_data_dir}[key]

    def get_app_folder(self, key: str) -> Path:
        return app_folder(self._user_data_dir, key)


def _build_bundle(tmp_path: Path, *, recipe_id="tiny", tamper_data=False,
                   ) -> tuple[bytes, dict, Path]:
    """Build a real Mode 2 bundle zip in memory. Returns (zip_bytes, effective_run, original_recipe_path)."""
    src_dir = tmp_path / "source"
    data_path = src_dir / "T.tsv"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_text("sample_id\tgroup\nS1\tA\nS2\tB\n")

    original_recipe_path = _make_recipe(src_dir, recipe_id, data_path)
    loaded = load_data_analysis_recipe(original_recipe_path)

    mode2_cfg = bake_place_steps(loaded.raw, [], declared_plan_book(build_graph(loaded.raw)))

    data_bytes = data_path.read_bytes()
    if tamper_data:
        data_bytes += b"\nTAMPERED\n"

    sm = SessionManager(tmp_path / "user_data")
    data_batch_hash = sm.compute_data_batch_hash({"T": data_path})

    effective_run = {
        "generated": datetime.now(timezone.utc).isoformat(),
        "data_analysis_recipe_sha256": loaded.data_analysis_recipe_sha256,
        "data_batch_hash": data_batch_hash,
        "audit_steps_sha256": "0" * 64,
        "engine_fingerprint": engine_fingerprint(),
        "containerized": False,
        "image_ref": None,
        "uv_lock_sha256": None,
        "git_commit": "n/a",
        "release_version": "n/a",
        "software_versions": {"python": "3.14", **{k: v for k, v in current_versions().items() if k != "git_commit"}},
        "data_source_paths": {"T": str(data_path)},
        "seeds_per_plot": {},
    }

    buf = io.BytesIO()
    bundle_dir = "20261109_120000_autotest"
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{bundle_dir}/effective_run.yaml", yaml.safe_dump(effective_run, sort_keys=False))
        zf.writestr(
            f"{bundle_dir}/data_analysis_recipes_reproducibility/{recipe_id}.yaml",
            yaml.safe_dump(mode2_cfg, sort_keys=False, allow_unicode=True),
        )
        zf.writestr(f"{bundle_dir}/data_reproducibility/T.tsv", data_bytes)
    return buf.getvalue(), effective_run, original_recipe_path


def _rewrite_effective_run(zip_bytes: bytes, run: dict) -> bytes:
    """The same bundle with another effective_run.yaml."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.endswith("effective_run.yaml"):
                data = yaml.safe_dump(run, sort_keys=False).encode()
            zout.writestr(item.filename, data)
    return out.getvalue()


def _fresh_bootloader(tmp_path: Path, **kw) -> _FakeBootloader:
    recipes_dir = tmp_path / "recipes"
    recipes_dir.mkdir(parents=True, exist_ok=True)
    (tmp_path / "raw_data").mkdir(exist_ok=True)       # a folder of data files lying next to the importer: nothing may read it
    return _FakeBootloader(
        recipes_dir=recipes_dir,
        user_data_dir=tmp_path / "user_data",
        **kw,
    )


# ---------------------------------------------------------------------------

def test_missing_effective_run_raises(tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("bundle/README.txt", "nothing here")
    with pytest.raises(BundleImportError, match="effective_run.yaml"):
        import_bundle(buf.getvalue(), bootloader=_fresh_bootloader(tmp_path))


def test_mode1_only_bundle_refuses_with_a_clear_reason(tmp_path):
    """A bundle exported without the reproducibility checkbox has no recipe to import."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("bundle/effective_run.yaml", yaml.safe_dump({"data_batch_hash": "x"}))
    with pytest.raises(BundleImportError, match="reproducibility/reimport bundle"):
        import_bundle(buf.getvalue(), bootloader=_fresh_bootloader(tmp_path))


def test_missing_data_folder_raises(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    # Strip the data_reproducibility entries out of an otherwise valid bundle.
    with zipfile.ZipFile(io.BytesIO(zb)) as zf:
        keep = [n for n in zf.namelist() if "/data_reproducibility/" not in n]
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as out:
            for n in keep:
                out.writestr(n, zf.read(n))
    with pytest.raises(BundleImportError, match="data_reproducibility"):
        import_bundle(buf.getvalue(), bootloader=_fresh_bootloader(tmp_path))


def test_read_effective_run_standalone(tmp_path):
    zb, run, _orig = _build_bundle(tmp_path)
    assert read_effective_run(zb)["data_batch_hash"] == run["data_batch_hash"]


def test_import_makes_a_session_and_writes_no_recipe_file(tmp_path):
    """D-1053: the bundle becomes a session; nothing is written into the templates folder (MUTATION: the importer writes `<id>_imported_<time>.yaml` there again)."""
    zb, _run, _orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path)
    result = import_bundle(zb, bootloader=bl)

    assert result.recipe_id == "tiny" and result.created
    assert list((tmp_path / "recipes").iterdir()) == []
    assert not (tmp_path / "user_data" / "SPARMVET-VIZ_APP" / "imports").exists()
    session_dir = bl.get_app_folder("sessions") / result.session_id
    assert (session_dir / "session.json").exists()
    assert (session_dir / "tiny.yaml").exists()                      # its own flat copy of the bundle's recipe
    copy = yaml.safe_load((session_dir / "tiny.yaml").read_text())
    assert copy["id"] == "tiny" and "joins" in copy
    assert set(result.legs.keys()) == {"data", "engine", "recipe", "t3_steps"}


def _rewrite_zip(zb: bytes, *, drop=(), add=None) -> bytes:
    """The same bundle without the entries whose name contains one of `drop`, plus the entries in `add`."""
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(zb)) as zf, zipfile.ZipFile(buf, "w") as out:
        for n in zf.namelist():
            if not any(d in n for d in drop):
                out.writestr(n, zf.read(n))
        for n, content in (add or {}).items():
            out.writestr(n, content)
    return buf.getvalue()


def _tree(root: Path) -> set[str]:
    return {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()} if root.exists() else set()


def test_the_data_of_an_import_is_copied_into_the_session_folder(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path)
    result = import_bundle(zb, bootloader=bl)
    register = SessionManager(tmp_path / "user_data").read_register(result.session_id)
    record = register["main_data"]["files"]["T"]
    assert record["source"] == "bundle" and record["copy_path"].startswith("data/")
    copied = bl.get_app_folder("sessions") / result.session_id / record["copy_path"]
    assert copied.read_text().startswith("sample_id\tgroup")
    assert [e["kind"] for e in register["events"]].count("data_kept") == 1


def test_the_scratch_folder_of_the_import_is_gone_afterwards(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path)
    import_bundle(zb, bootloader=bl)
    intake = SessionManager(tmp_path / "user_data").intake_root
    assert not intake.exists() or list(intake.iterdir()) == []


def _with_old_path(zb: bytes, where: str = "data_schemas") -> bytes:
    """The same bundle, its recipe as an app before W5 wrote it: the table names a data file."""
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(zb)) as zf, zipfile.ZipFile(buf, "w") as out:
        for n in zf.namelist():
            data = zf.read(n)
            if "/data_analysis_recipes_reproducibility/" in n:
                recipe = yaml.safe_load(data)
                recipe[where]["T"]["source"]["path"] = "/old/machine/T.tsv"
                data = yaml.safe_dump(recipe, sort_keys=False).encode()
            out.writestr(n, data)
    return buf.getvalue()


def test_a_bundle_whose_recipe_names_a_data_file_is_refused_and_nothing_is_written(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path)
    with pytest.raises(BundleImportError, match="older version of the app.*Nothing was imported"):
        import_bundle(_with_old_path(zb), bootloader=bl)
    assert _tree(tmp_path / "user_data") == set()
    assert list((tmp_path / "recipes").iterdir()) == []


def test_the_session_of_the_import_runs_on_its_own_copy_and_data(tmp_path):
    """The session's data is its own copy (W4a): the exporting machine's file and a file in the importer's raw folder change nothing, and a templates folder that holds nothing is enough."""
    from app.modules.orchestrator import DataOrchestrator
    from app.modules.recipe_copy import CopyOpener
    zb, _run, _orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path)
    (tmp_path / "raw_data" / "T.tsv").write_text("sample_id\tgroup\nOTHER\tZ\n")
    result = import_bundle(zb, bootloader=bl)
    (tmp_path / "source" / "T.tsv").write_text("sample_id\tgroup\nELSEWHERE\tZ\n")
    sm = SessionManager(tmp_path / "user_data")
    register = sm.read_register(result.session_id)
    orch = DataOrchestrator(bl.data_analysis_recipes_dir, copy_opener=CopyOpener(sm), intake_dir=sm.new_intake_dir())
    sm.follow_session_data(orch, "tiny", register)
    orch.set_recipe_run("tiny", sm.run_of_session(register))      # the order HOME's sync uses
    frame = orch.materialize_tier1("tiny", "C", tmp_path / "anchor.parquet")
    assert sorted(frame.collect()["sample_id"].to_list()) == ["S1", "S2"]


def test_the_session_of_the_import_records_the_files_the_bundle_carried(tmp_path):
    from utils.table_keys import dataset_file_hashes
    from app.modules.session_register import main_data_hash_of
    zb, run, _orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path)
    result = import_bundle(zb, bootloader=bl)
    assert result.legs["data"].actual == run["data_batch_hash"]
    register = SessionManager(tmp_path / "user_data").read_register(result.session_id)
    assert register["main_data"]["data_hash"] == main_data_hash_of(dataset_file_hashes({"T": tmp_path / "source" / "T.tsv"}))
    assert register["data_analysis_recipe_id"] == "tiny" and register["audits"] == []


def test_the_same_bundle_imported_twice_gives_one_session_and_says_so(tmp_path):
    """One session per recipe copy and main data (D-1062): the second import finds the first and makes none; the result says so."""
    zb, _run, _orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path)
    first = import_bundle(zb, bootloader=bl)
    second = import_bundle(zb, bootloader=bl)
    assert first.created and not second.created and first.session_id == second.session_id
    assert [p.name for p in bl.get_app_folder("sessions").iterdir() if p.is_dir()] == [first.session_id]
    assert list((tmp_path / "recipes").iterdir()) == []


def test_a_bundle_made_with_other_software_is_refused_and_nothing_is_written(tmp_path):
    """W8 (D-0961, D-0962): the same refusal as a session zip (MUTATION: the importer does not call `session_version_refusal`)."""
    zb, run, _orig = _build_bundle(tmp_path)
    other = dict(run)
    other["software_versions"] = {"python": "3.14", "app": "0.0.1-other", "polars": "0.0.1", "plotnine": "0.0.1"}
    bl = _fresh_bootloader(tmp_path)
    with pytest.raises(BundleImportError, match="other software"):
        import_bundle(_rewrite_effective_run(zb, other), bootloader=bl)
    assert _tree(tmp_path / "user_data") == set()
    assert list((tmp_path / "recipes").iterdir()) == []


def test_a_bundle_that_records_no_versions_is_refused_like_an_old_session(tmp_path):
    zb, run, _orig = _build_bundle(tmp_path)
    old = dict(run)
    del old["software_versions"]
    with pytest.raises(BundleImportError, match="before the app recorded the software versions"):
        import_bundle(_rewrite_effective_run(zb, old), bootloader=_fresh_bootloader(tmp_path))


def test_a_bundle_with_a_session_block_records_where_it_came_from(tmp_path):
    zb, run, _orig = _build_bundle(tmp_path)
    run = dict(run)
    run["session"] = {"session_id": "s_20261109T120000_abcdef", "audit_id": None, "metadata_version": "m1", "events": [{"kind": "x"}]}
    bl = _fresh_bootloader(tmp_path)
    result = import_bundle(_rewrite_effective_run(zb, run), bootloader=bl)
    events = SessionManager(tmp_path / "user_data").read_register(result.session_id)["events"]
    assert any(e["kind"] == "bundle_imported" and e.get("exported_session_id") == "s_20261109T120000_abcdef" for e in events)


def _with_session_block(zb, run):
    run = dict(run)
    run["session"] = {"session_id": "s_20261109T120000_abcdef", "audit_id": None, "metadata_version": "m1", "events": []}
    return _rewrite_effective_run(zb, run)


def _import_event(tmp_path, result):
    [event] = [e for e in SessionManager(tmp_path / "user_data").read_register(result.session_id)["events"] if e["kind"] == "bundle_imported"]
    return event


def test_the_event_of_an_import_holds_the_four_checks_with_the_failing_one_marked(tmp_path):
    """D-0435 point 1 (PROVISIONAL field `legs`): a bundle whose data differ is recorded as a data mismatch, beside the other three results."""
    zb, run, orig = _build_bundle(tmp_path, tamper_data=True)
    bl = _fresh_bootloader(tmp_path, available={"tiny": orig})
    result = import_bundle(_with_session_block(zb, run), bootloader=bl)
    legs = _import_event(tmp_path, result)["legs"]
    assert set(legs) == {"data", "engine", "recipe", "t3_steps"}
    assert legs["data"]["status"] == "mismatch"
    assert legs["data"]["recorded"] == run["data_batch_hash"] and legs["data"]["actual"] != run["data_batch_hash"]
    assert legs["engine"]["status"] == "match" and legs["recipe"]["status"] == "match" and legs["t3_steps"]["status"] == "not_checked"
    assert all("detail" in leg for leg in legs.values())
    assert {k: v["status"] for k, v in legs.items()} == {k: v.status for k, v in result.legs.items()}      # the record equals what the toast and report show


def test_the_event_of_an_import_where_nothing_differs_records_no_mismatch(tmp_path):
    zb, run, orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path, available={"tiny": orig})
    result = import_bundle(_with_session_block(zb, run), bootloader=bl)
    legs = _import_event(tmp_path, result)["legs"]
    assert {k: v["status"] for k, v in legs.items()} == {"data": "match", "engine": "match", "recipe": "match", "t3_steps": "not_checked"}


def test_a_mismatch_in_the_recipe_check_is_recorded_too_and_blocks_nothing(tmp_path):
    """D-1272: a verification only informs; the import goes on and the session exists."""
    zb, run, orig = _build_bundle(tmp_path)
    orig.write_text(orig.read_text().replace("group: {original_name", "team: {original_name"))
    clear_data_analysis_recipe_cache()
    result = import_bundle(_with_session_block(zb, run), bootloader=_fresh_bootloader(tmp_path, available={"tiny": orig}))
    assert result.created and _import_event(tmp_path, result)["legs"]["recipe"]["status"] == "mismatch"


def test_an_old_register_without_legs_still_loads_and_takes_a_new_event(tmp_path):
    """An event written before this field has no `legs`: the register reads and writes as before (no format change)."""
    zb, run, _orig = _build_bundle(tmp_path)
    sm = SessionManager(tmp_path / "user_data")
    result = import_bundle(_with_session_block(zb, run), bootloader=_fresh_bootloader(tmp_path))
    from app.modules import session_register as sr
    reg = sm.read_register(result.session_id)
    del [e for e in reg["events"] if e["kind"] == "bundle_imported"][0]["legs"]
    sr.write_register(sm.folder_of(result.session_id), reg)
    again = sm.read_register(result.session_id)
    assert "legs" not in _import_event(tmp_path, result)
    assert sm.add_event(result.session_id, "audit_started") is not None and again["session_id"] == result.session_id


def test_the_import_does_not_change_the_templates_folder(tmp_path):
    """Restart safety: the folder the app lists is as it was, so a start sees the same recipes (the old import wrote `<id>_imported_<time>.yaml` into it; D-1053)."""
    zb, _run, _orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path, available={"tiny": _orig})
    before = _tree(bl.data_analysis_recipes_dir)
    import_bundle(zb, bootloader=bl)
    assert _tree(bl.data_analysis_recipes_dir) == before


def test_a_dataset_that_the_recipe_does_not_name_is_kept_apart_and_reported_not_hashed(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    zb = _rewrite_zip(zb, add={"20261109_120000_autotest/data_reproducibility/EXTRA.tsv": b"x\n1\n"})
    result = import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    assert result.legs["data"].status == "match"                 # the hash covers the files the recipe reads
    assert "EXTRA" in result.legs["data"].detail                 # and the file that is not read is named


def test_a_dataset_named_by_the_recipe_but_missing_in_the_bundle_is_a_data_mismatch_that_names_it(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    zb = _rewrite_zip(zb, drop=("data_reproducibility/T.tsv",),
                      add={"20261109_120000_autotest/data_reproducibility/T_ERROR.txt": b"could not copy",
                           "20261109_120000_autotest/data_reproducibility/OTHER.tsv": b"x\n1\n"})
    result = import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    assert result.legs["data"].status == "mismatch"
    assert "T" in result.legs["data"].detail and "missing" in result.legs["data"].detail.lower()


def test_one_dataset_with_a_tsv_and_a_parquet_in_the_bundle_refuses_the_import_and_leaves_nothing(tmp_path):
    import polars as pl
    zb, _run, _orig = _build_bundle(tmp_path)
    pq = io.BytesIO()
    pl.DataFrame({"sample_id": ["S9"], "group": ["Q"]}).write_parquet(pq)
    zb = _rewrite_zip(zb, add={"20261109_120000_autotest/data_reproducibility/T.parquet": pq.getvalue()})
    bl = _fresh_bootloader(tmp_path)
    with pytest.raises(BundleImportError, match="T"):
        import_bundle(zb, bootloader=bl)
    assert _tree(tmp_path / "user_data") == set()
    assert list((tmp_path / "recipes").iterdir()) == []


def test_a_parquet_dataset_is_imported_and_read(tmp_path):
    import polars as pl
    zb, _run, _orig = _build_bundle(tmp_path)
    pq = io.BytesIO()
    pl.DataFrame({"sample_id": ["S1", "S2"], "group": ["A", "B"]}).write_parquet(pq)
    zb = _rewrite_zip(zb, drop=("data_reproducibility/T.tsv",),
                      add={"20261109_120000_autotest/data_reproducibility/T.parquet": pq.getvalue()})
    bl = _fresh_bootloader(tmp_path)
    result = import_bundle(zb, bootloader=bl)
    record = SessionManager(tmp_path / "user_data").read_register(result.session_id)["main_data"]["files"]["T"]
    assert record["copy_path"].endswith(".parquet")
    copied = bl.get_app_folder("sessions") / result.session_id / record["copy_path"]
    assert sorted(pl.read_parquet(copied)["sample_id"].to_list()) == ["S1", "S2"]


def test_data_leg_matches_on_an_intact_bundle(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    result = import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    assert result.legs["data"].status == "match"


def test_data_leg_mismatches_when_the_bundle_was_tampered_with(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path, tamper_data=True)
    result = import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    assert result.legs["data"].status == "mismatch"


def test_engine_leg_matches_when_run_on_the_same_machine(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    result = import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    # The bundle was built with this same process's engine_fingerprint(); git_commit is
    # "n/a" (no git subprocess assumed in a test sandbox) which the verifier treats as
    # unknown rather than a forced mismatch.
    assert result.legs["engine"].status == "match"


def test_engine_leg_mismatches_when_fingerprint_differs(tmp_path, monkeypatch):
    zb, _run, _orig = _build_bundle(tmp_path)
    import app.modules.bundle_importer as bi
    monkeypatch.setattr(bi, "engine_fingerprint", lambda: "different-fingerprint")
    result = import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    assert result.legs["engine"].status == "mismatch"


def test_recipe_leg_not_checked_when_original_not_available_locally(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    result = import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    assert result.legs["recipe"].status == "not_checked"
    # the wording names both things written into the frozen copy: the audited steps and the jitter seeds
    assert "T3 steps" in result.legs["recipe"].detail
    assert "seeds" in result.legs["recipe"].detail and "seeds_added_to_recipe" in result.legs["recipe"].detail


def test_recipe_leg_checked_and_matches_when_original_available_locally(tmp_path):
    zb, _run, original_recipe_path = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path, available={"tiny": original_recipe_path})
    result = import_bundle(zb, bootloader=bl)
    assert result.legs["recipe"].status == "match"


def test_recipe_leg_mismatches_when_the_local_original_was_edited(tmp_path):
    zb, _run, original_recipe_path = _build_bundle(tmp_path)
    # Edit the local original after the bundle was built — its hash now differs.
    original_recipe_path.write_text(
        original_recipe_path.read_text().replace("group: {original_name", "team: {original_name")
    )
    clear_data_analysis_recipe_cache()
    bl = _fresh_bootloader(tmp_path, available={"tiny": original_recipe_path})
    result = import_bundle(zb, bootloader=bl)
    assert result.legs["recipe"].status == "mismatch"


def test_t3_steps_leg_is_always_not_checked(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    result = import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    assert result.legs["t3_steps"].status == "not_checked"
    assert result.legs["t3_steps"].recorded == "0" * 64


def test_a_bundle_with_the_old_steps_hash_name_says_so_and_does_not_read_it_as_the_new_one(tmp_path):
    zb, run, _orig = _build_bundle(tmp_path)
    old = dict(run)
    old["t3_audit_steps_sha256"] = old.pop("audit_steps_sha256")
    zb = _rewrite_effective_run(zb, old)
    result = import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    leg = result.legs["t3_steps"]
    assert leg.recorded is None
    assert "older version" in leg.detail and "not compared" in leg.detail


def test_a_broken_frozen_recipe_raises_loudly_not_silently(tmp_path):
    """If the frozen copy can't even load, import must fail, not produce an unusable recipe."""
    zb, _run, _orig = _build_bundle(tmp_path)
    with zipfile.ZipFile(io.BytesIO(zb)) as zf:
        names = zf.namelist()
        recipe_name = next(n for n in names if n.endswith("tiny.yaml"))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as out:
            for n in names:
                if n == recipe_name:
                    out.writestr(n, "analysis_groups: {}\n")  # structurally invalid
                else:
                    out.writestr(n, zf.read(n))
    with pytest.raises(BundleImportError, match="could not be loaded"):
        import_bundle(buf.getvalue(), bootloader=_fresh_bootloader(tmp_path))
    assert _tree(tmp_path / "user_data") == set()          # a refused import leaves no data folder and no ghost
    assert list((tmp_path / "recipes").iterdir()) == []    # and no recipe file


def test_an_older_session_folder_does_not_stop_the_import_and_is_not_touched(tmp_path):
    """D-0312: a record of an older format is never written over. Since S1 the import makes a session of its own (a stable id), so an older folder is no longer in its way."""
    import json
    zb, _run, _orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path)
    key = "aaaaaaaaaaaa:bbbbbbbbbbbb"
    sessions = bl.get_app_folder("sessions") / key
    sessions.mkdir(parents=True)
    old = sessions / "assembly.json"
    old.write_text(json.dumps({"session_key": key, "data_analysis_recipe_id": "x", "label": "mine"}))   # no format number
    old_bytes = old.read_bytes()
    result = import_bundle(zb, bootloader=bl)
    assert result.session_id != key and (bl.get_app_folder("sessions") / result.session_id / "session.json").exists()
    assert old.read_bytes() == old_bytes


def test_a_bundle_with_the_old_name_of_the_audit_record_is_refused_not_read():
    """D-0823: `t3_steps.yaml` became `audit_steps.yaml`; a bundle that holds the older name was made by an older app and is refused as a whole (MUTATION: the importer reads it as before)."""
    import io
    import zipfile
    from app.modules.bundle_importer import BundleImportError, import_bundle
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr("b/effective_run.yaml", "data_batch_hash: x\n")
        zf.writestr("b/data_analysis_recipes/t3_steps.yaml", "steps_by_place: []\n")
    with pytest.raises(BundleImportError, match="audit record of an older version"):
        import_bundle(buffer.getvalue(), bootloader=None)
