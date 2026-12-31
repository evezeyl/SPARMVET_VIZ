"""The caption and the remarks of a figure outside the picture: the one list, the notes file beside each exported picture and the text under the figure in the report (D-1948, D-1961 to D-1964, D-2027).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_figure_notes.py -q

# @deps
# provides: test:figure_notes
# consumes: app/modules/figure_notes.py, app/handlers/export_handlers.py (plot_report_lines, report_note_lines), app/tests/test_session_part_writer.py (make_session, export, step), app/tests/test_export_unread_tables.py (Wide)
# consumed_by: CI
# doc: .claude/design/export_specification.md
# @end_deps
"""
from __future__ import annotations

import re

import pytest
import yaml

from app.handlers.export_handlers import plot_report_lines, report_note_lines
from app.modules.figure_notes import SHARE_WARNING, TRIAL_LINE, FigureNotes, figure_notes, notes_block, notes_file_text, plot_entry_of
from app.tests.test_export_unread_tables import Wide
from app.tests.test_session_part_writer import export, make_session, sha, step
from app.modules.session_manager import make_audit_step
from utils.entity_words import EntityWords
from utils.table_keys import clear_data_analysis_recipe_cache
from viz_factory.viz_factory import VizFactory

HOSTILE = '<img src=x onerror=alert(1)> [x](javascript:alert(1)) {{< include /etc/hostname >}} `{python} open("x","w")`'
NORDIC = "Prøver fra Ålesund: æ, ø, å, ikke testet."
ENTITY = EntityWords("isolate", "isolates")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


# -- the one list -------------------------------------------------------------------------------------------------------------------------------------
def test_the_recipe_comes_first_then_the_app():
    entry = {"figure_caption": " C \r\n", "figure_remarks": ["one", "  ", "two"]}
    assert figure_notes(entry, ["3 rows are not drawn."]) == FigureNotes("C", ("one", "two", "3 rows are not drawn."))


def test_nothing_to_say_is_empty_and_an_app_sentence_alone_is_said():
    assert not figure_notes({}) and not figure_notes(None) and not figure_notes({"figure_remarks": []})
    assert figure_notes({}, ["x"]).remarks == ("x",)


def test_control_characters_are_taken_out_and_a_line_break_stays():
    assert figure_notes({"figure_caption": "a\x1b[31mb\nc"}).caption == "a [31mb\nc"


def _text(**over):
    args = dict(plot_id="p", label="P", recipe_id="r", version="1.2", picture="p.svg", refused=None, notes=figure_notes({"figure_remarks": [HOSTILE, NORDIC]}), steps=[], entity=ENTITY)
    return notes_file_text(**{**args, **over})


def _fact(**over):
    return {"what": "keep group A", "where": "T1: T", "why": "bad run", "rows_removed": 3, "samples_removed": 2, "samples_note": "", "plots": ["p"], "date": "2026-12-26", **over}


def test_the_notes_file_is_plain_text_with_every_word_as_written():
    text = _text()
    assert f"- {HOSTILE}\n- {NORDIC}\n" in text
    assert "Recipe: r, version 1.2\nPicture: p.svg\n" in text
    assert "Audit steps that change this figure\n(none)\n" in text and SHARE_WARNING not in text


def test_the_audit_steps_of_a_figure_are_listed_only_under_it_and_the_file_says_to_check_before_sharing():
    facts = [_fact(), _fact(what="another step", plots=["q"])]
    text = _text(steps=facts)
    assert text.startswith(SHARE_WARNING + "\n")
    assert "keep group A" in text and "why: bad run" in text and "rows removed: 3" in text and "isolates removed: 2" in text and "another step" not in text
    assert "another step" in _text(plot_id="q", steps=facts)


def test_a_refused_figure_keeps_its_caption_and_remarks_with_the_reason():
    text = _text(picture=None, refused="a group of\none value", notes=figure_notes({"figure_caption": "Cap.", "figure_remarks": ["Needs two values per group."]}), steps=[_fact()])
    assert "Not drawn: a group of one value\n" in text and "Picture:" not in text
    assert "Cap." in text and "- Needs two values per group." in text and "keep group A" in text
    assert "Warnings" not in text


def test_warnings_and_seeds_are_written_for_a_drawn_figure():
    text = _text(warnings=["first\nwarning"], warnings_unreadable=True, seed_line="seed 7, written in the recipe")
    assert "- first warning\n- The warnings of this figure could not be read.\n" in text and "Random arrangement: seed 7, written in the recipe\n" in text


