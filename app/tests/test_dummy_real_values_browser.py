"""TEST_LAB, the effect of the controls that keep real values out of a shared file: "Dummy data" and "Anonymise" (control tests, item 402, group 3).

Every control is used on the screen and the DOWNLOADED files are read: the id map tick (REAL ids), invented and linked columns, the prefix of the fake ids, the
reuse of an earlier id map, and for Anonymise the id column, the personal columns and the pattern. "No real id" is searched in the bytes of every file of a zip.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_dummy_real_values_browser.py -q
"""
import io
import os
import re
import zipfile
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.testlab import words
from app.tests.conftest import shiny_app  # noqa: F401 -- re-exports fixture

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")

pytestmark = pytest.mark.skipif(_LAUNCH_APP_FEATURES not in ("developer", "qa"), reason="Test Lab is only enabled for developer and qa app features")

# Real ids that cannot turn up by chance in a header, a record or a fake id.
REAL_IDS = [f"REALISO-QZ{i:03d}" for i in range(1, 31)]
SPECIES = ["Ecoli", "Saureus", "Kpneumoniae", "Paeruginosa", "Efaecium"]
GENUS = ["Escherichia", "Staphylococcus", "Klebsiella", "Pseudomonas", "Enterococcus"]      # one genus per species
PAIRS = set(zip(SPECIES, GENUS))
COUNTS = list(range(101, 131))


OWNERS_OF_FARMS = [f"RealOwner{i:02d}" for i in range(1, 31)]                  # the second file: one column per way a column is handled
FARMS = [f"farm{i}" for i in range(5)]
COUNTIES = [f"county{i}" for i in range(5)]                                    # one county per farm
LABS = ["labA", "labB", "labC"]


def _data_text() -> str:
    rows = "".join(f"{sid}\t{SPECIES[i % 5]}\t{GENUS[i % 5]}\t{COUNTS[i]}\n" for i, sid in enumerate(REAL_IDS))
    return "sample\tspecies\tgenus\tcount\n" + rows


def _meta_text() -> str:
    rows = "".join(f"{sid},{OWNERS_OF_FARMS[i]},{FARMS[i % 5]},{COUNTIES[i % 5]},{LABS[i % 3]}\n" for i, sid in enumerate(REAL_IDS))
    return "Isolate ID,owner,farm,county,lab\n" + rows


def _wait_shiny(page: Page, timeout: int = 60_000) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=timeout)


def _open_tool(page: Page, app: ShinyAppProc, tool: str, ready: str) -> None:
    page.goto(app.url)
    page.wait_for_selector("#sidebar_nav", timeout=60_000)
    page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
    page.wait_for_selector("#tl-menu .accordion-button", timeout=120_000)
    _wait_shiny(page, timeout=120_000)          # HOME may still be opening its recipe: the shorter waits below are for one action
    page.locator("#nav_sidebar").get_by_role("button", name=tool, exact=True).click()
    page.wait_for_selector(ready, state="attached", timeout=60_000)


def _zip_of_download(page: Page, button: str) -> dict:
    with page.expect_download(timeout=60_000) as dl:
        page.click(button)
    with open(dl.value.path(), "rb") as fh:
        zf = zipfile.ZipFile(io.BytesIO(fh.read()))
    return {n: zf.read(n) for n in zf.namelist()}


def _table(data: bytes, sep: str = "\t") -> tuple[list, list]:
    lines = [r.split(sep) for r in data.decode("utf-8-sig").splitlines() if not r.startswith("#")]
    return lines[0], lines[1:]


def _column(data: bytes, name: str) -> list:
    header, rows = _table(data)
    return [r[header.index(name)] for r in rows]


def _real_ids_in(files: dict) -> list:
    """Every (file, real id) found: in the bytes of a file or in its name."""
    return [(n, sid) for n, data in files.items() for sid in REAL_IDS if sid.encode() in data or sid in n]


# -- dummy data ---------------------------------------------------------------------------------------------------------


