"""D-1116 (defect D3 of the Windows retest): the Data Lineage diagrams of the report fit a page of the PDF and the Word file.

The report drew one diagram of the whole recipe: 13.4 x 45 inches in the PDF, 5.8 x 19.7 in Word. Now: one diagram per analysis group (cut into parts for a group of many plots), a width on the page,
and a smoke check of the size in the PDF and the Word file. The first tests are headless and need nothing; the last one renders a real PDF and a real Word file with the Quarto, the Chromium and the
TinyTeX of a release folder when SPARMVET_RELEASE_FOLDER names one (it is skipped otherwise).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_lineage_diagrams.py -q
"""
from __future__ import annotations

import importlib.util
import io
import os
import shutil
import re
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

import pytest

from app.modules.program_run import run_group
from app.modules.lineage_diagrams import (DIAGRAM_PADDING_PX, EXTRA_PADDING_IMAGE_PX, FIG_WIDTH_INCHES, FONT_SIZE_PX, INIT_LINE, MIN_FIG_WIDTH_INCHES, PLOTS_PER_DIAGRAM, cell_lines, diagrams_for, estimated_width_px,
                                          fig_width_inches)
from app.modules.qmd_text import mermaid_label, yaml_string

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


smoke = _load("smoke_portable_release", ROOT / "assets" / "scripts" / "smoke_portable_release.py")


def _graph(groups: dict[str, int]):
    """A recipe: for each group n plots; every plot reads its own join, which reads a data file of its own and the metadata that all share."""
    nodes = {"meta__data_source": {"type": "data_source", "label": "metadata"}}
    edges, per_plot, group_list = set(), {}, []
    for group, count in groups.items():
        ids = []
        for n in range(count):
            key = f"{group}_{n}"
            nodes.update({f"{key}__data_source": {"type": "data_source", "label": f"file {key}"}, f"{key}__join": {"type": "join", "label": f"join {key}"},
                          f"{key}__plot_spec": {"type": "plot_spec", "label": f"plot {key}"}})
            edges |= {(f"{key}__data_source", f"{key}__join"), ("meta__data_source", f"{key}__join"), (f"{key}__join", f"{key}__plot_spec")}
            per_plot[key] = ["meta__data_source", f"{key}__data_source", f"{key}__join", f"{key}__plot_spec"]
            ids.append(key)
        group_list.append((group, ids))
    return nodes, edges, per_plot, group_list


def _compact(groups: dict[str, int]):
    """A recipe where all plots of a group read ONE join (the diagram is as high as the number of its plots, no more)."""
    nodes = {"meta__data_source": {"type": "data_source", "label": "metadata"}}
    edges, per_plot, group_list = set(), {}, []
    for group, count in groups.items():
        nodes.update({f"{group}__data_source": {"type": "data_source", "label": f"file {group}"}, f"{group}__join": {"type": "join", "label": f"join {group}"}})
        edges |= {(f"{group}__data_source", f"{group}__join"), ("meta__data_source", f"{group}__join")}
        ids = []
        for n in range(count):
            key = f"{group}_{n}"
            nodes[f"{key}__plot_spec"] = {"type": "plot_spec", "label": f"plot {key}"}
            edges.add((f"{group}__join", f"{key}__plot_spec"))
            per_plot[key] = ["meta__data_source", f"{group}__data_source", f"{group}__join", f"{key}__plot_spec"]
            ids.append(key)
        group_list.append((group, ids))
    return nodes, edges, per_plot, group_list


def test_one_diagram_per_group_with_only_the_nodes_its_plots_need():
    nodes, edges, per_plot, groups = _compact({"Quality": 2, "AMR": 3})
    diagrams = diagrams_for(nodes, edges, per_plot, groups, mermaid_label)
    assert [d.title for d in diagrams] == ["Quality", "AMR"] and [len(d.plot_ids) for d in diagrams] == [2, 3]
    quality, amr = diagrams
    assert "plot Quality_0" in quality.mermaid and "plot AMR_0" not in quality.mermaid, "a plot of another group is not in this diagram"
    assert "metadata" in quality.mermaid and "metadata" in amr.mermaid, "a table that two groups read is drawn in both"
    assert quality.mermaid.count("-->") == 2 + 2, "its file and the metadata to the join, the join to each of the two plots"
    assert quality.mermaid.splitlines()[0] == INIT_LINE and quality.mermaid.splitlines()[1] == "flowchart LR"


