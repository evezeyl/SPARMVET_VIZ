"""TEST_LAB is switched on by the app features file, any file, not only the developer's (answer 365; D-1757).

The shipped files with the lab on are the developer's and `qa`; these tests copy a file that has it off, switch only that flag, and start the app from the copy.
The screen itself, per shipped file, is checked in the browser by `test_every_app_features_starts.py`.

# @deps
# consumes: config/app_features/web-demo.yaml, config/app_features/pipeline-static.yaml, app/src/bootloader.py, app/modules/app_features_validator.py, app/src/ui.py
# doc: .claude/design/spaces/TEST_LAB.md (section 14)
# @end_deps
"""
import subprocess
import sys
from pathlib import Path

import pytest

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
