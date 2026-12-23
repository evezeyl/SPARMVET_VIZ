"""Random sequences of every action of "Prepare and check files", Undo of any earlier decision included, checked after EACH action. No Shiny; every file is made up
in this test, with fixed seeds, so a failing seed gives the same run again.

After each action:
(a) no id place is silently left without its partner: a place (table, line) that had the same id in another file when the files were first checked, or was asked together
    with ids of another file (a look-alike or a similar spelling), and has no partner now, is in an open item that names what it was linked to, or the user herself said
    that it is another sample ("Keep separate", "Not the same", "Leave it as it is"); and nothing can be written while such an item is open.
(b) the state (cells, rows, open items) is the state of a fresh run that takes exactly the decisions in force, and the written copies are the same bytes.
(c) the sentence on the button that is pressed says the change that is made.
(d) no note on the screen, in the decision record or in report.txt is false for the present state, and report.txt numbers the decisions as the screen does.

The oracle of (a) is written here, from the cells and the items of the first check; it uses nothing of the library's own rule.

`SPARMVET_RANDOM_SEEDS` sets how many seeds are run (default 40); `SPARMVET_RANDOM_FIRST` the first one.

# @deps
# consumes: app/testlab/model.py, app/testlab/words.py, libs/test_lab/src/test_lab/assistant.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16.3)
# @end_deps
"""
import os
import random
import re

import pytest
from test_lab import affixes
from test_lab.assistant import Run
from test_lab.change_tables import tsv_bytes
from test_lab.cleaning import GroupItem, LostPartner, SimilarPair
from utils import value_variants as vv

from app.testlab import words
from app.testlab.model import FileRefused, NeedsConfirm, PrepareModel, StaleItem

CLOCK = lambda: "2026-01-01T00:00:00"
FIRST = int(os.environ.get("SPARMVET_RANDOM_FIRST", "0"))
SEEDS = int(os.environ.get("SPARMVET_RANDOM_SEEDS", "40"))
ACTIONS = 14

NBSP = chr(0xA0)
BASES = ("SAMPLE_008", "SAMPLE_003", "SAMPLE_011", "T 1")
TYPED = ("SAMPLE_008", "sample_008", "SAMPLE_003", "SAMPLE_900", "ZZZ", "T1", "SAMPLE_011")
FILES = ("meta.tsv", "data.tsv", "e.tsv")


def _spelling(rng: random.Random, base: str) -> str:
    return rng.choice((base, base, base, base.lower(), base.replace("_", "-").replace(" ", "-"), base.replace("_", "").replace(" ", ""),
                       base.replace("_", NBSP).replace(" ", NBSP), base + ".fa"))


def _file_set(seed: int) -> dict[str, bytes]:
    """Every eighth seed is the reviewer's own case (other actions each time); the others are made at random: three files, a few ids each, spelled in several ways."""
    if seed % 8 == 0:
        return {"meta.tsv": b"id\tv\nSAMPLE_008\t1\n", "data.tsv": b"id\tw\nsample_008\t2\n", "e.tsv": b"id\tx\nSAMPLE_003\t3\n"}
    rng = random.Random(seed)
    out = {}
    for name in FILES:
        rows = [f"{_spelling(rng, rng.choice(BASES))}\t{rng.choice(('a', 'b', 'a b', 'A', '1,5'))}" for _ in range(rng.randint(1, 4))]
        out[name] = ("id\tv\n" + "".join(r + "\n" for r in rows)).encode("utf-8")
    return out


def _model(tmp_path, files: dict, metadata: bool) -> PrepareModel:
    m = PrepareModel(tmp_path, clock=CLOCK)
    for name, data in files.items():
        m.add(name, data)
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    for name in files:
        m.set_id(name, "id")
    if metadata:
        m.set_metadata("meta.tsv")
    return m


# ---- the cells, read apart from what is under test ---------------------------------------------------------------------------------------
def _cells(run: Run) -> dict:
    """{table: (headers, rows; None for a removed row)} as the copies would hold them."""
    return {t.label: (list(t.headers), [list(r) if t.alive[n] else None for n, r in enumerate(t.rows)]) for t in run._state().tabs}


def _ids(run: Run) -> dict:
    """{(table, original line): id} of the rows that are in the copies, for the tables with an id column."""
    out = {}
    for t in run._state().tabs:
        if t.idcol < 0:
            continue
        for n, row in enumerate(t.rows):
            if t.alive[n] and t.idcol < len(row):
                out[(t.label, t.lines[n])] = row[t.idcol]
    return out


def _really_changed(before: dict, after: dict) -> dict:
    """{table: places changed (a header or a cell) and rows removed}."""
    out = {}
    for label, (heads, rows) in before.items():
        n = sum(1 for a, b in zip(heads, after[label][0]) if a != b)
        for a, b in zip(rows, after[label][1]):
            if a is None:
                continue
            n += 1 if b is None else sum(1 for x, y in zip(a, b) if x != y)
        if n:
            out[label] = n
    return out