def test_a_group_with_many_plots_is_cut_into_equal_parts_that_say_so(monkeypatch):
    import app.modules.lineage_diagrams as module
    monkeypatch.setattr(module, "MAX_HEIGHT_INCHES", 999)          # here only the number of plots decides
    nodes, edges, per_plot, groups = _compact({"Big": 7, "Small": 2})
    diagrams = diagrams_for(nodes, edges, per_plot, groups, mermaid_label)
    assert [d.title for d in diagrams] == ["Big (part 1 of 2)", "Big (part 2 of 2)", "Small"]
    assert [len(d.plot_ids) for d in diagrams] == [4, 3, 2], "7 plots are 4 + 3, not 6 + 1"
    assert all(len(d.plot_ids) <= PLOTS_PER_DIAGRAM for d in diagrams)
    covered = [p for d in diagrams for p in d.plot_ids]
    assert sorted(covered) == sorted(per_plot), "every plot is in exactly one diagram"


def test_a_diagram_that_would_be_taller_than_the_page_is_cut_into_more_parts():
    """The height is estimated from the graph (`estimated_height_inches`): few plots stay together, many are cut, and a part of one plot is the last resort."""
    from app.modules.lineage_diagrams import MAX_HEIGHT_INCHES, estimated_height_inches
    nodes, edges, per_plot, groups = _compact({"G": 40})
    diagrams = diagrams_for(nodes, edges, per_plot, groups, mermaid_label)
    assert len(diagrams) > 6 and sorted(p for d in diagrams for p in d.plot_ids) == sorted(per_plot)
    assert all(estimated_height_inches({n for p in d.plot_ids for n in per_plot[p]}, edges, nodes, mermaid_label) <= MAX_HEIGHT_INCHES for d in diagrams), "every part fits the estimate"
    tiny = _compact({"G": 2})
    assert len(diagrams_for(tiny[0], tiny[1], tiny[2], tiny[3], mermaid_label)) == 1
    # one plot with a very wide first rank cannot be cut further: it is still one diagram, never dropped
    wide_nodes = {f"s{n}__data_source": {"type": "data_source", "label": f"s{n}"} for n in range(30)} | {"p__plot_spec": {"type": "plot_spec", "label": "p"}}
    wide_edges = {(f"s{n}__data_source", "p__plot_spec") for n in range(30)}
    only = diagrams_for(wide_nodes, wide_edges, {"p": list(wide_nodes)}, [("g", ["p"])], mermaid_label)
    assert len(only) == 1 and only[0].plot_ids == ("p",)


def _recipe_graph(name: str):
    """The nodes, edges, plots of each plot's lineage and the groups of a shipped recipe, as the export builds them (`export_handlers`, the Data Lineage section)."""
    from app.handlers.export_handlers import export_plot_entries, export_plot_groups
    from utils.recipe_structure import build_plot_lineage, recipe_structure_of_file
    from utils.config_loader import ConfigManager
    path = str(ROOT / "testing" / "recipes" / f"{name}.yaml")
    cfg, structure = ConfigManager(path), recipe_structure_of_file(path)
    nodes, edges, per_plot = {}, set(), {}
    for plot_id, _ in export_plot_entries(cfg.raw_config):
        steps = build_plot_lineage(plot_id, path, structure)
        if not steps:
            continue
        ids = []
        for s in steps:
            node_id = f"{s['schema_id']}__{s['type']}"
            nodes.setdefault(node_id, {"id": node_id, "type": s["type"], "schema_id": s["schema_id"], "label": s["label"], "rel": s.get("rel", "")})
            ids.append(node_id)
        per_plot[plot_id] = ids
        join = next((s for s in steps if s["type"] == "join"), None)
        plot = next((s for s in steps if s["type"] == "plot_spec"), None)
        gate = join or plot
        gate_id = f"{gate['schema_id']}__{gate['type']}" if gate else None
        i = 0
        while i < len(steps):
            s = steps[i]
            sid = f"{s['schema_id']}__{s['type']}"
            nxt = steps[i + 1] if i + 1 < len(steps) else None
            if s["type"] == "data_source" and nxt and nxt["type"] == "wrangling" and nxt["schema_id"] == s["schema_id"]:
                wid = f"{nxt['schema_id']}__{nxt['type']}"
                edges.add((sid, wid))
                if gate_id and wid != gate_id:
                    edges.add((wid, gate_id))
                i += 2
                continue
            if s["type"] == "data_source" and gate_id and sid != gate_id:
                edges.add((sid, gate_id))
            elif s["type"] == "join" and plot:
                edges.add((sid, f"{plot['schema_id']}__{plot['type']}"))
            i += 1
    return nodes, edges, per_plot, [(g, [p for p, _ in plots]) for g, plots in export_plot_groups(cfg.raw_config)]


