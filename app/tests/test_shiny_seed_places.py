"""SEED-HOLDS-1 (ADR-104): the seed lines of the real handlers, in a real app (browser).

The pure functions are tested in test_plot_seeds.py; what only a running app can show is that the handlers
CALL them and put nothing between (a flag, a replaced number, a dropped argument). HOME draws no seed
(Eve, 2026-11-15): a layer that writes a number keeps it, a layer that writes none uses 0, in every place.

  1. a seed written in the recipe (123) holds in HOME (two sessions show the same picture), in the comparison
     original pane of Compare, in the export and its record
  2. a recipe that writes no seed (the layer is the modified jitter, which brings the default 0; an exact component with no seed is
     refused, D-1603, D-1632, so that is the only way to write none): 0 in every place, so two sessions show the SAME arrangement, the reference
     pane shows the same as the audited plot, and the export records seed 0 as `default` in `effective_run.yaml` (no recipe is
     written with it, D-1311)
  3. Reshuffle belongs to Audit mode (D-0341): in Audit mode the pin reaches HOME and the export, and the export lists it as a
     step (audit_steps.yaml, report); in Exploration, and in a setup with the audit off (`pipeline-exploration-simple`), the
     button is not shown and the plot is the recipe's plot
  4. a seed written once in plot_defaults counts for the exact component (D-1633): HOME says "recipe default", no Reshuffle

Each scenario starts its own app on a STAGED COPY of the recipes folder (the tracked plot file is never edited).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_shiny_seed_places.py -q
"""
import io
import re
import shutil
import socket
import subprocess
import time
import urllib.request
import zipfile
from contextlib import contextmanager
from pathlib import Path

from app.tests.conftest import own_run_folder
import pytest
from app.tests.example_data_page import auto_continue
import yaml
from PIL import Image, ImageChops
from playwright.sync_api import Page, expect

from app.tests.browser_view import set_compare, set_mode
from app.tests.conftest import browser  # noqa: F401
from app.tests.subprocess_env import app_command, app_env
from app.tests.test_shiny_smoke import _navigate_to_phenotype_plot, _wait_shiny
from app.tests.listed_data import copy_recipes

REPO = Path(__file__).resolve().parents[2]
PID = "phenotype_genome_length_fragmentation"
RECIPES = REPO / "testing/recipes"
PLOT_FILE_IN_RECIPES = Path("1_test_data_ST22_dummy/plots/phenotype_genome_length_dotplot.yaml")
WRITTEN = 'position: "jitter", random_state: 0}'     # the shipped plot writes its seed (item 3 of SEED-HOLDS-1)
LOCAL = "testing/deployments/local.yaml"
PIPELINE = "testing/deployments/pipeline_test.yaml"


MODIF_NAME = 'name: "modif_geom_jitter"'
EXACT_NAME = 'name: "plotnine_geom_point"'
BRINGS_ITS_OWN = "BRINGS_ITS_OWN"      # layer_params value: the layer is the modified jitter, which writes no seed and brings the default 0