# ---- (a) the oracle --------------------------------------------------------------------------------------------------------------------
def _first_links(first: Run) -> dict:
    """{place: set of places of another file it was linked to when the files were first checked}: the same id, or asked together."""
    ids = _ids(first)
    links: dict = {}

    def link(a, b):
        if a[0] != b[0] and a in ids and b in ids:
            links.setdefault(a, set()).add(b)
            links.setdefault(b, set()).add(a)

    by_id: dict = {}
    for place, value in ids.items():
        if value:
            by_id.setdefault(value, []).append(place)
    for places in by_id.values():
        for a in places:
            for b in places:
                link(a, b)
    for item in first.items:
        p = item.payload
        if isinstance(p, GroupItem) and p.scope == "ids":
            members = [m.places for m in p.group.members]
        elif isinstance(p, SimilarPair):
            members = [p.first.places, p.second.places]
        else:
            continue
        for n, one in enumerate(members):
            for other in members[n + 1:]:
                for a in one:
                    for b in other:
                        link(tuple(a), tuple(b))
    return links


def _said_apart(run: Run) -> set:
    """(place, the id it was written then, another place) for every "Keep separate" and "Not the same" in force: the user said that it is another sample."""
    out = set()
    for e in run.active_decisions():
        for _item, effect in e.effects:
            if effect.target != "ids" or effect.mapping or len(effect.names) < 2:
                continue
            places = {v: p for v, _s, p in e.names}
            for n, one in enumerate(effect.names):
                for m, other in enumerate(effect.names):
                    if n != m:
                        out |= {(tuple(a), one, tuple(b)) for a in places.get(one, ()) for b in places.get(other, ())}
    return out


def _check_partners(model: PrepareModel, links: dict, first_ids: dict, where: str) -> None:
    run = model.run
    ids = _ids(run)
    holders: dict = {}
    for place, value in ids.items():
        holders.setdefault(value, set()).add(place[0])
    apart = _said_apart(run)
    left = {(i.table, line) for i in run.items if isinstance(i.payload, LostPartner) and run.is_decided(i.id) for line in i.payload.lines}
    open_items = run.open_items()
    lost_lines = {(i.table, line): i for i in open_items if isinstance(i.payload, LostPartner) for line in i.payload.lines}
    for place, partners in links.items():
        value = ids.get(place)
        if not value or holders[value] - {place[0]} or place in left:
            continue
        unanswered = [q for q in partners if q in ids and (place, value, q) not in apart]
        if not unanswered:
            continue
        if place in lost_lines:
            text = model.item_view(lost_lines[place].id).lines[0]
            assert any(f"`{vv.spelled(first_ids[q])}`" in text and q[0] in text for q in partners), f"{where}: (a) the item of {place} {value!r} does not name what it was linked to: {text}"
            continue
        asked = []
        for item in open_items:
            p = item.payload
            if isinstance(p, GroupItem) and p.scope == "ids":
                asked.append({m.value for m in p.group.members})
            elif isinstance(p, SimilarPair):
                asked.append({p.first.value, p.second.value})
        silent = [q for q in unanswered if not any(value in values and ids[q] in values for values in asked)]
        assert not silent, (f"{where}: (a) {place} is now {value!r}, in no other file; it was linked to {[(q, first_ids[q], ids[q]) for q in silent]}; no open item says it. "
                            f"Open: {[type(i.payload).__name__ for i in open_items]}")
    for place, item in lost_lines.items():
        assert not holders[ids[place]] - {place[0]}, f"{where}: (a) {place} {ids[place]!r} is said to be in no other file, and it is"


# ---- (b) the replay --------------------------------------------------------------------------------------------------------------------
def _fixed(sources, run: Run) -> Run:
    """A fresh run of the same files with the same choices about the characters inside values, and no decision."""
    again = Run(sources, clock=CLOCK)
    states = run.kind_states()
    if any(v != "pending" for v in states.values()):
        again.accept_fixes({k for k, v in states.items() if v == "accepted"})
        for key, state in states.items():
            if state == "pending":
                again.undo_fix(key)
    return again


