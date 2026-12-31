"""An Undo of an early decision checks the later decisions again (`Run.steps`): every state is checked, and what depends only on a pair of written ids is measured once for
the run, not once for every state (TL-UNDO-EARLY-SPEED). Two things are asked: nothing said or written is changed by it, and the amount of work (counted, not timed).
Every id is made up, with fixed seeds.

# @deps
# consumes: libs/test_lab/src/test_lab/assistant.py, libs/test_lab/src/test_lab/cleaning.py, libs/test_lab/src/test_lab/affixes.py, libs/utils/src/utils/value_variants.py
# doc: .claude/design/spaces/TEST_LAB.md (16.3)
# @end_deps
"""
import difflib
import random

import pytest
from test_lab import affixes, assistant, cleaning
from test_lab.assistant import AssistantError, Run, Source
from test_lab.cleaning import Table
from test_lab.reading import automatic, read_text
from utils import value_variants as vv

CLOCK = lambda: "2026-01-01T00:00:00"   # noqa: E731
ZW = chr(0x200B)


def _sources(folder, files: dict) -> list:
    out = []
    for name, ids in files.items():
        path = folder / f"{name}.tsv"
        path.write_text("sample_id\tv\n" + "".join(f"{i}\t{n}\n" for n, i in enumerate(ids)), encoding="utf-8")
        out.append(Source(path, Table(automatic(read_text(path, "utf-8", "\t")), id_column="sample_id", is_metadata=name == "meta")))
    return out


def _files(seed: int) -> dict:
    """Three tables of numbered ids with typing errors, swapped digits, capitals, other separators, empty and repeated values, and (one table, one seed in three) a shared
    ending."""
    rng = random.Random(seed)
    base = [f"SAMPLE_{n:03d}" for n in (1, 2, 3, 10, 11, 12, 21, 101, 110, 120)] + ["lab A7", "VET101"]

    def spell(v):
        return rng.choice((v, v, v, v, v.lower(), v.replace("_", "-"), v + "x", v[:-2] + v[-1] + v[-2], v.replace("_", " "), "LAB_" + v, v + ZW, ""))

    files = {name: [spell(v) for v in rng.sample(base, rng.randint(6, len(base)))] for name in ("meta", "data", "typing")}
    files["data"] += files["data"][:2]
    if seed % 3 == 0:
        files["typing"] = [v + ".fasta" if v else v for v in files["typing"]]
    return files


def _said(run: Run) -> list:
    """Everything the run says and writes down."""
    steps = [(n, before.items, sorted(before.open), after.items, sorted(after.open)) for n, before, after in run.steps()]
    return [run.items, tuple(i.id for i in run.open_items()), steps, sorted(run.not_suggested()), run.set_check(), run.record_text(), run.log]


def _walk(folder, seed: int) -> list:
    """A run through decisions, Undos of earlier ones, and changes of what is suggested; what it says after each."""
    rng = random.Random(seed + 500)
    run = Run(_sources(folder, _files(seed)), clock=CLOCK)
    run.accept_fixes() if run.panel else None
    said = []
    for _ in range(14):
        act = rng.choice(["decide"] * 6 + ["undo"] * 3 + ["threshold", "numbers", "affix"])
        try:
            if act == "undo" and run.active_decisions():
                run.undo(rng.choice(run.active_decisions()[:2]).number)
            elif act == "threshold":
                run.set_similar_threshold(rng.choice((0.6, 0.7, 0.9)))
            elif act == "numbers":
                run.set_numbers_check(not run.numbers_check)
            elif act == "affix":
                run.remove_affix("typing", "suffix", ".fasta")
            elif run.open_items():
                item = rng.choice(run.open_items())
                choice = rng.choice([c for c in run.choices(item.id) if c not in (assistant.TYPE, assistant.RENAME)])
                payload = item.payload
                value = None
                if choice == assistant.USE:
                    value = payload.suggestions[0].value if hasattr(payload, "suggestions") else getattr(payload, "first", None) and payload.first.value
                run.decide(item.id, choice, value=value, line=payload.lines[0] if choice == assistant.KEEP_LINE else None)
        except AssistantError as refused:
            said.append(str(refused))
        said.append(_said(run))
    return said