def test_the_estimate_is_above_the_height_of_every_measured_diagram_and_not_far_above():
    """Calibration of D-1117 (measured 2026-12-09 with the release's Quarto and Chromium, image pixels width x height of the picture; the height on the page is height / width x the width placed).

    The demo recipe's groups are drawn from the real recipe `testing/recipes/1_test_data_ST22_dummy.yaml` and figshare_integration; the 3-rank stacks are the earlier tall kind (`_graph`)."""
    from app.modules.lineage_diagrams import estimated_height_inches
    # the real groups (MEASURED 2026-12-09, picture size in image pixels, the groups drawn whole): (recipe, group label start, width, height)
    real = [("1_test_data_ST22_dummy", "Quality Control", 3136, 1610), ("1_test_data_ST22_dummy", "AMR Profiling", 3136, 963), ("1_test_data_ST22_dummy", "Plasmid", 3136, 908),
            ("1_test_data_ST22_dummy", "Curiosity", 3136, 1108), ("1_test_data_ST22_dummy", "AMR and", 3136, 2165), ("1_test_data_ST22_dummy", "Cat", 3136, 878),
            ("1_test_data_ST22_dummy", "QA canaries", 3076, 4148), ("figshare_integration", "AMR Phenotype", 3136, 905)]
    graphs = {name: _recipe_graph(name) for name in {r[0] for r in real}}
    for recipe, start, width_px, height_px in real:
        nodes, edges, per_plot, groups = graphs[recipe]
        label, ids = next((g, p) for g, p in groups if (g or "").replace("\U0001f4ca", "").replace("\U0001f48a", "").replace("\U0001f431", "").replace("\u2753", "").replace("\U0001f9ec", "").strip().startswith(start))
        keep = {n for p in ids for n in per_plot[p]}
        width = estimated_width_px(keep, edges, nodes, mermaid_label)
        measured = height_px / width_px * fig_width_inches(width)
        estimate = estimated_height_inches(keep, edges, nodes, mermaid_label)
        assert measured <= estimate <= measured * 3.5, (recipe, start, estimate, measured)
    stacks = [(rows, 1941, h) for rows, h in ((2, 685), (3, 1278), (4, 1985), (5, 2692), (6, 3508), (7, 4324), (8, 5140), (9, 5956))]
    for rows, width_px, height_px in stacks:
        nodes, edges, per_plot, _ = _graph({"G": rows})
        keep = {n for p in per_plot for n in per_plot[p]}
        estimate = estimated_height_inches(keep, edges, nodes, mermaid_label)
        width = estimated_width_px(keep, edges, nodes, mermaid_label)
        measured = height_px / width_px * fig_width_inches(width)
        assert measured <= estimate <= measured * 3.5, (rows, estimate, measured)


def test_a_node_taller_by_its_lines_of_text_makes_the_estimate_taller_and_a_join_grows_fastest():
    from app.modules.lineage_diagrams import _node_height_px
    short, long_ = {"type": "wrangling", "label": "a"}, {"type": "wrangling", "label": "a" * 80}
    assert _node_height_px(long_, mermaid_label) > _node_height_px(short, mermaid_label)
    assert _node_height_px({"type": "join", "label": "j" * 80}, mermaid_label) > 2 * _node_height_px(long_, mermaid_label)