def staged_deployment(deployment: str, layer_params: str, tmp_path: Path, recipe_seed: int | None = None) -> str:
    """A deployment file whose recipes folder is a COPY of the shipped one, with another written seed on the jitter layer of the
    phenotype plot, or `BRINGS_ITS_OWN`: the layer becomes `modif_geom_jitter` (the same points, the same mapping), which writes no seed
    and brings the default 0. An exact component with no written seed is REFUSED (D-1603, D-1632), so that is the only way to have
    "nothing written". The repository is never edited, so a killed run leaves nothing behind."""
    recipes = tmp_path / "recipes"
    copy_recipes(RECIPES, recipes)
    plot_file = recipes / PLOT_FILE_IN_RECIPES
    original = plot_file.read_text()
    assert WRITTEN in original, "the plot file changed: update this test"
    assert EXACT_NAME in original
    if layer_params == BRINGS_ITS_OWN:
        staged_plot = original.replace(EXACT_NAME, MODIF_NAME).replace(", " + WRITTEN, "}")
    else:
        staged_plot = original.replace(WRITTEN, layer_params)
    plot_file.write_text(staged_plot)
    if recipe_seed is not None:                 # PROVISIONAL (S3): the one seed of the whole recipe
        recipe_file = recipes / "1_test_data_ST22_dummy.yaml"
        text = recipe_file.read_text()
        assert "plot_defaults:\n  theme: modif_theme_minimal\n" in text
        recipe_file.write_text(text.replace("plot_defaults:\n  theme: modif_theme_minimal\n",
                                            f"plot_defaults:\n  random_state: {recipe_seed}\n  theme: modif_theme_minimal\n"))
    text = (REPO / deployment).read_text()
    text, n = re.subn(r'(?m)^(\s*data_analysis_recipes:\s*).*$', lambda m: f'{m.group(1)}"{recipes}/"', text)
    assert n == 1
    # WHY: a session is the recipe on its data and keeps its own copy of the template (D-0999, W2): with the shared user_data
    # folder the next scenario reopened the session of the one before and ran ITS copy, so the seed written here never arrived.
    text, n = re.subn(r'(?m)^(\s*user_data:\s*).*$', lambda m: f'{m.group(1)}"{tmp_path / "user"}/"', text)
    assert n == 1
    staged = tmp_path / "deployment.yaml"
    staged.write_text(text)
    return str(staged)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextmanager
def running_app(app_features: str, deployment: str, tmp_path):
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES=app_features, SPARMVET_DEPLOYMENT=deployment)
    log_folder = own_run_folder("seed_places")
    log_folder.mkdir(parents=True, exist_ok=True)
    with open(log_folder / f"{app_features}.log", "w") as out:
        proc = subprocess.Popen(app_command(port),
                                cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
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


def settle(page: Page, *ids: str) -> None:
    """Wait until every plot is drawn (an image in it) and the spinners are gone: a screenshot taken while a plot
    is still being drawn shows the spinner, not the picture."""
    for plot_id in ids:
        page.wait_for_selector(f"#{plot_id} img", timeout=60_000)
    page.wait_for_timeout(8_000)


THEATER_QUIET_MS = 2_000

# The export of the no-seed run took about 126 s at low load (measured 2026-12-13), so 120 s failed with no real fault. These are waits on a state
# (the download event, Shiny idle), only with a margin of a few times the measured time: a hang or a download that never comes still fails.
DOWNLOAD_WAIT_MS = 300_000
SHINY_WAIT_MS = 90_000


def wait_theater_quiet(page: Page, quiet_ms: int = THEATER_QUIET_MS) -> None:
    """Wait until the theater (`#dynamic_tabs`) has not changed for `quiet_ms`.

    Why: HOME draws its tabs twice when a recipe opens at once (the second session of one app process: its tables are stored and its plots are
    proven, so the opening takes no time). The first draw happens before the recipe selector's value has reached the server and uses the default
    recipe; the selector's value arrives a moment later and draws the same tabs again. A click that lands between the two draws is wiped with the old
    tabs (found 2026-11-24: the group tab "Curiosity" was clicked, then the first group was active again and the phenotype plot stayed hidden;
    it happens with the code of `dev` too). In the first session the opening takes about 15 s and hides it. The app side is reported to the owner
    (the double draw is a choice for HOME, not part of this test); the test waits until the draws are over before it navigates."""
    page.evaluate(
        """(quiet) => new Promise((resolve) => {
            const root = document.querySelector('#dynamic_tabs');
            let timer;
            const finish = () => { observer.disconnect(); resolve(); };
            const observer = new MutationObserver(() => { clearTimeout(timer); timer = setTimeout(finish, quiet); });
            observer.observe(root, {childList: true, subtree: true});
            timer = setTimeout(finish, quiet);
        })""",
        quiet_ms,
    )


def open_phenotype_plot(page: Page, url: str, choose_recipe: bool) -> None:
    page.goto(url)
    if choose_recipe:
        page.wait_for_selector("#data_analysis_recipe_id", timeout=90_000)
        _wait_shiny(page, 60_000)
        page.locator("#data_analysis_recipe_id").select_option("1_test_data_ST22_dummy")
        _wait_shiny(page, SHINY_WAIT_MS)
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=90_000)
    _wait_shiny(page, 60_000)
    wait_theater_quiet(page)
    if page.locator("#home_mode").count():
        _navigate_to_phenotype_plot(page)
    else:       # a setup with the audit off has no mode control (and only Exploration): open the group and the plot tab without it
        page.locator(".nav-link:has-text('Curiosity')").first.click()
        _wait_shiny(page)
        plot_tab = page.locator(".nav-link:has-text('Phenotype Genome Length Fragmentation')")
        if plot_tab.count() > 0:
            plot_tab.first.click()
            _wait_shiny(page)
    expect(page.locator(f"#plot_group_{PID}")).to_be_visible(timeout=SHINY_WAIT_MS)
    settle(page, f"plot_group_{PID}")