def _upload_dummy(page: Page, app: ShinyAppProc, tmp_path) -> None:
    data = tmp_path / "data.tsv"
    data.write_text(_data_text(), encoding="utf-8")
    meta = tmp_path / "meta.csv"
    meta.write_text(_meta_text(), encoding="utf-8")
    _open_tool(page, app, "Dummy data", "#tl_dummy_files")
    page.set_input_files("#tl_dummy_files", [str(data), str(meta)])
    expect(page.locator("#tl_dummy_options_ui")).to_contain_text("meta.csv", timeout=60_000)
    page.select_option("[id^=tl_dummy_id_][id$=_0]", label="sample")
    page.select_option("[id^=tl_dummy_id_][id$=_1]", label="Isolate ID")


def _generate(page: Page, seed: int) -> dict:
    """Generate with a seed not used before in this page (the status line of the new run is told apart from the old one by it) and download."""
    page.fill("#tl_dummy_seed", str(seed))
    _wait_shiny(page)
    page.click("#tl_dummy_generate")
    expect(page.locator("#tl_dummy_status_ui")).to_contain_text(f"Made with seed {seed}", timeout=60_000)
    return _zip_of_download(page, "#tl_dummy_download")


def _pick(page: Page, input_id: str, label: str) -> None:      # `input_id` is a CSS selector: the name of a control holds a mark of its upload
    """Pick one option of a multiple selectize by clicking it."""
    control = page.locator(f"{input_id} + .selectize-control")
    control.locator(".selectize-input").click()
    control.locator(".selectize-dropdown-content [data-value]", has_text=re.compile(f"^{re.escape(label)}$")).click()
    expect(control.locator(".selectize-input .item", has_text=label)).to_have_count(1, timeout=30_000)
    page.keyboard.press("Escape")


def test_the_id_map_tick_decides_whether_a_real_id_is_anywhere_in_the_zip(page: Page, shiny_app: ShinyAppProc, tmp_path):
    _upload_dummy(page, shiny_app, tmp_path)

    off = _generate(page, 11)
    assert sorted(off) == ["data_dummy.tsv", "dummy_data.yaml", "meta_dummy.tsv"]
    assert _real_ids_in(off) == []

    page.check("#tl_dummy_keep_map")
    on = _generate(page, 12)
    assert sorted(on) == ["data_dummy.tsv", "dummy_data.yaml", "dummy_id_map.tsv", "meta_dummy.tsv"]
    header, rows = _table(on["dummy_id_map.tsv"])
    assert header == ["real_id", "fake_id"] and sorted(r[0] for r in rows) == REAL_IDS
    mapping = dict(rows)
    assert _column(on["data_dummy.tsv"], "sample") == [mapping[s] for s in REAL_IDS]          # the map is the true one, line by line
    assert _column(on["meta_dummy.tsv"], "Isolate ID") == [mapping[s] for s in REAL_IDS]
    assert _real_ids_in({n: d for n, d in on.items() if n != "dummy_id_map.tsv"}) == []        # only the map holds them

    page.uncheck("#tl_dummy_keep_map")
    again = _generate(page, 13)
    assert "dummy_id_map.tsv" not in again and _real_ids_in(again) == []


def test_an_invented_column_holds_no_real_value_and_the_others_only_real_ones(page: Page, shiny_app: ShinyAppProc, tmp_path):
    _upload_dummy(page, shiny_app, tmp_path)
    _pick(page, "[id^=tl_dummy_inv_][id$=_0]", "species")
    _pick(page, "[id^=tl_dummy_inv_][id$=_0]", "count")
    files = _generate(page, 21)
    species = _column(files["data_dummy.tsv"], "species")
    counts = _column(files["data_dummy.tsv"], "count")
    assert len(species) == 30 and not set(species) & set(SPECIES)
    assert all(re.fullmatch(r"-?\d+", c) for c in counts) and counts != [str(c) for c in COUNTS]      # a number is still a number, and not the file's column
    assert set(_column(files["data_dummy.tsv"], "genus")) <= set(GENUS)                             # the column that was not chosen holds real values