def _by_hand(sources, run: Run, upto: int | None = None) -> dict:
    """The cells of the files after the decisions in force (before decision `upto`), each decision done here by hand from what it says it does."""
    fresh = _fixed(sources, run)
    cells = _cells(fresh)
    idcol = {t.label: t.idcol for t in fresh._state().tabs}
    lines = {t.label: t.lines for t in fresh._state().tabs}
    for e in run.active_decisions():
        if upto is not None and e.number >= upto:
            break
        for _item, effect in e.effects:
            mapping = dict(effect.mapping)
            if effect.target in ("ids", "field"):
                for label, (_heads, rows) in cells.items():
                    if effect.table not in (None, label):
                        continue
                    c = idcol[label] if effect.target == "ids" else effect.column
                    for row in rows:
                        if row is not None and 0 <= c < len(row) and row[c] in mapping:
                            row[c] = mapping[row[c]]
            elif effect.target == "affix":
                for row in cells[effect.table][1]:
                    if row is not None and row[idcol[effect.table]] != affixes.strip(row[idcol[effect.table]], effect.after, effect.before):
                        row[idcol[effect.table]] = affixes.strip(row[idcol[effect.table]], effect.after, effect.before)
            elif effect.target == "row":
                rows = cells[effect.table][1]
                for n, row in enumerate(rows):
                    if row is not None and lines[effect.table][n] != effect.line and row[effect.column] == effect.before:
                        rows[n] = None
            elif effect.target == "header":
                cells[effect.table][0][effect.column] = effect.after
            elif effect.target == "cells":
                for line, c, _before, after in effect.cells:
                    cells[effect.table][1][lines[effect.table].index(line)][c] = after
    return cells


def _check_replay(model: PrepareModel, sources, tmp_path, where: str) -> None:
    run = model.run
    by_hand = _by_hand(sources, run)
    assert _cells(run) == by_hand, f"{where}: (b) the cells are not what the listed decisions make of the files"
    only = run.before(10 ** 9)                     # the same decisions, without what was undone on the way
    assert sorted(i.id for i in run.open_items()) == sorted(i.id for i in only.open_items()), f"{where}: (b) the open items depend on what was undone on the way"
    if model.refusal() is None:
        folder = tmp_path / f"w-{where.replace(' ', '')}"
        run.write(folder)
        for t in run._state().tabs:
            heads, rows = by_hand[t.label]
            assert (folder / (t.read.name + ".tsv")).read_bytes() == tsv_bytes(heads, [r for r in rows if r is not None]), f"{where}: (b) the written copy of {t.label} differs"


# ---- (d) the notes ---------------------------------------------------------------------------------------------------------------------
_EVERY = re.compile(r"`([^`]*)` is now in every file it was missing from")
_OTHER = re.compile(r"`([^`]*)` is written another way now")


def _check_claims(text: str, run: Run, where: str, source: str) -> None:
    ids = _ids(run)
    tables = {t.label for t in run._state().tabs if t.idcol >= 0}
    spelled: dict = {}
    for (table, _line), value in ids.items():
        spelled.setdefault(vv.spelled(value), set()).add(table)
    for value in _EVERY.findall(text):
        assert spelled.get(value, set()) == tables, f"{where}: (d) {source} says `{value}` is in every file; it is in {sorted(spelled.get(value, set()))}"
    for value in _OTHER.findall(text):
        assert value not in spelled, f"{where}: (d) {source} says `{value}` is written another way now; it is still in {sorted(spelled[value])}"


def _check_notes(model: PrepareModel, sources, tmp_path, where: str) -> None:
    run = model.run
    present = {model._label(run, i) for i in run.items}
    decisions = model.decisions()
    assert [d.ordinal for d in decisions] == list(range(1, len(decisions) + 1))
    for d in decisions:
        if not d.settled:
            continue
        for label, why in d.settled.gone:
            assert label not in present, f"{where}: (d) decision {d.ordinal} says it settled an item that is still there: {label}"
            _check_claims(why, run, where, f"the panel of decision {d.ordinal}")
        for label in d.settled.new:
            assert label in present, f"{where}: (d) decision {d.ordinal} says an item appeared that is not there: {label}"
    texts = [("the decision record", model.record_bytes().decode("utf-8"))]
    if model.refusal() is None:
        model.write()
        report = (model._written[1].folder / "report.txt").read_text(encoding="utf-8")
        texts.append(("report.txt", report))
        assert [int(n) for n in re.findall(r"^  Decision (\d+)", report, re.M)] == [d.ordinal for d in decisions], f"{where}: (d) report.txt numbers the decisions otherwise than the screen"
    for source, text in texts:
        notes = "\n".join(line for line in text.splitlines() if "decision" in line.lower())
        _check_claims(notes, run, where, source)
        for n, files, value in ((m.group(1), m.group(3), m.group(2)) for m in re.finditer(r"decision (\d+)[^\n:]*: the value `([^`]*)` was already an id in (.*?); the user confirmed", text)):
            number = decisions[int(n) - 1].number if int(n) <= len(decisions) else None
            assert number is not None, f"{where}: (d) {source} has a note of decision {n}, which is not one of the {len(decisions)} decisions"
            before = _by_hand(sources, run, upto=number)
            columns = {t.label: t.idcol for t in run._state().tabs}
            for table in files.split(", "):
                assert value in {vv.spelled(r[columns[table]]) for r in before[table][1] if r is not None}, f"{where}: (d) {source}: `{value}` was not an id in {table} before decision {n}"
        for n in re.findall(r"[Dd]ecision (\d+)", notes):
            assert int(n) <= len(decisions), f"{where}: (d) {source} names decision {n}; there are {len(decisions)}"


