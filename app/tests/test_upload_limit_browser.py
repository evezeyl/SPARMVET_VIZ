"""In a real browser: a data file above the limit of the deployment is not sent, and the user reads why; the same box then takes a file within the limit.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_upload_limit_browser.py -q
"""
import re

from playwright.sync_api import Page, expect

from app.tests.conftest import browser  # noqa: F401
from app.tests.example_data_page import auto_continue
from app.tests.test_shiny_data_import import OWN_FILE, REPO, _open_data_import
from app.tests.test_shiny_seed_places import LOCAL, running_app


def _deployment_with_a_small_limit(tmp_path) -> str:
    text = (REPO / LOCAL).read_text()
    text, changed = re.subn(r'(?m)^(\s*user_data:\s*).*$', lambda m: f'{m.group(1)}"{tmp_path / "user"}/"', text)
    assert changed == 1
    path = tmp_path / "deployment.yaml"
    path.write_text(text + "\nsize_limits:\n  max_data_file_mb: 1\n")
    return str(path)


def test_a_file_above_the_limit_is_not_sent_and_a_smaller_one_is(browser, tmp_path):
    large = tmp_path / "large.tsv"
    large.write_bytes(b"x\n" * 1_000_000)      # 2 MB
    with running_app("qa", _deployment_with_a_small_limit(tmp_path), tmp_path) as url:
        page: Page = browser.new_page()
        auto_continue(page)
        sent = []
        page.on("request", lambda request: sent.append(request.url) if "/upload/" in request.url else None)
        try:
            _open_data_import(page, url)
            page.set_input_files("#data_import_multi_upload", str(large))
            expect(page.locator(".shiny-notification", has_text="'large.tsv' is too large")).to_contain_text("at most 1.0 MB", timeout=30_000)
            expect(page.locator("#data_import_multi_upload_progress")).to_contain_text("Not uploaded: the file is too large.", timeout=15_000)
            assert sent == []
            page.set_input_files("#data_import_multi_upload", str(OWN_FILE))
            expect(page.locator("#data_import_assignment_ui")).to_contain_text(OWN_FILE.name, timeout=30_000)
            assert len(sent) == 1
        finally:
            page.close()