def open_export_panel(page: Page) -> None:
    if not page.locator("#export_bundle_download").is_visible():
        page.locator("#nav_accordion").get_by_text("Reproducibility bundle", exact=True).first.click()
        _wait_shiny(page)


def export_run_and_png(page: Page, with_recipe: bool = False):
    """`with_recipe` is kept only for the callers' sake; every bundle is whole (D-1315) and holds the session part with the recipe copy."""
    open_export_panel(page)
    _wait_shiny(page)
    page.locator("input[name=export_plot_format][value=png]").check(force=True)   # the picture is compared as a PNG
    page.locator("#export_user_name").fill("autotest")
    with page.expect_download(timeout=DOWNLOAD_WAIT_MS) as info:
        page.locator("#export_bundle_download").click()
    z = zipfile.ZipFile(io.BytesIO(Path(info.value.path()).read_bytes()))
    run = yaml.safe_load(z.read(next(n for n in z.namelist() if n.endswith("effective_run.yaml"))).decode())
    png = next(z.read(n) for n in z.namelist() if n.endswith(f"/plots/{PID}.png"))
    return run, png, z


def recipe_seeds(z: zipfile.ZipFile) -> set:
    """The `random_state` written on the jitter layers of the plot in the recipe copy of the bundle's session part (the recipe as it is: nothing is baked into it, D-1311)."""
    name = next(n for n in z.namelist() if "/session/" in n and n.endswith("1_test_data_ST22_dummy.yaml"))
    recipe = yaml.safe_load(z.read(name).decode())
    spec = next(g["plots"][PID] for g in recipe["analysis_groups"].values() if PID in g["plots"])
    return {l["params"].get("random_state") for l in spec["layers"] if (l.get("params") or {}).get("position") == "jitter"}


def seed_line(page: Page) -> str:
    """The seed line HOME shows with the phenotype plot (text only; it is never part of the picture)."""
    return " ".join(page.locator(f"#plot_seed_{PID}").inner_text().split())


def drawn_picture(page: Page, plot_id: str) -> str:
    """The picture HOME drew for a plot: the image the app sent to the browser (a data URL), not a screenshot of its card.

    WHY: a screenshot of the card depends on where the card sits in the window. The lineage panel above the plots
    (Audit mode) pushes the card below the window edge, so after a change of mode the browser scrolls it into view
    at another sub-pixel offset and its last pixel row differs (white or page grey) though the plot is the same
    (measured 2026-11-25: image sources identical, rows 0..479 identical, only row 480 differed)."""
    page.wait_for_selector(f"#{plot_id} img", timeout=60_000)
    return page.locator(f"#{plot_id} img").first.get_attribute("src")


def same_picture(a: bytes, b: bytes) -> bool:
    return ImageChops.difference(Image.open(io.BytesIO(a)).convert("RGB"),
                                 Image.open(io.BytesIO(b)).convert("RGB")).getbbox() is None


