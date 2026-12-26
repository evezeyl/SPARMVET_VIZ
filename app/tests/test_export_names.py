"""The names an export makes from ids and labels (`app/modules/export_names.py`, `app/handlers/export_handlers.py`; D-1279, D-1283, D-1286; TABLE-FOLDER-COLLISION-GUARD).

What is checked, headless, with small invented data under `tmp_path`:
- pure: the label keeps its letters (NFC, other characters `_`, 40 characters, a reserved name gets a `_`); the folder of a table key keeps its letters and two keys that would share a folder get two
  (`name`, `name_2`); a plot's file is its id in NFC; the figure id and the render name are ASCII and one to one (two plots whose ids differ only in a letter do not share a cross-reference);
- through the real download generator, on a recipe with two plotted tables: ids that differ only in the Nordic letters give two folders, each with its own `T1.tsv` and its own plot; ids that differ
  only by capitals (a file system that ignores capitals would merge them) give `Tab` and `tab_2`; the README and the report name the folder of each table; every member name of the zip is NFC and a
  UTF-8 name; the same export twice gives the same names (the order is the order of the recipe);
- the name of the download: the letters stay, it is NFC, and Shiny turns a name with letters into the RFC 5987 form (`filename*=utf-8''...`) (read from the installed Shiny: a test fails when that
  changes).

Mutation index (each was made once and the named test failed):
  M1 `folder_names` without the guard (the plain name for every key)          -> test_two_tables_that_a_file_system_would_merge_get_two_folders, test_the_folder_guard
  M2 `bundle_label` back to `[^A-Za-z0-9_-]` -> `_`                             -> test_the_label_keeps_its_letters
  M3 `figure_id` back to `[^A-Za-z0-9]` -> `-`                                  -> test_two_plot_ids_that_differ_only_in_a_letter_do_not_share_a_figure_id
  M4 `plot_file` does not normalise                                             -> test_a_plot_file_is_written_in_nfc

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_names.py -q
"""
from __future__ import annotations

import re
import inspect
import io
import shutil
import unicodedata
import urllib.parse
import zipfile

import pytest

from app.modules.program_run import run_group
from app.modules import export_names as en
from app.tests.test_cache_chain import World, bump
from app.tests.test_export_download_path import _download_function, _run
from utils.table_keys import clear_data_analysis_recipe_cache

AE, OE, AA, UAE, UOE, UAA = "æøåÆØÅ"
AA_NFD = unicodedata.normalize("NFD", AA)


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


# ---------------------------------------------------------------- pure

def test_the_label_keeps_its_letters():
    """MUTATION M2 fails here."""
    assert en.bundle_label("Tr" + OE + "ndelag " + UAA + "r 2026!") == "Tr" + OE + "ndelag_" + UAA + "r_2026_"
    assert en.bundle_label("Troms" + OE + "_" + UAA + "se") != en.bundle_label("Troms" + OE + "_" + UOE + "se"), "two labels that differ only in a letter stay two names"
    assert en.bundle_label("   ") == "user" and en.bundle_label("") == "user"
    assert en.bundle_label("x" * 80) == "x" * 40
    assert en.bundle_label("m" + AA_NFD + "l") == "m" + AA + "l"
    assert en.bundle_label("con") == "con_", "a name that Windows reserves for a device"
    assert len(en.bundle_label(OE * 80).encode("utf-8")) == 80, "40 letters of 2 bytes: far under the 255 bytes of a file name"


def test_the_folder_guard():
    """MUTATION M1 fails here: two keys, one folder name, two folders; the first keeps the plain name; the order of the keys decides, so the same recipe gives the same names."""
    names = en.folder_names(["Tab", "tab", "tab", UAA + "se", AA + "se", AA_NFD + "se", "a b", "a_b", "__anchor__"])
    assert names["Tab"] == "Tab" and names["tab"] == "tab_2"
    assert names[UAA + "se"] == UAA + "se" and names[AA + "se"] == AA + "se_2" and names[AA_NFD + "se"] == AA + "se_3"
    assert names["a b"] == "a_b" and names["a_b"] == "a_b_2"
    assert names["__anchor__"] == "__anchor__"
    folded = {n.lower() for n in names.values()}
    assert len(folded) == len(names), "every folder name is its own name even on a file system that ignores capitals"
    assert all(unicodedata.is_normalized("NFC", n) for n in names.values())
    assert en.folder_names(["Tab", "tab", "tab"]) == {"Tab": "Tab", "tab": "tab_2"}, "a key seen twice is one key"
    assert en.folder_names([]) == {}


