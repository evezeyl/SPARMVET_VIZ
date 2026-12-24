"""An `!include` of a session on disk that leaves the recipe's folder (case 10 of the security review of the BLUEPRINT session import). The import
refuses such a session (`libs/blueprint_arch/tests/test_session_hostile.py`); a file changed on disk still reaches the readers.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_include_read_outside.py -q
"""
import pytest

from app.blueprint.helper_request import recipe_files_text
from blueprint_arch.draft_session import DraftStore


@pytest.mark.xfail(strict=True, reason="slice 2 of the sessions plan (addendum): an include outside is refused when it is READ, also in the text sent to the Claude helper")
def test_the_text_for_the_helper_does_not_hold_a_file_outside_the_recipe_folder(tmp_path):
    sentinel = tmp_path / "victim.txt"
    sentinel.write_text("secret: sentinel-3f9a\n")
    store = DraftStore(tmp_path / "blueprint")
    session = store.new("r1", "R")
    session.recipe_file.write_text(f"id: r1\ninfo: {{ui_label: R}}\ndata_schemas:\n  A:\n    input_fields: !include {sentinel}\n")
    assert "sentinel-3f9a" not in recipe_files_text(store.open(session.id))
