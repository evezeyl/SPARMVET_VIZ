"""The texts of a data analysis recipe (and of its guide) that may still say a value the recipe no longer has: "these texts still say ..." of BLUEPRINT (items 536 and 537).

A list that informs: it changes no file and blocks nothing. The earlier states of the recipe (one per change in force) are compared with the recipe as it is now. A value counts as old when a
place held it in an earlier state and holds it less often now:

- a number (also a number inside a formula; 0 and 1 are not searched) is searched in the texts of that place and of all places built from it, and in the guide (two digits or more there),
- a name or a category text that is nowhere in the recipe any more is searched in every text and in the guide.

The texts are the names, descriptions, reasons, comments and figure texts a reader sees; the `#` comments of a file are not part of the recipe and are not read. Whole words only, capitals
ignored; a number is no part of another number or word ("1990", "T3", "tier 3").

Pure: resolved recipes (dictionaries) and the guide's text in, plain records out.

# @deps
# provides: class:Finding, function:old_words, function:recipe_mark, function:place_of
# consumes: libs/utils/src/utils/recipe_graph.py (build_graph), libs/utils/src/utils/recipe_tiers.py, libs/utils/src/utils/component_names.py (is_family)
# consumed_by: app/blueprint/used_lists.py, libs/utils/tests/test_old_words.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from utils import recipe_tiers
from utils.component_names import is_family
from utils.recipe_graph import RecipeGraph, RecipeGraphError, build_graph

NUMBER, WORD = "number", "word"

# Arguments that say how a step works or why, not what it is limited to or called.
_NOT_A_VALUE = {"action", "comment", "description", "why", "how", "op", "na", "dtype", "keep", "maintain_order", "descending", "nulls_last", "closed", "coalesce", "validate", "strategy",
                "method", "interpolation", "engine", "data_engine", "aggregate_function", "relationship", "join_nulls", "suffix"}
_NOT_SEARCHED = (0, 1)
_WHOLE = "*"                                       # the place of a recipe that cannot be read as places


@dataclass(frozen=True)
class Finding:
    """One text that may be old. `node`: the node id of the recipe graph, "info", "group:<id>" or "guide"; `field`: which text of it; `sentence`: the sentence that says `word`; `key`: the
    identity of this finding, which changes when the sentence changes."""
    node: str
    field: str
    sentence: str
    word: str
    key: str


def recipe_mark(raw: Any) -> str:
    """A short identity of the recipe as it reads: equal recipes give equal marks."""
    return hashlib.sha256(json.dumps(raw, sort_keys=True, default=str, ensure_ascii=False).encode("utf-8")).hexdigest()


def old_words(earlier: Sequence[Any], current: Any, guide: str = "") -> Tuple[Finding, ...]:
    """Every text that may still say a value one of the `earlier` recipes had and the `current` one has less often, in the order of the recipe, the guide last."""
    if not earlier or not isinstance(current, dict):
        return ()
    graph = _graph(current)
    now = _values(current, graph)
    now_all = _total(now)
    present = {text for kind, text in now_all if kind == WORD} | set(_names(current))
    numbers: Dict[str, Set[str]] = {}                          # number -> places where it was held more often
    words: Set[str] = set()
    for before in earlier:
        if not isinstance(before, dict):
            continue
        held = _values(before, _graph(before))
        total = _total(held)
        for node, counter in held.items():
            for (kind, text), count in counter.items():
                if kind == NUMBER and count > now.get(node, Counter())[(kind, text)] and total[(kind, text)] > now_all[(kind, text)]:
                    numbers.setdefault(text, set()).add(node)
                elif kind == WORD and text not in present:
                    words.add(text)
    if not numbers and not words:
        return ()

    reach: Dict[str, Set[str]] = {}
    for number, places in numbers.items():
        found: Set[str] = set()
        for node in places:
            if node == _WHOLE or graph is None or not graph.has_node(node):
                found = {_WHOLE}
                break
            found |= {node, *graph.lineage_forward(node)}
        reach[number] = found

    findings: List[Finding] = []
    seen: Set[str] = set()

    def add(node: str, field: str, sentence: str, word: str) -> None:
        key = hashlib.sha256("\x00".join((node, field, sentence, word)).encode("utf-8")).hexdigest()[:20]
        if key not in seen:
            seen.add(key)
            findings.append(Finding(node, field, sentence, word, key))

    def read(node: str, field: str, text: str, wanted: Iterable[str]) -> None:
        for sentence in _sentences(text):
            for word in wanted:
                if _says(sentence, word, present):
                    add(node, field, sentence, word)

    for node, field, text, plots in _texts(current, graph):
        wanted = list(words)
        for number, places in reach.items():
            if _WHOLE in places or node in places or node == "info" or any(f"P:{p}" in places for p in plots):
                wanted.append(number)
        read(node, field, text, sorted(wanted))

    in_guide = sorted(words) + sorted(n for n in numbers if len(n.split(".")[0].lstrip("-")) > 1 or "." in n)
    for heading, sentence in _guide_sentences(guide):
        for word in in_guide:
            if _says(sentence, word, present):
                add("guide", heading, sentence, word)
    return tuple(findings)


# ------------------------------------------------------------------ the values the recipe holds

def _graph(raw: Any) -> Optional[RecipeGraph]:
    try:
        return build_graph(raw)
    except (RecipeGraphError, KeyError, TypeError, AttributeError):
        return None


def _number(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else repr(float(value))


def _tokens(value: Any, found: Counter) -> None:
    """The numbers and texts an argument holds; a formula gives the constants it holds, not its own text."""
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, (int, float)):
        if value == value and abs(value) != float("inf") and value not in _NOT_SEARCHED:
            found[(NUMBER, _number(value))] += 1
    elif isinstance(value, str):
        if "pl." in value or "cs." in value:
            try:
                tree = ast.parse(value.strip(), mode="eval")
            except (SyntaxError, ValueError, RecursionError):
                found.update((NUMBER, n) for n in re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])", value) if float(n) not in _NOT_SEARCHED)
                return
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant):
                    constant = node.value
                    if isinstance(constant, str) and ("{" in constant or "\n" in constant):
                        continue                                     # a label format, not a category
                    _tokens(constant, found)
        elif len(value) >= 2:
            found[(WORD, value)] += 1
    elif isinstance(value, Mapping):
        for key, item in value.items():
            if key in _NOT_A_VALUE:
                continue
            if isinstance(key, str) and len(key) >= 2:
                found[(WORD, key)] += 1
            _tokens(item, found)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _tokens(item, found)


def _step_tokens(step: Any, found: Counter) -> None:
    if not isinstance(step, Mapping):
        return
    for key, item in step.items():
        if key not in _NOT_A_VALUE:
            _tokens(item, found)


def _values(raw: Any, graph: Optional[RecipeGraph]) -> Dict[str, Counter]:
    """{place: the numbers and texts of its logic}."""
    out: Dict[str, Counter] = {}
    if graph is None:
        whole = out[_WHOLE] = Counter()
        _tokens({k: v for k, v in raw.items() if k not in ("info", "analysis_groups")}, whole)
        return out
    plots = recipe_tiers.plot_entries(raw)
    for node_id in graph.nodes():
        node = graph.node(node_id)
        found = out[node_id] = Counter()
        if node.kind == "P":
            entry = plots.get(node.name) or {}
            for key in ("mapping", "facet_by", "filters"):
                _tokens(entry.get(key), found)
            continue
        for step in node.steps:
            _step_tokens(step, found)
    return out


def _total(held: Dict[str, Counter]) -> Counter:
    total: Counter = Counter()
    for counter in held.values():
        total.update(counter)
    return total


def _names(raw: Any) -> Iterable[str]:
    """The ids, labels and field names the recipe has: a word that is one of them is not old."""
    for table, body in recipe_tiers.schema_bodies(raw).items():
        yield str(table)
        fields = body.get("input_fields") if isinstance(body, Mapping) else None
        yield from (str(f) for f in (fields if isinstance(fields, Mapping) else []))
    joins = raw.get("joins")
    yield from (str(j) for j in (joins if isinstance(joins, Mapping) else []))
    for place, (_, _, entry) in recipe_tiers.named_place_index(raw).items():
        yield str(place)
        yield str(entry.get("ui_label") or "")
    for plot_id, plot in recipe_tiers.plot_entries(raw).items():
        yield str(plot_id)
        yield str(plot.get("ui_label") or "")
    groups = raw.get("analysis_groups")
    for gid, group in (groups.items() if isinstance(groups, Mapping) else []):
        yield str(gid)
        yield str(group.get("ui_label") or "") if isinstance(group, Mapping) else ""


# ------------------------------------------------------------------ the texts a reader sees

_PLACE_TEXTS = ("ui_label", "description", "why", "comment")


def _own(body: Any, keys: Sequence[str] = _PLACE_TEXTS) -> Iterable[Tuple[str, str]]:
    if isinstance(body, Mapping):
        for key in keys:
            if isinstance(body.get(key), str) and body[key].strip():
                yield key, body[key]


def _texts(raw: Any, graph: Optional[RecipeGraph]) -> Iterable[Tuple[str, str, str, Tuple[str, ...]]]:
    """(place, which text, the text, the plots it speaks of) of every text a reader sees."""
    for field, text in _own(raw.get("info"), ("ui_label", "subtitle", "description", "comment")):
        yield "info", field, text, ()
    plots = recipe_tiers.plot_entries(raw)
    nodes = graph.nodes() if graph else []
    for node_id in nodes:
        node = graph.node(node_id)
        if node.kind == "DS":
            continue
        if node.kind == "P":
            entry = plots.get(node.name) or {}
            for field, text in _own(entry):
                yield node_id, field, text, ()
            for layer in entry.get("layers") or []:
                if isinstance(layer, Mapping) and is_family(str(layer.get("name") or ""), "labs"):
                    for field, text in (layer.get("params") or {}).items():
                        if isinstance(text, str) and text.strip():
                            yield node_id, f"figure {field}", text, ()
            yield from ((node_id, f"display name of {name}", text, ()) for name, text in (entry.get("labels") or {}).items() if isinstance(text, str))
            continue
        body = graph.place_entry(node_id) if node.kind in ("T2", "T3", "PS") else recipe_tiers.collection_body(raw, node.name)
        for field, text in _own(body):
            yield node_id, field, text, ()
        for number, step in enumerate(node.steps, start=1):
            for field, text in _own(step, ("comment", "why", "description")):
                yield node_id, f"step {number}, {field}", text, ()
        labels = body.get("labels") if isinstance(body, Mapping) else None
        yield from ((node_id, f"display name of {name}", text, ()) for name, text in (labels if isinstance(labels, Mapping) else {}).items() if isinstance(text, str))
    groups = raw.get("analysis_groups")
    for gid, group in (groups.items() if isinstance(groups, Mapping) else []):
        held = tuple(group.get("plots") or ()) if isinstance(group, Mapping) else ()
        for field, text in _own(group):
            yield f"group:{gid}", field, text, held


def _sentences(text: str) -> Iterable[str]:
    for line in str(text).split("\n"):
        for sentence in re.split(r"(?<=[.!?])\s+(?=[\"'(*]*[A-Z0-9])", line):
            if sentence.strip():
                yield sentence.strip()


def _guide_sentences(guide: str) -> Iterable[Tuple[str, str]]:
    heading = ""
    for line in guide.split("\n"):
        bare = line.strip()
        if bare.startswith("#"):
            heading = bare.lstrip("#").strip()
        for sentence in _sentences(bare.lstrip("#>-*| ").replace("**", "")):
            yield heading, sentence


def _says(sentence: str, word: str, present: Set[str]) -> bool:
    """True when the sentence says `word` as a whole word (a number: as a whole number), outside a longer name the recipe still has."""
    if re.fullmatch(r"-?\d+(\.\d+)?", word):
        tail = "" if "." in word else r"(?:\.0+)?"
        pattern = rf"(?<![\w.]){re.escape(word)}{tail}(?!\w|[.,]\d)"
        spans = [m for m in re.finditer(pattern, sentence)
                 if not re.search(r"\b(tier|step|steps|figure|section|version)\s+$", sentence[:m.start()], re.IGNORECASE)]
        return bool(spans)
    spans = [m.span() for m in re.finditer(rf"(?<!\w){re.escape(word)}(?!\w)", sentence, re.IGNORECASE)]
    if not spans:
        return False
    longer = [m.span() for name in present if len(name) > len(word) and word.casefold() in name.casefold()
              for m in re.finditer(re.escape(name), sentence, re.IGNORECASE)]
    return any(not any(a <= start and end <= b for a, b in longer) for start, end in spans)


def place_of(finding: Finding) -> str:
    """The node id of the recipe place a finding sits at; "" for the info card, a group or the guide."""
    return "" if finding.node in ("info", "guide") or finding.node.startswith("group:") else finding.node
