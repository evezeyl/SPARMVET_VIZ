"""The README of the export names exactly the table files that are in the zip, and says the true thing about T2 and T3 files (the review of the HOME pages, B2; D-1458).

Before: the "Tiers" line said "every plot has a T3 file" while a named place with no steps has no file and a plot has no table file of its own. The words "T3-steps hashes" named
what is the hash of the audit steps (and the Reshuffle seed pins, D-1330).

Mutation index (each seen failing): MUTATION R1 the README lists a file the zip does not hold; MUTATION R2 the old sentence "every plot has a T3 file" is back.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_readme_names_the_files.py -q
"""
import io
import re
import zipfile

import pytest

from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_export_audited_tables import _fresh_cache, step, world_of  # noqa: F401 (the fixture is used by name)
from app.tests.test_export_download_path import _download_function, _run

CASES = {
    "no_steps": ([], False),
    "one_plot_step": ([step("T2:c_t2", op="ne", value=4, reason="one plot", for_plot="p_plain")], False),
    "step_at_a_table": ([step("T1:T", op="ne", value=4, reason="a table")], False),
    "shared_t3": ([step("T3:p_steps_t3", op="ne", value=4, reason="shared", for_plot="p_steps")], True),
}


def readme_and_files(tmp_path, monkeypatch, nodes, shared):
    world = world_of(tmp_path, shared)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))[0]))
    top = archive.namelist()[0].split("/")[0]
    readme = archive.read(next(n for n in archive.namelist() if n.endswith("README.txt"))).decode()
    files = {n[len(top) + 1:] for n in archive.namelist() if n.endswith(".tsv") and not n.startswith(f"{top}/session/")}
    return readme, files


def listed_tables(readme: str) -> set:
    """The table files the README names: the lines of 'Tables and plots' under their folder, and every file written with its folder in backticks."""
    found, folder = set(), None
    section = readme.split("Tables and plots", 1)[1].split("\nPlots reached by audit steps", 1)[0].split("\n  plot ", 1)[0]
    for line in section.splitlines():
        if re.fullmatch(r"  [^\s]+/", line):
            folder = line.strip()
        elif folder and (m := re.match(r"    (\S+\.tsv)\b", line)):
            found.add(folder + m.group(1))
    found |= set(re.findall(r"`([^`\s]+\.tsv)`", readme))
    return found


@pytest.mark.parametrize("name", sorted(CASES))
def test_the_readme_names_exactly_the_table_files_of_the_zip(tmp_path, monkeypatch, name):
    nodes, shared = CASES[name]
    readme, files = readme_and_files(tmp_path, monkeypatch, nodes, shared)
    assert files, "the zip holds table files"
    assert listed_tables(readme) == files, (sorted(listed_tables(readme) ^ files))


@pytest.mark.parametrize("name", sorted(CASES))
def test_the_readme_does_not_say_that_every_plot_has_a_t3_file(tmp_path, monkeypatch, name):
    nodes, shared = CASES[name]
    readme, files = readme_and_files(tmp_path, monkeypatch, nodes, shared)
    assert "every plot has a T3 file" not in readme and "T3-steps" not in readme
    assert "only for a named place that has steps" in readme
