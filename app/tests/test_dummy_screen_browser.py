"""TEST_LAB, the Dummy data tool (the menu's section, once the panel Synthetic Data), dummy data with shared ids, in a real browser (DUMMY-DATA-SHARED-IDS; D-1352 to D-1355).

Two files are uploaded (a data table and a metadata table whose id columns have different names), the id column of each is chosen, the plan names the columns that
hold REAL values, and the zip that is downloaded holds dummy files that share their fake ids, keep the headers, and a record file with no real value.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_dummy_screen_browser.py -q
"""
import dataclasses
import io
import re
import os
import zipfile

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc
from test_lab import dummy

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")


# While HOME is still opening its first recipe the app is busy, and the Test Lab's screens come 30 to 49 s late (measured on a busy computer): every wait of this file allows for it.
OPENING_WAIT_MS = 120_000


def _wait_shiny(page: Page, timeout: int = OPENING_WAIT_MS) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=timeout)


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in ("developer", "qa"), reason="Test Lab is only enabled for developer and qa app features")
def test_dummy_data_screen_shares_ids_across_files(page: Page, shiny_app: ShinyAppProc, tmp_path):
    data = tmp_path / "data1.tsv"
    data.write_text("sample\tspecies\tcountry\tregion\ns1\tEcoli\tNO\tN\ns1\tEcoli\tSE\tS\ns2\tSaureus\tNO\tN\ns3\tEcoli\tDK\tS\n", encoding="utf-8")
    meta = tmp_path / "meta.csv"
    meta.write_text("Isolate ID,farm\ns1,A\ns2,B\ns3,A\ns4,C\n", encoding="utf-8")
    page.goto(shiny_app.url)
    page.wait_for_selector("#sidebar_nav", timeout=60_000)
    page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
    page.wait_for_selector("#tl-menu .accordion-button", timeout=OPENING_WAIT_MS)
    page.locator("#nav_sidebar").get_by_role("button", name="Dummy data", exact=True).click()     # the earlier tool of dummy data is a section of the menu in the left panel (TL9b)
    page.wait_for_selector("#tl_dummy_files", state="attached", timeout=OPENING_WAIT_MS)
    page.set_input_files("#tl_dummy_files", [str(data), str(meta)])
    expect(page.locator("#tl_dummy_options_ui")).to_contain_text("data1.tsv", timeout=OPENING_WAIT_MS)
    expect(page.locator("#tl_dummy_options_ui")).to_contain_text("meta.csv")
    page.select_option("[id^=tl_dummy_id_][id$=_0]", label="sample")
    page.select_option("[id^=tl_dummy_id_][id$=_1]", label="Isolate ID")
    page.fill("#tl_dummy_seed", "7")
    _wait_shiny(page)
    plan = page.locator("#tl_dummy_plan_ui")
    expect(plan).to_contain_text("REAL values", timeout=OPENING_WAIT_MS)                          # the list of the real-value columns is shown before generating
    expect(plan).to_contain_text("This tool does not anonymise")
    expect(plan).to_contain_text("meta.csv is written as meta_dummy.tsv: a tab-separated UTF-8 file")      # said before generating (item 348 (c))
    # before anything is made the download is shown closed, with the reason (D-1799)
    closed = page.locator("#tl_dummy_download_ui")
    expect(closed.locator("button")).to_be_disabled()
    expect(closed).to_contain_text("Nothing to download yet: click Generate dummy data first.")
    expect(page.locator("#tl_dummy_download")).to_have_count(0)
    # after an error: still closed, and the reason says so
    page.fill("#tl_dummy_seed", "abc")
    _wait_shiny(page)
    page.click("#tl_dummy_generate")
    expect(page.locator("#tl_dummy_status_ui")).to_contain_text("must be a whole number", timeout=OPENING_WAIT_MS)
    expect(closed).to_contain_text("Nothing to download: no file was made.")
    expect(page.locator("#tl_dummy_download")).to_have_count(0)
    page.fill("#tl_dummy_seed", "7")
    _wait_shiny(page)
    page.fill("#tl_dummy_prefix", "")
    _wait_shiny(page)
    page.click("#tl_dummy_generate")
    expect(page.locator("#tl_dummy_status_ui")).to_contain_text("Made with seed 7", timeout=OPENING_WAIT_MS)
    expect(page.locator("#tl_dummy_status_ui")).to_contain_text("A fake id starts with: ID (the box is empty, so this is used).")
    button = page.locator("#tl_dummy_download")
    expect(button).to_have_text("Download the dummy files and their record (.zip)")
    expect(button).to_have_class(re.compile(r"spv-tl-btn spv-tl-primary"))
    expect(closed).not_to_contain_text("Nothing to download")
    with page.expect_download() as dl:
        page.click("#tl_dummy_download")
    zf = zipfile.ZipFile(io.BytesIO(open(dl.value.path(), "rb").read()))
    names = zf.namelist()
    assert names == ["data1_dummy.tsv", "meta_dummy.tsv", "dummy_data.yaml"]              # no id map unless asked
    d1 = [r.split("\t") for r in zf.read("data1_dummy.tsv").decode().splitlines()]
    m1 = [r.split("\t") for r in zf.read("meta_dummy.tsv").decode().splitlines()]
    assert d1[0] == ["sample", "species", "country", "region"] and m1[0] == ["Isolate ID", "farm"]
    fake_data = {r[0] for r in d1[1:]}
    fake_meta = {r[0] for r in m1[1:]}
    assert len(d1) == 5 and len(m1) == 5
    assert len(fake_data) == 3 and len(fake_data & fake_meta) == 3 and len(fake_meta) == 4   # s1 s2 s3 share their fake ids; s4 is only in the metadata
    # the same real id has the same fake id in both files: data lines are s1 s1 s2 s3, metadata lines s1 s2 s3 s4
    assert d1[1][0] == d1[2][0] == m1[1][0] and d1[3][0] == m1[2][0] and d1[4][0] == m1[3][0]
    assert not (fake_data | fake_meta) & {"s1", "s2", "s3", "s4"}
    record = zf.read("dummy_data.yaml").decode()
    assert record.startswith("# NOT a data analysis recipe.") and "seed: 7" in record and "Ecoli" not in record


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in ("developer", "qa"), reason="Test Lab is only enabled for developer and qa app features")
def test_dummy_data_screen_more_lines_gives_new_ids_and_extends_the_metadata(page: Page, shiny_app: ShinyAppProc, tmp_path):
    data = tmp_path / "d.tsv"
    data.write_text("sample\tx\n" + "".join(f"s{i}\ta{i % 2}\n" for i in range(1, 5)), encoding="utf-8")
    meta = tmp_path / "m.tsv"
    meta.write_text("id\tfarm\n" + "".join(f"s{i}\tf{i % 2}\n" for i in range(1, 5)), encoding="utf-8")
    page.goto(shiny_app.url)
    page.wait_for_selector("#sidebar_nav", timeout=60_000)
    page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
    page.wait_for_selector("#tl-menu .accordion-button", timeout=OPENING_WAIT_MS)
    page.locator("#nav_sidebar").get_by_role("button", name="Dummy data", exact=True).click()     # the earlier tool of dummy data is a section of the menu in the left panel (TL9b)
    page.wait_for_selector("#tl_dummy_files", state="attached", timeout=OPENING_WAIT_MS)
    page.set_input_files("#tl_dummy_files", [str(data), str(meta)])
    expect(page.locator("#tl_dummy_options_ui")).to_contain_text("d.tsv", timeout=OPENING_WAIT_MS)
    page.select_option("[id^=tl_dummy_id_][id$=_0]", label="sample")
    page.select_option("[id^=tl_dummy_id_][id$=_1]", label="id")
    page.fill("[id^=tl_dummy_lines_][id$=_0]", "7")
    page.fill("#tl_dummy_seed", "3")
    _wait_shiny(page)
    plan = page.locator("#tl_dummy_plan_ui")
    expect(plan).to_contain_text("d.tsv: 3 more line(s) than the input: 3 new id(s)", timeout=OPENING_WAIT_MS)
    expect(plan).to_contain_text("m.tsv: has one line per id, so it is extended by 3")
    page.click("#tl_dummy_generate")
    expect(page.locator("#tl_dummy_status_ui")).to_contain_text("Made with seed 3", timeout=OPENING_WAIT_MS)
    with page.expect_download() as dl:
        page.click("#tl_dummy_download")
    zf = zipfile.ZipFile(io.BytesIO(open(dl.value.path(), "rb").read()))
    d = [r.split("\t")[0] for r in zf.read("d_dummy.tsv").decode().splitlines()[1:]]
    m = [r.split("\t")[0] for r in zf.read("m_dummy.tsv").decode().splitlines()[1:]]
    assert len(d) == len(set(d)) == 7 and len(m) == len(set(m)) == 7 and set(d) == set(m)


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in ("developer", "qa"), reason="Test Lab is only enabled for developer and qa app features")
def test_dummy_data_screen_passes_the_seed_to_the_plan(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """Two files whose ids differ (12 of 20 in common), 10 lines asked for the first, seed 7: the refusal stands in the plan BEFORE Generate, and the same text in the status after it."""
    a = tmp_path / "a.tsv"
    a.write_text("id\tv\n" + "".join(f"{i}\tx\n" for i in [f"a{k}" for k in range(8)] + [f"c{k}" for k in range(12)]), encoding="utf-8")
    b = tmp_path / "b.tsv"
    b.write_text("id\tv\n" + "".join(f"{i}\tx\n" for i in [f"b{k}" for k in range(8)] + [f"c{k}" for k in range(12)]), encoding="utf-8")
    page.goto(shiny_app.url)
    page.wait_for_selector("#sidebar_nav", timeout=60_000)
    page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
    page.wait_for_selector("#tl-menu .accordion-button", timeout=OPENING_WAIT_MS)
    page.locator("#nav_sidebar").get_by_role("button", name="Dummy data", exact=True).click()     # the earlier tool of dummy data is a section of the menu in the left panel (TL9b)
    page.wait_for_selector("#tl_dummy_files", state="attached", timeout=OPENING_WAIT_MS)
    page.set_input_files("#tl_dummy_files", [str(a), str(b)])
    expect(page.locator("#tl_dummy_options_ui")).to_contain_text("b.tsv", timeout=OPENING_WAIT_MS)
    page.select_option("[id^=tl_dummy_id_][id$=_0]", label="id")
    page.select_option("[id^=tl_dummy_id_][id$=_1]", label="id")
    page.fill("[id^=tl_dummy_lines_][id$=_0]", "10")
    page.fill("#tl_dummy_seed", "7")
    _wait_shiny(page)
    # The text of seed 7, asked of the tool itself. A part of it is not enough to wait for: until the page has sent the seed, the plan is that of the random starting seed, which can refuse in
    # nearly the same words ("it gets 9 lines", with another end).
    tables = [dataclasses.replace(dummy.read_table(a, name="a.tsv", separator="\t"), id_column="id", lines=10),
              dataclasses.replace(dummy.read_table(b, name="b.tsv", separator="\t"), id_column="id")]
    with pytest.raises(dummy.DummyRefused) as refused:
        dummy.plan(tables, seed=7)
    refusal = str(refused.value)
    assert "10 lines were asked" in refusal and "it gets 9 lines (no new repeats)" in refusal
    plan = page.locator("#tl_dummy_plan_ui")
    expect(plan).to_have_text(refusal, timeout=OPENING_WAIT_MS)   # the refusal of seed 7 is in the plan before Generate, and nothing else
    page.click("#tl_dummy_generate")
    status = page.locator("#tl_dummy_status_ui")
    expect(status).to_have_text(refusal, timeout=OPENING_WAIT_MS)