def test_letters_that_differ_give_different_folders_without_a_suffix():
    names = en.folder_names(["t" + AE + "b", "t" + OE + "b", "t" + AA + "b", "tab", "tub"])
    assert list(names.values()) == ["t" + AE + "b", "t" + OE + "b", "t" + AA + "b", "tab", "tub"]


def test_a_plot_file_is_written_in_nfc():
    """MUTATION M4 fails here."""
    assert en.plot_file("pl" + AA_NFD + "tt") == "pl" + AA + "tt"
    assert en.plot_file("plot_a") == "plot_a"


def test_two_plot_ids_that_differ_only_in_a_letter_do_not_share_a_figure_id():
    """MUTATION M3 fails here: the figure id and the render name are ASCII and one to one."""
    ids = ["pl" + AE + "tt", "pl" + OE + "tt", "pl" + AA + "tt", "pl_tt"]
    figs = [en.figure_id(i) for i in ids]
    assert len(set(figs)) == len(figs) == 4
    renders = [en.render_name(i) for i in ids]
    assert len(set(renders)) == 4
    for value in figs + renders:
        assert value.isascii() and " " not in value
    assert en.figure_id("multi_resistance") == "fig-multi-resistance", "an ASCII plot id has the figure id it had"
    assert en.render_name("multi_resistance") == "multi_resistance"
    assert "-" not in en.render_name("a" + AA)


# ---------------------------------------------------------------- the name of the download

def test_the_download_name_keeps_the_letters_and_shiny_sends_it_as_rfc_5987():
    """The name made for the download is NFC and holds the letters; the header is built by Shiny: a name that quoting changes goes as `filename*=utf-8''...` (RFC 5987). The test reads the installed
    Shiny, so a version that stops doing so fails here (read: shiny/session/_session.py, `_handle_request_impl`)."""
    from shiny.session import _session
    source = inspect.getsource(_session)
    assert "filename*=utf-8''" in source and "urllib.parse.quote(filename)" in source
    name = "20261212_101010_" + en.bundle_label("Tr" + OE + "ndelag " + UAA + "se") + "_results.zip"
    assert name == "20261212_101010_Tr" + OE + "ndelag_" + UAA + "se_results.zip"
    quoted = urllib.parse.quote(name)
    assert quoted != name and quoted.isascii(), "the letters are percent-encoded UTF-8, so the header is ASCII"
    assert urllib.parse.unquote(quoted) == name, "the browser decodes the name back, letters and all"
    assert "%C3%B8" in quoted and "%C3%85" in quoted


# ---------------------------------------------------------------- the bundle of a recipe with two plotted tables

