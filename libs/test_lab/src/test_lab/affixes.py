"""A shared ending or beginning of the ids of one table that the other tables do not have (for example `S1.fasta` in a table of files, `S1` everywhere else).

Detection only (item 340): `find` looks at the ids and says what it would remove, with a count and examples; it changes nothing and is never applied by itself.
The user clicks, and `Run.remove_affix` (assistant.py) records ONE decision that holds the text removed.

The rule is deliberately narrow, so that a proposal is almost always right and a wrong guess is rare:
- the text starts (suffix) or ends (prefix) at a character that is not a letter or a digit (a dot, an underscore, a hyphen), and at least half of the ids of the table
  have it, and at least two;
- the other tables do not have it: at most one tenth of the ids of any other table have it;
- removing it leaves every id non-empty and no two ids equal, and makes MORE ids of the table appear in the other tables than before.
With one table only, nothing is proposed (there is nothing to compare with).
An ending or beginning that meets the other rules but would leave an id empty or make two ids equal is not proposed; it is returned as BLOCKED, with the ids, when it would
make more ids meet than the one proposed (or when none is proposed), so that the user is told and nothing is skipped in silence.

PROVISIONAL (an agent's choices, listed in the report): the three limits above (half, one tenth, at least two).

Consumed by: `assistant.Run.remove_affix` and `app/testlab/model.py`. If deleted: no proposal is made; the similar-spellings check still runs on the ids as they are.
"""
# @deps
# provides: class:AffixProposal, function:find, function:strip
# consumes: -
# consumed_by: libs/test_lab/src/test_lab/assistant.py, app/testlab/model.py, libs/test_lab/tests/test_affixes.py, libs/test_lab/tests/test_undo_reuse.py
# doc: .claude/design/spaces/TEST_LAB.md#165
# @end_deps
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import ceil
from typing import Mapping, Optional, Sequence

SUFFIX, PREFIX = "suffix", "prefix"
HALF = 0.5                      # PROVISIONAL: the share of the table's ids that must have the text
OTHER_TABLES_AT_MOST = 0.1      # PROVISIONAL: the share of any other table's ids that may have it
MIN_IDS = 2                     # PROVISIONAL
EXAMPLES = 3


@dataclass(frozen=True)
class AffixProposal:
    """`table`: the label of the table; `side`: "suffix" or "prefix"; `text`: what is removed; `count`: ids that change; `total`: ids of the table; `examples`: up to three
    (before, after); `gain`: ids of the table found in the other tables after the change minus before. `clashes`: groups of ids that would all become the same id;
    `empty`: ids that would be left empty. With either, the proposal is BLOCKED: it is told to the user and cannot be taken."""
    table: str
    side: str
    text: str
    count: int
    total: int
    examples: tuple[tuple[str, str], ...]
    gain: int
    clashes: tuple[tuple[str, ...], ...] = ()
    empty: tuple[str, ...] = ()

    @property
    def blocked(self) -> bool:
        return bool(self.clashes or self.empty)


def _clashes(ids: Sequence[str], after: Sequence[str]) -> tuple[tuple[str, ...], ...]:
    """The groups of ids that are different now and would be one id (`after`, in the order of `ids`)."""
    held: dict[str, list[str]] = {}
    for before, new in zip(ids, after):
        if new:
            held.setdefault(new, []).append(before)
    return tuple(tuple(group) for group in held.values() if len(group) > 1)


def strip(value: str, side: str, text: str) -> str:
    if side == SUFFIX and value.endswith(text):
        return value[: len(value) - len(text)]
    if side == PREFIX and value.startswith(text):
        return value[len(text):]
    return value


def _candidates(ids: Sequence[str], side: str) -> set[str]:
    out: set[str] = set()
    for v in ids:
        if side == SUFFIX:
            for i, ch in enumerate(v):
                if i > 0 and not ch.isalnum():
                    out.add(v[i:])
        else:
            for i, ch in enumerate(v):
                if i < len(v) - 1 and not ch.isalnum():
                    out.add(v[: i + 1])
    return out


def _holders(ids: Sequence[str], side: str) -> Counter:
    """How many of the (distinct) ids end (suffix) or start (prefix) with each text that ends or starts at a character that is not a letter or a digit: one pass over the ids,
    instead of one look at every id for every text."""
    out: Counter = Counter()
    for v in ids:
        for i, ch in enumerate(v):
            if not ch.isalnum():
                out[v[i:] if side == SUFFIX else v[: i + 1]] += 1
    return out


def _has(v: str, side: str, text: str) -> bool:
    return v.endswith(text) if side == SUFFIX else v.startswith(text)


def find(ids_by_table: Mapping[str, Sequence[str]]) -> tuple[AffixProposal, ...]:
    """The proposals for the tables given (label -> its ids, in the file's order). Per table and side at most one that can be taken and one that is blocked; ordered by table,
    suffix first."""
    tables = {k: list(dict.fromkeys(v)) for k, v in ids_by_table.items()}      # distinct ids, in order
    out: list[AffixProposal] = []
    for label in sorted(tables):
        ids = tables[label]
        others = [set(v) for k, v in tables.items() if k != label]
        universe = set().union(*others) if others else set()
        if not universe or len(ids) < MIN_IDS:
            continue
        before_found = sum(1 for v in ids if v in universe)
        for side in (SUFFIX, PREFIX):
            best: Optional[AffixProposal] = None
            refused: Optional[AffixProposal] = None
            held_by = _holders(ids, side)
            for text in sorted(_candidates(ids, side)):
                if held_by[text] < max(MIN_IDS, ceil(HALF * len(ids))):
                    continue
                having = [v for v in ids if _has(v, side, text)]
                if any(sum(1 for v in o if _has(v, side, text)) > OTHER_TABLES_AT_MOST * len(o) for o in others if o):
                    continue
                after = [strip(v, side, text) for v in ids]
                clashes = _clashes(ids, after)
                empty = tuple(v for v, a in zip(ids, after) if a == "")
                gain = sum(1 for a in after if a in universe) - before_found
                if gain <= 0:
                    continue
                examples = tuple((v, strip(v, side, text)) for v in having[:EXAMPLES])
                cand = AffixProposal(label, side, text, len(having), len(ids), examples, gain, clashes, empty)
                held = refused if cand.blocked else best
                if held is None or (cand.gain, len(cand.text)) > (held.gain, len(held.text)):
                    best, refused = (best, cand) if cand.blocked else (cand, refused)
            if best is not None:
                out.append(best)
            if refused is not None and (best is None or refused.gain > best.gain):
                out.append(refused)
    return tuple(out)
