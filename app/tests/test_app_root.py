"""The app's own folder in the user's place (session register slice S2; the build at start is DECIDED, M742; the wording of the messages is PROVISIONAL).

Why: everything the app writes in `locations.user_data` goes under ONE folder, `SPARMVET-VIZ_APP`, built at start. The build creates only what is missing and
never overwrites or deletes; something in the way stops the start with one plain line; the retired `cache` location is refused; every writer writes under the root.

MUTATIONS (each was made once and the named test failed): M1 `build_app_root` writes the README again over an existing one -> test_the_build_twice_leaves_what_existed_untouched;
M2 `_ensure_folder` skips the check of a file in the way -> test_a_file_where_a_folder_is_expected_stops_the_start; M3 `cache` removed from REMOVED_LOCATION_KEYS
-> test_a_deployment_that_lists_cache_is_refused; M4 the orchestrator test writes to the user's root -> test_every_writer_writes_under_the_app_root.
"""
import shutil
from pathlib import Path

import pytest
import yaml

from app.modules.app_root import APP_ROOT_NAME, FOLDERS, README_NAME, AppRootError, app_folder, app_root, build_app_root
from app.modules.renamed_keys import renamed_deployment_key_errors


def _tree(root: Path) -> dict:
    return {str(p.relative_to(root)): (p.read_bytes() if p.is_file() else None) for p in sorted(root.rglob("*"))}


def test_the_build_makes_the_folder_its_subfolders_and_the_readme(tmp_path):
    report = build_app_root(tmp_path / "user")
    root = app_root(tmp_path / "user")
    assert root.name == APP_ROOT_NAME == "SPARMVET-VIZ_APP"
    assert all((root / name).is_dir() for name in FOLDERS.values())
    assert "do not edit" in (root / README_NAME).read_text().lower()
    assert (root / "sessions" / README_NAME).is_file() and "do not edit" in (root / "sessions" / README_NAME).read_text().lower()   # W4a: a session folder holds its own copies
    assert not (root / "data_hashed").exists() and not (root / "recipe_copies").exists(), "the shared store and the run folder are gone (D-1034)"
    assert (root / "session_intake").is_dir()
    assert "" in report.created and README_NAME in report.created and not report.found


def test_the_build_twice_leaves_what_existed_untouched(tmp_path):
    user = tmp_path / "user"
    build_app_root(user)
    (app_folder(user, "sessions") / "s_1").mkdir()
    (app_folder(user, "sessions") / "s_1" / "session.json").write_text('{"mine": 1}')
    (app_root(user) / README_NAME).write_text("edited by the user")
    (user / "my_own_file.txt").write_text("not the app's")
    before = _tree(user)
    again = build_app_root(user)
    assert _tree(user) == before                     # nothing overwritten, nothing deleted, nothing added
    assert again.created == [] and len(again.found) == len(FOLDERS) + 3    # root + folders + README + the README of sessions


def test_only_what_is_missing_is_created(tmp_path):
    user = tmp_path / "user"
    build_app_root(user)
    shutil.rmtree(app_folder(user, "logs"))
    (app_folder(user, "tables") / "T.parquet").write_bytes(b"x")
    report = build_app_root(user)
    assert report.created == ["logs", "logs/id_logs", "logs/audit_logs"] and app_folder(user, "id_logs").is_dir() and app_folder(user, "audit_logs").is_dir()
    assert (app_folder(user, "tables") / "T.parquet").read_bytes() == b"x"
    assert "logs/id_logs" in report.text()


def test_the_id_logs_are_inside_the_logs_folder_of_the_app_folder(tmp_path):
    from app.modules.id_check_run import id_log_folder
    user = tmp_path / "user"
    build_app_root(user)
    assert id_log_folder(user) == user / APP_ROOT_NAME / "logs" / "id_logs"
    assert id_log_folder(user).is_dir() and not (user / APP_ROOT_NAME / "id_logs").exists()


