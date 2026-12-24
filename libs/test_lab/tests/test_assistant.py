"""TEST_LAB cleaning assistant (TL5b): decisions, bulk, the Undo log, the open count, the one pass that writes, reuse.

Design: .claude/design/studies/testlab_2026-12/round4/design.md sections 5.2 to 5.8 and 13 (the TL5b row of section 14). Decisions: D-1175, D-1179, D-1180,
D-1186, D-1187, D-1189 (e), D-1192, D-1193.

The proof "no silent change" uses `independent_applier.py`, written before the writer from the format of the outputs only: it applies `changes.tsv` to the
originals (strictly decoded) and must give every copy byte for byte. Each group below can fail: the mutations tried by hand are listed in
tmpAI/reports/tl5b_builder.md of the main checkout. Invisible characters are written as code points (`chr(0x200B)`), never as the literal character.

# @deps
# consumes: libs/test_lab/src/test_lab/assistant.py, libs/test_lab/src/test_lab/cleaning.py, libs/test_lab/src/test_lab/reading.py, libs/ingestion/src/ingestion/ingestor.py
# doc: .claude/design/studies/testlab_2026-12/round4/design.md (5, 13)
# @end_deps
"""
import csv
import datetime as dt
import re
import unicodedata
from pathlib import Path

import polars as pl
import pytest
import yaml
from openpyxl import Workbook

import independent_applier
from ingestion.ingestor import ingest_file
from utils import value_variants as vv
from test_lab import assistant, cleaning
from test_lab.change_tables import tsv_line
from test_lab.assistant import AssistantError, Run, Source, WriteRefused, read_record
from test_lab.cleaning import Table
from test_lab.reading import automatic, read_text, read_workbook

ZW = chr(0x200B)
NBSP = chr(0xA0)
ZWNJ = chr(0x200C)
TICK = lambda: "2026-12-11T10:00:00+01:00"   # noqa: E731


def put(folder: Path, name: str, text: str, encoding="utf-8", bom=b"") -> Path:
    path = folder / name
    path.write_bytes(bom + text.encode(encoding))
    return path


def src(path: Path, encoding="utf-8", separator="\t", id_column="sample_id", is_metadata=False, marked=()) -> Source:
    return Source(path, Table(automatic(read_text(path, encoding, separator)), id_column=id_column, is_metadata=is_metadata, marked=tuple(marked)))


def tsv(header, *rows, end="\n", sep="\t"):
    return end.join([sep.join(header)] + [sep.join(r) for r in rows]) + end


def by_number(run):
    return {run.item_number(i.id): i for i in run.open_items()}


def open_of(run, category=None, kind=None):
    out = [i for i in run.open_items() if (category is None or i.category == category) and (kind is None or type(i.payload).__name__ == kind)]
    return out


def decide_all(run, *, group=assistant.KEEP):
    """Decide every open item with a choice that changes nothing (keep separate, leave, not the same, ...), in order."""
    if any(v == assistant.PENDING for v in run.kind_states().values()):
        run.accept_fixes()
    guard = 0
    while run.open_items():
        guard += 1
        assert guard < 500
        item = run.open_items()[0]
        choices = run.choices(item.id)
        p = item.payload
        if assistant.RENAME in choices and len(choices) == 1:
            run.decide(item.id, assistant.RENAME, value=f"{p.header.strip()}_{p.column + 1}")
        elif assistant.KEEP_ALL in choices:
            run.decide(item.id, assistant.KEEP_ALL)
        else:
            for c in (group, assistant.KEEP, assistant.LEAVE, assistant.NOT_SAME, assistant.AS_STORED):
                if c in choices:
                    if c == assistant.USE:
                        run.decide(item.id, c, value=p.suggestions[0].value)
                    else:
                        run.decide(item.id, c)
                    break


def home_cells(path: Path):
    """HOME's own read of a copy: `ingest_file` with every column a String, no strip, no missing-value word."""
    headers = pl.scan_csv(path, separator="\t", infer_schema=False).collect_schema().names()
    schema = {"null_values": [], "strip": False, "input_fields": {h: {"type": "String"} for h in headers}}
    frame = ingest_file(path, "T", schema).collect()
    return tuple(headers), [tuple("" if v is None else v for v in row) for row in frame.rows()]


def copy_cells(path: Path):
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle, delimiter="\t", quotechar='"', strict=True))
    return tuple(rows[0]), [tuple(r) for r in rows[1:]]


def proof(run: Run, out: Path, originals: dict):
    """Write, then (1) the independent applier gives every copy byte for byte, (2) HOME reads every copy with exactly the cells written."""
    written = run.write(out)
    copies = independent_applier.apply(out, originals)
    record = yaml.safe_load((out / "decisions.yaml").read_text(encoding="utf-8"))
    assert sorted(copies) == sorted(i["copy"] for i in record["inputs"])
    for name, data in copies.items():
        assert data == (out / name).read_bytes(), name
        assert home_cells(out / name) == copy_cells(out / name), name
    return written


# --- the fixtures ----------------------------------------------------------------------------------------------------------------------

def mixed_set(tmp_path):
    """A metadata file (UTF-8, CRLF, an empty line, end spaces, a zero-width space that makes a repeat) and a data file (Windows-1252, semicolons, a quoted line break)."""
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", tsv(["sample_id", "country"], ["Saba", "Norway "], [], ["S1" + ZW, "NO"], ["S1 ", "no"], ["s2", "Tromsø"], end="\r\n"))
    amr = put(d, "amr.csv", 'sample_id;gene\nSaba;blaA\nsaba;"x\ny"\nS2;"g""1"\n', encoding="cp1252")
    return d, [src(meta, is_metadata=True), src(amr, "windows-1252", ";")], {"meta.tsv": meta, "amr.csv": amr}


def decide_mixed(run):
    run.accept_fixes()
    for item in list(run.open_items()):
        if not any(i.id == item.id for i in run.open_items()):
            continue
        p = item.payload
        if isinstance(p, cleaning.GroupItem) and p.scope == "ids":
            run.decide(item.id, assistant.USE, value=p.suggestions[0].value)
        elif isinstance(p, cleaning.Repeat):
            run.decide(item.id, assistant.KEEP_LINE, line=p.lines[0])
        elif isinstance(p, cleaning.SingleItem):
            run.decide(item.id, assistant.USE)
    decide_all(run)


# --- no silent change: the independent applier --------------------------------------------------------------------------------------

def test_no_silent_change_the_independent_applier_gives_every_copy_byte_for_byte(tmp_path):
    d, sources, originals = mixed_set(tmp_path)
    run = Run(sources, clock=TICK)
    decide_mixed(run)
    proof(run, tmp_path / "out", originals)
    meta = (tmp_path / "out" / "meta.tsv").read_text(encoding="utf-8")
    assert meta == "sample_id\tcountry\nSaba\tNorway\nS1\tNO\ns2\tTromsø\n"          # the metadata's form is offered first
    amr = (tmp_path / "out" / "amr.tsv").read_bytes()
    assert amr == b'sample_id\tgene\nSaba\tblaA\nSaba\tx y\ns2\t"g""1"\n'


