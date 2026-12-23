"""A change of `info.version` ALONE in the template reaches a session with an older copy as the changed-template notice (item 304, 2026-12-21).

The version is content (a plain value of the flat recipe, not a comment), so the content hash of D-0979 differs and the user is told; the part that differs is the recipe's info.
"""
from __future__ import annotations

import re

from app.modules import template_notice as tn
from app.tests.test_template_notice import DEMO, _fresh_cache, _notice, world  # noqa: F401 - fixtures
from utils.table_keys import clear_data_analysis_recipe_cache


def _set_version(path, value: str) -> None:
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(r"(?m)^(  version: ).*$", rf"\g<1>'{value}'", text, count=1)
    assert n == 1, "the demo template has a line `info.version`"
    path.write_text(new, encoding="utf-8")
    clear_data_analysis_recipe_cache()


def test_a_change_of_the_version_alone_gives_the_notice_and_names_the_info(world):
    assert _notice(world) is None
    _set_version(world.template, "9.9")
    notice = _notice(world)
    assert notice is not None, "version is content: the hash differs, the user is told"
    assert [key for key, _ in notice.parts] == ["info"]
    assert notice.can_start_new and not notice.problems


def test_writing_the_same_version_again_gives_no_notice(world):
    current = re.search(r"(?m)^  version: '?([^'\n]*)'?\s*$", world.template.read_text(encoding="utf-8")).group(1)
    _set_version(world.template, current)
    assert _notice(world) is None