def test_a_seed_written_in_the_recipe_holds_in_home_the_original_pane_and_the_export(browser, tmp_path):
    with running_app("qa", staged_deployment(LOCAL, 'position: "jitter", random_state: 123}', tmp_path), tmp_path) as url:
        shots, runs = [], []
        for _ in range(2):                     # two sessions: each would draw its own seed if HOME drew over the recipe
            context = browser.new_context()
            auto_continue(context)      # W4b: the example-data question is answered "Continue" (example_data_page.py)
            page = context.new_page()
            try:
                open_phenotype_plot(page, url, choose_recipe=True)
                shots.append(page.locator(f"#plot_group_{PID}").screenshot())
                assert seed_line(page) == "seed 123, written in the recipe"
                expect(page.locator(f"#plot_reshuffle_btn_{PID}")).to_have_count(0)
                if len(shots) == 1:
                    set_mode(page, "audit")
                    set_compare(page, True)
                    settle(page, f"plot_group_{PID}", f"plot_group_{PID}_cmp_base")
                    reference = page.locator(f"#plot_group_{PID}_cmp_base").screenshot()
                    mine = page.locator(f"#plot_group_{PID}").screenshot()
                    assert same_picture(reference, mine), "the original pane does not show the recipe's seed"
                runs.append(export_run_and_png(page, with_recipe=len(runs) == 0))
            finally:
                context.close()
    assert same_picture(shots[0], shots[1]), "two sessions show different pictures: HOME drew over the recipe's seed"
    for run, _png, _z in runs:
        assert run["seeds_per_plot"][PID] == 123 and run["seed_source_per_plot"][PID] == "recipe"
        assert [r["seed"] for r in run["seeds_per_layer"][PID]] == [123]
    assert same_picture(runs[0][1], runs[1][1]), "the export of two sessions differs although the recipe fixes the seed"
    assert recipe_seeds(runs[0][2]) == {123}


def test_without_a_seed_in_the_recipe_every_place_uses_zero_and_two_sessions_show_the_same_arrangement(browser, tmp_path):
    with running_app("qa", staged_deployment(LOCAL, BRINGS_ITS_OWN, tmp_path), tmp_path) as url:
        page = browser.new_page()
        auto_continue(page)      # W4b: the example-data question is answered "Continue" (example_data_page.py)
        try:
            open_phenotype_plot(page, url, choose_recipe=True)
            assert seed_line(page) == "seed 0, default (nothing written in the recipe)"
            set_mode(page, "audit")
            set_compare(page, True)
            settle(page, f"plot_group_{PID}", f"plot_group_{PID}_cmp_base")
            reference = page.locator(f"#plot_group_{PID}_cmp_base").screenshot()
            mine = page.locator(f"#plot_group_{PID}").screenshot()
            assert same_picture(reference, mine), "the original pane was drawn with another seed than the audited plot"
            # a second session shows the SAME arrangement: nothing is drawn per session any more
            other_context = browser.new_context()
            auto_continue(other_context)      # W4b: the example-data question is answered "Continue" (example_data_page.py)
            other = other_context.new_page()
            try:
                open_phenotype_plot(other, url, choose_recipe=True)
                other_view = other.locator(f"#plot_group_{PID}").screenshot()
            finally:
                other_context.close()
            set_mode(page, "exploration")            # back to the Result plot: the page layout is then the same as the other session's (an extra strip row of Audit mode shifts the plot by a fraction of a pixel and the screenshots differ)
            settle(page, f"plot_group_{PID}")
            assert same_picture(other_view, page.locator(f"#plot_group_{PID}").screenshot()), \
                "two sessions show different arrangements: HOME drew a seed"
            run, _png, z = export_run_and_png(page, with_recipe=True)
        finally:
            page.close()
    assert run["seeds_per_plot"][PID] == 0 and run["seed_source_per_plot"][PID] == "default"
    assert [(r["seed"], r["source"]) for r in run["seeds_per_layer"][PID]] == [(0, "default")]
    assert "seeds_added_to_recipe" not in run and not any("reproducibility/" in n for n in z.namelist()), "no recipe is baked with the seeds (D-1311): the seed used is recorded in effective_run.yaml"