class TwoTables(World):
    """A recipe 'tiny' with the tables `ids` read directly by one plot each (the data of each in its own file); the data file of the base class is not used."""

    def __init__(self, root, ids, plot_ids=None):
        self.ids = list(ids)
        self.plot_ids = list(plot_ids) if plot_ids else [f"plot_{n}" for n in range(len(self.ids))]
        super().__init__(root)

    def write_data_analysis_recipe(self, **kw) -> None:
        tables, groups, listing = [], [], []
        for number, tid in enumerate(self.ids):
            data = self.data_dir / f"file{number}.tsv"
            data.write_bytes(f"sample_id\tgroup\ns{number}a\tA\ns{number}b\tB\ns{number}c\tB\n".encode("utf-8"))
            tables.append(f"""  {tid}:
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: {tid.replace('-', '_')}_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: Categorical, ui_label: Sample, is_entity_id: true}}
      group: {{original_name: group, type: Categorical, ui_label: Group}}
    tier1: {{steps: []}}""")
            groups.append(f"""      {self.plot_ids[number]}:
        ui_label: Plot {tid}
        from: {tid}
        mapping: {{x: group}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}""")
            listing.append(f"  {tid}: {{path: ../data/{data.name}}}")
        entry = self.data_analysis_recipes_dir / "tiny.yaml"
        entry.write_bytes(("id: tiny\ninfo: {ui_label: Tiny}\ndata_engine: python-polars\nplot_engine: python-plotnine\ndata_schemas:\n" + "\n".join(tables)
                           + "\nanalysis_groups:\n  g:\n    ui_label: G\n    plots:\n" + "\n".join(groups) + "\n").encode("utf-8"))
        side = self.data_analysis_recipes_dir / "tiny.data.yaml"
        side.write_bytes(("recipe_id: tiny\ntables:\n" + "\n".join(listing) + "\n").encode("utf-8"))
        for f in (entry, side):
            bump(f)

    def write_data(self, text: str) -> None:
        pass


def _bundle(world, monkeypatch, **kw):
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, **kw))
    assert len(yielded) == 1
    return zipfile.ZipFile(io.BytesIO(yielded[0]))


def _members(z):
    return z.namelist()


def _folders_with_data(z):
    return sorted({n.split("/")[1] for n in z.namelist() if n.endswith("/T1.tsv")})


def test_ids_that_differ_only_in_the_nordic_letters_get_their_own_folders(tmp_path, monkeypatch):
    ids = ["t" + AE + "b", "t" + OE + "b", "t" + AA + "b"]
    z = _bundle(TwoTables(tmp_path, ids), monkeypatch)
    assert "EXPORT_NOT_CREATED.txt" not in z.namelist(), z.namelist()
    assert _folders_with_data(z) == sorted(ids), "one folder for each id, with the letters, no `_` and no suffix"
    for number, tid in enumerate(ids):
        text = z.read(next(n for n in z.namelist() if n.endswith(f"/{tid}/T1.tsv"))).decode("utf-8")
        own = [line for line in text.splitlines() if line.endswith("\tfalse")]                   # a line the table has; the others are lines completed from the other tables
        assert [line.split("\t")[0] for line in own] == [f"s{number}a", f"s{number}b", f"s{number}c"], "each folder holds the data of its own table"
    plots = [n for n in z.namelist() if "/plots/" in n and not n.endswith("_notes.txt")]      # the pictures; each also has its notes file
    assert len(plots) == 3 and len({p.split("/")[1] for p in plots}) == 3, plots


def test_two_tables_that_a_file_system_would_merge_get_two_folders(tmp_path, monkeypatch):
    """MUTATION M1 fails here: `Tab` and `tab` are two tables, and on Windows or macOS one folder; the second gets `tab_2`, and the README says which folder is which table."""
    z = _bundle(TwoTables(tmp_path, ["Tab", "tab"]), monkeypatch)
    folders = _folders_with_data(z)
    assert len(folders) == 2 and len({f.lower() for f in folders}) == 2, folders
    assert "Tab" in folders and "tab_2" in folders
    readme = z.read(next(n for n in z.namelist() if n.endswith("/README.txt"))).decode("utf-8")
    assert "  tab_2/   (the table 'tab'" in readme and "\n  Tab/\n" in readme


def test_every_member_name_is_nfc_and_a_utf_8_name_and_the_export_is_repeatable(tmp_path, monkeypatch):
    ids = ["t" + AA + "b", "t" + OE + "b"]
    first = _bundle(TwoTables(tmp_path / "a", ids), monkeypatch)
    second = _bundle(TwoTables(tmp_path / "b", ids), monkeypatch)
    # the first part is the time stamp; the session folder is named with the time of its making
    strip = lambda z: sorted(re.sub(r"^session/s_[0-9T]+_[0-9a-f]+/", "session/<id>/", n.split("/", 1)[1]) for n in z.namelist() if "/" in n)
    assert strip(first) == strip(second), "the same recipe gives the same names"
    for info in first.infolist():
        assert unicodedata.is_normalized("NFC", info.filename), info.filename
        if not info.filename.isascii():
            assert info.flag_bits & 0x800, f"{info.filename}: not flagged as UTF-8"
        assert "�" not in info.filename


