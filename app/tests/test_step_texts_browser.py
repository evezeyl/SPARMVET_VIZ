"""Headings and sentences of recipe steps in the browser (item 579, item 649).

# @deps
# consumes: app/handlers/audit_stack.py, app/modules/recipe_steps_block.py, app/handlers/export_handlers.py, app/modules/step_text_check.py
# @end_deps

A staged recipe (one table of 30 rows, a heading over two steps, a third step under a second heading) in a folder of `tmpAI/`; no tracked file is touched.
In the qa app features:

- Audit mode: the right panel shows each heading and sentence, the steps of a group are in a fold that is closed at first and opens;
- a change of one sentence only, after an export with the old words: after a reload, in a new session (the old one keeps its copy of the template), the new sentence is in the panel and no stored table was written again; the first press of Export gives only
  EXPORT_NOT_CREATED.txt with the old and the new words, a reload between changes nothing, the second press gives the export with the new words.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_step_texts_browser.py -q
"""
import io
import re
import socket
import subprocess
import time
import urllib.request
import zipfile
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.browser_view import open_export_panel, set_mode, show_place
from app.tests.conftest import own_run_folder
from app.tests.fresh_user_data import ONE_USER
from app.tests.subprocess_env import app_command, app_env
from app.tests.test_shiny_smoke import _open_app, _wait_shiny
from utils.example_data import example_data_text
from utils.recipe_factory import minimal_plot, minimal_recipe, minimal_schema

