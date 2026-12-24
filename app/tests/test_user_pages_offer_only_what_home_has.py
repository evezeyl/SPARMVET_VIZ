"""A user page does not offer what HOME does not have.

"Remove from all the data" (one removal written in every table that holds an entity id) has no screen: a user page must not name it as something HOME does.
Developer pages that describe the library are not user pages and are not read here.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_user_pages_offer_only_what_home_has.py -q
"""
from pathlib import Path

DOCS = Path(__file__).resolve().parents[2] / "docs"


def test_no_user_guide_page_names_remove_from_all_the_data():
    pages = sorted((DOCS / "user_guide").glob("*.qmd"))
    assert pages
    found = [page.name for page in pages if "remove from all the data" in page.read_text(encoding="utf-8").lower()]
    assert not found, f"HOME has no 'remove from all the data': {found}"
