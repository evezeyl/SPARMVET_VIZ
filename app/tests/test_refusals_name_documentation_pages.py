"""A refusal of the start names the documentation page that helps by the title the reader sees, not by a file path.

The titles are read from the pages themselves, so a renamed page is found; the pages must be chapters of the book, which the release holds rendered.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_refusals_name_documentation_pages.py -q
"""
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from app.src.bootloader import Bootloader
from connector.filesystem import FilesystemConnector
from connector.irida import IridaConnector
from utils import recipe_guide
from utils.deployment_error import CONTAINER_PAGE, DEPLOYMENT_GUIDE, STARTUP_ERRORS_PAGE

ROOT = Path(__file__).resolve().parents[2]
PAGES = {DEPLOYMENT_GUIDE: "deployment/deployment_guide.qmd", CONTAINER_PAGE: "deployment/container.qmd", STARTUP_ERRORS_PAGE: "troubleshooting/index.qmd"}


@pytest.fixture(autouse=True)
def clean_launch_env(monkeypatch, tmp_path):
    for var in ("SPARMVET_DEPLOYMENT", "SPARMVET_APP_FEATURES", "SPARMVET_USER_DATA", "SPARMVET_RECIPES_DIR", "SPARMVET_GALLERY_DIR",
                "SPARMVET_IRIDA_TOKEN", "SPARMVET_DATA_ANALYSIS_RECIPE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.chdir(ROOT)


@pytest.mark.parametrize("named, source", PAGES.items())
def test_the_name_is_the_title_of_a_page_of_the_book(named, source):
    title = yaml.safe_load((ROOT / "docs" / source).read_text(encoding="utf-8").split("---")[1])["title"]
    assert named == f'"{title}" in the documentation'
    assert source in (ROOT / "docs" / "_quarto.yml").read_text(encoding="utf-8")


def refusal(call, capsys) -> str:
    with pytest.raises(SystemExit):
        call()
    return capsys.readouterr().err


def start(tmp_path, monkeypatch, without=(), **extra):
    locations = {}
    for key in ("data_analysis_recipes", "user_data", "gallery"):
        (tmp_path / key).mkdir(exist_ok=True)
        if key not in without:
            locations[key] = str(tmp_path / key)
    body = {"deployment_type": "filesystem", "locations": locations, "default_app_features": "qa", **extra}
    path = tmp_path / "dep.yaml"
    path.write_text(yaml.safe_dump(body), encoding="utf-8")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(path))
    return Bootloader()


@pytest.mark.parametrize("extra", [
    {"branding": {"show_recipe_name": "yes"}},
    {"pipeline_data": 5},
    {recipe_guide.SETTING_BLOCK: {recipe_guide.SETTING_KEY: -1}},
    {"without": ("gallery",)},
], ids=["banner_switch", "pipeline_data", "guide_size", "missing_location"])
def test_a_refused_deployment_names_the_guide(tmp_path, monkeypatch, capsys, extra):
    assert f"See:        {DEPLOYMENT_GUIDE}" in refusal(lambda: start(tmp_path, monkeypatch, **extra), capsys)


def test_a_user_folder_that_cannot_be_built_names_the_guide(tmp_path, monkeypatch, capsys):
    (tmp_path / "user_data").write_text("a file", encoding="utf-8")
    locations = {key: str(tmp_path / key) for key in ("data_analysis_recipes", "user_data", "gallery")}
    (tmp_path / "data_analysis_recipes").mkdir()
    (tmp_path / "gallery").mkdir()
    path = tmp_path / "dep.yaml"
    path.write_text(yaml.safe_dump({"deployment_type": "filesystem", "locations": locations, "default_app_features": "qa"}), encoding="utf-8")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(path))
    assert f"See:        {DEPLOYMENT_GUIDE}" in refusal(Bootloader, capsys)


def test_a_refused_folder_variable_names_the_container_page(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SPARMVET_USER_DATA", "${SPARMVET_NOT_SET_ANYWHERE}")
    assert f"See:        {CONTAINER_PAGE}" in refusal(lambda: start(tmp_path, monkeypatch), capsys)


def test_a_missing_deployment_file_names_the_guide(tmp_path, capsys):
    missing = SimpleNamespace(deployment_path=tmp_path / "none.yaml")
    assert f"See:        {DEPLOYMENT_GUIDE}" in refusal(lambda: Bootloader._load_deployment_config(missing), capsys)


def test_no_deployment_anywhere_names_the_guide(tmp_path, monkeypatch, capsys):
    if Path("/etc/sparmvet/deployment.yaml").exists():
        pytest.skip("this computer has a system deployment file")
    monkeypatch.setattr("app.src.bootloader.app_file", lambda name: tmp_path / name)      # an app without the development settings (a release ships none)
    assert f"See:        {DEPLOYMENT_GUIDE}" in refusal(lambda: Bootloader._resolve_deployment_path(None), capsys)


def test_the_filesystem_connector_names_the_guide(tmp_path, capsys):
    connector = FilesystemConnector({"locations": {"gallery": str(tmp_path / "none")}})
    assert f"See:        {DEPLOYMENT_GUIDE}" in refusal(connector.resolve_paths, capsys)


def test_the_irida_connector_names_the_error_catalogue_for_both_faults(capsys):
    text = refusal(lambda: IridaConnector({"locations": {}})._validate_irida_config(), capsys)
    assert text.count(f"See:        {STARTUP_ERRORS_PAGE}") == 2