def test_reshuffle_is_not_offered_in_exploration_nor_when_the_audit_is_off(browser, tmp_path):
    """D-0341: the button is offered in Audit mode only. A setup with the audit off has no Audit mode, so no button and no pin."""
    simple, with_audit = tmp_path / "simple", tmp_path / "audit"
    simple.mkdir()
    with_audit.mkdir()
    with running_app("pipeline-exploration-simple", staged_deployment(PIPELINE, BRINGS_ITS_OWN, simple), simple) as url:
        page = browser.new_page()
        auto_continue(page)      # W4b: the example-data question is answered "Continue" (example_data_page.py)
        try:
            open_phenotype_plot(page, url, choose_recipe=False)
            assert page.locator("#home_mode").count() == 0, "this setup has no Audit mode"
            assert seed_line(page) == "seed 0, default (nothing written in the recipe)"
            expect(page.locator(f"#plot_reshuffle_btn_{PID}")).to_have_count(0)
        finally:
            page.close()
    with running_app("qa", staged_deployment(LOCAL, BRINGS_ITS_OWN, with_audit), with_audit) as url:
        page = browser.new_page()
        auto_continue(page)      # W4b: the example-data question is answered "Continue" (example_data_page.py)
        try:
            open_phenotype_plot(page, url, choose_recipe=True)
            set_mode(page, "exploration")
            expect(page.locator(f"#plot_reshuffle_btn_{PID}")).to_have_count(0)
            set_mode(page, "audit")
            expect(page.locator(f"#plot_reshuffle_btn_{PID}")).to_be_visible(timeout=10_000)
            set_mode(page, "exploration")
            expect(page.locator(f"#plot_reshuffle_btn_{PID}")).to_have_count(0, timeout=8_000)
        finally:
            page.close()