# ---- the actions -----------------------------------------------------------------------------------------------------------------------
def _act(model: PrepareModel, rng: random.Random, where: str) -> str:
    """One random press. (c) is checked here: the sentence of the button against the change made. Returns what was done, for the failure message."""
    run = model.run
    decisions = model.decisions()
    open_ids = [i.id for i in run.open_items()]
    states = run.kind_states()
    pending = [k for k, v in states.items() if v == "pending"]
    done = [k for k, v in states.items() if v != "pending"]
    moves = ["press"] * 6 if open_ids else []
    moves += ["undo"] * 3 if decisions else []
    moves += ["accept"] * 2 if pending else []
    moves += ["undo_fix"] if done else []
    if not moves:
        return "nothing"
    move = rng.choice(moves)
    before = _cells(run)
    try:
        if move == "undo":
            d = rng.choice(decisions)
            model.undo(d.number)
            return f"undo {d.ordinal} ({d.text})"
        if move == "accept":
            ticks = [k for k in pending if rng.random() < 0.7]
            try:
                model.accept_fixes(ticks)
            except NeedsConfirm:
                model.confirm_question() if rng.random() < 0.7 else model.cancel_question()
            return f"accept {ticks}"
        if move == "undo_fix":
            key = rng.choice(done)
            try:
                model.undo_fix(key)
            except NeedsConfirm:
                model.confirm_question() if rng.random() < 0.7 else model.cancel_question()
            return f"undo_fix {key}"
        item_id = rng.choice(open_ids)
        view = model.item_view(item_id)
        if view.bulk is not None and rng.random() < 0.3:
            use = rng.random() < 0.6
            said, label = (view.bulk.use_effect, words.BULK_USE) if use else (view.bulk.keep_effect, words.BULK_KEEP)
            try:
                model.press_bulk(view.bulk.kind, view.bulk.scope, use)
            except NeedsConfirm:
                if rng.random() < 0.2:
                    model.cancel_question()
                    return "bulk, go back"
                model.confirm_question()
            expected = words.change_line(label, _really_changed(before, _cells(run)))
            assert said == expected, f"{where}: (c) the button for all said {said!r}; it did {expected!r}"
            return f"bulk {view.bulk.kind} use={use}"
        at = rng.randrange(len(view.buttons))
        button, said = view.buttons[at], view.effects[at]
        typed = rng.choice(TYPED) if button.kind == "typed" else ""
        try:
            model.press(item_id, button.key, typed)
        except NeedsConfirm:
            if rng.random() < 0.2:
                model.cancel_question()
                return f"{button.label}, go back"
            model.confirm_question()
        made = _really_changed(before, _cells(run))
        if button.kind == "typed":
            most = re.search(r": changes up to (\d+) place", said)
            assert sum(made.values()) <= (int(most.group(1)) if most else 0), f"{where}: (c) {said!r}; it changed {made}"
        else:
            expected = words.change_line(button.label, made, removes=button.kind == "line")
            assert said == expected, f"{where}: (c) the button said {said!r}; it did {expected!r}"
        return f"press {view.title!r}: {button.label} {typed}".rstrip()
    except (FileRefused, StaleItem) as error:
        return f"refused: {error}"


@pytest.mark.parametrize("seed", range(FIRST, FIRST + SEEDS))
def test_no_sequence_of_actions_leaves_an_id_alone_silently_or_says_what_is_false(tmp_path, seed):
    rng = random.Random(f"actions-{seed}")
    files = _file_set(seed)
    model = _model(tmp_path / "scratch", files, metadata=seed % 2 == 1)
    proposals = [v for v in model.affix_proposals() if not v.proposal.blocked] if rng.random() < 0.7 else []
    if proposals:
        pick = rng.choice(proposals)
        model.take_affix(pick.proposal.table, pick.proposal.side, pick.proposal.text)
    try:
        model.check()
    except FileRefused:
        pytest.skip("the files cannot be checked")
    sources = model.run.sources
    first = Run(sources, clock=CLOCK)
    links, first_ids = _first_links(first), _ids(first)
    trail = [f"seed {seed}", f"affix {pick.proposal.table} {pick.proposal.text}" if proposals else "no affix"]
    for step in range(ACTIONS):
        where = f"seed {seed} step {step}"
        try:
            trail.append(_act(model, rng, where))
            _check_partners(model, links, first_ids, where)
            _check_replay(model, sources, tmp_path, where)
            _check_notes(model, sources, tmp_path, where)
        except AssertionError:
            print("\n".join(trail))
            raise