# -- the report ---------------------------------------------------------------------------------------------------------------------------------------
def test_the_report_escapes_the_texts_and_puts_them_under_the_figure_before_the_file_name():
    lines = plot_report_lines("p", "P", "P", "fig-p", "png", None, [], "t", "p.svg", report_note_lines(figure_notes({"figure_caption": "Cap.", "figure_remarks": [HOSTILE]})))
    body = "\n".join(lines)
    image, named = next(i for i, l in enumerate(lines) if l.startswith("![")), next(i for i, l in enumerate(lines) if "Plot file" in l)
    assert image < lines.index("Cap.") < named
    # Markdown's backslash makes the next mark plain text: only a mark with none before it acts.
    for raw in ("<img", "](javascript", "{{< include", "`{python}"):
        assert not re.search(r"(?<!\\)" + re.escape(raw), body), raw
    assert "alert" in body


def test_a_refused_figure_has_its_remarks_in_the_report():
    lines = plot_report_lines("p", "P", "P", "fig-p", "png", "one value", notes_lines=report_note_lines(figure_notes({"figure_remarks": ["Needs two."]})))
    assert "- Needs two." in lines and any("not drawn" in l for l in lines)


# -- the export ---------------------------------------------------------------------------------------------------------------------------------------
class Remarked(Wide):
    """Wide with texts on the plot `p` (reads C, which reads T) and a second plot `q` that reads D (reads V): an audit step at T reaches `p` only."""

    def write_data_analysis_recipe(self, **kwargs) -> None:
        super().write_data_analysis_recipe(**kwargs)
        entry = self.data_analysis_recipes_dir / "tiny.yaml"
        text = entry.read_text()
        head = "      p:\n        ui_label: P\n"
        assert head in text
        text = text.replace(head, head + "        figure_caption: Cap of P.\n        figure_remarks: ['Each bar is a group, counted.', '<b>not bold</b>']\n")
        entry.write_text(text + "      q:\n        ui_label: Q\n        from: D\n        mapping: {x: color}\n        layers:\n          - name: plotnine_geom_bar\n            params: {}\n")


def _bundle(tmp_path, monkeypatch, refused=()):
    world = Remarked(tmp_path)
    real = VizFactory.render

    def render(self, lf, cfg, plot_id, *a, **k):
        if plot_id in refused:
            raise ValueError("made to fail for this test")
        return real(self, lf, cfg, plot_id, *a, **k)

    monkeypatch.setattr(VizFactory, "render", render)
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes)
    members, _ = export(world, monkeypatch, nodes, manager, sid)
    return members


def test_each_picture_of_an_export_has_its_notes_file_in_the_fingerprints_and_the_report_shows_the_texts(tmp_path, monkeypatch):
    members = _bundle(tmp_path, monkeypatch)
    pictures = sorted(n for n in members if "/plots/" in n and n.endswith((".svg", ".png", ".pdf")))
    notes = sorted(n for n in members if n.endswith("_notes.txt"))
    assert [n.rsplit(".", 1)[0] + "_notes.txt" for n in pictures] == notes and len(notes) == 2
    p, q = (members[next(n for n in notes if n.endswith(f"/{i}_notes.txt"))].decode() for i in ("p", "q"))
    assert p.startswith(SHARE_WARNING) and "Cap of P." in p and "- Each bar is a group, counted.\n- <b>not bold</b>" in p and "keep group A" in p
    assert "(none)" in q.split("Audit steps that change this figure")[1] and "keep group A" not in q and SHARE_WARNING not in q
    fingerprints = yaml.safe_load(members["effective_run.yaml"])["fingerprints"]["output_files"]
    assert all(fingerprints[n] == sha(members[n]) for n in notes)
    report = members["report.qmd"].decode()
    assert 'fig-pos: "H"' in report      # in the PDF the figure does not float away from its text
    assert "Cap of P." in report and "Each bar is a group, counted." in report and "<b>not bold" not in report
    assert "_notes.txt" in members["README.txt"].decode()


def test_a_refused_figure_has_a_notes_file_with_its_reason_and_remarks(tmp_path, monkeypatch):
    members = _bundle(tmp_path, monkeypatch, refused=("p",))
    name = next(n for n in members if n.endswith("/p_notes.txt"))
    text = members[name].decode()
    assert "Not drawn: made to fail for this test" in text and "Each bar is a group, counted." in text
    assert name.replace("_notes.txt", "_ERROR.txt") in members
    assert "Each bar is a group, counted." in members["report.qmd"].decode()


# -- the block under a figure in HOME -----------------------------------------------------------------------------------------------------------------
def test_the_block_under_a_figure_shows_every_text_as_text():
    html = str(notes_block(figure_notes({"figure_caption": "Cap.\nTwo.", "figure_remarks": [HOSTILE, NORDIC]}), label='A "quoted" <name>'))
    assert "Cap.\nTwo." in html and NORDIC in html and "&lt;img src=x onerror=alert(1)&gt;" in html
    assert "<img" not in html and "<name>" not in html
    assert 'role="note"' in html and TRIAL_LINE not in html


