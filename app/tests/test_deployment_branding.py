"""What the bootloader gives for the branding of every shipped deployment (headless).

The proof that the customized deployments (demo-vetinst and web-demo) still show what they showed before the rename of the banner
keys (D-0411: `title` -> `ui_label`, `subtitle` -> `description`): the values below are the ones recorded before the rename. The keys are
read through `deployment_branding_keys`. The expected values are read from the YAML file, so a test fails when the reader of the
bootloader stops reading a key that the file sets. A deployment has no name key any more (D-0479).
"""
from pathlib import Path

import pytest
import yaml

from app.src.bootloader import Bootloader
from app.tests.fresh_user_data import with_fresh_user_data
from app.tests.deployment_branding_keys import banner_line, banner_logo, banner_title

REPO = Path(__file__).resolve().parents[2]
# The demo file starts only where its user directory exists (not in a fresh clone): test_demo_deployment_file.py starts a copy of it.
TESTED_ELSEWHERE = {"202612_demo_deployment.yaml"}
SHIPPED = sorted(p for p in [*(REPO / "config" / "deployment").glob("*/*.yaml"), *(REPO / "testing" / "deployments").glob("*.yaml")]
                 if not p.name.endswith("_template.yaml") and p.name not in TESTED_ELSEWHERE)
CUSTOMIZED = {"deployments/demo-vetinst.yaml", "deployments/demo-vetinst-figshare.yaml", "deployments/web-demo.yaml"}
DEFAULT_CSS = REPO / "config/ui/theme.css"      # the file of the app, whatever folder it is started from


def _rel(p):
    return f"{p.parent.name}/{p.name}"


@pytest.fixture(autouse=True)
def start_from_repo(monkeypatch):
    for var in ("SPARMVET_DEPLOYMENT", "SPARMVET_APP_FEATURES", "SPARMVET_DATA_ANALYSIS_RECIPE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.chdir(REPO)


def _boot(path, monkeypatch, tmp_path):
    # a copy with a fresh user_data: the shipped files save into USER_DIRECTORY/, which a test must never write to
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", with_fresh_user_data(str(Path(path).relative_to(REPO)), tmp_path))
    if "default_app_features" not in yaml.safe_load(path.read_text()):
        monkeypatch.setenv("SPARMVET_APP_FEATURES", "pipeline-static")
    return Bootloader()


def test_the_two_customized_deployments_are_among_the_shipped_ones():
    assert CUSTOMIZED <= {_rel(p) for p in SHIPPED}


@pytest.mark.parametrize("path", SHIPPED, ids=_rel)
def test_branding_the_bootloader_gives_equals_what_the_file_sets(path, monkeypatch, tmp_path):
    file_data = yaml.safe_load(path.read_text())
    branding = file_data.get("branding") or {}
    banner = branding.get("banner") or {}
    b = _boot(path, monkeypatch, tmp_path)
    assert b.get_ui_banner() == (banner or None)
    assert banner_title(b.get_ui_banner()) == banner_title(banner)
    assert banner_line(b.get_ui_banner()) == banner_line(banner)
    assert banner_logo(b.get_ui_banner()) == banner_logo(banner)
    assert str(b.get_theme_css_path()) == branding.get("theme_css", str(DEFAULT_CSS))
    assert b.get_contact() == (branding.get("contact") or None)
    assert not hasattr(b, "deployment_name")
    assert b.show_recipe_name() is (branding.get("show_recipe_name", True) is not False)
    # the files named exist
    assert b.get_theme_css_path().exists()
    if banner_logo(banner) and not banner_logo(banner).startswith("http"):
        assert Path(banner_logo(banner)).exists()


@pytest.mark.parametrize("path", [p for p in SHIPPED if _rel(p) not in CUSTOMIZED], ids=_rel)
def test_the_other_deployments_have_the_defaults(path, monkeypatch, tmp_path):
    b = _boot(path, monkeypatch, tmp_path)
    # no banner, the base stylesheet
    assert b.get_ui_banner() is None
    assert b.get_theme_css_path() == DEFAULT_CSS


def test_demo_vetinst_values_as_they_are_today(monkeypatch, tmp_path):
    b = _boot(REPO / "testing/deployments/demo-vetinst.yaml", monkeypatch, tmp_path)
    assert banner_title(b.get_ui_banner()) == "AMR Surveillance — Overview"
    assert banner_line(b.get_ui_banner()) == "Norwegian Veterinary Institute"
    assert banner_logo(b.get_ui_banner()) == "testing/branding/logo-no.svg"
    assert str(b.get_theme_css_path()) == "testing/branding/demo_vetinst.css"
    assert b.get_contact() == "amr-surveillance@vetinst.no"


def test_web_demo_values_as_they_are_today(monkeypatch, tmp_path):
    b = _boot(REPO / "testing/deployments/web-demo.yaml", monkeypatch, tmp_path)
    # the banner holds a logo and empty text
    assert banner_title(b.get_ui_banner()) == "" and banner_line(b.get_ui_banner()) == ""
    assert banner_logo(b.get_ui_banner()) == "testing/branding/logo-no.svg"
    assert str(b.get_theme_css_path()) == "testing/branding/web_demo.css"
    assert b.get_contact() is None


def test_the_keys_of_the_banner_are_the_new_ones_in_both_customized_files():
    for rel in CUSTOMIZED:
        banner = yaml.safe_load((REPO / "testing" / rel).read_text())["branding"]["banner"]
        assert set(banner) == {"logo_url", "ui_label", "description"}, (rel, banner)