def test_the_applier_fails_when_a_change_is_not_logged_or_logged_wrong(tmp_path):
    d, sources, originals = mixed_set(tmp_path)
    run = Run(sources, clock=TICK)
    decide_mixed(run)
    out = tmp_path / "out"
    run.write(out)
    rows = list(csv.reader(open(out / "changes.tsv", encoding="utf-8", newline=""), delimiter="\t"))
    header, body = rows[0], rows[1:]

    def rewrite(new_body):
        with open(out / "changes.tsv", "w", encoding="utf-8", newline="") as h:
            h.write("".join(tsv_line(r) + "\n" for r in [header] + new_body))

    for broken in (body[1:], [r[:1] + [str(int(r[1]) + 1)] + r[2:] if i == 0 else r for i, r in enumerate(body)],
                   [r[:2] + ["9"] + r[3:] if r[2] not in ("", "9") else r for r in body]):
        rewrite(broken)
        with pytest.raises(AssertionError):
            copies = independent_applier.apply(out, originals)
            assert all(copies[n] == (out / n).read_bytes() for n in copies)
    rewrite(body)
    (out / "meta.tsv").write_bytes((out / "meta.tsv").read_bytes().replace(b"Norway", b"Norge"))
    copies = independent_applier.apply(out, originals)
    assert copies["meta.tsv"] != (out / "meta.tsv").read_bytes()


ENCODINGS = [
    ("utf-16.tsv", "utf-16", "\t", b""),
    ("latin.csv", "latin-1", ",", b""),
    ("bom.tsv", "utf-8", "\t", b"\xef\xbb\xbf"),
]


@pytest.mark.parametrize("name, encoding, separator, bom", ENCODINGS)
def test_every_encoding_and_separator_converts_and_the_applier_agrees(tmp_path, name, encoding, separator, bom):
    d = tmp_path / "in"
    d.mkdir()
    text = tsv(["sample_id", "place"], ["S1", "Ålesund "], ["S2", "Bodø"], ["S3", "æ ø å"], sep=separator)
    path = put(d, name, text, encoding=encoding, bom=bom)
    run = Run([src(path, encoding, separator)], clock=TICK)
    decide_all(run)
    proof(run, tmp_path / "out", {name: path})
    stem = Path(name).stem
    assert (tmp_path / "out" / f"{stem}.tsv").read_text(encoding="utf-8") == "sample_id\tplace\nS1\tÅlesund\nS2\tBodø\nS3\tæ ø å\n"