def test_a_group_without_a_lineage_and_a_recipe_without_groups_are_handled():
    nodes, edges, per_plot, groups = _graph({"A": 1})
    assert diagrams_for(nodes, edges, per_plot, [("Empty", []), ("No lineage", ["ghost"])], mermaid_label) == []
    only = diagrams_for(nodes, edges, per_plot, [(None, ["A_0"])], mermaid_label)
    assert [d.title for d in only] == ["all plots"]
    assert diagrams_for({}, [], {}, [], mermaid_label) == []


def test_a_label_cannot_break_the_diagram_or_run_code():
    nodes = {"a__plot_spec": {"type": "plot_spec", "label": 'bad "quote" `tick` <b>'}}
    out = diagrams_for(nodes, [], {"p": ["a__plot_spec"]}, [("g", ["p"])], mermaid_label)[0].mermaid
    assert '"quote"' not in out and "`" not in out and "<b>" not in out


def test_the_cell_has_a_caption_and_a_width_that_fits_the_page():
    nodes, edges, per_plot, groups = _graph({'Group "one" {x}': 1})
    diagram = diagrams_for(nodes, edges, per_plot, groups, mermaid_label)[0]
    lines = cell_lines(diagram, yaml_string)
    assert lines[0] == "```{mermaid}" and lines[-2] == "```"
    assert lines[1].startswith("%%| fig-cap: \"") and lines[1].endswith('"') and lines[2] == f"%%| fig-width: {diagram.fig_width:g}"
    assert FIG_WIDTH_INCHES <= 6.5, "Word's text area is 6.5 inches wide and the PDF's 6.9: a diagram placed wider is cut off"
    assert "{{<" not in lines[1], "a shortcode in a group name never reaches Quarto"


def test_a_group_name_or_a_label_that_is_code_never_becomes_a_code_cell_of_the_report():
    """cell_lines is on the list of the builders of report lines (test_export_report_texts.LINE_BUILDERS): the title goes through yaml_string and the labels through mermaid_label."""
    evil = "g\n```{python}\nimport os\n```\n{{< include /etc/passwd >}} `{python} 1`"
    nodes = {"a__plot_spec": {"type": "plot_spec", "label": evil}}
    diagram = diagrams_for(nodes, [], {"p": ["a__plot_spec"]}, [(evil, ["p"])], mermaid_label)[0]
    text = "\n".join(cell_lines(diagram, yaml_string))
    assert text.count("```") == 2 and "```{python}" not in text, "one fenced block, and it is the mermaid one"
    assert not any(line.startswith("{{<") or "{{<" in line for line in text.splitlines()) and "\n```{python}" not in text
    assert "{python}" not in diagram.mermaid or "`" not in diagram.mermaid


def test_the_report_has_no_single_diagram_of_the_whole_recipe_any_more():
    source = (ROOT / "app" / "handlers" / "export_handlers.py").read_text(encoding="utf-8")
    assert "diagrams_for(" in source and "cell_lines(_dg" in source and "export_plot_groups(cfg.raw_config)" in source
    assert 'qmd_lines += ["```{mermaid}", "flowchart LR"]' not in source, "the one big diagram is gone"


# ---- the smoke checks of the size ----------------------------------------------------------------------------------------------------------------------------------

def _pdf(content: str, media: str = "[0 0 612 792]") -> bytes:
    stream = zlib.compress(content.encode("latin-1"))
    return (b"%PDF-1.5\n1 0 obj\n<< /Type /Page /MediaBox " + media.encode() + b" >>\nendobj\n2 0 obj\n<< /Length " + str(len(stream)).encode() + b" /Filter /FlateDecode >>\nstream\n"
            + stream + b"\nendstream\nendobj\n%%EOF\n")