def test_what_is_chosen_for_the_second_file_is_done_to_the_second_file(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """Invented, linked and picked, each on a column of the SECOND file: a choice read for the first file only would send real values out."""
    _upload_dummy(page, shiny_app, tmp_path)
    _pick(page, "[id^=tl_dummy_inv_][id$=_1]", "owner")
    page.locator("#tl_dummy_options_ui details summary", has_text="belong together").nth(1).click()
    _pick(page, "[id^=tl_dummy_g_][id$=_1_0]", "farm")
    _pick(page, "[id^=tl_dummy_g_][id$=_1_0]", "county")
    meta = _generate(page, 22)["meta_dummy.tsv"]
    owners = _column(meta, "owner")
    assert len(owners) == 30 and not set(owners) & set(OWNERS_OF_FARMS)                        # invented: no real value
    assert set(zip(_column(meta, "farm"), _column(meta, "county"))) <= set(zip(FARMS, COUNTIES))  # linked: only real combinations
    assert set(_column(meta, "lab")) == set(LABS)                                             # picked: real values, every one of them


@pytest.mark.parametrize("linked", [False, True], ids=["not linked", "linked"])
def test_linked_columns_keep_the_real_combinations(page: Page, shiny_app: ShinyAppProc, tmp_path, linked):
    _upload_dummy(page, shiny_app, tmp_path)
    if linked:
        page.locator("#tl_dummy_options_ui details summary", has_text="belong together").first.click()
        _pick(page, "[id^=tl_dummy_g_][id$=_0_0]", "species")
        _pick(page, "[id^=tl_dummy_g_][id$=_0_0]", "genus")
    files = _generate(page, 31)
    made = set(zip(_column(files["data_dummy.tsv"], "species"), _column(files["data_dummy.tsv"], "genus")))
    if linked:
        assert made <= PAIRS
    else:
        assert not made <= PAIRS                                                  # the control case: without the link the columns are picked apart


def test_the_prefix_is_the_start_of_every_fake_id(page: Page, shiny_app: ShinyAppProc, tmp_path):
    _upload_dummy(page, shiny_app, tmp_path)
    page.fill("#tl_dummy_prefix", "ZZ-")
    files = _generate(page, 41)
    for ids in (_column(files["data_dummy.tsv"], "sample"), _column(files["meta_dummy.tsv"], "Isolate ID")):
        assert len(set(ids)) == 30 and all(re.fullmatch(r"ZZ-\d+", i) for i in ids)


def test_the_earlier_id_map_gives_every_real_id_its_earlier_fake_id(page: Page, shiny_app: ShinyAppProc, tmp_path):
    _upload_dummy(page, shiny_app, tmp_path)
    page.check("#tl_dummy_keep_map")
    first = _generate(page, 51)
    other_seed = _generate(page, 52)                                               # without the earlier map another seed numbers the ids differently
    assert _column(other_seed["data_dummy.tsv"], "sample") != _column(first["data_dummy.tsv"], "sample")

    earlier = tmp_path / "dummy_id_map.tsv"
    earlier.write_bytes(first["dummy_id_map.tsv"])
    page.set_input_files("#tl_dummy_ids_from", str(earlier))
    expect(page.locator("#tl_dummy_ids_from_progress")).to_contain_text("Upload complete", timeout=60_000)
    reused = _generate(page, 53)
    assert _column(reused["data_dummy.tsv"], "sample") == _column(first["data_dummy.tsv"], "sample")
    assert _column(reused["meta_dummy.tsv"], "Isolate ID") == _column(first["meta_dummy.tsv"], "Isolate ID")


# -- anonymise ----------------------------------------------------------------------------------------------------------

OWNERS = [f"OwnerName{i:02d}" for i in range(1, 7)]
ANIMALS = [f"REALANIMAL-{i:02d}" for i in range(1, 7)]


def _anon_text() -> str:
    return "sample\tanimal\towner\tresult\n" + "".join(f"{REAL_IDS[i]}\t{ANIMALS[i]}\t{OWNERS[i]}\tpos{i % 2}\n" for i in range(6))


def _anonymise(page: Page, expected_first: str) -> dict:
    """Click Anonymise, wait until the preview shows a code of this run, download."""
    _wait_shiny(page)
    page.click("#tl_anon_run")
    expect(page.locator("#tl_anon_preview_table")).to_contain_text(expected_first, timeout=60_000)
    return _zip_of_download(page, "#tl_anon_download")


def _shared_table(files: dict) -> bytes:
    """The one file of the folder to share (its name is told by a test of its own, below)."""
    names = [n for n in files if n.startswith("to_share/")]
    assert len(names) == 1 and names[0].startswith("to_share/anonymised_") and names[0].endswith(".tsv"), names
    return files[names[0]]


def test_the_name_of_the_file_of_the_user_is_not_in_the_files_and_the_screen_says_which_is_which(page: Page, shiny_app: ShinyAppProc, tmp_path):
    source = tmp_path / f"{REAL_IDS[0]}_lab.tsv"                                     # a file name that holds a real id
    source.write_text(_anon_text(), encoding="utf-8")
    _open_tool(page, shiny_app, "Anonymise", "#tl_anon_file")
    page.set_input_files("#tl_anon_file", str(source))
    expect(page.locator("select[id^=tl_anon_id_column_]")).to_be_attached(timeout=60_000)
    files = _anonymise(page, "ANON_0001")
    assert [n for n in files if n.startswith("to_share/")] == ["to_share/anonymised_data.tsv"]
    assert not [n for n in files if "_lab" in n] and not [n for n, d in files.items() if f"{REAL_IDS[0]}_lab".encode() in d]
    status = page.locator("#tl_anon_status_ui")
    expect(status).to_contain_text(f"Your file {source.name} is in the zip as to_share/anonymised_data.tsv")


def test_anonymise_replaces_the_chosen_column_and_keeps_personal_values_out_of_the_share_folder(page: Page, shiny_app: ShinyAppProc, tmp_path):
    source = tmp_path / "lab.tsv"
    source.write_text(_anon_text(), encoding="utf-8")
    _open_tool(page, shiny_app, "Anonymise", "#tl_anon_file")
    page.set_input_files("#tl_anon_file", str(source))
    expect(page.locator("select[id^=tl_anon_id_column_]")).to_be_attached(timeout=60_000)
    page.select_option("select[id^=tl_anon_id_column_]", "animal")                              # not the first column
    page.check("input[name^=tl_anon_personal_cols_][value=owner]")
    page.check("input[name^=tl_anon_personal_cols_][value=sample]")
    page.fill("#tl_anon_prefix", "BEAST")

    files = _anonymise(page, "BEAST_0001")
    share = {n: d for n, d in files.items() if n.startswith("to_share/")}
    private = {n: d for n, d in files.items() if n.startswith("keep_private/")}
    assert len(share) == 1 and "keep_private/mapping_animal.tsv" in private
    for value in ANIMALS + OWNERS + REAL_IDS[:6]:
        assert not [n for n, d in share.items() if value.encode() in d], value
    header, rows = _table(_shared_table(files))
    assert header == ["anon_animal", "result"]
    assert [r[0] for r in rows] == [f"BEAST_{i:04d}" for i in range(1, 7)]
    mapping_header, mapping_rows = _table(private["keep_private/mapping_animal.tsv"])
    mapped = {r[mapping_header.index("original_animal")]: r for r in mapping_rows}
    assert sorted(mapped) == ANIMALS
    assert all(OWNERS[i] in mapped[a] and REAL_IDS[i] in mapped[a] for i, a in enumerate(ANIMALS))   # the personal values are kept, in the private file


@pytest.mark.parametrize("pattern,shown,code", [("hash", "HX_", r"HX_[0-9A-F]{12}"), ("custom", "K007x", None)], ids=["hash", "custom"])
def test_the_anonymise_pattern_shapes_the_codes(page: Page, shiny_app: ShinyAppProc, tmp_path, pattern, shown, code):
    source = tmp_path / "lab.tsv"
    source.write_text("sample\tresult\n" + "".join(f"{sid}\tpos\n" for sid in REAL_IDS[:8]), encoding="utf-8")
    _open_tool(page, shiny_app, "Anonymise", "#tl_anon_file")
    page.set_input_files("#tl_anon_file", str(source))
    expect(page.locator("select[id^=tl_anon_id_column_]")).to_be_attached(timeout=60_000)
    page.select_option("#tl_anon_pattern", pattern)
    if pattern == "hash":
        page.fill("#tl_anon_prefix", "HX")
    else:
        page.fill("#tl_anon_custom_fmt", "K{:03d}x")
    files = _anonymise(page, shown)
    codes = _column(_shared_table(files), "anon_sample")
    assert len(set(codes)) == 8
    if code:
        assert all(re.fullmatch(code, c) for c in codes), codes
    else:
        assert codes == [f"K{i:03d}x" for i in range(1, 9)]
    assert not [n for n, d in files.items() if n.startswith("to_share/") and any(s.encode() in d for s in REAL_IDS)]


@pytest.mark.parametrize("pattern,box,said,value", [("custom", "#tl_anon_custom_fmt", "Format of the new ids", "SUBJ_{:05d}"),
                                                     ("sequential", "#tl_anon_prefix", "A new id starts with", "ANON")], ids=["format", "prefix"])
def test_the_result_line_says_the_value_used_for_an_emptied_box(page: Page, shiny_app: ShinyAppProc, tmp_path, pattern, box, said, value):
    source = tmp_path / "lab.tsv"
    source.write_text(_anon_text(), encoding="utf-8")
    _open_tool(page, shiny_app, "Anonymise", "#tl_anon_file")
    page.set_input_files("#tl_anon_file", str(source))
    expect(page.locator("select[id^=tl_anon_id_column_]")).to_be_attached(timeout=60_000)
    page.select_option("#tl_anon_pattern", pattern)
    page.fill(box, "")
    _anonymise(page, value.split("_")[0] + "_")
    expect(page.locator("#tl_anon_status_ui")).to_contain_text(words.used_default(said, value))


def test_changing_the_anonymise_pattern_keeps_what_was_typed(page: Page, shiny_app: ShinyAppProc, tmp_path):
    source = tmp_path / "lab.tsv"
    source.write_text(_anon_text(), encoding="utf-8")
    _open_tool(page, shiny_app, "Anonymise", "#tl_anon_file")
    page.set_input_files("#tl_anon_file", str(source))
    expect(page.locator("select[id^=tl_anon_id_column_]")).to_be_attached(timeout=60_000)
    page.fill("#tl_anon_prefix", "BEAST")
    page.select_option("#tl_anon_pattern", "custom")
    page.fill("#tl_anon_custom_fmt", "K{:03d}x")
    expect(page.locator("#tl_anon_prefix")).to_be_hidden()
    for pattern in ("hash", "custom", "sequential"):
        page.select_option("#tl_anon_pattern", pattern)
        _wait_shiny(page)
        page.wait_for_timeout(700)                                        # a box that is drawn again would be drawn by now
        _wait_shiny(page)
    expect(page.locator("#tl_anon_prefix")).to_have_value("BEAST")
    expect(page.locator("#tl_anon_custom_fmt")).to_have_value("K{:03d}x")
    expect(page.locator("#tl_anon_custom_fmt")).to_be_hidden()


def test_anonymise_refuses_when_the_chosen_personal_columns_cannot_be_read(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """The page sends something that is no list of columns: nothing is made. Going on with no columns would leave the personal ones in the file to share."""
    source = tmp_path / "lab.tsv"
    source.write_text(_anon_text(), encoding="utf-8")
    _open_tool(page, shiny_app, "Anonymise", "#tl_anon_file")
    page.set_input_files("#tl_anon_file", str(source))
    expect(page.locator("select[id^=tl_anon_id_column_]")).to_be_attached(timeout=60_000)
    _wait_shiny(page)
    name = page.locator("input[name^=tl_anon_personal_cols_]").first.get_attribute("name")        # the control of this upload
    page.evaluate("name => Shiny.setInputValue(name, 5, {priority: 'event'})", name)
    _wait_shiny(page)
    page.click("#tl_anon_run")
    expect(page.locator("#tl_anon_status_ui")).to_contain_text("Nothing was anonymised", timeout=60_000)
    _wait_shiny(page)
    expect(page.locator("#tl_anon_preview_table")).not_to_contain_text("ANON_")
    expect(page.locator("#tl_anon_download_ui")).to_contain_text("Nothing to download: no file was made.")
    expect(page.locator("#tl_anon_download_ui button")).to_be_disabled()
    expect(page.locator("#tl_anon_download")).to_have_count(0)          # no empty file can be taken


def test_anonymise_download_is_closed_before_the_run_and_after_an_unexpected_error(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """D-1799: that there is nothing to download is said, and a fault while the files are made is one line and no file (never an empty one)."""
    source = tmp_path / "small.tsv"
    source.write_text("sample_id\tx\ns1\ta\n", encoding="utf-8")
    _open_tool(page, shiny_app, "Anonymise", "#tl_anon_file")
    closed = page.locator("#tl_anon_download_ui")
    expect(closed).to_contain_text("Nothing to download yet: click Anonymise first.", timeout=60_000)
    expect(closed.locator("button")).to_be_disabled()
    page.set_input_files("#tl_anon_file", str(source))
    expect(page.locator("select[id^=tl_anon_id_column_]")).to_be_attached(timeout=60_000)
    _wait_shiny(page)
    page.select_option("#tl_anon_pattern", "custom")
    page.fill("#tl_anon_custom_fmt", "{nope}")                             # a format that cannot be used: the run fails
    _wait_shiny(page)
    page.click("#tl_anon_run")
    expect(page.locator("#tl_anon_status_ui")).to_contain_text("Nothing was anonymised", timeout=60_000)
    expect(page.locator("#tl_anon_status_ui")).to_contain_text("Suggestion:")
    expect(closed).to_contain_text("Nothing to download: no file was made.")
    expect(page.locator("#tl_anon_download")).to_have_count(0)


def test_anonymise_says_that_the_columns_could_not_be_read_and_not_that_no_file_was_uploaded(page: Page, shiny_app: ShinyAppProc, tmp_path):
    source = tmp_path / "ragged.tsv"
    source.write_text("sample_id\tx\ns1\ta\textra\n", encoding="utf-8")       # a line with more cells than the header
    _open_tool(page, shiny_app, "Anonymise", "#tl_anon_file")
    page.set_input_files("#tl_anon_file", str(source))
    expect(page.locator("#tl_anon_columns_ui")).to_contain_text("Could not read columns.", timeout=60_000)
    _wait_shiny(page)
    page.click("#tl_anon_run")
    status = page.locator("#tl_anon_status_ui")
    expect(status).to_contain_text("Nothing was anonymised: the columns of this file could not be read.", timeout=60_000)
    expect(status).not_to_contain_text("Upload a file first")
    expect(page.locator("#tl_anon_download_ui")).to_contain_text("Nothing to download: no file was made. The reason is above.")
    expect(page.locator("#tl_anon_download")).to_have_count(0)


@pytest.mark.parametrize("tool, upload", [("Dummy data", "#tl_dummy_files"), ("Anonymise", "#tl_anon_file")])
def test_a_file_that_is_not_utf_8_is_told_with_what_to_do(page: Page, shiny_app: ShinyAppProc, tmp_path, tool, upload):
    source = tmp_path / "town.csv"
    source.write_bytes("sample_id,town\ns1,Troms\u00f8\n".encode("latin-1"))
    _open_tool(page, shiny_app, tool, upload)
    page.set_input_files(upload, str(source))
    body = page.locator("body")
    expect(body).to_contain_text("town.csv is not UTF-8 text", timeout=60_000)
    expect(body).to_contain_text("open 'Prepare and check files'")
    expect(body).not_to_contain_text("Name another encoding")