def test_nothing_to_say_is_an_empty_box_even_in_a_trial():
    assert str(notes_block(figure_notes({}), label="p", trial=True)) == "<div></div>"
    assert TRIAL_LINE in str(notes_block(figure_notes({"figure_remarks": ["x"]}), label="p", trial=True))


def test_the_entry_of_a_plot_is_read_from_its_group_or_the_top_level():
    raw = {"analysis_groups": {"g": {"plots": {"p": {"ui_label": "P"}}}}, "plots": {"q": {"ui_label": "Q"}}}
    assert plot_entry_of(raw, "p")["ui_label"] == "P" and plot_entry_of(raw, "q")["ui_label"] == "Q" and plot_entry_of(raw, "x") == {}


# -- every audit step, from the same source as audit_steps.yaml and the report (D-1964) -----------------------------------------------------------------
class Jittered(Wide):
    """The plot `p` of Wide draws jittered points by sample, so that it has a seed to pin; a step at T1:T reaches it."""

    def write_data_analysis_recipe(self, **kwargs) -> None:
        super().write_data_analysis_recipe(**kwargs)
        entry = self.data_analysis_recipes_dir / "tiny.yaml"
        text = entry.read_text()
        old = "mapping: {x: group}\n        layers:\n          - name: plotnine_geom_bar"
        assert old in text
        entry.write_text(text.replace(old, "mapping: {x: sample_id, y: sample_id}\n        layers:\n          - name: modif_geom_jitter"))


def test_the_notes_file_holds_every_step_kind_that_audit_steps_yaml_and_the_report_hold(tmp_path, monkeypatch):
    world = Jittered(tmp_path)
    place = "T1:T"
    nodes = [step(place, reason="why the filter"),
             make_audit_step("exclusion_row", {"column": "group", "op": "eq", "value": "B", "dtype": "Categorical", "na": "keep"}, reason="why the exclusion", place=place, started_from="subtab_p"),
             make_audit_step("drop_column", {"column": "group"}, reason="why the drop", place=place, started_from="subtab_p")]
    pins = {"subtab_p": {"random_state": 42}}
    manager, sid = make_session(world, nodes, overrides=pins)
    members, _ = export(world, monkeypatch, nodes, manager, sid, overrides=pins)
    written = yaml.safe_load(members["audit_steps.yaml"])
    by_place = written["steps_by_place"]
    seeds = written["plot_seeds"]["p"]
    notes = members[next(n for n in members if n.endswith("/p_notes.txt"))].decode()
    listed = notes.split("Audit steps that change this figure\n")[1].split("\n\n")[0].splitlines()
    report = members["report.qmd"].decode()
    table = [line for line in report.split("### Audit steps")[1].splitlines() if re.match(r"\| \d+ \|", line)]
    assert len(by_place) == 3 and len(seeds) == 1 and len(listed) == len(table) == 4, (written, listed, table)
    for reason in ("why the filter", "why the exclusion", "why the drop", seeds[0]["reason"]):
        assert sum(reason in line for line in listed) == 1, (reason, listed)
    assert [line.split(".")[0] for line in listed] == [line.split("|")[1].strip() for line in table]      # the same numbers
    assert "random_seed seed=42" in listed[-1] and notes.startswith(SHARE_WARNING)
    assert all("plots affected: P (p)" in line for line in listed[:-1]), listed      # as README.txt names a plot: the files are named by the id
    assert "Random arrangement: seed 42, pinned in the audit" in notes


def test_a_text_of_several_lines_makes_no_false_section(tmp_path):
    fake = "Short.\n\nRemarks\n(none)\n\nAudit steps that change this figure\n(none)"
    text = _text(label="L\nRecipe: forged", version="1\nPicture: forged", notes=figure_notes({"figure_caption": fake, "figure_remarks": [fake]}), steps=[_fact(why=fake)])
    lines = text.splitlines()
    for heading in ("Remarks", "Audit steps that change this figure"):
        assert lines.count(heading) == 1, text
    assert [l for l in lines if l.startswith(("Recipe:", "Picture:"))] == ["Recipe: r, version 1", "Picture: p.svg"]
    assert text.count("Short.") == 3 and text.count("forged") == 2      # nothing is lost
    for separator in ("\u2028", "\u2029", "\r", "\x0c"):
        assert "Remarks" not in _text(notes=figure_notes({"figure_caption": f"a{separator}Remarks"})).split("\n\nRemarks\n")[0].splitlines()[-1:], repr(separator)