@pytest.mark.parametrize("where", ["root", "sessions", "readme"])
def test_a_file_where_a_folder_is_expected_stops_the_start(tmp_path, where):
    user = tmp_path / "user"
    user.mkdir()
    if where == "root":
        (user / APP_ROOT_NAME).write_text("a file")
    else:
        build_app_root(user)
        target = app_folder(user, "sessions") if where == "sessions" else app_root(user) / README_NAME
        shutil.rmtree(target) if target.is_dir() else target.unlink()
        if where == "sessions":
            target.write_text("a file")
        else:
            target.mkdir()
    before = _tree(user)
    with pytest.raises(AppRootError) as caught:
        build_app_root(user)
    assert "\n" not in str(caught.value) and "Cannot start" in str(caught.value)
    assert _tree(user) == before                     # the file in the way is not touched


def test_a_user_directory_that_is_a_file_stops_the_start(tmp_path):
    (tmp_path / "user").write_text("a file")
    with pytest.raises(AppRootError, match="user directory"):
        build_app_root(tmp_path / "user")


def test_an_unknown_folder_key_is_refused(tmp_path):
    with pytest.raises(KeyError, match="not a folder of the app folder"):
        app_folder(tmp_path, "anchors")


def test_a_deployment_that_lists_cache_is_refused():
    errors = renamed_deployment_key_errors({"locations": {"cache": "x/", "user_data": "u/"}}, "dep.yaml")
    assert len(errors) == 1 and "locations.cache" in errors[0].location
    assert "the location `cache` is removed: delete this line; the stored tables are kept in the app's own folder under the user's place" in errors[0].problem
    assert renamed_deployment_key_errors({"locations": {"user_data": "u/"}}, "dep.yaml") == []


def test_no_shipped_deployment_lists_cache():
    repo = Path(__file__).resolve().parents[2]
    for path in sorted([*(repo / "config" / "deployment").rglob("*.yaml"), *(repo / "testing" / "deployments").rglob("*.yaml")]):
        locations = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("locations") or {}
        assert "cache" not in locations, path


def test_every_writer_writes_under_the_app_root(tmp_path):
    """The stored tables of a shipped recipe, built through the orchestrator the way the bootloader's folder says, and the session register: after the run
    the user's place holds the app folder and nothing else."""
    from app.modules.orchestrator import DataOrchestrator
    from app.modules.session_manager import SessionManager
    from utils.table_keys import clear_data_analysis_recipe_cache
    repo = Path(__file__).resolve().parents[2]
    user = tmp_path / "user"
    build_app_root(user)
    recipes = tmp_path / "recipes"
    data = tmp_path / "raw"
    recipes.mkdir()
    data.mkdir()
    (data / "T.tsv").write_text("sample_id\tv\ns1\t1\ns2\t2\n")
    (recipes / "tiny.yaml").write_text(yaml.safe_dump({
        "id": "tiny", "data_engine": "python-polars", "info": {"ui_label": "T"},
        "data_schemas": {"T": {"source": {"type": "local_tsv"},
                               "input_fields": {"sample_id": {"type": "String"}, "v": {"type": "Int64"}},
                               "null_values": [], "strip": True, "tier1": {"steps": []}}},
        "joins": {"C": {"ingredients": ["T"], "null_values": [], "strip": True, "tier1": {"steps": []}}},
        "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {"ui_label": "P", "target_dataset": "C", "mapping": {"x": "v"},
                                                                   "layers": [{"name": "plotnine_geom_bar", "params": {}}]}}}}}))
    (recipes / "tiny.data.yaml").write_text("recipe_id: tiny\ntables:\n  T: {path: ../raw/T.tsv}\n")      # W5: the file is listed, relative to the recipe's folder (D-1148)
    clear_data_analysis_recipe_cache()
    orch = DataOrchestrator(recipes, example_base=recipes.parent)
    orch.materialize_tier1("tiny", "C", app_folder(user, "tables") / "C.parquet")
    SessionManager(user)                              # makes and probes its folder
    assert [p.name for p in user.iterdir()] == [APP_ROOT_NAME]
    assert (app_folder(user, "tables") / "C.parquet").is_file()
    assert repo.exists()