def test_old_mac_line_ends_and_numeric_looking_ids_stay_text(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    ids = [f"{i:03d}" for i in range(1, 151)]
    path = put(d, "ids.tsv", tsv(["isolate", "v"], *[(i, "x") for i in ids], end="\r"))
    run = Run([src(path, id_column="isolate")], clock=TICK)
    decide_all(run)
    proof(run, tmp_path / "out", {"ids.tsv": path})
    headers, rows = home_cells(tmp_path / "out" / "ids.tsv")
    assert [r[0] for r in rows] == ids


KINDS_58 = [0xA0, 0x202F, 0x2007, 0x2003, 0x3000, 0x1680, 0x200B, 0x2060, 0xFEFF, 0xAD, 0x200E, 0x202A, 0x2066, 0x2064, 0x61C, 0x07, 0x7F, 0x85, 0x9F]


def test_each_kind_inside_and_at_the_end_of_an_id_is_fixed_logged_and_reproduced(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    rows = []
    for n, code in enumerate(KINDS_58):
        rows.append((f"A{n}" + chr(code) + "x", "inside"))
        rows.append((f"B{n}" + chr(code), "end"))
    path = put(d, "k.tsv", tsv(["id", "where"], *rows))
    run = Run([src(path, id_column="id")], clock=TICK)
    assert {iv.key.split(":")[0] for iv in run.panel} == set(cleaning.INSIDE_KINDS)
    decide_all(run)
    proof(run, tmp_path / "out", {"k.tsv": path})
    changes = list(csv.DictReader(open(tmp_path / "out" / "changes.tsv", encoding="utf-8", newline=""), delimiter="\t"))
    fixed = [c for c in changes if c["rule"].startswith("inside values")]
    assert {int(c["line"]) for c in fixed} >= {2 + 2 * n for n in range(len(KINDS_58))}      # every value with a kind inside is fixed by the click
    for c in fixed:
        assert c["by"] == "user" and c["decision"] == "1"
        assert not cleaning.inside_keys(c["after"])
    _h, rows = copy_cells(tmp_path / "out" / "k.tsv")
    assert [r[0] for r in rows] == [x for n in range(len(KINDS_58)) for x in (f"A{n}" + (" " if unicodedata.category(chr(KINDS_58[n])) == "Zs" else "") + "x", f"B{n}")]


# --- inside values, offered ticked (D-1186, D-1192) ---------------------------------------------------------------------------------

def inside_set(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    path = put(d, "m.tsv", tsv(["id", "note"], ["S1" + ZW, "a" + NBSP + "b"], ["S2", "c" + ZW + "d"], ["S3", "plain"]))
    return path, src(path, id_column="id")


def test_nothing_inside_a_value_changes_before_the_click(tmp_path):
    path, s = inside_set(tmp_path)
    run = Run([s], clock=TICK)
    assert all(iv.ticked for iv in run.panel)
    assert run.open_count().kinds_pending == 2
    decide_all_but_fixes = [i for i in run.open_items()]
    for item in decide_all_but_fixes:
        run.decide(item.id, run.choices(item.id)[-1] if run.choices(item.id)[-1] != assistant.RENAME else assistant.KEEP)
    with pytest.raises(WriteRefused, match="not accepted yet"):
        run.write(tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_accept_changes_exactly_the_ticked_kinds_and_an_unticked_kind_is_kept_and_recorded(tmp_path):
    path, s = inside_set(tmp_path)
    run = Run([s], clock=TICK)
    run.accept_fixes(ticked=["zero_width"])
    states = run.kind_states()
    assert states == {"zero_width": "accepted", "no_break_space": "kept"}
    decide_all(run)
    out = tmp_path / "out"
    proof(run, out, {"m.tsv": path})
    _h, rows = copy_cells(out / "m.tsv")
    assert rows == [("S1", "a" + NBSP + "b"), ("S2", "cd"), ("S3", "plain")]        # the no-break space stays byte-equal
    changes = list(csv.DictReader(open(out / "changes.tsv", encoding="utf-8", newline=""), delimiter="\t"))
    assert sorted((c["line"], c["column"], c["rule"]) for c in changes) == [("2", "id", "inside values: zero-width character removed"),
                                                                             ("3", "note", "inside values: zero-width character removed")]
    record = read_record(out / "decisions.yaml")
    assert {iv["key"]: iv["state"] for iv in record["inside_values"]} == {"zero_width": "accepted", "no_break_space": "kept"}


def test_a_joiner_in_a_joining_script_stays_unticked_by_default(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    word = "می" + ZWNJ + "خواهم"
    path = put(d, "fa.tsv", tsv(["id", "word"], ["S1", word], ["S2", "x"]))
    run = Run([src(path, id_column="id")], clock=TICK)
    run.accept_fixes()
    assert run.kind_states() == {"other_format:U+200C": "kept"}
    decide_all(run)
    proof(run, tmp_path / "out", {"fa.tsv": path})
    assert copy_cells(tmp_path / "out" / "fa.tsv")[1][0][1] == word


def test_undo_of_a_kind_reopens_it_and_blocks_the_copy(tmp_path):
    path, s = inside_set(tmp_path)
    run = Run([s], clock=TICK)
    decide_all(run)
    assert run.refusal() is None
    run.undo_fix("no_break_space")
    assert run.kind_states()["no_break_space"] == "pending"
    assert run.open_count().kinds_pending == 1
    with pytest.raises(WriteRefused):
        run.write(tmp_path / "out")
    run.accept_fixes(ticked=[])
    assert run.kind_states()["no_break_space"] == "kept"
    with pytest.raises(AssistantError):
        run.undo_fix("nothing")


# --- replay ---------------------------------------------------------------------------------------------------------------------------

def outputs(folder: Path) -> dict:
    return {p.name: p.read_bytes() for p in sorted(folder.iterdir())}


def test_replay_same_inputs_and_decisions_give_the_same_bytes_whatever_the_order_of_the_files(tmp_path):
    d, sources, originals = mixed_set(tmp_path)
    a = Run(sources, clock=TICK)
    decide_mixed(a)
    a.write(tmp_path / "a")
    b = Run(list(reversed(sources)), clock=TICK)
    decide_mixed(b)
    b.write(tmp_path / "b")
    assert outputs(tmp_path / "a") == outputs(tmp_path / "b")


def test_a_time_reaches_only_the_log_of_the_record(tmp_path):
    d, sources, _o = mixed_set(tmp_path)
    a = Run(sources, clock=TICK)
    decide_mixed(a)
    a.write(tmp_path / "a")
    b = Run(sources, clock=lambda: "2030-01-01T00:00:00+00:00")
    decide_mixed(b)
    b.write(tmp_path / "b")
    oa, ob = outputs(tmp_path / "a"), outputs(tmp_path / "b")
    for name in oa:
        if name != "decisions.yaml":
            assert oa[name] == ob[name], name
    ya = read_record(tmp_path / "a" / "decisions.yaml")
    yb = read_record(tmp_path / "b" / "decisions.yaml")
    for e in ya["log"] + yb["log"]:
        e.pop("time")
    assert ya["log"] == yb["log"]


# --- no copy while open (D-1179, D-1189 (e)) ------------------------------------------------------------------------------------------

def test_no_copy_while_one_item_is_open_field_items_included(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    path = put(d, "a.tsv", tsv(["id", "mic"], ["S1", "0,5"], ["s1", "0,25"]))
    run = Run([src(path, id_column="id")], clock=TICK)
    items = run.open_items()
    assert {i.category for i in items} == {"group_strong", "column"}
    group = next(i for i in items if i.category == "group_strong")
    run.decide(group.id, assistant.KEEP)
    with pytest.raises(WriteRefused, match=r"1 item is still open \(item 2\)"):
        run.write(tmp_path / "out")
    assert not (tmp_path / "out").exists()
    column = run.open_items()[0]
    run.decide(column.id, assistant.CONVERT)
    assert run.open_count().total == 0
    proof(run, tmp_path / "out", {"a.tsv": path})
    assert copy_cells(tmp_path / "out" / "a.tsv")[1] == [("S1", "0.5"), ("s1", "0.25")]


def test_keep_separate_and_not_the_same_count_as_decisions(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", tsv(["id"], ["Saab"], ["Saac"], ["Saba"]))
    data = put(d, "data.tsv", tsv(["id"], ["Sabb"], ["Saac"], ["saba"]))
    run = Run([src(meta, id_column="id", is_metadata=True), src(data, id_column="id")], clock=TICK)
    similar = [i for i in run.open_items() if i.category == "similar"]
    assert similar, "a similar spelling is always listed (D-1193)"
    assert assistant.USE in run.choices(similar[0].id) and assistant.NOT_SAME in run.choices(similar[0].id)
    decide_all(run)
    assert run.refusal() is None
    proof(run, tmp_path / "out", {"meta.tsv": meta, "data.tsv": data})
    assert copy_cells(tmp_path / "out" / "data.tsv")[1] == [("Sabb",), ("Saac",), ("saba",)]


def test_an_item_whose_values_change_after_its_decision_is_asked_again(tmp_path):
    """A column item keeps its id when its values change: the decision holds only for the values it was made on (the signature)."""
    d = tmp_path / "in"
    d.mkdir()
    path = put(d, "a.tsv", 'id\tmic\nS1\t0,5\nS2\t0,25\nS3\t"1,\n5"\n')
    run = Run([src(path, id_column="id")], clock=TICK)
    column = next(i for i in run.open_items() if i.category == "column")
    single = next(i for i in run.open_items() if i.category == "single")
    assert run.choices(column.id) == (assistant.LEAVE,)                 # not convertible while `1,<LF>5` is there
    run.decide(column.id, assistant.LEAVE)
    run.decide(single.id, assistant.TYPE, value="1,5")
    again = run.item(column.id)
    assert not run.is_decided(column.id) and again.payload.convertible
    assert run.choices(column.id) == (assistant.CONVERT, assistant.LEAVE)
    with pytest.raises(WriteRefused):
        run.write(tmp_path / "out")
    run.decide(column.id, assistant.CONVERT)
    proof(run, tmp_path / "out", {"a.tsv": path})
    assert copy_cells(tmp_path / "out" / "a.tsv")[1] == [("S1", "0.5"), ("S2", "0.25"), ("S3", "1.5")]


# --- decisions and bulk -------------------------------------------------------------------------------------------------------------

def test_use_rewrites_every_member_in_every_file_and_the_id_change_table_gives_the_rematch(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", tsv(["sid", "c"], ["Saba", "a"], ["S2", "b"]))
    data = put(d, "data.tsv", tsv(["key", "g"], ["saba ", "x"], ["saba", "y"], ["S2", "z"]))
    run = Run([src(meta, id_column="sid", is_metadata=True), src(data, id_column="key")], clock=TICK)
    (group,) = [i for i in run.open_items() if i.category == "group_strong"]
    assert group.payload.suggestions[0].value == "Saba"            # the metadata's form first
    run.decide(group.id, assistant.USE, value="Saba")
    decide_all(run)
    out = tmp_path / "out"
    proof(run, out, {"meta.tsv": meta, "data.tsv": data})
    ids = list(csv.DictReader(open(out / "id_changes.tsv", encoding="utf-8", newline=""), delimiter="\t"))
    assert [(r["file"], r["column"], r["id_before"], r["id_after"], r["lines"]) for r in ids] == [
        ("data.tsv", "key", "saba", "Saba", "3"), ("data.tsv", "key", "saba ", "Saba", "2")]
    rematch = {r["id_after"] for r in ids}
    assert rematch == {"Saba"}


def test_a_field_choice_stays_in_its_column(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    path = put(d, "a.tsv", tsv(["id", "country", "other"], ["S1", "NO", "NO"], ["S2", "no", "no"]))
    run = Run([src(path, id_column="id")], clock=TICK)
    groups = [i for i in run.open_items() if isinstance(i.payload, cleaning.GroupItem) and i.payload.column == "country"]
    run.decide(groups[0].id, assistant.USE, value="NO")
    decide_all(run)
    proof(run, tmp_path / "out", {"a.tsv": path})
    assert copy_cells(tmp_path / "out" / "a.tsv")[1] == [("S1", "NO", "NO"), ("S2", "NO", "no")]


def test_type_a_value_and_its_refusals(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    path = put(d, "a.tsv", tsv(["id"], ["S1"], ["s1"], ["S2"]))
    run = Run([src(path, id_column="id")], clock=TICK)
    (group,) = [i for i in run.open_items() if i.category == "group_strong"]
    for bad in ("", " S9", "S9 ", "S" + ZW + "9", "S\n9"):
        with pytest.raises(AssistantError):
            run.decide(group.id, assistant.TYPE, values={"s1": bad})
    with pytest.raises(AssistantError):
        run.decide(group.id, assistant.TYPE, values={"not a member": "S9"})
    with pytest.raises(AssistantError):
        run.decide(group.id, assistant.USE, value="S9")                    # USE takes one of the forms offered, never a new value
    with pytest.raises(AssistantError):
        run.decide(group.id, "merge")
    kept = run.decide(group.id, assistant.KEEP)
    with pytest.raises(AssistantError, match="undo that decision first"):
        run.decide(group.id, assistant.TYPE, values={"s1": "S9"})
    run.undo(kept.number)
    run.decide(group.id, assistant.TYPE, values={"s1": "S9"})
    decide_all(run)
    proof(run, tmp_path / "out", {"a.tsv": path})
    assert copy_cells(tmp_path / "out" / "a.tsv")[1] == [("S1",), ("S9",), ("S2",)]


def test_bulk_per_kind_is_one_entry_naming_its_items_and_one_undo_reopens_them(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", tsv(["id"], ["S1"], ["S2"], ["S3"], ["S-4"]))
    data = put(d, "data.tsv", tsv(["id"], ["s1"], ["s2"], ["S3"], ["S_4"]))
    run = Run([src(meta, id_column="id", is_metadata=True), src(data, id_column="id")], clock=TICK)
    caps = [i for i in run.open_items() if isinstance(i.payload, cleaning.GroupItem) and i.payload.group.kind == "capitals"]
    assert len(caps) == 2
    entry = run.decide_kind("capitals", "ids", assistant.USE)
    assert entry.action == "bulk" and {i for i, _s, _v in entry.bulk} == {c.id for c in caps}
    assert not [i for i in run.open_items() if isinstance(i.payload, cleaning.GroupItem) and i.payload.group.kind == "capitals"]
    run.undo(entry.number)
    assert len([i for i in run.open_items() if isinstance(i.payload, cleaning.GroupItem) and i.payload.group.kind == "capitals"]) == 2
    with pytest.raises(AssistantError):
        run.decide_kind("similar", "ids", assistant.USE)                    # never for similar spellings
    with pytest.raises(AssistantError):
        run.decide_kind("capitals", "ids", assistant.TYPE)
    run.decide_kind("capitals", "ids", assistant.KEEP)
    decide_all(run)
    proof(run, tmp_path / "out", {"meta.tsv": meta, "data.tsv": data})


def test_a_group_of_another_kind_that_shares_values_is_found_again_after_a_bulk_and_stays_open(tmp_path):
    """Overlapping groups (a design detail of the assistant, not a decision of the owner; D-1205 covers HOME's warning only): a bulk decides only its own kind; the other group is made again on the new values and asked."""
    d = tmp_path / "in"
    d.mkdir()
    path = put(d, "a.tsv", tsv(["id"], ["S1"], ["s1"], ["s-1"], ["S-1"]))
    run = Run([src(path, id_column="id")], clock=TICK)
    kinds = sorted(i.payload.group.kind for i in run.open_items() if isinstance(i.payload, cleaning.GroupItem))
    assert kinds == ["capitals", "capitals", "separator_missing"]
    run.decide_kind("capitals", "ids", assistant.USE)
    (left,) = run.open_items()
    assert left.payload.group.kind == "separator_missing"
    assert sorted(m.value for m in left.payload.group.members) == ["S-1", "S1"]
    run.decide(left.id, assistant.KEEP)
    proof(run, tmp_path / "out", {"a.tsv": path})
    assert copy_cells(tmp_path / "out" / "a.tsv")[1] == [("S1",), ("S1",), ("S-1",), ("S-1",)]


def test_repeat_created_by_the_trim_keep_one_line_keeps_the_original_lines(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", "id\tc\n\nS1\ta\nS1 \tb\nS2\tc\n")
    run = Run([src(meta, id_column="id", is_metadata=True)], clock=TICK)
    (rep,) = [i for i in run.open_items() if i.category == "repeat"]
    assert rep.payload.lines == (3, 4)
    with pytest.raises(AssistantError):
        run.decide(rep.id, assistant.KEEP_LINE, line=2)
    run.decide(rep.id, assistant.KEEP_LINE, line=3)
    decide_all(run)
    out = tmp_path / "out"
    proof(run, out, {"meta.tsv": meta})
    assert copy_cells(out / "meta.tsv")[1] == [("S1", "a"), ("S2", "c")]
    changes = list(csv.DictReader(open(out / "changes.tsv", encoding="utf-8", newline=""), delimiter="\t"))
    removed = [c for c in changes if c["column_number"] == "" and c["by"] == "user"]
    assert [(c["line"], c["line_in_copy"]) for c in removed] == [("4", "")]


# --- revert (D-1180) -------------------------------------------------------------------------------------------------------------------

def strip_decision_numbers(folder: Path) -> dict:
    out = outputs(folder)
    rows = list(csv.reader(out["changes.tsv"].decode("utf-8").splitlines(keepends=False), delimiter="\t"))
    out["changes.tsv"] = "\n".join("\t".join(r[:-1]) for r in rows).encode()
    out.pop("decisions.yaml")
    out.pop("report.txt")
    return out


def test_undo_reopens_the_item_and_the_copy_equals_a_fresh_run_with_the_new_decision(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    path = put(d, "a.tsv", tsv(["id"], ["S1"], ["s1"], ["S2"]))
    run = Run([src(path, id_column="id")], clock=TICK)
    (group,) = [i for i in run.open_items() if i.category == "group_strong"]
    first = run.decide(group.id, assistant.USE, value="S1")
    assert run.open_count().items_open == 0
    run.undo(first.number)
    assert [i.id for i in run.open_items()] == [group.id]
    assert run.log[-1].action == "undo" and run.log[-1].reason == "by the user"
    run.decide(group.id, assistant.KEEP)
    decide_all(run)
    run.write(tmp_path / "undo")
    fresh = Run([src(path, id_column="id")], clock=TICK)
    fresh.decide(group.id, assistant.KEEP)
    decide_all(fresh)
    fresh.write(tmp_path / "fresh")
    assert strip_decision_numbers(tmp_path / "undo") == strip_decision_numbers(tmp_path / "fresh")
    with pytest.raises(AssistantError):
        run.undo(first.number)


def test_undo_reverts_a_later_decision_that_named_a_value_only_it_made(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    path = put(d, "a.tsv", tsv(["id"], ["S1"], ["s1"], ["s7"]))
    run = Run([src(path, id_column="id")], clock=TICK)
    (group,) = [i for i in run.open_items() if i.category == "group_strong"]
    a = run.decide(group.id, assistant.TYPE, values={"s1": "S7"})
    (new,) = [i for i in run.open_items() if i.category == "group_strong"]
    assert {m.value for m in new.payload.group.members} == {"S7", "s7"}
    b = run.decide(new.id, assistant.USE, value="S7")
    added = run.undo(a.number)
    assert [(e.action, e.undoes) for e in added] == [("undo", a.number), ("undo", b.number)]
    assert "no longer there" in added[1].reason
    assert {e.number for e in run.active_decisions()} == set()
    assert [i.id for i in run.open_items() if i.category == "group_strong"] == [group.id]


def test_unticking_a_fix_reverts_the_decisions_that_named_its_fixed_values(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", tsv(["id"], ["Saba" + ZW], ["S2"]))
    data = put(d, "data.tsv", tsv(["id"], ["saba"], ["S2"]))
    run = Run([src(meta, id_column="id", is_metadata=True), src(data, id_column="id")], clock=TICK)
    run.accept_fixes()
    (group,) = [i for i in run.open_items() if i.category == "group_strong"]
    assert {m.value for m in group.payload.group.members} == {"Saba", "saba"}
    dec = run.decide(group.id, assistant.USE, value="Saba")
    run.undo_fix("zero_width")
    added = run.accept_fixes(ticked=[])
    assert added.action == "fixes"
    assert dec.number not in {e.number for e in run.active_decisions()}
    assert any(e.action == "undo" and e.undoes == dec.number and e.reason != "by the user" for e in run.log)


# --- reuse (D-1180) ------------------------------------------------------------------------------------------------------------------

def test_reuse_is_asked_and_applies_every_choice_on_the_same_files(tmp_path):
    d, sources, originals = mixed_set(tmp_path)
    first = Run(sources, clock=TICK)
    decide_mixed(first)
    w1 = first.write(tmp_path / "first")
    second = Run(sources, clock=TICK)
    before = (len(second.log), second.open_count())
    plan = second.reuse_plan(tmp_path / "first" / "decisions.yaml")
    assert (len(second.log), second.open_count()) == before                # nothing applies before "Reuse"
    assert dict(plan.files) == {"amr.csv": "same", "meta.tsv": "same"}
    assert plan.applies == len(first.active_decisions()) and all(dd.applies for dd in plan.decisions)
    second.reuse(plan)
    assert second.open_count().total == 0
    w2 = second.write(tmp_path / "second")
    for name in ("meta.tsv", "amr.tsv", "id_changes.tsv"):
        assert w1.sha256[name] == w2.sha256[name]
    rec = read_record(tmp_path / "second" / "decisions.yaml")
    assert {r["copy"]: r["sha256"] for r in rec["replaces"]} == {n: w1.sha256[n] for n in ("amr.tsv", "meta.tsv")}        # the copies it replaces
    assert all(e.get("reused_from") for e in rec["log"] if e["action"] == "decide")


def test_reuse_on_a_changed_file_applies_only_the_choices_whose_values_all_remain(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", tsv(["id"], ["S1"], ["S2"], ["S3"]))
    data = put(d, "data.tsv", tsv(["id"], ["s1"], ["s2"], ["S3"]))
    first = Run([src(meta, id_column="id", is_metadata=True), src(data, id_column="id")], clock=TICK)
    for g in [i for i in first.open_items() if i.category == "group_strong"]:
        first.decide(g.id, assistant.USE, value=g.payload.suggestions[0].value)
    decide_all(first)
    record = first.record_text()                                     # "save my choices so far"
    assert record.startswith(assistant.RECORD_FIRST_LINE)
    data.write_bytes(tsv(["id"], ["s1"], ["S_2"], ["S3"]).encode())                  # s2 is gone, S_2 is new
    second = Run([src(meta, id_column="id", is_metadata=True), src(data, id_column="id")], clock=TICK)
    plan = second.reuse_plan(record)
    assert dict(plan.files) == {"data.tsv": "changed", "meta.tsv": "same"}
    applied = {tuple(sorted(v for v, _s, _p in dd.names)): dd.applies for dd in plan.decisions if dd.kind == "GroupItem"}
    assert applied[("S1", "s1")] is True
    assert applied[("S2", "s2")] is False
    second.reuse(plan)
    assert not any(i.category == "group_strong" and {m.value for m in i.payload.group.members} == {"S1", "s1"} for i in second.open_items())
    assert any({m.value for m in i.payload.group.members} == {"S2", "S_2"} for i in second.open_items() if isinstance(i.payload, cleaning.GroupItem))


def test_reuse_does_not_apply_a_choice_to_an_item_that_kept_its_id_but_has_other_values(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    path = put(d, "a.tsv", 'id\tmic\nS1\t0,5\nS2\t0,25\nS3\t"1,\n5"\n')
    first = Run([src(path, id_column="id")], clock=TICK)
    column = next(i for i in first.open_items() if i.category == "column")
    first.decide(column.id, assistant.LEAVE)
    record = first.record_text()
    path.write_bytes(b"id\tmic\nS1\t0,5\nS2\t0,25\nS3\t1,5\n")
    second = Run([src(path, id_column="id")], clock=TICK)
    plan = second.reuse_plan(record)
    (dd,) = [x for x in plan.decisions if x.kind == "ColumnItem"]
    assert dd.applies is False and "other values" in dd.reason
    second.reuse(plan)
    assert not second.is_decided(column.id)


def test_reuse_refused_when_the_run_changed_since_the_plan_and_a_record_is_checked(tmp_path):
    d, sources, _o = mixed_set(tmp_path)
    first = Run(sources, clock=TICK)
    decide_mixed(first)
    second = Run(sources, clock=TICK)
    plan = second.reuse_plan(first.record_text())
    second.accept_fixes()
    with pytest.raises(AssistantError, match="read it again"):
        second.reuse(plan)
    with pytest.raises(AssistantError, match="not a decision record"):
        read_record("format: 1\n")
    with pytest.raises(AssistantError, match="another format"):
        read_record(assistant.RECORD_FIRST_LINE + "\nformat: 99\n")


def test_not_the_same_is_not_offered_again_after_reuse(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", tsv(["id"], ["Saab"], ["Saac"]))
    data = put(d, "data.tsv", tsv(["id"], ["Sabb"], ["Saac"]))
    sources = [src(meta, id_column="id", is_metadata=True), src(data, id_column="id")]
    first = Run(sources, clock=TICK)
    pairs = [i for i in first.open_items() if i.category == "similar"]
    assert pairs
    for pair in pairs:
        first.decide(pair.id, assistant.NOT_SAME)
    second = Run(sources, clock=TICK)
    second.reuse(second.reuse_plan(first.record_text()))
    assert not [i for i in second.open_items() if i.category == "similar"]


# --- headers, Excel ----------------------------------------------------------------------------------------------------------------

def test_headers_cleaned_or_renamed_and_two_equal_headers_never_written(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    path = put(d, "h.tsv", "id\tcountry" + ZW + "\tsite\tsite \nS1\tNO\ta\tb\n")
    run = Run([src(path, id_column="id")], clock=TICK)
    heads = {i.payload.header: i for i in run.open_items() if i.category == "header"}
    assert run.choices(heads["site"].id) == (assistant.RENAME,)
    with pytest.raises(AssistantError, match="already has a column"):
        run.decide(heads["site "].id, assistant.RENAME, value="site")
    run.decide(heads["country" + ZW].id, assistant.CLEAN)
    run.decide(heads["site "].id, assistant.RENAME, value="site_2")
    decide_all(run)
    out = tmp_path / "out"
    proof(run, out, {"h.tsv": path})
    assert home_cells(out / "h.tsv")[0] == ("id", "country", "site", "site_2")


def test_excel_shown_and_stored_damage_dates_and_an_empty_sheet(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    wb = Workbook()
    ws = wb.active
    ws.title = "prøver"
    ws.append(["sample", "date", "code"])
    for n in (1, 2, 3):
        ws.append([n, dt.datetime(2023, 9, n), "x"])
        ws.cell(row=n + 1, column=1).number_format = "000"
    ws.cell(row=4, column=3).value = "1.23457E+11"
    wb.create_sheet("tom")
    path = d / "book.xlsx"
    wb.save(path)
    book = read_workbook(path)
    assert book.empty_sheets == ("tom",)
    (table,) = book.tables
    run = Run([Source(path, Table(automatic(table), id_column="sample"))], clock=TICK)
    excel = {type(i.payload).__name__: i for i in run.open_items() if i.category == "excel"}
    run.decide(excel["ShownStored"].id, assistant.AS_SHOWN)
    run.decide(excel["Damage"].id, assistant.TYPE, value="ST131")
    decide_all(run)
    out = tmp_path / "out"
    proof(run, out, {"book.xlsx": path})
    headers, rows = copy_cells(out / "book_prøver.tsv")
    assert rows == [("001", "2023-09-01", "x"), ("002", "2023-09-02", "x"), ("003", "2023-09-03", "ST131")]
    changes = list(csv.DictReader(open(out / "changes.tsv", encoding="utf-8", newline=""), delimiter="\t"))
    assert any(c["by"] == "reader" and c["after"] == "2023-09-01" for c in changes)


# --- the folder, names, the record ----------------------------------------------------------------------------------------------------

def test_the_users_files_are_never_written_over(tmp_path):
    d, sources, originals = mixed_set(tmp_path)
    before = {n: p.read_bytes() for n, p in originals.items()}
    run = Run(sources, clock=TICK)
    decide_mixed(run)
    with pytest.raises(WriteRefused, match="not empty"):
        run.write(d)
    (tmp_path / "taken").mkdir()
    (tmp_path / "taken" / "x").write_text("x")
    with pytest.raises(WriteRefused):
        run.write(tmp_path / "taken")
    run.write(tmp_path / "out")
    assert {n: p.read_bytes() for n, p in originals.items()} == before


def test_copy_names_that_clash_are_refused(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    a = put(d, "a.csv", "id,v\nS1,x\n")
    b = put(d, "a.tsv", "id\tv\nS2\ty\n")
    run = Run([src(a, separator=",", id_column="id"), src(b, id_column="id")], clock=TICK)
    decide_all(run)
    with pytest.raises(WriteRefused, match="both be written as a.tsv"):
        run.write(tmp_path / "out")
    c = put(d, "changes.csv", "id,v\nS1,x\n")
    run = Run([src(c, separator=",", id_column="id")], clock=TICK)
    decide_all(run)
    with pytest.raises(WriteRefused, match="record file"):
        run.write(tmp_path / "out2")


def test_the_record_holds_no_invisible_character_and_reads_back_every_value_exactly(tmp_path):
    values = ["S1" + chr(c) + "x" for c in KINDS_58 + [0x2028, 0x2029, 0xE000]] + ["A" + chr(0x30A) + "7", "Tromsø", 'q"u\\o', "null", "1.0", " lead", "yes"]
    text = assistant.record_yaml({"format": 1, "values": values, "nested": [{"v": v, "n": None, "b": True, "i": 3} for v in values]})
    assert text.startswith(assistant.RECORD_FIRST_LINE + "\n")
    for ch in text:
        cat = unicodedata.category(ch)
        assert ch == "\n" or not (cat in ("Cc", "Cf", "Zl", "Zp", "Co", "Cn", "Mn") or (cat == "Zs" and ch != " ")), hex(ord(ch))
    data = yaml.safe_load(text)
    assert data["values"] == values
    assert [x["v"] for x in data["nested"]] == values and data["nested"][0]["n"] is None and data["nested"][0]["b"] is True


def test_the_open_count_is_always_given(tmp_path):
    d, sources, _o = mixed_set(tmp_path)
    run = Run(sources, clock=TICK)
    c = run.open_count()
    assert c.kinds_pending == 1 and c.items_open == len(run.items) and c.items_decided == 0
    run.accept_fixes()
    first = run.open_items()[0]
    run.decide(first.id, run.choices(first.id)[-1] if run.choices(first.id)[-1] != assistant.KEEP_LINE else assistant.KEEP_ALL)
    c2 = run.open_count()
    assert c2.kinds_pending == 0 and c2.items_decided >= 1 and c2.total == c2.items_open


# --- the code ------------------------------------------------------------------------------------------------------------------------

SOURCE = Path(assistant.__file__)


def test_no_column_name_is_assumed_and_no_invisible_character_is_written_in_the_code():
    code = SOURCE.read_text(encoding="utf-8")
    assert "sample_id" not in code
    for path in (SOURCE, Path(__file__), Path(independent_applier.__file__)):
        for n, ch in enumerate(path.read_text(encoding="utf-8")):
            cat = unicodedata.category(ch)
            assert ch in "\n\t" or not (cat in ("Cc", "Cf", "Zl", "Zp", "Co", "Cn") or (cat == "Zs" and ch != " ")), (path.name, n, hex(ord(ch)))


def test_the_applier_is_independent_of_the_cleaning_and_the_assistant():
    text = Path(independent_applier.__file__).read_text(encoding="utf-8")
    assert not re.search(r"^\s*(from|import)\s+test_lab\.(cleaning|assistant)|from test_lab import (cleaning|assistant)", text, re.M)


def test_a_set_with_too_many_ids_to_compare_stops_the_run_and_nothing_is_written(tmp_path):
    """Item 339: the similar-spellings check is never skipped. Above the cap (a small one is given, so no huge file is made) the run refuses to write, in the library too."""
    a = put(tmp_path, "a.tsv", tsv(("sample_id", "v"), *[(f"A{n:03d}", "1") for n in range(30)]))
    b = put(tmp_path, "b.tsv", tsv(("sample_id", "w"), *[(f"B{n:03d}", "1") for n in range(30)]))
    run = Run([src(a, is_metadata=True), src(b)], clock=TICK, similar_cap=100)
    stop = run.similar_stop()
    assert stop is not None and stop.cap == 100 and dict(stop.unmatched) == {"a.tsv": 30, "b.tsv": 30}
    assert "Not written" in run.refusal() and "Add other files" in run.refusal()
    with pytest.raises(WriteRefused):
        run.write(tmp_path / "out")
    assert not (tmp_path / "out").exists()
    again = Run([src(a, is_metadata=True), src(b)], clock=TICK, similar_cap=100_000)
    assert again.similar_stop() is None


# --- the cause of a repeated id -------------------------------------------------------------------------------------------------------
def test_a_repeat_made_by_a_merge_names_the_decision_and_not_the_end_spaces(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", "id\tc\nSaab\ta\nsaab\tb\nS2\tc\n")
    run = Run([src(meta, id_column="id", is_metadata=True)], clock=TICK)
    (group,) = [i for i in run.open_items() if i.category.startswith("group")]
    entry = run.decide(group.id, assistant.USE, value="Saab")
    (rep,) = [i for i in run.open_items() if i.category == "repeat"]
    assert rep.payload.created_by == ("decision",) and rep.payload.decisions == (entry.number,)


def test_a_repeat_made_by_the_end_spaces_and_then_a_merge_names_both(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", "id\tc\nSaab\ta\nSaab \tb\nsaab\tc\nS2\tc\n")
    run = Run([src(meta, id_column="id", is_metadata=True)], clock=TICK)
    (group,) = [i for i in run.open_items() if i.category.startswith("group")]
    entry = run.decide(group.id, assistant.USE, value="Saab")
    (rep,) = [i for i in run.open_items() if i.category == "repeat"]
    assert rep.payload.lines == (2, 3, 4)
    assert rep.payload.created_by == ("trim", "decision") and rep.payload.decisions == (entry.number,)


# --- how alike two spellings are before they are suggested (D-1193; the value the user sets) -----------------------------------------

NEAR, FAR, CLOSE = "ALPHA-abcde", "ALPHA-abjjj", "QLPHAX-abcde"      # 0.73 alike to NEAR, and 0.87 alike to NEAR


def near_set(tmp_path, *extra):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", tsv(["id"], [NEAR], ["zz"]))
    data = put(d, "data.tsv", tsv(["id"], [FAR], *[[x] for x in extra], ["zz"]))
    return [src(meta, id_column="id", is_metadata=True), src(data, id_column="id")], {"meta.tsv": meta, "data.tsv": data}


def similar_of(run):
    return [i for i in run.open_items() if i.category == "similar"]


def test_the_lab_suggests_from_0_7_and_homes_warning_is_as_it_was(tmp_path):
    sources, _files = near_set(tmp_path)
    assert 0.7 < cleaning.pair_ratio(NEAR, FAR) < 0.75
    run = Run(sources, clock=TICK)
    assert run.similar_threshold == cleaning.SIMILAR_THRESHOLD == 0.7
    assert [(i.payload.first.value, i.payload.second.value) for i in similar_of(run)] == [(NEAR, FAR)]
    assert vv.SIMILAR_THRESHOLD == 0.75                                       # HOME's id warning takes this one and no other
    assert not vv.similar_pairs({NEAR: {"a"}, FAR: {"b"}}, {"a", "b"}).pairs


def test_a_pair_comes_and_goes_with_the_value_and_a_wrong_value_is_refused(tmp_path):
    sources, _files = near_set(tmp_path)
    run = Run(sources, clock=TICK)
    run.set_similar_threshold(0.75)
    assert run.similar_threshold == 0.75 and not similar_of(run) and run.refusal() is None
    run.set_similar_threshold(0.7)
    assert len(similar_of(run)) == 1 and run.refusal() is not None
    for bad in (-0.1, 0, 1.5, "much", None, True, float("nan")):
        with pytest.raises(AssistantError):
            run.set_similar_threshold(bad)
    assert run.similar_threshold == 0.7


@pytest.mark.parametrize("choice", [assistant.USE, assistant.NOT_SAME])
def test_a_decision_about_a_pair_that_is_no_longer_suggested_stays_and_is_listed(tmp_path, choice):
    sources, files = near_set(tmp_path)
    run = Run(sources, clock=TICK)
    (pair,) = similar_of(run)
    entry = run.decide(pair.id, choice, value=FAR if choice == assistant.USE else None)
    assert run.not_suggested() == frozenset()
    run.set_similar_threshold(0.75)
    assert [e.number for e in run.active_decisions()] == [entry.number]
    assert run.not_suggested() == {entry.number}
    out = tmp_path / "out"
    proof(run, out, files)
    assert copy_cells(out / "meta.tsv")[1][0] == ((FAR,) if choice == assistant.USE else (NEAR,))
    report = (out / "report.txt").read_text(encoding="utf-8")
    assert "Similar spellings were suggested from 0.75 alike" in report
    assert "not asked at the value set now" in report
    run.set_similar_threshold(0.7)
    assert run.not_suggested() == frozenset() and [e.number for e in run.active_decisions()] == [entry.number]


def left_alone(tmp_path):
    """A run with a "leave it" whose question exists only while the 0.73 pair is suggested; returns (run, files, the two decisions)."""
    sources, files = near_set(tmp_path, CLOSE, "ZZ")                 # `ZZ` beside `zz`: one more item, for a decision taken later
    run = Run(sources, clock=TICK)
    (first,) = [i for i in similar_of(run) if i.payload.second.value == CLOSE]
    taken = run.decide(first.id, assistant.USE, value=CLOSE)
    (lost,) = [i for i in run.open_items() if i.category == "lost_partner"]
    return run, files, taken, run.decide(lost.id, assistant.LEAVE)


def test_a_leave_it_whose_question_goes_with_the_value_is_kept_and_listed(tmp_path):
    run, files, taken, left = left_alone(tmp_path)
    run.set_similar_threshold(0.75)
    assert run.similar_threshold == 0.75
    (capitals,) = [i for i in run.open_items() if i.category.startswith("group")]
    later = run.decide(capitals.id, assistant.USE, value="zz")                                  # a decision after the change settles the run
    assert [e.number for e in run.active_decisions()] == [taken.number, left.number, later.number]
    assert not [e for e in run.log if e.action == "undo"]                                       # not reverted: no "undo" entry was written
    assert run.not_suggested() == {left.number}
    out = tmp_path / "out"
    proof(run, out, files)
    assert "not asked at the value set now" in (out / "report.txt").read_text(encoding="utf-8")
    run.set_similar_threshold(0.7)
    assert run.not_suggested() == frozenset() and run.is_decided(left.item)


def test_a_leave_it_that_is_kept_at_another_value_is_still_reverted_when_its_cause_is_undone(tmp_path):
    run, _files, taken, left = left_alone(tmp_path)
    run.set_similar_threshold(0.75)
    run.undo(taken.number)
    assert left.number not in [e.number for e in run.active_decisions()]
    run.set_similar_threshold(0.7)
    assert [i for i in run.open_items() if i.category == "lost_partner"] == []


def test_the_value_is_recorded_and_set_again_by_a_reuse(tmp_path):
    sources, _files = near_set(tmp_path)
    first = Run(sources, clock=TICK, similar_threshold=0.85)
    record = read_record(first.record_text())
    assert record["similar_threshold"] == "0.85"
    second = Run(sources, clock=TICK)
    plan = second.reuse_plan(first.record_text())
    assert plan.similar_threshold == 0.85 and "0.85" in plan.similar_note and "Reusing sets that value" in plan.similar_note
    assert second.similar_threshold == 0.7                       # reading the record changes nothing
    second.reuse(plan)
    assert second.similar_threshold == 0.85 and not similar_of(second)


def test_an_old_record_with_no_value_says_it_was_made_with_0_75(tmp_path):
    sources, _files = near_set(tmp_path)
    old = read_record(Run(sources, clock=TICK).record_text())
    del old["similar_threshold"]
    second = Run(sources, clock=TICK)
    plan = second.reuse_plan(old)
    assert plan.similar_threshold == 0.75
    assert "holds no value" in plan.similar_note and "0.75" in plan.similar_note
    second.reuse(plan)
    assert second.similar_threshold == 0.75 and not similar_of(second)


def test_a_record_holds_the_value_a_leave_it_was_taken_at_and_a_replay_sets_the_records_value(tmp_path):
    run, _files, _taken, left = left_alone(tmp_path)
    run.set_similar_threshold(0.75)
    record = read_record(run.record_text())
    assert [e.get("similar_from") for e in record["log"]] == [None, "0.70"]
    (tmp_path / "again").mkdir()
    sources, _f = near_set(tmp_path / "again", CLOSE)
    second = Run(sources, clock=TICK)
    second.reuse(second.reuse_plan(run.record_text()))
    assert second.similar_threshold == 0.75 and second.refusal() is None


# --- what the screen reads of the tables (TESTLAB-RUN-STATE-ACCESSOR) -----------------------------------------------------------------

def test_tables_now_gives_each_table_as_the_copies_would_hold_it_without_the_removed_rows(tmp_path):
    d, sources, originals = mixed_set(tmp_path)
    run = Run(sources, clock=TICK)
    tables = {table.label: table for table in run.tables_now()}
    meta, amr = tables["meta.tsv"], tables["amr.csv"]
    assert meta.headers == ("sample_id", "country") and meta.id_column == 0 and meta.is_metadata and not amr.is_metadata
    decide_mixed(run)
    written = run.write(tmp_path / "out")
    assert written
    now = {table.label: table for table in run.tables_now()}
    for label, copy_name in (("meta.tsv", "meta.tsv"), ("amr.csv", "amr.tsv")):
        headers, rows = copy_cells(tmp_path / "out" / copy_name)
        assert (now[label].headers, list(now[label].rows)) == (headers, rows), label


def test_tables_now_cannot_change_the_run(tmp_path):
    d, sources, originals = mixed_set(tmp_path)
    run = Run(sources, clock=TICK)
    table = run.tables_now()[0]
    assert isinstance(table.headers, tuple) and isinstance(table.rows, tuple) and all(isinstance(row, tuple) for row in table.rows)


def test_no_code_outside_the_library_reads_the_private_state_of_a_run():
    app = Path(__file__).resolve().parents[3] / "app"
    assert [p.relative_to(app).as_posix() for p in app.rglob("*.py") if "tests" not in p.parts and "._state().tabs" in p.read_text(encoding="utf-8")] == []


# --- item 473: pairs that differ only in their numbers --------------------------------------------------------------------------------

def numbered_set(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", tsv(["id"], ["VET-2023-001"], ["zz"]))
    data = put(d, "data.tsv", tsv(["id"], ["VET-2023-052"], ["zz"]))
    return [src(meta, id_column="id", is_metadata=True), src(data, id_column="id")]


def test_the_report_says_how_many_pairs_differ_only_in_their_numbers(tmp_path):
    run = Run(numbered_set(tmp_path), clock=TICK)
    assert similar_of(run) == [] and run.numbers_only() == 2
    run.write(tmp_path / "out")
    assert "2 ids without a match differ only in the numbers from other ids: no suggestion is made" in (tmp_path / "out" / "report.txt").read_text(encoding="utf-8")


def test_a_record_that_decided_a_pair_of_numbers_is_not_applied_and_says_why(tmp_path, monkeypatch):
    sources = numbered_set(tmp_path)
    with monkeypatch.context() as earlier:                              # a record made before the rule
        earlier.setattr(vv, "differ_only_in_numbers", lambda a, b: False)
        first = Run(sources, clock=TICK)
        (item,) = similar_of(first)
        first.decide(item.id, assistant.USE, value="VET-2023-001")
        first.write(tmp_path / "first")
    second = Run(sources, clock=TICK)
    (decision,) = second.reuse_plan(tmp_path / "first" / "decisions.yaml").decisions
    assert not decision.applies and "differ only in their numbers" in decision.reason


# --- items 515 and 517: a likely typing error in the numbers, and the check turned off ------------------------------------------------

def typo_set(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "metadata.tsv", tsv(["id"], ["zz"], ["S001"]))
    data = put(d, "amr.csv", "id\n" + "zz\n" * 10 + "S011\n")
    return [src(meta, id_column="id", is_metadata=True), src(data, id_column="id")]


def test_the_approved_example_text_9_is_what_the_real_function_finds(tmp_path):
    run = Run(typo_set(tmp_path), clock=TICK)
    ((item),) = similar_of(run)
    found = {m.value: m for m in (item.payload.first, item.payload.second)}
    where = {label: [line for _, line in places] for label, places in ((v, found[v].places) for v in ("S011", "S001"))}
    assert set(found) == {"S011", "S001"}
    assert where == {"S011": [12], "S001": [3]}
    spec = (Path(__file__).resolve().parents[3] / ".claude/design/spaces/TEST_LAB.md").read_text(encoding="utf-8")
    assert "`S011` (amr.csv, line 12, no match) and `S001` (metadata.tsv, line 3, no match)" in spec


def test_turning_the_check_off_leaves_the_pair_out_says_so_and_is_recorded_and_replayed(tmp_path):
    sources = typo_set(tmp_path)
    run = Run(sources, clock=TICK)
    assert run.numbers_check and len(similar_of(run)) == 1
    run.set_numbers_check(False)
    assert similar_of(run) == [] and run.numbers_only() == 2
    run.write(tmp_path / "out")
    assert "The check for a typing error in the numbers is off: 2 ids without a match differ only in the numbers from other ids, and no suggestion is made for that." in (tmp_path / "out" / "report.txt").read_text(encoding="utf-8")
    assert yaml.safe_load((tmp_path / "out" / "decisions.yaml").read_text(encoding="utf-8"))["numbers_check"] is False
    other = Run(sources, clock=TICK)
    plan = other.reuse_plan(tmp_path / "out" / "decisions.yaml")
    assert plan.numbers_check is False and "check for a typing error in the numbers off" in plan.similar_note
    other.reuse(plan)
    assert not other.numbers_check and similar_of(other) == []


def test_a_decision_taken_on_such_a_pair_stays_and_is_marked_when_the_check_is_turned_off(tmp_path):
    run = Run(typo_set(tmp_path), clock=TICK)
    (item,) = similar_of(run)
    run.decide(item.id, assistant.USE, value="S001")
    assert not run.not_suggested()
    run.set_numbers_check(False)
    assert [e.kind for e in run.log] == ["SimilarPair"] and len(run.not_suggested()) == 1
    assert ["S001" for _ in run.tables_now()[1].rows if _[0] == "S011"] == []          # the decision still applies: S011 stays replaced
    run.write(tmp_path / "out")
    report = (tmp_path / "out" / "report.txt").read_text(encoding="utf-8")
    assert "(not asked: the check for a typing error in the numbers is off; the decision stays)" in report and "not asked at the value" not in report
    assert run.not_suggested_by_check() == run.not_suggested()
    run.set_numbers_check(True)
    assert not run.not_suggested()


@pytest.mark.parametrize("check", [True, False])
def test_no_line_about_numbers_when_no_id_is_counted(tmp_path, check):
    run = Run(near_set(tmp_path)[0], clock=TICK)
    run.set_numbers_check(check)
    assert run.numbers_only() == 0
    (item,) = similar_of(run)
    run.decide(item.id, assistant.NOT_SAME)
    run.write(tmp_path / "out")
    report = (tmp_path / "out" / "report.txt").read_text(encoding="utf-8")
    assert "only in the numbers" not in report
    assert ("The check for a typing error in the numbers is off." in report.splitlines()) == (not check)      # the report always says it
    assert ("error in the numbers" in report) == (not check)


@pytest.mark.parametrize("threshold", [0.6, 1.0])
def test_short_ids_without_a_match_are_counted_whatever_the_value_with_the_check_off(tmp_path, threshold):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", tsv(["id"], ["S1"], ["zz"]))
    data = put(d, "data.tsv", tsv(["id"], ["S2"], ["zz"]))
    run = Run([src(meta, id_column="id", is_metadata=True), src(data, id_column="id")], clock=TICK)
    run.set_similar_threshold(threshold)
    run.set_numbers_check(False)
    assert similar_of(run) == [] and run.numbers_only() == 2


def test_a_replayed_decision_is_not_applied_when_one_of_the_ids_has_a_match_now(tmp_path):
    sources = typo_set(tmp_path)
    first = Run(sources, clock=TICK)
    (item,) = similar_of(first)
    first.decide(item.id, assistant.USE, value="S001")
    first.write(tmp_path / "out")
    (tmp_path / "in" / "amr.csv").write_text("id\nzz\nS001\nS011\n", encoding="utf-8")
    amr = tmp_path / "in" / "amr.csv"
    second = Run([sources[0], src(amr, id_column="id")], clock=TICK)
    (decision,) = second.reuse_plan(tmp_path / "out" / "decisions.yaml").decisions
    assert not decision.applies and "one of them has a match" in decision.reason


def test_a_decision_on_a_short_pair_below_the_value_is_not_marked_as_not_asked(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    meta = put(d, "meta.tsv", tsv(["id"], ["S1"], ["zz"]))
    data = put(d, "data.tsv", tsv(["id"], ["S2"], ["zz"]))
    run = Run([src(meta, id_column="id", is_metadata=True), src(data, id_column="id")], clock=TICK)
    (item,) = similar_of(run)
    run.decide(item.id, assistant.USE, value="S1")
    assert not run.not_suggested()
    run.set_similar_threshold(0.9)
    assert not run.not_suggested()
    run.set_numbers_check(False)
    assert len(run.not_suggested()) == 1


def test_copy_names_that_differ_only_by_capitals_are_refused(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    a = put(d, "A.csv", "id,v\nS1,x\n")
    b = put(d, "a.tsv", "id\tv\nS2\ty\n")
    run = Run([src(a, separator=",", id_column="id"), src(b, id_column="id")], clock=TICK)
    decide_all(run)
    with pytest.raises(WriteRefused, match="two names"):
        run.write(tmp_path / "out")
    assert not (tmp_path / "out").exists() or not list((tmp_path / "out").iterdir())
