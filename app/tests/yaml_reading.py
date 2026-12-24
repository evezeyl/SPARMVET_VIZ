"""The one reading of a shipped YAML file with `!include` for tests that look at its content (D-0282: no include constructor is registered on `yaml.SafeLoader`, so each read
states what it needs). An included file is read from the folder of the file that names it; a file that is not there fails the test.

# @deps
# provides: function:read_yaml
# consumes: libs/utils/src/utils/strict_yaml.py (include_loader)
# consumed_by: app/tests/test_names_pass.py, app/tests/test_fresh_user_data.py, app/tests/test_data_import_not_utf8_browser.py
# @end_deps
"""
from pathlib import Path

import yaml

from utils.strict_yaml import include_loader


def read_yaml(path: Path):
    path = Path(path)

    def include(loader, node):
        return read_yaml(path.parent / loader.construct_scalar(node))

    return yaml.load(path.read_text(encoding="utf-8"), Loader=include_loader(include, yaml.SafeLoader))
