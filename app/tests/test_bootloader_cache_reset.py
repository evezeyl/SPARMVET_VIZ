"""The conftest fixture empties the Bootloader's path-keyed caches before each test (D-1249: a reused tmp_path must not serve old settings)."""
import yaml

from app.src.bootloader import Bootloader


def _write(path, recipe):
    root = path.parent / "data"
    locs = {}
    for key in ("data_analysis_recipes", "user_data", "gallery"):
        (root / key).mkdir(parents=True, exist_ok=True)
        locs[key] = str(root / key)
    path.write_text(yaml.safe_dump({"deployment_type": "filesystem", "marker": recipe, "locations": locs}))


def test_first_test_fills_the_caches(tmp_path, monkeypatch):
    dep = tmp_path / "dep.yaml"
    _write(dep, "first")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    assert Bootloader(app_features="qa").deployment_config["marker"] == "first"
    assert Bootloader._deployment_cache


def test_next_test_starts_with_empty_caches_and_reads_its_own_file(tmp_path, monkeypatch):
    # runs after the test above: without the conftest fixture the caches still hold its entry
    assert not Bootloader._deployment_cache and not Bootloader._resolved_locations_cache and not Bootloader._app_features_cache
    dep = tmp_path / "dep.yaml"
    _write(dep, "second")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    assert Bootloader(app_features="qa").deployment_config["marker"] == "second"
