"""What the TEST_LAB screen needs from the deployment, handed in as a value (design TEST_LAB.md section 3.3: the screen imports no bootloader).

`server.py` (the composition root) builds it; a test builds it by hand.

# @deps
# provides: class:TestLabSettings
# consumes: standard library
# consumed_by: app/testlab/screen.py, app/src/server.py, app/tests/testlab_screen_app.py
# doc: .claude/design/spaces/TEST_LAB.md (sections 3.3, 14)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class TestLabSettings:
    """`scratch_parent`: the folder in which a run keeps its own copies of the files it was given and what it writes (a new folder of its own, removed when the browser session ends);
    None means the system's temporary folder."""
    __test__ = False          # not a pytest class, although the name starts with Test
    scratch_parent: Optional[Path] = None