def test_the_pdf_check_finds_the_picture_that_is_larger_than_the_page_and_reads_the_scale_of_the_whole_page():
    # LuaTeX scales the page first, so the 3076 x 10394 pixels of the retest are drawn at 13.4 x 45 inches
    cut = _pdf("q 0.2332 0 0 0.2332 0 0 cm q 3076 0 0 10394 0 0 cm /Im1 Do Q Q")
    problems = smoke.pdf_picture_problems(cut)
    assert len(problems) == 1 and "10.0 x 33.7 inches on a page of 8.5 x 11.0" in problems[0] and "cut off" in problems[0]
    fits = _pdf("q 0.1 0 0 0.1 0 0 cm q 3136 0 0 1610 0 0 cm /Im1 Do Q Q q 468 0 0 300 72 72 cm /Im2 Do Q")
    assert smoke.pdf_picture_problems(fits) == []


def test_the_pdf_check_restores_the_matrix_at_the_end_of_a_group_and_needs_a_page_size():
    two = _pdf("q 0.1 0 0 0.1 0 0 cm /Im1 Do Q /Im2 Do")           # the second picture is drawn at its own size (1 unit = 1 point): 1 x 1 points
    assert smoke.pdf_picture_problems(two) == []
    assert "no page size" in smoke.pdf_picture_problems(b"%PDF-1.5\nnothing\n%%EOF\n")[0]
    assert smoke.pdf_picture_problems(_pdf("q 700 0 0 100 0 0 cm /Im1 Do Q", "[0 0 595 842]"))[0].startswith("picture 1 of report.pdf is drawn 9.7 x 1.4")


def _docx(extents: list[tuple[float, float]], page: str = "") -> bytes:
    body = "".join(f'<w:p><w:drawing><wp:inline><wp:extent cx="{int(w * 914400)}" cy="{int(h * 914400)}"/></wp:inline></w:drawing></w:p>' for w, h in extents)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", f"<w:document><w:body>{body}{page}</w:body></w:document>")
    return buffer.getvalue()


def test_the_word_check_finds_the_picture_that_is_taller_than_the_text_area():
    assert smoke.docx_picture_problems(_docx([(5.8, 19.7)]))[0].startswith("picture 1 of report.docx is 5.8 x 19.7 inches, larger than the text area")
    assert smoke.docx_picture_problems(_docx([(5.83, 3.0), (5.83, 4.46), (6.5, 9.0)])) == []
    assert len(smoke.docx_picture_problems(_docx([(7.0, 2.0), (5.0, 9.5)]))) == 2


def test_the_word_check_reads_the_page_of_the_file_when_it_names_one():
    a5 = '<w:sectPr><w:pgSz w:w="8392" w:h="11906"/><w:pgMar w:top="1440" w:right="2400" w:bottom="1440" w:left="2400"/></w:sectPr>'      # a text area of 2.5 x 6.2 inches
    assert smoke.docx_picture_problems(_docx([(3.5, 2.0)], a5)) and not smoke.docx_picture_problems(_docx([(2.4, 2.0)], a5))


# ---- a real report ---------------------------------------------------------------------------------------------------------------------------------------------------

RELEASE = os.environ.get("SPARMVET_RELEASE_FOLDER")


@pytest.mark.skipif(not RELEASE or not (Path(RELEASE or "x") / "quarto").is_dir(), reason="SPARMVET_RELEASE_FOLDER names no release folder (with quarto, tinytex and chromium)")
def test_a_real_report_with_the_diagrams_of_a_big_recipe_fits_its_pages_in_pdf_and_word(tmp_path):
    release = Path(RELEASE)
    env = {**os.environ, "PATH": os.pathsep.join([str(release / "quarto" / "bin"), *(str(p) for p in (release / "tinytex" / "bin").glob("*")), os.environ["PATH"]]),
           "QUARTO_CHROMIUM": str(release / "chromium" / "chrome-headless-shell"), "OSFONTDIR": str(tmp_path / "nofonts"), "TEXMFVAR": str(tmp_path / "texvar")}
    nodes, edges, per_plot, groups = _graph({"Quality control": 2, "AMR": 5, "A group of many plots with a long name that goes on and on": 9})      # the tallest kind of recipe
    cells = "\n".join("\n".join(cell_lines(d, yaml_string)) for d in diagrams_for(nodes, edges, per_plot, groups, mermaid_label))
    (tmp_path / "report.qmd").write_text("---\ntitle: t\nformat:\n  pdf:\n    documentclass: article\n    geometry: margin=2cm\n  docx: default\n---\n\n## Data Lineage\n\n" + cells, encoding="utf-8")
    for fmt in ("pdf", "docx"):
        done = run_group(["quarto", "render", "report.qmd", "--to", fmt], cwd=tmp_path, env=env, encoding="utf-8", timeout=600)
        assert done.returncode == 0, done.stderr[-800:]
    assert smoke.pdf_picture_problems((tmp_path / "report.pdf").read_bytes()) == []
    assert smoke.docx_picture_problems((tmp_path / "report.docx").read_bytes()) == []