def test_the_reshuffle_pin_reaches_home_and_the_export_in_audit_mode(browser, tmp_path):
    with running_app("qa", staged_deployment(LOCAL, BRINGS_ITS_OWN, tmp_path), tmp_path) as url:
        page = browser.new_page()
        auto_continue(page)      # W4b: the example-data question is answered "Continue" (example_data_page.py)
        try:
            open_phenotype_plot(page, url, choose_recipe=True)
            exploration_before = drawn_picture(page, f"plot_group_{PID}")     # the recipe's plot, in Exploration
            set_mode(page, "audit")
            settle(page, f"plot_group_{PID}")
            run_a, png_a, _ = export_run_and_png(page)
            assert run_a["seed_source_per_plot"][PID] == "default" and run_a["seeds_per_plot"][PID] == 0
            assert seed_line(page) == "seed 0, default (nothing written in the recipe)"
            before = drawn_picture(page, f"plot_group_{PID}")
            btn = page.locator(f"#plot_reshuffle_btn_{PID}")
            expect(btn).to_be_visible(timeout=10_000)
            btn.click()
            _wait_shiny(page)
            settle(page, f"plot_group_{PID}")
            assert drawn_picture(page, f"plot_group_{PID}") != before, "HOME ignored the pinned seed"
            # once pinned there is nothing left to reshuffle: the control disappears, and the plot shows no error
            expect(page.locator(f"#plot_reshuffle_btn_{PID}")).to_have_count(0, timeout=8_000)
            assert page.locator(".shiny-output-error").count() == 0
            pinned_line = seed_line(page)
            assert re.fullmatch(r"seed \d+, pinned in the audit Remove the pinned seed", pinned_line), pinned_line
            pinned_picture = drawn_picture(page, f"plot_group_{PID}")
            # D-0341: with the pin stored, Exploration shows the recipe's plot (no pin, no button, the recipe's seed); Audit mode shows the pin again
            set_mode(page, "exploration")
            settle(page, f"plot_group_{PID}")
            assert drawn_picture(page, f"plot_group_{PID}") == exploration_before, "Exploration drew the pinned seed"
            assert seed_line(page) == "seed 0, default (nothing written in the recipe)"
            expect(page.locator(f"#plot_reshuffle_btn_{PID}")).to_have_count(0)
            set_mode(page, "audit")
            settle(page, f"plot_group_{PID}")
            assert re.fullmatch(r"seed \d+, pinned in the audit Remove the pinned seed", seed_line(page))
            # the way back: remove the pinned seed; the plot returns to the recipe's seed and Reshuffle is offered again
            page.locator(f"#plot_unpin_btn_{PID}").click()
            _wait_shiny(page)
            settle(page, f"plot_group_{PID}")
            expect(page.locator(f"#plot_reshuffle_btn_{PID}")).to_be_visible(timeout=8_000)
            assert seed_line(page) == "seed 0, default (nothing written in the recipe)"
            assert drawn_picture(page, f"plot_group_{PID}") == before, "removing the pinned seed did not bring the plot back"
            assert drawn_picture(page, f"plot_group_{PID}") != pinned_picture
            # after the way back the export holds no trace of the pin: the recipe's seed, no step, no word in the report
            run_c, png_c, z_c = export_run_and_png(page)
            assert run_c["seed_source_per_plot"][PID] == "default" and run_c["seeds_per_plot"][PID] == 0
            assert same_picture(png_c, png_a), "the export after removing the pin is not the export before it"
            names = z_c.namelist()
            assert not any(n.endswith("audit_steps.yaml") for n in names), "a step file was written for a removed pin"
            report_c = z_c.read(next(n for n in names if n.endswith("report.qmd"))).decode()
            assert "random_seed" not in report_c and "pinned" not in report_c.lower()
            btn.click()                          # pin again for the export below
            _wait_shiny(page)
            settle(page, f"plot_group_{PID}")
            run_b, png_b, z = export_run_and_png(page)
        finally:
            page.close()
    assert run_b["seed_source_per_plot"][PID] == "audit", "the export ignored the pinned seed"
    assert run_b["seeds_per_plot"][PID] != 0
    assert not same_picture(png_b, png_a)
    # the pin is a step of the audit trail: listed in audit_steps.yaml and in the report
    steps = yaml.safe_load(z.read(next(n for n in z.namelist() if n.endswith("audit_steps.yaml"))).decode())
    (step,) = steps["plot_seeds"][PID]
    assert step["action"] == "random_seed" and step["seed"] == run_b["seeds_per_plot"][PID] and step["reason"]
    report = z.read(next(n for n in z.namelist() if n.endswith("report.qmd"))).decode()
    assert "random_seed" in report and str(step["seed"]) in report


def test_a_recipe_default_seed_is_shown_holds_and_hides_reshuffle(browser, tmp_path):
    """PROVISIONAL (S3): plot_defaults.random_state is the seed of a layer that writes none; HOME says so, Reshuffle is
    not offered (a click would override the recipe's seed) and the export records it as the recipe default."""
    with running_app("qa", staged_deployment(LOCAL, 'position: "jitter"}', tmp_path, recipe_seed=5), tmp_path) as url:
        page = browser.new_page()
        auto_continue(page)      # W4b: the example-data question is answered "Continue" (example_data_page.py)
        try:
            open_phenotype_plot(page, url, choose_recipe=True)
            assert seed_line(page) == "seed 5, recipe default (plot_defaults)"
            expect(page.locator(f"#plot_reshuffle_btn_{PID}")).to_have_count(0)
            run, _png, _z = export_run_and_png(page)
        finally:
            page.close()
    assert run["seeds_per_plot"][PID] == 5 and run["seed_source_per_plot"][PID] == "recipe default"
