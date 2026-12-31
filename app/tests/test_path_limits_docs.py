"""D-1126: the numbers of the path limits are written in ONE place, `.claude/design/current_limits.md` (section "Length of names and folders"), as lines `LIMIT <name> = <number>`;
this test holds each number to the constant in the code, so a change of a constant that forgets the page fails here. The deployment pages link to that section; they and the user guide
must not carry the numbers (a number copied into several files drifts). The user guide does not link to it: the page is written for agents.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_path_limits_docs.py -q
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

from app.modules.session_data import SHORT_HASH_LENGTH
from utils import path_length

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / ".claude" / "design" / "current_limits.md"
SECTION = "Length of names and folders (the Windows path limit)"


def _build_module():
    spec = importlib.util.spec_from_file_location("build_portable_release", ROOT / "assets" / "scripts" / "build_portable_release.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def written() -> dict[str, int]:
    text = PAGE.read_text(encoding="utf-8")
    assert f"## {SECTION}" in text
    return {name: int(number) for name, number in re.findall(r"^LIMIT (\w+) = (\d+)", text, flags=re.M)}


def in_code() -> dict[str, int]:
    build = _build_module()
    return {
        "windows_max_path": path_length.WINDOWS_MAX_PATH,
        "user_data_budget": path_length.USER_DATA_RELATIVE_BUDGET,
        "app_folder_budget": path_length.APP_FOLDER_RELATIVE_BUDGET,
        "zip_path_limit": build.MAX_PATH_IN_ZIP,
        "stored_name_limit": path_length.USER_DATA_RELATIVE_BUDGET,
        "deepest_app_folder": path_length.longest_allowed_folder(path_length.USER_DATA_RELATIVE_BUDGET) - len("my_data") - 1,
        "unzip_folder": path_length.WINDOWS_MAX_PATH - build.MAX_PATH_IN_ZIP - 1 - 36 - 1,
        "short_hash_length": SHORT_HASH_LENGTH,
    }


def test_every_number_written_in_the_limits_section_equals_the_constant_in_the_code():
    assert written() == in_code()


def test_the_check_can_fail_a_changed_constant_is_seen(monkeypatch):
    monkeypatch.setattr(path_length, "USER_DATA_RELATIVE_BUDGET", path_length.USER_DATA_RELATIVE_BUDGET + 1)
    assert written() != in_code()


def test_the_readme_of_the_release_zip_says_how_to_avoid_a_path_too_long():
    """The limits page is not in the zip, so the tester guide itself has to give the advice."""
    text = (ROOT / "docs" / "deployment" / "_tester_guide.md").read_text(encoding="utf-8")
    for advice in (f"{path_length.WINDOWS_MAX_PATH + 1} characters", "Unzip it into a short folder", "Path too long"):      # the limit of Windows counts the end mark
        assert advice in text, advice


def test_the_pages_that_explain_the_limits_link_to_the_section_and_do_not_copy_the_numbers():
    deployment = [ROOT / "docs" / "deployment" / "release_howto.qmd"]
    tester = ROOT / "docs" / "deployment" / "_tester_guide.md"       # the README of the release zip: the page of the limits is not in the zip
    user = ROOT / "docs" / "user_guide" / "good_practice_recipes.qmd"
    numbers = {f"{n} characters" for n in (path_length.USER_DATA_RELATIVE_BUDGET, path_length.APP_FOLDER_RELATIVE_BUDGET, path_length.USER_DATA_RELATIVE_BUDGET)}
    for page in deployment:
        text = page.read_text(encoding="utf-8")
        assert "current_limits.md" in text and "Length of names and folders" in text, page
    for page in [*deployment, tester, user]:
        assert not [n for n in numbers if n in page.read_text(encoding="utf-8")], (page, "a number of the budget is copied here: link to the section instead")
    assert "current_limits" not in user.read_text(encoding="utf-8"), "a user page sends the reader to a page written for agents"
    assert "current_limits" not in tester.read_text(encoding="utf-8"), "the release zip does not hold that page"