# ---- the cosmetics of round 3 (CONTAINER-PATHS-1): one font, one type word, no double space, a width that follows the diagram ------------------------------------------------

def test_every_diagram_has_the_same_fixed_font_in_its_init_line():
    assert f'"fontSize": "{FONT_SIZE_PX}px"' in INIT_LINE and "themeVariables" in INIT_LINE
    nodes, edges, per_plot, groups = _graph({"A": 1, "B": 7})
    assert all(d.mermaid.splitlines()[0] == INIT_LINE for d in diagrams_for(nodes, edges, per_plot, groups, mermaid_label)), "no diagram has a font or a size of its own"


def test_a_node_says_its_type_once_whatever_its_label_already_says():
    nodes = {"w__wrangling": {"type": "wrangling", "label": "ResFinder / wrangling"}, "d__data_source": {"type": "data_source", "label": "ResFinder"},
             "n__wrangling": {"type": "wrangling", "label": "Fast P / wrangling (tier 1; tier 2 only where Fast P is plotted directly)"}, "p__plot_spec": {"type": "plot_spec", "label": "plot"}}
    text = diagrams_for(nodes, [("d__data_source", "w__wrangling"), ("w__wrangling", "p__plot_spec")], {"x": list(nodes)}, [("g", ["x"])], mermaid_label)[0].mermaid
    assert "ResFinder / wrangling\"" in text and "wrangling / wrangling" not in text and text.count("Fast P / wrangling (tier 1") == 1
    assert "ResFinder / source" in text and "plot / plot" in text, "a label that does not say its type is given it"


def test_a_double_space_in_a_group_name_or_a_label_is_collapsed():
    nodes = {"a__plot_spec": {"type": "plot_spec", "label": "a  b   c"}}
    diagram = diagrams_for(nodes, [], {"p": ["a__plot_spec"]}, [("AMR and  Virulence", ["p"])], mermaid_label)[0]
    assert diagram.title == "AMR and Virulence" and "a b c / plot" in diagram.mermaid and all("  " not in line.strip() for line in diagram.mermaid.splitlines())


def test_a_small_diagram_is_placed_narrower_so_that_its_text_is_not_enlarged_and_a_big_one_is_never_wider_than_the_page():
    nodes = {"a__data_source": {"type": "data_source", "label": "A"}, "a__plot_spec": {"type": "plot_spec", "label": "p"}}
    small = diagrams_for(nodes, [("a__data_source", "a__plot_spec")], {"x": list(nodes)}, [("g", ["x"])], mermaid_label)[0]
    big_nodes, big_edges, big_per, big_groups = _graph({"Quality control group": 1})
    big = diagrams_for(big_nodes, big_edges, big_per, big_groups, mermaid_label)[0]
    assert MIN_FIG_WIDTH_INCHES <= small.fig_width < big.fig_width <= FIG_WIDTH_INCHES
    assert fig_width_inches(10_000_000) == FIG_WIDTH_INCHES and fig_width_inches(1) == MIN_FIG_WIDTH_INCHES, "never wider than the page, never a stamp"
    assert f"%%| fig-width: {small.fig_width:g}" in cell_lines(small, yaml_string)


