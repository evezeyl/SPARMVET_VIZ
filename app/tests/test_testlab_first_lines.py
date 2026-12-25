"""Item 520: the header and the first lines of a file, as read with the encoding named, and the warning for a file with a header and no rows.

# @deps
# consumes: app/testlab/first_lines.py, libs/test_lab/src/test_lab/reading.py, app/testlab/words.py
# doc: .claude/design/spaces/TEST_LAB.md (section 4.2)
# @end_deps
"""
from types import SimpleNamespace

import pytest
from shiny import reactive, render

from app.handlers import test_lab_handlers
from app.testlab import first_lines, words
from app.tests.test_testlab_download_refusal import _Input
from test_lab import reading


def _file(tmp_path, name, data: bytes):
    path = tmp_path / name
    path.write_bytes(data)
    return path


def _html(path, encoding="utf-8", separator="\t", open_=False, name=None) -> str:
    return str(first_lines.from_file(path, name or path.name, encoding, separator, open_))


def test_the_right_encoding_shows_the_header_and_five_lines_with_nordic_letters(tmp_path):
    path = _file(tmp_path, "a.tsv", ("id\tsted\n" + "".join(f"{i}\tTromsø ÆØÅ{i}\n" for i in range(9))).encode("cp1252"))
    html = _html(path, "windows-1252", open_=True)
    assert "First 5 lines of a.tsv, read as Windows-1252, separated by tab" in html
    assert "Tromsø ÆØÅ4" in html and "Tromsø ÆØÅ5" not in html and "<th>id</th>" in html
    assert '<details class="spv-tl-details" open="open">' in html and words.NO_ROWS_WHY not in html


def test_windows_1252_named_utf_16_gives_a_header_and_no_rows_and_says_so(tmp_path):
    path = _file(tmp_path, "amr.tsv", "id\tsted\n1\tTromsø\n".encode("cp1252") + b" ")
    html = _html(path, "utf-16")
    if "cannot be shown" not in html:                                   # an even number of bytes reads as other characters on one line
        assert words.no_rows("amr.tsv", excel=False) in html and "Tromsø" not in html
    path = _file(tmp_path, "b.tsv", b"id\tv\n1\t23\n")                 # an even number of bytes: it decodes, to senseless characters
    assert reading.read_text(path, "utf-16", "\t").rows == ()           # what the read makes of it
    assert words.no_rows("b.tsv", excel=False) in _html(path, "utf-16")


def test_a_byte_that_does_not_decode_is_said_and_no_table_is_shown(tmp_path):
    html = _html(_file(tmp_path, "a.tsv", "id\tæ\n".encode("cp1252")), "utf-8")
    assert "cannot be shown" in html and "cannot be read as utf-8" in html and "<table" not in html


def test_one_row_no_warning_and_a_header_alone_or_with_blank_lines_is_warned(tmp_path):
    assert words.no_rows("a.tsv", excel=False) not in _html(_file(tmp_path, "a.tsv", b"id\n1\n"))
    for data in (b"id\tv\n", b"id\tv\n\n\n", b"id\tv\n\t\n"):
        assert words.no_rows("b.tsv", excel=False) in _html(_file(tmp_path, "b.tsv", data))
    later = _file(tmp_path, "c.tsv", b"id\n" + b"\n" * 8 + b"1\n")       # the only row comes after the lines that are shown
    assert words.no_rows("c.tsv", excel=False) not in _html(later)


def test_a_byte_order_mark_is_not_part_of_the_first_header(tmp_path):
    assert "<th>id</th>" in _html(_file(tmp_path, "a.tsv", "\ufeffid\n1\n".encode("utf-8")))


def test_cells_are_shown_as_text_and_nothing_active_reaches_the_page(tmp_path):
    bad = '<script>alert(1)</script>\t<img src=x onerror=alert(2)>\n"</table><a href=javascript:x>"\t&amp;\n'
    name = "<b>.tsv"
    html = _html(_file(tmp_path, "a.tsv", bad.encode()), name=name)
    for active in ("<script", "<img", "<a ", "<b>"):
        assert active not in html
    assert "&lt;script&gt;" in html and "&amp;amp;" in html and html.count("</table>") == 1


