"""Ids that may be one sample although no rule of the look-alikes joins them and their spellings may be far apart: the same parts in another order (`ABCD_001`,
`001_ABCD`), a beginning or an ending with no separator (`VET101`, `101`), and a beginning or an ending with a separator that only few ids have (`LAB_101`, `101`).

A GUESS, shown with the similar spellings and answered one pair at a time; nothing is chosen or changed here, and the value the user sets for how alike two spellings
must be does not change these pairs. The narrow conditions, so that a wrong guess is rare (PROVISIONAL, an agent's choices):
- the two ids are of two different files, and each is missing from a file the other is in;
- they are not already offered together as a group of look-alikes;
- parts: split at `_ - . /` and spaces, at least two parts, the same parts, in another order; capitals are not told apart;
- no separator: the extra text and the id meet at a letter beside a digit (`VET|101`), never a digit beside a digit (`A1|101`) or a letter beside a letter (`test|ola`);
- a separator: the extra text ends (or begins) with a character that is not a letter or a digit. A pair that `test_lab.affixes` offers to remove for the whole file is
  left to that offer.
An id that fits two or more ids is said so (`several`); the tool never chooses among them.

Lab only: HOME's id warning (`utils.value_variants`) does not look for these.
"""
# @deps
# provides: class:Mismatch, function:find
# consumes: -
# consumed_by: libs/test_lab/src/test_lab/cleaning.py, libs/test_lab/tests/test_mismatches.py
# doc: .claude/design/spaces/TEST_LAB.md
# @end_deps
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Collection, Mapping, Optional

from utils import value_variants as vv

_SEPARATORS = re.compile(r"[_\-./ ]+")


@dataclass(frozen=True)
class Mismatch:
    """`first` < `second`, the two ids; `why`: why they are suggested; `several`: (id, the ids it fits) for each of the two that fits more than one."""
    first: str
    second: str
    why: str
    several: tuple[tuple[str, tuple[str, ...]], ...] = ()


def _parts(value: str) -> list[str]:
    return [p for p in _SEPARATORS.split(value.casefold()) if p]


def _other_order(values: Collection[str]):
    """(a, b, why) for the ids made of the same parts in another order."""
    by_parts: dict[tuple[str, ...], list[tuple[str, list[str]]]] = {}
    for value in values:
        parts = _parts(value)
        if len(parts) > 1:
            by_parts.setdefault(tuple(sorted(parts)), []).append((value, parts))
    for held in by_parts.values():
        for n, (first, parts) in enumerate(held):
            for second, others in held[n + 1:]:
                if parts != others:
                    yield first, second, "Same parts in another order"


def _meet(left: str, right: str) -> str:
    """How two characters that stand beside each other part a text: "separator" (one is not a letter or a digit), "change" (a letter beside a digit) or "" (neither)."""
    if not left.isalnum() or not right.isalnum():
        return "separator"
    return "change" if left.isdigit() != right.isdigit() else ""


def _longer(values: Collection[str]):
    """(long, short, side, extra) for each id that is another id with a text in front or behind, parted by a separator or by a letter beside a digit."""
    held: dict[str, list[str]] = {}
    for value in values:
        held.setdefault(value.casefold(), []).append(value)
    for long in values:
        for cut in range(1, len(long)):
            front, back = long[:cut], long[cut:]
            if not _meet(front[-1], back[0]):
                continue
            for short, side, extra in ((back, "prefix", front), (front, "suffix", back)):
                if short[0 if side == "prefix" else -1].isalnum():                  # an id does not end in the separator that parts it
                    for found in held.get(short.casefold(), ()):
                        yield long, found, side, extra


def find(found_in: Mapping[str, Collection[str]], group_of: Mapping[str, Collection[str]], offered: Collection[tuple[str, str, str]],
         numbers_only: Optional[set] = None, numbers_check: bool = True) -> tuple[Mismatch, ...]:
    """The pairs of ids to ask about. `found_in`: each id -> the files it is in; `group_of`: each id -> the look-alike groups it is in; `offered`: the (file, side, text)
    that is offered to be removed from a whole file. Ordered by the two ids. A pair that differs only in its numbers is suggested only by `utils.value_variants.numbers_pair_suggested`, and not at all when
    `numbers_check` is off; when `numbers_only` is given, the pairs left out are added to it."""
    def may(a: str, b: str) -> bool:
        if not (set(found_in[a]) - set(found_in[b]) and set(found_in[b]) - set(found_in[a])) or set(group_of.get(a, ())) & set(group_of.get(b, ())):
            return False
        if vv.differ_only_in_numbers(a, b) and not (numbers_check and vv.numbers_pair_suggested(a, b, found_in[a], found_in[b])):
            if numbers_only is not None:
                numbers_only.add(tuple(sorted((a, b))))
            return False
        return True

    pairs: dict[tuple[str, str], str] = {}
    values = sorted(found_in)
    for a, b, why in _other_order(values):
        if may(a, b):
            pairs.setdefault(tuple(sorted((a, b))), why)
    for long, short, side, extra in _longer(values):
        if not may(long, short) or all((table, side, extra) in offered for table in found_in[long]):
            continue
        where = "in front" if side == "prefix" else "behind"
        pairs.setdefault(tuple(sorted((long, short))), f"`{vv.spelled(short)}` with `{vv.spelled(extra)}` {where}")
    fits: dict[str, list[str]] = {}
    for a, b in pairs:
        fits.setdefault(a, []).append(b)
        fits.setdefault(b, []).append(a)
    return tuple(Mismatch(a, b, why, tuple((v, tuple(sorted(fits[v]))) for v in (a, b) if len(fits[v]) > 1)) for (a, b), why in sorted(pairs.items()))