def test_the_width_estimate_grows_with_the_label_and_with_the_number_of_ranks_and_stops_at_the_wrap():
    one = {"a": {"type": "plot_spec", "label": "x" * 2}}
    longer = {"a": {"type": "plot_spec", "label": "x" * 8}}
    wrapped = {"a": {"type": "plot_spec", "label": "x " * 100}}
    assert estimated_width_px({"a"}, [], one, mermaid_label) < estimated_width_px({"a"}, [], longer, mermaid_label) < estimated_width_px({"a"}, [], wrapped, mermaid_label)
    assert estimated_width_px({"a"}, [], wrapped, mermaid_label) <= 1104 + EXTRA_PADDING_IMAGE_PX, "a text wraps at a fixed width"
    chain = {"a": {"type": "data_source", "label": "x" * 8}, "b": {"type": "plot_spec", "label": "x" * 8}}
    assert estimated_width_px({"a", "b"}, [("a", "b")], chain, mermaid_label) > estimated_width_px({"a", "b"}, [], chain, mermaid_label), "two ranks are wider than one"


def test_the_diagram_has_a_margin_larger_than_mermaids_default():
    """Mermaid measures wrapped text too small, so with its default margin (8) the widest boxes and the last diamond were cut off in the PDF and Word picture (D-1117)."""
    assert DIAGRAM_PADDING_PX > 8 and f'"diagramPadding": {DIAGRAM_PADDING_PX}' in INIT_LINE


CANARY = """flowchart LR
    a1[("Quast / source")] --> a2("Quast / wrangling") --> a3{"QA_L50_integer / join"} --> a4["QA L50 Integer / plot"]
    b1[("ResFinder / source")] --> b2("ResFinder / wrangling (tier 1; tier 2 only where ResFinder is plotted directly)") --> b3{"QA_AMR_per_sample / join"} --> b4["QA AMR Genes Per Sample / plot"]
    c1[("metadata_schema / source")] --> c2("metadata_schema / wrangling") --> b3
    d1[("QA_year_types / source")] --> d2("QA_year_types / wrangling") --> d4["QA Year Label / plot"]
    e1[("Summary_quality / source")] --> e2("Summary_quality / wrangling") --> e3{"QA_ST_with_NA / join"} --> e4["QA Sequence Type Missing / plot"]"""


@pytest.mark.skipif(not os.environ.get("SPARMVET_CHROMIUM_ROOT") or shutil.which("quarto") is None, reason="needs Quarto and a browser folder: set SPARMVET_CHROMIUM_ROOT (a folder that holds chromium/)")
@pytest.mark.parametrize("margin_ok", [True, False])
def test_the_canary_diagram_is_not_cut_at_its_right_and_bottom_edge(tmp_path, margin_ok):
    """The diagram 'QA canaries part 1' (Windows retest 2026-12-09) drawn by the real Quarto and the bundled browser into a Word file: the last column and the last rows of the picture are
    white (nothing is cut off). With Mermaid's own margin (the False case) the picture IS cut, which proves the check can fail."""
    import subprocess
    import zipfile
    from PIL import Image
    init = INIT_LINE if margin_ok else INIT_LINE.replace(f'"diagramPadding": {DIAGRAM_PADDING_PX}, ', "")
    (tmp_path / "d.qmd").write_text("---\ntitle: t\nformat: docx\n---\n\n```{mermaid}\n%%| fig-width: 6.5\n" + init + "\n" + CANARY + "\n```\n", encoding="utf-8")
    env = {**os.environ, "QUARTO_CHROMIUM": str(Path(os.environ["SPARMVET_CHROMIUM_ROOT"]) / "chromium" / "run-chrome-headless-shell")}
    assert run_group(["quarto", "render", "d.qmd"], cwd=tmp_path, env=env, text=False, timeout=300).returncode == 0
    with zipfile.ZipFile(tmp_path / "d.docx") as bundle:
        image = Image.open(io.BytesIO(bundle.read(next(n for n in bundle.namelist() if n.startswith("word/media/"))))).convert("L")
    width, height = image.size
    right = [image.getpixel((width - 1 - k, y)) for k in range(3) for y in range(height)]
    bottom = [image.getpixel((x, height - 1 - k)) for k in range(3) for x in range(width)]
    clean = min(right) > 250 and min(bottom) > 250
    assert clean is margin_ok