def test_a_very_long_cell_is_cut_with_a_sign_and_a_very_wide_file_scrolls(tmp_path):
    path = _file(tmp_path, "w.tsv", ("\t".join(f"c{i}" for i in range(400)) + "\n" + "x" * 300_000 + "\t1" * 399 + "\n").encode())
    html = _html(path)
    assert "x" * first_lines.CUT + first_lines.CUT_SIGN in html and "x" * (first_lines.CUT + 1) not in html
    assert "spv-tl-tablewrap" in html


@pytest.mark.parametrize("columns", [1, first_lines.COLUMNS, first_lines.COLUMNS + 1, 400])
def test_a_fixed_number_of_columns_is_shown_and_the_number_in_the_file_is_said(tmp_path, columns):
    lines = ["\t".join(f"c{i}" for i in range(columns)), "\t".join(f"v{i}" for i in range(columns))]
    html = _html(_file(tmp_path, "w.tsv", ("\n".join(lines) + "\n").encode()))
    shown = min(columns, first_lines.COLUMNS)
    assert html.count("<th>") == shown and html.count("<td>") == shown and f"<th>c{shown - 1}</th>" in html
    note = words.first_columns(first_lines.COLUMNS, columns)
    assert (note in html) == (columns > first_lines.COLUMNS)


def test_invisible_characters_are_written_out(tmp_path):
    html = _html(_file(tmp_path, "a.tsv", "id\nS1\u200b\n".encode()))
    assert "S1&lt;U+200B&gt;" in html and words.FIRST_LINES_SPELLED.replace("<", "&lt;").replace(">", "&gt;") in html


def test_two_files_keep_their_own_lines(tmp_path):
    one, two = _file(tmp_path, "one.tsv", b"a\n1\n"), _file(tmp_path, "two.csv", b"b,c\n2,3\n")
    first, second = _html(one), _html(two, separator=",")
    assert "one.tsv" in first and "two.csv" not in first and "<th>c</th>" in second and "separated by comma" in second


@pytest.mark.parametrize("output, control, name, data", [
    ("tl_dummy_options_ui", "tl_dummy_files", "d.tsv", "sample\tsted\nS1\tTromsø\n"),
    ("tl_anon_columns_ui", "tl_anon_file", "p.csv", "sample,sted\nS1,Tromsø\n"),
    ("tl_dummy_options_ui", "tl_dummy_files", "e.tsv", "sample\tsted\n"),
])
def test_dummy_data_and_anonymise_show_the_first_lines_too(tmp_path, monkeypatch, output, control, name, data):
    path = _file(tmp_path, name, data.encode("utf-8"))
    outputs = {}

    def ui_output(fn):
        outputs[fn.__name__] = fn
        return fn

    monkeypatch.setattr(render, "ui", ui_output)
    monkeypatch.setattr(render, "download", lambda **k: (lambda fn: fn))
    monkeypatch.setattr(reactive, "Calc", lambda fn: fn)
    monkeypatch.setattr(reactive, "Effect", lambda fn: fn)
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    values = {control: [{"name": name, "datapath": str(path), "size": path.stat().st_size}]}
    def register(fn=None, **_options):      # `@output` and `@output(suspend_when_hidden=False)`
        return fn if fn is not None else (lambda f: f)

    test_lab_handlers.define_server(_Input(values), register, SimpleNamespace(), dev_studio=None, bootloader=None)
    with reactive.isolate():
        html = str(outputs[output]())
    assert f"First 5 lines of {name}, read as UTF-8" in html and '<details class="spv-tl-details">' in html      # folded: the encoding is fixed
    assert ("Tromsø" in html) == ("Tromsø" in data)
    assert (words.no_rows(name, excel=False) in html) == (data.count("\n") == 1)
