# @deps
# provides: function:bundle_text
# consumes: libs/utils/src/utils/machine_paths.py (without_machine_paths)
# consumed_by: app/handlers/export_handlers.py, app/handlers/home_theater.py, app/handlers/trial_handlers.py, app/modules/metadata_update.py, app/modules/audit_log_use.py
# @end_deps
"""How a text that may name a folder of this computer is written where it is given to others: the export bundle, and the records of the audit that go into it byte for byte.

A path of the project is written from the project, any other folder of this computer by its last name (`utils.machine_paths`). The full path stays in the log of the app.
No Shiny.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Callable

from utils.machine_paths import without_machine_paths


def bundle_text(bootloader=None) -> Callable[[object], str]:
    """The cleaning function. With the `bootloader` of the app the folders of the deployment are known too; without it, the app folder, home, temporary and working folder."""
    app_folder = Path(__file__).resolve().parents[2]
    project = [p for p in (app_folder, getattr(bootloader, "project_root", None)) if p]
    others = [Path.home(), tempfile.gettempdir(), Path.cwd(), *getattr(bootloader, "allowed_data_folders", ())]
    if hasattr(bootloader, "get_location"):
        others.append(bootloader.get_location("user_data"))
    others = [o for o in others if o and os.path.realpath(os.fspath(o)) not in {os.path.realpath(os.fspath(p)) for p in project}]
    return lambda text: without_machine_paths(str(text), inside=project, outside=others)
