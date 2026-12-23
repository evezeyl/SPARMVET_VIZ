"""The README of the export names exactly the table files that are in the zip, and says the true thing about T2 and T3 files (the review of the HOME pages, B2; D-1458).

Before: the "Tiers" line said "every plot has a T3 file" while a named place with no steps has no file and a plot has no table file of its own. The words "T3-steps hashes" named
what is the hash of the audit steps (and the Reshuffle seed pins, D-1330).
Third round: the list is read from the section 'Tables and plots' only (before, the backticked files of other sections hid an omission); MUTATION R3: the audited files are left out of that list.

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
    """The table files the README names in its list 'Tables and plots' (under their folder), and nowhere else: a sentence elsewhere in the page that names an audited file must not hide an omission
    from the list."""
    found, folder = set(), None
    section = readme.split("Tables and plots\n" + "-" * 20 + "\n", 1)[1].split("\nPlots reached by audit steps", 1)[0].split("\n  plot ", 1)[0]
    for line in section.splitlines():
        if re.fullmatch(r"  [^\s]+/", line):
            folder = line.strip()
        elif folder and (m := re.match(r"    (\S+\.tsv)\b", line)):
            found.add(folder + m.group(1))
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
    assert "every plot has a T3 file" not in readme and "T3-steps" not in readme and "audit-steps hash" not in readme
    assert "only for a named place that has steps" in readme


def test_the_list_of_tables_fails_when_the_audited_files_are_left_out_of_the_section(tmp_path, monkeypatch):
    """The reader must read the section only: the page names the audited files in other sentences, which must not fill the gap (the mutation that survived)."""
    nodes, shared = CASES["step_at_a_table"]
    readme, files = readme_and_files(tmp_path, monkeypatch, nodes, shared)
    audited = {f for f in files if f.endswith("_audited.tsv")}
    assert audited and audited <= listed_tables(readme)
    names = {a.rsplit("/", 1)[1] for a in audited}
    cut = "\n".join(l for l in readme.splitlines() if not (l.startswith("    ") and any(l.strip().startswith(n) for n in names) and "audit steps applied" in l))
    assert listed_tables(cut) != files, "the omission must be seen"
    assert audited & listed_tables(cut) == set()


def test_the_hash_is_named_for_what_it_covers(tmp_path, monkeypatch):
    readme, _files = readme_and_files(tmp_path, monkeypatch, *CASES["no_steps"])
    assert "audit steps and Reshuffle seed pins" in readme and "audit-steps/engine" not in readme


@pytest.mark.parametrize("name", ["no_steps", "step_at_a_table"])
def test_the_readme_says_how_to_open_the_tables_in_excel_and_no_table_starts_with_a_byte_order_mark(tmp_path, monkeypatch, name):
    """D-1285: the README holds the lines of `EXCEL_UTF8_LINES` (Data, From Text/CSV, File origin UTF-8, and that there is no byte-order mark), and no exported `.tsv` (the audited
    ones included) starts with a byte-order mark. It was held by a per-plot T3 test removed with the `from:` change.
    MUTATION X1: the README without `*EXCEL_UTF8_LINES`; MUTATION X2: a table written with `utf-8-sig`."""
    from app.handlers.export_handlers import EXCEL_UTF8_LINES

    nodes, shared = CASES[name]
    world = world_of(tmp_path, shared)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))[0]))
    readme = " ".join(archive.read(next(n for n in archive.namelist() if n.endswith("README.txt"))).decode().split())
    for line in EXCEL_UTF8_LINES:
        assert " ".join(line.split()) in readme
    assert "Data, From Text/CSV" in readme and "File origin to UTF-8" in readme and "no byte-order mark" in readme
    tables = [n for n in archive.namelist() if n.endswith(".tsv")]
    assert tables
    assert [n for n in tables if archive.read(n).startswith(b"\xef\xbb\xbf")] == []