def test_a_label_with_letters_is_the_name_of_the_bundle_folder(tmp_path, monkeypatch):
    z = _bundle(TwoTables(tmp_path, ["t" + AA + "b"]), monkeypatch, extra_values={"export_user_name": "Tr" + OE + "ndelag " + UAA + "se"})
    tops = {n.split("/")[0] for n in z.namelist()}
    assert len(tops) == 1 and ("_Tr" + OE + "ndelag_" + UAA + "se") in next(iter(tops)), tops


def test_the_bundle_label_typed_is_in_the_folder_the_record_and_the_report(tmp_path, monkeypatch):
    """The control "Bundle label / name" (D-1799): what is typed names the folder, is the author of the report and is the "User" of README.txt."""
    z = _bundle(TwoTables(tmp_path, ["tab"]), monkeypatch, extra_values={"export_user_name": "lab two"})
    tops = {n.split("/")[0] for n in z.namelist()}
    assert len(tops) == 1 and next(iter(tops)).endswith("_lab_two"), tops
    qmd = z.read(next(n for n in z.namelist() if n.endswith("/report.qmd"))).decode("utf-8")
    assert re.search(r'^author: ["\']?lab_two["\']?$', qmd, re.M), qmd[:400]
    readme = z.read(next(n for n in z.namelist() if n.endswith("/README.txt"))).decode("utf-8")
    assert "User             : lab_two\n" in readme


@pytest.mark.skipif(not shutil.which("quarto") or not (shutil.which("lualatex") or shutil.which("xelatex")) or not shutil.which("pdftotext"),
                    reason="the PDF test needs Quarto, a LaTeX engine (lualatex or xelatex) and pdftotext")
def test_the_pdf_report_of_a_recipe_with_the_nordic_letters_in_its_ids_renders_and_holds_the_letters(tmp_path, monkeypatch):
    """The figure files the report reads are ASCII (`render_name`), so the letters of the ids reach only the text, which LuaLaTeX sets in a font that has them. This renders the report.qmd of the
    bundle for real (Quarto and LuaLaTeX of this machine; the TinyTeX of the release and Windows are NOT tested here) and reads the words back from the PDF."""
    import re
    import subprocess
    ids = ["t" + AE + "b", "t" + OE + "b", "t" + AA + "b"]
    plot_ids = ["pl" + AE, "pl" + OE, "pl" + AA]
    world = TwoTables(tmp_path / "w", ids, plot_ids)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    z = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, extra_values={"export_report_format": "pdf"}))[0]))
    names = {n.split("/", 1)[-1]: n for n in z.namelist()}
    qmd = z.read(names["report.qmd"]).decode("utf-8")
    work = tmp_path / "render"
    (work / "_render").mkdir(parents=True)
    for pid in plot_ids:
        png = next(n for n in z.namelist() if n.endswith(f"/plots/{pid}.png"))
        (work / "_render" / f"{en.render_name(pid)}.png").write_bytes(z.read(png))
    for extra in (n for n in names if n.endswith((".lua", ".scss"))):
        (work / extra).write_bytes(z.read(names[extra]))
    (work / "report.qmd").write_text(qmd, encoding="utf-8")
    assert all(ord(c) < 128 for c in re.findall(r"_render/\S+?\.png", qmd)[0]), "the figure files are named in ASCII"
    monkeypatch.undo()
    result = run_group(["quarto", "render", "report.qmd", "--no-execute", "--to", "pdf"], cwd=work, encoding="utf-8", timeout=600)
    assert (work / "report.pdf").exists(), result.stderr[-2000:]
    text = subprocess.run(["pdftotext", "report.pdf", "-"], cwd=work, capture_output=True, text=True, check=True).stdout
    for letter_id in ids:
        assert letter_id in unicodedata.normalize("NFC", text), f"{letter_id} is in the PDF"