@pytest.mark.parametrize("seed", range(8))
def test_keeping_what_was_measured_changes_nothing_that_is_said_or_written(tmp_path, monkeypatch, seed):
    kept = _walk(tmp_path, seed)
    findings, pair_ratio = cleaning.findings, cleaning.pair_ratio
    monkeypatch.setattr(cleaning, "findings", lambda *a, memo=None, **k: findings(*a, **k))           # every check measures every pair again
    monkeypatch.setattr(cleaning, "pair_ratio", lambda first, second, memo=None: pair_ratio(first, second))
    assert _walk(tmp_path, seed) == kept


def _decided(tmp_path, decisions: int) -> Run:
    ids = [f"SAMPLE_{n:03d}" for n in range(1, 61)]
    other = list(ids)
    for n in range(0, 48, 4):
        other[n], other[n + 1], other[n + 2], other[n + 3] = ids[n].lower(), ids[n + 1] + "x", ids[n + 2].replace("_", "-"), ids[n + 3].replace("_", " ")
    run = Run(_sources(tmp_path, {"meta": ids, "data": other}), clock=CLOCK)
    for _ in range(decisions):
        item = next(i for i in run.open_items() if isinstance(i.payload, cleaning.GroupItem))
        run.decide(item.id, assistant.USE, value=item.payload.suggestions[0].value)
        run.steps()
    return run


def test_an_undo_of_the_first_decision_does_not_measure_the_same_pairs_again_for_every_later_one(tmp_path, monkeypatch):
    """The later decisions are all checked again (10 states here), almost all of whose pairs were measured before. The count of difflib ratios and of number checks over
    the whole Undo must stay below what ONE check of the files takes; measuring again for every state takes about ten times that."""
    calls = {"ratio": 0, "numbers": 0}
    ratio, numbers = difflib.SequenceMatcher.ratio, vv.differ_only_in_numbers

    def counted(key, real):
        def call(*args):
            calls[key] += 1
            return real(*args)
        return call

    monkeypatch.setattr(difflib.SequenceMatcher, "ratio", counted("ratio", ratio))
    monkeypatch.setattr(vv, "differ_only_in_numbers", counted("numbers", numbers))
    Run(_sources(tmp_path, {"meta": [f"SAMPLE_{n:03d}" for n in range(1, 61)], "data": ["SAMPLE_001x"]}), clock=CLOCK).items
    assert calls["ratio"] and calls["numbers"]                                        # the counters do see the check
    run = _decided(tmp_path, 10)
    calls.update(ratio=0, numbers=0)
    Run(run.sources, clock=CLOCK).items                                                # one check of the files, from nothing
    once = dict(calls)
    calls.update(ratio=0, numbers=0)
    run.undo(run.active_decisions()[0].number)
    assert len(run.steps()) == 9
    assert calls["ratio"] < once["ratio"] and calls["numbers"] < once["numbers"], (calls, once)


def test_what_was_measured_stays_with_the_run(tmp_path):
    """The tools are stateless between runs: a new run of the same files starts with nothing."""
    sources = _sources(tmp_path, {"meta": ["SAMPLE_001"], "data": ["SAMPLE_001x"]})
    first = Run(sources, clock=CLOCK)
    first.items
    assert first._memo == {}                                            # the first check keeps nothing
    first.decide(first.open_items()[0].id, assistant.NOT_SAME)
    first.items
    assert first._memo["ratios"] and first._fork()._memo is first._memo
    assert Run(sources, clock=CLOCK)._memo == {}


def test_a_full_memo_keeps_no_more_and_changes_nothing(tmp_path, monkeypatch):
    kept = _walk(tmp_path, 1)
    monkeypatch.setattr(vv, "MEMO_LIMIT", 5)
    sizes = []
    findings = cleaning.findings

    def watched(*args, memo=None, **named):
        out = findings(*args, memo=memo, **named)
        sizes.extend(len(held) for held in (memo or {}).values())
        return out

    monkeypatch.setattr(cleaning, "findings", watched)
    assert _walk(tmp_path, 1) == kept
    assert max(sizes) == 5


def test_the_count_of_ids_with_a_shared_text_is_the_count_of_looking_at_every_id():
    rng = random.Random(3)
    for _ in range(200):
        ids = list(dict.fromkeys("".join(rng.choice("aa1_._-") for _ in range(rng.randint(1, 8))) for _ in range(rng.randint(1, 12))))
        for side in (affixes.SUFFIX, affixes.PREFIX):
            held = affixes._holders(ids, side)
            for text in affixes._candidates(ids, side):
                assert held[text] == sum(1 for v in ids if affixes._has(v, side, text)), (ids, side, text)
