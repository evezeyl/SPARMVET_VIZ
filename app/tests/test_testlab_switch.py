"""TEST_LAB is switched on by the app features file, any file, not only the developer's (answer 365; D-1757).

The shipped files with the lab on are the developer's and `qa`; these tests copy a file that has it off, switch only that flag, and start the app from the copy.
The screen itself, per shipped file, is checked in the browser by `test_every_app_features_starts.py`.

The lab brings its right panel (D-1888): the decisions and Undo are in it, so the flag alone, set by the file or by the deployment's override, is enough.

# @deps
# consumes: config/app_features/web-demo.yaml, config/app_features/pipeline-static.yaml, app/src/bootloader.py, app/modules/app_features_validator.py, app/src/ui.py, config/app_features/pipeline-exploration-simple.yaml, release/app_features_release.yaml, config/ui/sidebars/testlab_standard_right.yaml
# doc: .claude/design/spaces/TEST_LAB.md (section 14)
# @end_deps
"""
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from app.tests.fresh_user_data import with_fresh_user_data
from app.tests.subprocess_env import app_env

REPO = Path(__file__).resolve().parents[2]

PROBE = """import sys, app.src.main
from app.src.bootloader import bootloader
from app.modules.app_features_validator import AppFeaturesValidator
print('FLAG', bootloader.is_enabled('test_lab_enabled'))
print('ERRORS', AppFeaturesValidator().validate(bootloader.config, str(bootloader.app_features_path), bootloader.deployment_config.get('app_features_override')))
from app.src.ui import app_ui
print('SCREEN', 'spv-tl-screen' in str(app_ui), 'app.testlab.screen' in sys.modules)
"""


@pytest.mark.parametrize("name", ["web-demo", "pipeline-static"])
@pytest.mark.parametrize("on", [True, False])
def test_a_features_file_that_is_not_the_developers_switches_the_lab_on(tmp_path, name, on):
    text = (REPO / "config" / "app_features" / f"{name}.yaml").read_text(encoding="utf-8")
    assert text.count("test_lab_enabled: false") == 1
    copy = tmp_path / f"{name}.yaml"
    copy.write_text(text.replace("test_lab_enabled: false", f"test_lab_enabled: {'true' if on else 'false'}"), encoding="utf-8")
    result = subprocess.run([sys.executable, "-c", PROBE], cwd=REPO, capture_output=True, text=True, timeout=300,
                            env=app_env(SPARMVET_APP_FEATURES=str(copy), SPARMVET_DATA_ANALYSIS_RECIPE="1_test_data_ST22_dummy"))
    found = {line.split(" ", 1)[0]: line.split(" ", 1)[1] for line in result.stdout.splitlines() if line.split(" ", 1)[0] in ("FLAG", "ERRORS", "SCREEN")}
    assert set(found) == {"FLAG", "ERRORS", "SCREEN"}, f"the app did not start:\n{result.stdout[-1500:]}\n{result.stderr[-1500:]}"
    assert found == {"FLAG": str(on), "ERRORS": "[]", "SCREEN": f"{on} {on}"}


PANEL_PROBE = """import app.src.main
from app.src.bootloader import bootloader
from app.src.ui import app_ui
cfg = bootloader.get_sidebar_config('test_lab', 'right')
print('PANEL', cfg.visible, ','.join(p['type'] for p in cfg.panels) or '-')
print('PAGE', 'id="audit_sidebar"' in str(app_ui), 'spv-lab-only-right' in str(app_ui))
"""


def _panel(tmp_path, *, flag_in_file=False, written="", override=False):
    """Start a setup made from `web-demo` (HOME has no right panel): the lab's flag in the file or in the deployment's override, and a right panel written for TEST_LAB or none."""
    text = (REPO / "config" / "app_features" / "web-demo.yaml").read_text(encoding="utf-8").replace("!include ../ui/sidebars/", f"!include {REPO}/config/ui/sidebars/")
    if flag_in_file:
        assert text.count("test_lab_enabled: false") == 1
        text = text.replace("test_lab_enabled: false", "test_lab_enabled: true")
    if written:
        head, mark, tail = text.partition("\n  test_lab:\n")
        assert mark
        text = head + mark + written + tail
    copy = tmp_path / "setup.yaml"
    copy.write_text(text, encoding="utf-8")
    deployment = Path(with_fresh_user_data("testing/deployments/pipeline_test.yaml", tmp_path))
    if override:
        data = yaml.safe_load(deployment.read_text(encoding="utf-8"))
        data["app_features_override"] = {"test_lab_enabled": True}
        deployment.write_text(yaml.safe_dump(data), encoding="utf-8")
    result = subprocess.run([sys.executable, "-c", PANEL_PROBE], cwd=REPO, capture_output=True, text=True, timeout=300,
                            env=app_env(SPARMVET_APP_FEATURES=str(copy), SPARMVET_DEPLOYMENT=str(deployment), SPARMVET_DATA_ANALYSIS_RECIPE="1_test_data_ST22_dummy"))
    found = {line.split(" ", 1)[0]: line.split(" ", 1)[1] for line in result.stdout.splitlines() if line.split(" ", 1)[0] in ("PANEL", "PAGE")}
    assert set(found) == {"PANEL", "PAGE"}, f"the app did not start:\n{result.stdout[-1500:]}\n{result.stderr[-1500:]}"
    return found, result.stdout


@pytest.mark.parametrize("how", ["flag_in_file", "override"])
def test_the_flag_alone_brings_the_standard_right_panel(tmp_path, how):
    found, out = _panel(tmp_path, **{how: True})
    assert found == {"PANEL": "True test_lab_decisions", "PAGE": "True True"}
    assert "is not followed" not in out


def test_visible_false_is_not_followed_and_the_start_text_says_so(tmp_path):
    found, out = _panel(tmp_path, flag_in_file=True, written="    right_sidebar:\n      visible: false\n      panels: []\n")
    assert found["PANEL"] == "True test_lab_decisions"
    assert [line for line in out.splitlines() if "is not followed" in line] == [line for line in out.splitlines() if "test_lab.right_sidebar.visible: false" in line]
    assert len([line for line in out.splitlines() if "is not followed" in line]) == 1


def test_a_written_right_panel_is_kept_and_gets_the_decisions(tmp_path):
    found, _ = _panel(tmp_path, flag_in_file=True, written="    right_sidebar:\n      visible: true\n      panels:\n        - type: notification_log\n")
    assert found["PANEL"] == "True notification_log,test_lab_decisions"


def test_with_the_lab_off_there_is_no_right_panel(tmp_path):
    found, _ = _panel(tmp_path)
    assert found == {"PANEL": "False -", "PAGE": "False False"}


SHIPPED_FILES = sorted((REPO / "config" / "app_features").glob("*.yaml")) + [REPO / "release" / "app_features_release.yaml"]


class _IncludeAsText(yaml.SafeLoader):
    pass


_IncludeAsText.add_constructor("!include", lambda loader, node: {"included": loader.construct_scalar(node)})


@pytest.mark.parametrize("path", SHIPPED_FILES, ids=lambda p: p.stem)
def test_no_shipped_file_says_that_test_lab_has_no_right_panel(path):
    data = yaml.load(path.read_text(encoding="utf-8"), Loader=_IncludeAsText)
    written = ((data.get("workspaces") or {}).get("test_lab") or {}).get("right_sidebar")
    if data["flags"].get("test_lab_enabled"):
        assert written == {"included": "../ui/sidebars/testlab_standard_right.yaml"}
    else:
        assert written is None, "a file with the lab off writes nothing about that panel"
