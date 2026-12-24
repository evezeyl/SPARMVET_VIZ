"""Random sequences of every action of "Prepare and check files", Undo of any earlier decision included, checked after EACH action. No Shiny; every file is made up
in this test, with fixed seeds, so a failing seed gives the same run again.

After each action:
(a) no id place is silently left without its partner: a place (table, line) that had the same id in another file, or was asked together with ids of another file (a
    look-alike or a similar spelling), before any decision on an item, and has no partner now, is in an open item that names what it was linked to, or the user herself
    said that it is another sample ("Keep separate", "Not the same", "Leave it as it is"); and nothing can be written while such an item is open. And nothing is said
    that is not so: a place in such an item had a partner and is in no other file now.
(b) the cells are what the decisions in force make of the files, the written copies are the same bytes, and the open items are those of a new run that takes only the
    shared endings and beginnings, the choices about characters and the decisions that are left.
(c) the sentence on the button that is pressed says the change that is made.
(d) no note on the screen, in the decision record or in report.txt is false for the present state, and report.txt numbers the decisions as the screen does.

The oracle of (a) is written here, from runs that take no decision on an item; it uses nothing of the library's own code of the rule.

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
from test_lab.assistant import AssistantError, Run, _signature
from test_lab.change_tables import tsv_bytes
from test_lab.cleaning import GroupItem, LostPartner, SimilarPair
from utils import value_variants as vv

from app.testlab import words
from app.testlab.model import FileRefused, NeedsConfirm, PrepareModel, StaleItem

CLOCK = lambda: "2026-01-01T00:00:00"
FIRST = int(os.environ.get("SPARMVET_RANDOM_FIRST", "0"))
SEEDS = int(os.environ.get("SPARMVET_RANDOM_SEEDS", "40"))
ACTIONS = 14
FOUND = (296, 560)        # seeds that found a fault once, run with every set of seeds: a partner known only after a shared ending was taken out

NBSP = chr(0xA0)
BASES = ("SAMPLE_008", "SAMPLE_003", "SAMPLE_011", "T 1")
NUMBERED = ("SAMPLE_001", "SAMPLE_002", "SAMPLE_003", "SAMPLE_010", "SAMPLE_011", "SAMPLE_101")   # ids that look alike
ENDINGS = ("_assembly_contigs_final", ".fasta", "_R1_trimmed")
BEGINNINGS = ("batch2024run_", "lab7_")
TYPED = ("SAMPLE_008", "sample_008", "SAMPLE_003", "SAMPLE_900", "ZZZ", "T1", "SAMPLE_011")
FILES = ("meta.tsv", "data.tsv", "e.tsv")


CASES = (                                              # (meta, data, e): the ids of the cases a review found
    (("SAMPLE_008",), ("sample_008",), ("SAMPLE_003",)),
    (("SAMPLE_008",), ("SAMPLE_003_assembly_contigs_final", "SAMPLE_008_assembly_contigs_final"), ("SAMPLE_003_R1_trimmed",)),
    (("SAMPLE_008", "SAMPLE_011"), ("batch2024run_sample_008", "batch2024run_SAMPLE_011"), ("SAMPLE_003", "SAMPLE_011")),
)


def _spelling(rng: random.Random, base: str) -> str:
    return rng.choice((base, base, base, base.lower(), base.replace("_", "-").replace(" ", "-"), base.replace("_", "").replace(" ", ""),
                       base.replace("_", NBSP).replace(" ", NBSP), base + ".fa"))


def _file_set(seed: int) -> dict[str, bytes]:
    """By the seed: one of the reviewers' own cases (seed % 8 == 0; other actions each time), three files of a few ids spelled in several ways, numbered ids that look alike, or ids of which one file
    or two carry a shared ending or beginning."""
    if seed % 8 == 0:
        meta, data, other = CASES[seed // 8 % len(CASES)]
        return {name: ("id\tv\n" + "".join(f"{i}\t1\n" for i in ids)).encode("utf-8") for name, ids in zip(FILES, (meta, data, other))}
    rng = random.Random(seed)
    bases = NUMBERED if seed % 4 == 1 else BASES
    carried: dict = {}                                  # file -> (what goes before, what goes after) every id of it
    if seed % 4 >= 2:
        bases = NUMBERED if seed % 8 in (3, 6) else BASES
        for name in rng.sample(FILES, rng.choice((1, 1, 2))):
            carried[name] = ("", rng.choice(ENDINGS)) if rng.random() < 0.6 else (rng.choice(BEGINNINGS), "")
    out = {}
    for name in FILES:
        before, after = carried.get(name, ("", ""))
        count = rng.randint(2 if name in carried else 1, 4) if not carried else rng.randint(2, 4)
        ids = [b if carried and rng.random() < 0.7 else _spelling(rng, b) for b in rng.sample(bases, count)]     # enough ids match for a removal to be proposed
        if name not in carried and rng.random() < 0.3:
            ids.append(rng.choice(bases) + rng.choice(ENDINGS))           # one id that keeps what another file's removal takes off
        rows = [f"{before}{i}{after}\t{rng.choice(('a', 'b', 'a b', 'A', '1,5'))}" for i in ids]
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
def _clean_run(sources, run: Run, affix: bool, chosen: bool) -> Run:
    """A new run with no decision on an item: with the endings and beginnings in force taken out (`affix`), and the choices about characters in force (`chosen`)."""
    new = _fixed(sources, run) if chosen else Run(sources, clock=CLOCK)
    for e in run.active_decisions() if affix else ():
        if e.action == "affix":
            try:
                new.remove_affix(e.item, e.scope, e.value)
            except AssistantError:                      # with these characters no id has it
                pass
    return new


def _partners(sources, run: Run) -> dict:
    """{place: {place of another file: the ids that one had then}}: they held the same id, or one item asked about them, before any decision on an item."""
    links: dict = {}
    for new, asked in ((_clean_run(sources, run, True, True), True), (_clean_run(sources, run, True, False), True), (_clean_run(sources, run, False, False), False)):
        ids = _ids(new)

        def link(a, b, ids=ids):
            if a[0] != b[0] and a in ids and b in ids:
                links.setdefault(a, {}).setdefault(b, set()).add(ids[b])
                links.setdefault(b, {}).setdefault(a, set()).add(ids[a])

        by_id: dict = {}
        for place, value in ids.items():
            if value:
                by_id.setdefault(value, []).append(place)
        for places in by_id.values():
            for a in places:
                for b in places:
                    link(a, b)
        for item in new.items if asked else ():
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
    """The pairs of ids that "Keep separate" and "Not the same" in force named: the user said that the two are not one sample."""
    return {frozenset((one, other)) for e in run.active_decisions() for _item, effect in e.effects if effect.target == "ids" and not effect.mapping
            for n, one in enumerate(effect.names) for other in effect.names[n + 1:]}


def _check_partners(model: PrepareModel, sources, where: str) -> None:
    run = model.run
    links = _partners(sources, run)
    ids = _ids(run)
    holders: dict = {}
    for place, value in ids.items():
        holders.setdefault(value, set()).add(place[0])
    apart = _said_apart(run)

    def said(value, q, partners):
        return bool(apart & {frozenset((value, ids.get(q))), *(frozenset((value, then)) for then in partners[q])})

    left = {(i.table, line) for i in run.items if isinstance(i.payload, LostPartner) and run.is_decided(i.id) for line in i.payload.lines}
    open_items = run.open_items()
    lost_lines = {(i.table, line): i for i in open_items if isinstance(i.payload, LostPartner) for line in i.payload.lines}
    for place, partners in links.items():
        value = ids.get(place)
        if not value or holders[value] - {place[0]} or place in left:
            continue
        unanswered = [q for q in partners if q in ids and not said(value, q, partners)]
        if not unanswered:
            continue
        if place in lost_lines:
            text = model.item_view(lost_lines[place].id).lines[0]
            assert any(f"`{vv.spelled(then)}`" in text and q[0] in text for q in partners for then in partners[q]), \
                f"{where}: (a) the item of {place} {value!r} does not name what it was linked to: {text}"
            continue
        asked = []
        for item in open_items:
            p = item.payload
            if isinstance(p, GroupItem) and p.scope == "ids":
                asked.append({m.value for m in p.group.members})
            elif isinstance(p, SimilarPair):
                asked.append({p.first.value, p.second.value})
        silent = [q for q in unanswered if not any(value in values and ids[q] in values for values in asked)]
        assert not silent, (f"{where}: (a) {place} is now {value!r}, in no other file; it was linked to {[(q, partners[q], ids[q]) for q in silent]}; no open item says "
                            f"it. Open: {[type(i.payload).__name__ for i in open_items]}")
    for place, item in lost_lines.items():
        assert not holders[ids[place]] - {place[0]}, f"{where}: (a) {place} {ids[place]!r} is said to be in no other file, and it is"
        assert links.get(place), f"{where}: (a) {place} {ids[place]!r} is said to be alone now, and it never had a partner"
        assert any(not said(ids[place], q, links[place]) for q in links[place]), f"{where}: (a) {place} {ids[place]!r}: the user answered every partner it had"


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
    only = _taken_again(sources, run)
    if only is not None:                           # None: a decision left can no longer be taken on its own (its question came from one that was undone)
        # A decision answers an item only while the item asks what it asked when decided. The history and the new run take the decisions at different moments, so an
        # item whose question moved under a decision in one of the two is left out of both.
        again = _asked_again(run) | _asked_again(only)
        said = sorted((i.id, i.category) for i in run.open_items() if i.id not in again)
        assert said == sorted((i.id, i.category) for i in only.open_items() if i.id not in again), \
            f"{where}: (b) the open items are not those of a new run with the decisions that are left"
    if model.refusal() is None:
        folder = tmp_path / f"w-{where.replace(' ', '')}"
        run.write(folder)
        for t in run._state().tabs:
            heads, rows = by_hand[t.label]
            assert (folder / (t.read.name + ".tsv")).read_bytes() == tsv_bytes(heads, [r for r in rows if r is not None]), f"{where}: (b) the written copy of {t.label} differs"


def _taken_again(sources, run: Run):
    """A new run of the same files that takes only what is in force, in its order; None when a decision cannot be taken again as it was."""
    new = _fixed(sources, run)
    try:
        for e in run.active_decisions():
            if e.action == "affix":
                new.remove_affix(e.item, e.scope, e.value)
                continue
            parts = [(e.item, e.value)] if e.action == "decide" else [(item_id, value) for item_id, _signature, value in e.bulk]
            for item_id, value in parts:
                new.decide(item_id, e.choice, value=value, values=dict(e.typed) if e.typed else None, line=e.line)
    except (AssistantError, KeyError, StopIteration):
        return None
    return new


def _asked_again(run: Run) -> set:
    """The ids of the items whose decision no longer fits what they ask now."""
    asked = {i.id: _signature(i.payload) for i in run.items}
    return {item_id for e in run.active_decisions() if e.action in ("decide", "bulk")
            for item_id, sig in ([(e.item, e.signature)] if e.action == "decide" else [(i, s) for i, s, _v in e.bulk]) if asked.get(item_id, sig) != sig}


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


@pytest.mark.parametrize("seed", sorted({*range(FIRST, FIRST + SEEDS), *FOUND}))
def test_no_sequence_of_actions_leaves_an_id_alone_silently_or_says_what_is_false(tmp_path, seed):
    rng = random.Random(f"actions-{seed}")
    files = _file_set(seed)
    model = _model(tmp_path / "scratch", files, metadata=seed % 2 == 1)
    taken: dict = {}                                    # (file, side) -> the proposal taken
    for view in model.affix_proposals():
        p = view.proposal
        if not p.blocked and (p.table, p.side) not in taken and rng.random() < 0.85:
            taken[(p.table, p.side)] = p
    for p in taken.values():
        model.take_affix(p.table, p.side, p.text)
    try:
        model.check()
    except (FileRefused, AssistantError):
        pytest.skip("the files cannot be checked")
    sources = model.run.sources
    trail = [f"seed {seed}", f"affix {[(p.table, p.side, p.text) for p in taken.values()]}"]
    for step in range(ACTIONS):
        where = f"seed {seed} step {step}"
        try:
            trail.append(_act(model, rng, where))
            _check_partners(model, sources, where)
            _check_replay(model, sources, tmp_path, where)
            _check_notes(model, sources, tmp_path, where)
        except AssertionError:
            print("\n".join(trail))
            raise
