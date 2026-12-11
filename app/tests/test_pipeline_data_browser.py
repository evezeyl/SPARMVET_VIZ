"""A pipeline deployment opens on the data its pipeline file hands, in the browser (slice W6; D-0974, D-0976, D-1007, D-1022, D-0966, D-0968, D-0764).

What the design expects (stated before the run, D-0561):
- `pipeline_test` with `pipeline-exploration-simple`: HOME opens the default recipe on the pipeline's data with NO question (no example-data notice), and ONE session is made
  whose register records, for every table, the origin kind "pipeline" and the path the pipeline file lists, with the session's own copy;
- `SPARMVET_PIPELINE_DATA` names, for one run, another pipeline file whose one listed file is missing: HOME names the missing file and the pipeline file where the theater would
  be, nothing is built, and no session is made (all or none).

The app runs in a process of its own (the deployment and the variable are set at launch, as a pipeline launcher does). Browser test: Playwright, about 1 minute per test.
Run: source tmpAI/env.sh; $PY -m pytest app/tests/test_pipeline_data_browser.py -q
"""
from __future__ import annotations

import os
import json
import shutil
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import yaml
from playwright.sync_api import Page, expect

from app.tests.fresh_user_data import with_fresh_user_data
from app.tests.subprocess_env import app_command, app_env

REPO = Path(__file__).resolve().parents[2]
PIPELINE = "testing/deployments/pipeline_test.yaml"
HANDOFF = REPO / "testing" / "data" / "by_dataset_id" / "pipeline_data.yaml"
RECIPE = "1_test_data_ST22_dummy"
MISSING_TABLE = "Quality_metrics"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _run(page: Page, tmp_path: Path, app_features: str, extra_env: dict, check):
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES=app_features, SPARMVET_DEPLOYMENT=with_fresh_user_data(PIPELINE, tmp_path), **extra_env)
    log = tmp_path / "server.log"
    with open(log, "w") as out:
        proc = subprocess.Popen(app_command(port), cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            url = f"http://127.0.0.1:{port}/"
            for _ in range(60):
                try:
                    urllib.request.urlopen(url, timeout=2)
                    break
                except Exception:
                    time.sleep(1)
            page.goto(url)
            check()
        finally:
            proc.terminate()
            proc.wait(timeout=20)
    text = log.read_text()
    assert "Traceback" not in text and "Unhandled error" not in text, text[-1500:]


def _registers(tmp_path: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((tmp_path / "user").rglob("sessions/s_*/session.json"))]


def test_pipeline_test_opens_on_the_pipelines_data_with_no_question(page: Page, tmp_path):
    listed = yaml.safe_load(HANDOFF.read_text(encoding="utf-8"))["tables"]

    def check():
        # the strip of the data choice is drawn only when the recipe opened on usable data (the demo recipe: a long opening, as in test_every_app_features_starts)
        expect(page.locator("#data_view")).to_have_count(1, timeout=180_000)
        assert page.locator("#home_example_data_notice").count() == 0, "a pipeline's data is handed in with no question"
        assert page.locator("#home_recipe_waiting_data").count() == 0
        for _ in range(30):
            if _registers(tmp_path):
                break
            time.sleep(1)

    _run(page, tmp_path, "pipeline-exploration-simple", {}, check)
    registers = _registers(tmp_path)
    assert len(registers) == 1, registers
    register = registers[0]
    meta = next(v for v in register["metadata_versions"] if v["id"] == register["current_metadata_version"])
    # D-1018: the tables that read the metadata file are recorded with the metadata version (`tables`), not as main data
    files = {**register["main_data"]["files"], "metadata_schema": meta, **{t: meta for t in meta.get("tables") or []}}
    assert set(files) == set(listed)
    for table, rec in files.items():
        # a table that reads the metadata's bytes is recorded with the metadata version (D-1018), so its path is the metadata's (the pipeline lists a file of equal bytes)
        expected = listed["metadata_schema" if rec is meta else table]["path"]
        assert rec["source"] == "pipeline" and rec["original_path"] == os.path.normpath(expected) and rec["stored"] and rec["copy_path"].startswith("data/"), (table, rec)


def test_the_variable_names_another_pipeline_file_and_a_missing_listed_file_imports_nothing(page: Page, tmp_path):
    run = tmp_path / "run_7"
    run.mkdir()
    shutil.copy(HANDOFF, run / "pipeline_data.yaml")
    text = (run / "pipeline_data.yaml").read_text(encoding="utf-8")
    text = text.replace(f"./testing/data/by_dataset_id/{MISSING_TABLE}.tsv", f"./testing/data/by_dataset_id/{MISSING_TABLE}_not_written.tsv")
    (run / "pipeline_data.yaml").write_text(text, encoding="utf-8")

    def check():
        waiting = page.locator("#home_recipe_waiting_data")
        expect(waiting).to_contain_text("the pipeline's data could not be imported, so nothing was imported", timeout=180_000)
        expect(waiting).to_contain_text(f"{MISSING_TABLE}_not_written.tsv")
        expect(waiting).to_contain_text(str(run / "pipeline_data.yaml"))
        assert page.locator("#data_view").count() == 0, "nothing is built"

    _run(page, tmp_path, "pipeline-exploration-simple", {"SPARMVET_PIPELINE_DATA": str(run / "pipeline_data.yaml")}, check)
    assert _registers(tmp_path) == [], "no session is made"