ANSWERS_THE_SESSION_LIST = True      # D-1058: HOME lists the sessions of a template and opens none by itself; this module clicks the list by hand (example_data_page.py)
REPO = Path(__file__).resolve().parents[2]
WORK = own_run_folder("browser_step_texts")
OLD = "Scores under five are test runs."
NEW = "Scores under five are test runs, not samples."


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _write_recipe(sentence: str) -> None:
    steps = [
        {"action": "modif_filter", "column": "score", "op": "ge", "value": 5, "na": "remove", "ui_label": "Keep the real runs", "description": sentence},
        {"action": "polars_sort", "by": ["score"], "maintain_order": True},
        {"action": "modif_filter", "column": "score", "op": "le", "value": 28, "na": "remove", "ui_label": "Leave out the controls"},
    ]
    schema = minimal_schema({"sample_id": "String", "year": "Int64", "score": "Int64"}, entity_key="sample_id", label="t", tier1=steps)
    schema["description"] = "One row per sample."
    plot = minimal_plot("t", {"x": "year"}, [{"name": "plotnine_geom_bar", "params": {}}], label="per year")
    plot["description"] = "The number of samples per year."
    recipe = minimal_recipe("t", label="T", schemas={"t": schema}, plots={"per_year": plot})
    recipe["info"]["description"] = "A table of 30 samples and one plot, for a browser test of the headings of recipe steps."
    group = recipe["analysis_groups"].pop("main")
    group.update({"ui_label": "TG", "description": "The one group."})
    recipe["analysis_groups"] = {"tg": group}
    (WORK / "recipes" / "t.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False), encoding="utf-8")


@pytest.fixture()
def staged_app():
    (WORK / "recipes").mkdir(parents=True, exist_ok=True)
    (WORK / "user").mkdir(exist_ok=True)
    (WORK / "t.tsv").write_text("sample_id\tyear\tscore\n" + "".join(f"s{i}\t{2000 + i % 3}\t{i}\n" for i in range(1, 31)), encoding="utf-8")
    _write_recipe(OLD)
    (WORK / "recipes" / "t.data.yaml").write_text(example_data_text("t", {"t": "../t.tsv"}), encoding="utf-8")
    deployment = WORK / "deployment.yaml"
    deployment.write_text(yaml.safe_dump({"deployment_type": "filesystem",
                                          "locations": {"data_analysis_recipes": str(WORK / "recipes"), "user_data": str(WORK / "user"),
                                                        "gallery": str(REPO / "assets" / "gallery_data")},
                                          "default_data_analysis_recipe": "t", "default_app_features": "qa", **ONE_USER}), encoding="utf-8")
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES="qa", SPARMVET_DEPLOYMENT=str(deployment))
    with open(WORK / "server.log", "w") as out:
        proc = subprocess.Popen(app_command(port), cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            url = f"http://127.0.0.1:{port}/"
            for _ in range(90):
                try:
                    urllib.request.urlopen(url, timeout=2)
                    break
                except Exception:
                    time.sleep(1)
            yield url
        finally:
            proc.terminate()
            proc.wait(timeout=20)


def _panel(page: Page):
    """Audit mode with the table shown: the box of its tier 1, opened down to the recipe steps."""
    set_mode(page, "audit")
    show_place(page, "T1:t", keep_chosen=False)
    _wait_shiny(page, 60_000)
    boxes = page.locator("#audit_tier_boxes")
    for fold in ("details.spv-sec", "details.spv-sec-part:has(.spv-step-groups)"):
        box = boxes.locator(fold).first
        expect(box).to_be_attached(timeout=30_000)
        if box.get_attribute("open") is None:
            box.locator(":scope > summary").click()
    return boxes


def _export(page: Page) -> zipfile.ZipFile:
    open_export_panel(page)
    page.locator("#export_user_name").fill("autotest")
    with page.expect_download(timeout=120_000) as info:
        page.locator("#export_bundle_download").click()
    data = Path(info.value.path()).read_bytes()
    _wait_shiny(page, 60_000)
    return zipfile.ZipFile(io.BytesIO(data))


def _reopen(page: Page, url: str, button: str) -> None:
    """The page after a reload: HOME lists the sessions of the template and opens none; `button` is the one the user clicks."""
    _open_app(page, url)
    expect(page.locator("#home_session_list")).to_be_visible(timeout=60_000)
    page.locator(button).click()
    _wait_shiny(page, 60_000)


def _stored() -> dict:
    return {p.name: p.stat().st_mtime_ns for p in (WORK / "user").rglob("*.parquet") if ".again_" not in str(p)}


def test_panel_groups_and_an_export_after_a_changed_sentence(page: Page, staged_app: str):
    _open_app(page, staged_app)
    boxes = _panel(page)
    expect(boxes.locator(".spv-step-heading")).to_have_text(["Keep the real runs", "Leave out the controls"])
    expect(boxes.locator(".spv-step-sentence")).to_have_text([OLD])
    expect(boxes.locator(".spv-step-count")).to_have_text(["30 -> 26 rows, 30 -> 26 entities", "26 -> 24 rows, 26 -> 24 entities"], timeout=60_000)
    group = boxes.locator(".spv-step-group").first
    expect(group.locator("li").first).to_be_hidden()
    group.locator("summary").click()
    expect(group.locator("li")).to_have_count(2)
    expect(group.locator("li").first).to_be_visible()

    assert "EXPORT_NOT_CREATED.txt" not in _export(page).namelist(), "the first export of a recipe has nothing to compare with"
    stored = _stored()
    assert stored, "no stored table under the user folder: the test would look at nothing"
    _write_recipe(NEW)
    _reopen(page, staged_app, "#session_list_new")      # the words of a changed template come with a new session: the old one keeps its own copy of the template
    expect(_panel(page).locator(".spv-step-sentence")).to_have_text([NEW], timeout=60_000)
    assert _stored() == stored, "a change of a sentence only built a table again at the load"

    first = _export(page)
    assert first.namelist() == ["EXPORT_NOT_CREATED.txt"]
    told = first.read("EXPORT_NOT_CREATED.txt").decode()
    assert OLD in told and NEW in told, told

    _reopen(page, staged_app, "#session_list_continue_0")      # a reload between the two presses: the page is new, so it tells the texts once more
    expect(_panel(page).locator(".spv-step-sentence")).to_have_text([NEW], timeout=60_000)
    again = _export(page)
    assert again.namelist() == ["EXPORT_NOT_CREATED.txt"]

    expect(page.locator("#export_bundle_download")).not_to_have_class(re.compile("export-not-ready"), timeout=60_000)
    second = _export(page)
    names = second.namelist()
    assert "EXPORT_NOT_CREATED.txt" not in names
    assert any(NEW in second.read(n).decode("utf-8", "ignore") for n in names if n.endswith((".yaml", ".qmd", ".md"))), names
