"""What the lineage panel of HOME hands to the browser: the plain data of `utils.lineage_data.lineage_of`, with the layout and the words (LINEAGE-VIEW-G, D-0629, D-0634).

Moved from app/modules/lineage_view.py (BP-S2, D-1136) so that BLUEPRINT draws the same map: HOME's behaviour is unchanged.

Pure: no Shiny, no file, no engine call. The panel is a list (the reader and the text twin of every dot) and a map of dots (one small dot per node, arrows left to right). This
module decides everything the browser only has to draw: the level of each node (the longest path from a root), the position of each dot, the dots that remain when the user asks for
"around my selection" (the lineage back and forward of the chosen place) and the plain sentences of the text area. The browser script (`app/src/www/lineage_view.js`) keeps no rule
of its own except "one chosen place for each independent graph" and the control "all original tables of this group" (the first places of the group); the server checks every choice
again at confirm (`RecipeGraph.chosen_places_problem`), so a case where the two differ is refused there, never accepted.

THE LAYOUT (`layout`): level = the longest path from a node with no arrow in, counted within the nodes shown; inside a level the nodes keep the order of the graph, grouped by
independent graph, then ordered by the mean place of their parents in the level before (a plain barycentre pass, ties by graph order), so that arrows cross little and the same input
gives the same picture. A dot sits at x = level * DX, y = place in the level * DY (all in pixels of the map's own coordinates). No two dots share a position (a test).

THE COLUMN HEADINGS (`column_headings`): the dots sit in columns (the level), but a level is NOT a tier: a joined table is built from original tables, so the tier 1 of a joined table and
the tier 2 of an original table share a level, and plots sit at the level after the table they read, wherever that is. So a heading never says "Tier 1", "Tier 2" or "Plot"; it says
"App start (T1)" for a column that holds only the tier 1 of original tables (D-1281, D-1282; the grey square is "As received"), else "Level N" (N arrows from the original tables), and its hover text lists what the column holds
(PROVISIONAL words, proposed for the owner: the first form of her item 8 would have printed wrong tier names). THE GRAPH NUMBERS (`graph_labels`): each independent graph is numbered in
the text (list heading "Independent graph N"); the map shows the same N at the left of the first dot of that graph.

THE NAMES (the owner, 2026-11-26): a line, a dot, the text area and the "Chosen" line show the same name, from `utils.display_names` (the recipe's `ui_label`, else the id with spaces; the id in
brackets only where two names would be equal), then "Table" and the tier as one short tag: "Summary phenotype length fragmentation: Table, T1". `line_text` is the one function.
THE CLASSES: `tier1` (a table after its tier 1), `tier2` (after its tier 2), `result` (a plot, or a result table nothing is built from). The colour of a class is
in `config/ui/theme.css` section 29; the words and the colours are PROVISIONAL (D-0634: "NOT decided: the exact colours and words").

Consumed by: app/handlers/lineage_handlers.py (the panel), app/tests/test_lineage_layout.py. If deleted: HOME's Audit mode has no lineage panel.

# @deps
# provides: function:layout, function:view_data, function:around_ids, function:built_from_sentence, function:node_detail, function:why_line, function:line_text, function:tier_class, function:column_headings, function:graph_labels, constant:DX, constant:DY, constant:HOME_DY, constant:MARGIN, constant:TOP
# consumes: libs/utils/src/utils/display_names.py (tagged_name, short_tag), libs/utils/src/utils/lineage_data.py (Lineage, LineageNode)
# consumed_by: app/handlers/lineage_handlers.py, app/tests/test_lineage_layout.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/knowledge/decision_ledger.md (D-0629, D-0634)
# @end_deps
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from utils import display_names
from utils import recipe_tiers
from utils import step_effects
from utils.lineage_data import ASOF, CONDITIONS, Lineage, LineageNode

DX = 78          # pixels between two levels
DY = 17          # pixels between two dots of one level (BLUEPRINT's map)
HOME_DY = 38     # the same for HOME's map: under a table there is room for the "shown" mark and the "*", and the next table stays far enough for each to read as its own (D-1171)
MARGIN = 22      # pixels around the map (room for the number of an independent graph at the left of its first dot)
TOP = 26         # pixels above the first row of dots: the headings of the columns (view_data shifts every dot down by it)



def line_text(node: LineageNode) -> str:
    """The one text of a node for every place that names it: "<shown name>: Table, T1" with " [+ meta]" for a table that takes the metadata in.
    The tier is the node's own (a result table is a tier 1). A source file is "<name>: As received" (D-1282), a figure (a plot's node `P:`) "<name>: Figure" (the words of the two kinds that are drawn and never a
    place). A named T2 or T3 is "T2: <ui_label> (of <table>)", the words of HOME's data choice. PROVISIONAL words."""
    if node.kind == "source":
        return f"{node.shown}: As received"
    if node.kind == "P":
        return f"{node.shown}: Figure"
    if node.tier in (2, 3):
        return f"T{node.tier}: {node.shown} (of {node.table})"
    return display_names.tagged_name(node.shown, node.tier) + (" [+ meta]" if node.brings_metadata else "")


def made_of_tag(node: LineageNode) -> str:
    """The short tag of what a joined table is made of ("" for any other node), one line.

    With the join steps of its tier 1 read (`node.joins`): "= <base> + <next> + ...", the tables in the order the steps join them. A join the app does not follow carries its kind in brackets
    ("+ APEC (full)"): every kind outside `step_effects.FOLLOWED_JOINS` (anti, right, full, cross, as-of, on conditions), and a self-join (the right table is the base or already joined) as
    "(self-join)". Left, inner and semi carry no mark (D-0998, refining D-0948). Without readable join
    steps: the set of the ingredients as written, "= A + B + meta", which says nothing about order or kind (the text area says so). A joined table that joins nothing but the metadata is "= meta".
    PROVISIONAL words."""
    if node.joins:
        seen = {node.join_base}
        parts = [node.join_base]
        for j in node.joins:
            mark = "self-join" if j.right in seen else j.how if j.how not in step_effects.FOLLOWED_JOINS else ""
            seen.add(j.right)
            parts.append(j.right + (f" ({mark})" if mark else ""))
        return "= " + " + ".join(parts)
    parts = list(node.made_of) + (["meta"] if node.brings_metadata else [])
    return "= " + " + ".join(parts) if parts else ""


_HOW_WORDS = {      # what a join of this kind does to the rows of the table so far (plain words, PROVISIONAL)
    "left": "keeps every row of the table so far",
    "inner": "keeps only the rows found in both",
    "semi": "keeps only the rows that have a match, and adds no column",
    "anti": "keeps only the rows that have no match",
    "right": "keeps every row of {right}; rows of the table so far with no match are removed",
    "full": "keeps every row of both; the rows with no match get empty values",
    "cross": "pairs every row with every row of {right}",
    ASOF: "matches each row with the nearest row of {right}; keeps every row of the table so far",
    CONDITIONS: "keeps only the pairs of rows that meet the condition",
}


def _keys_words(keys: Tuple[Tuple[str, ...], Tuple[str, ...]]) -> str:
    left, right = keys
    if not left and not right:
        return ""
    return f" on {', '.join(left)}" if left == right else f" on {', '.join(left)} (table so far) = {', '.join(right)} (right)"


def made_of_lines(node: LineageNode) -> List[str]:
    """The lines of "Made of" in the text area of a joined table ([] for any other node): numbered steps in join order with the kind and the keys of each, and one line on repeated keys;
    or, when the join steps could not be read, the set and a sentence saying that no order or kind is shown. The view counts nothing: it never says that rows were removed or added. PROVISIONAL words."""
    if not made_of_tag(node):
        return []
    if not node.joins:
        return [f"Made of: {made_of_tag(node)[2:]}.",
                "The order and the kind of the joins are not shown: the tier 1 of this table has no join step the app can read, so only the set of tables is known."]
    lines = ["Made of, in order:", f"1. {node.join_base} (base table)."]
    for k, j in enumerate(node.joins, start=2):
        right = "the metadata" if j.right_is_meta else j.right
        how = _HOW_WORDS.get(j.how, "")
        lines.append(f"{k}. {j.how} join with {right}{_keys_words(j.keys)}" + (f": {how.format(right=right)}." if how else "."))
    lines.append("A left join never removes a row of the table so far, so the tag does not mark it; a key that appears more than once on the right adds rows. The view does not count either.")
    return lines


SOURCE_TAG = "As received, read-only"      # D-1282 (the grey square); PROVISIONAL hover words below
FIGURE_TAG = "figure, read-only"
RED_TAG = "lineage not followed YET"
NOT_A_PLACE_TAG = "not a place"
SOURCE_ID = "DS:"


def is_synthetic(node_id: str) -> bool:
    """True for the id of a node the map draws that is not a node of the lineage: a source file (`DS:<table>`). Never a place. (A figure, `P:<plot>`, is a node of the lineage that is not a place.)"""
    return node_id.startswith(SOURCE_ID)


HEAD_HOVER = {      # the hover text of a column heading (D-1282; wording PROVISIONAL)
    "As received": "The file as the pipeline delivered it. It cannot be changed.",
    "App start (T1)": "The first tables made from the input files. Your audit steps can start here.",
}


LEGEND = [      # (kind of mark, class, words): the meaning of a mark of the map, said ONCE here and not repeated on each line (Eve, 2026-12-01: the map shows MEANING, not tier). PROVISIONAL words.
    ("shape", "square", "square: a table (as received, T1, a named T2 or a named T3)"),
    ("shape", "circle", "circle: a figure (the picture of a plot)"),
    ("colour", "viewonly", "grey: can be viewed, cannot be edited (as received, figures; also a place that is not a place for a step)"),
    ("colour", "place", "teal: an editable place, and the lineage can be followed from it"),
    ("colour", "red", "red: the lineage cannot be followed yet (a join the app does not follow). A row condition can still be written here; dropping a column the join may need is refused"),
    ("colour", "chosen", "black: your current selection"),
    ("colour", "built", "yellow: built from your selection"),
    ("mark", "audit", "*: holds an audit step"),
]


def tier_class(node: LineageNode) -> str:
    """The colour class of a node by what it MEANS: `viewonly` (grey: a source file, the figure of a plot, a table that is not a place), `place` (green: an audit step can be written here),
    `red` (a place where the lineage cannot YET be followed: its own tier holds a join of a kind the app does not follow, D-0452, D-0844). The chosen place is drawn black by the browser."""
    if node.unfollowed and node.choosable:
        return "red"
    if node.kind in ("source", "P") or not node.choosable:
        return "viewonly"
    return "place"


def shape_of(node: LineageNode) -> str:
    """`circle` for a plot (its figure), `square` for every table (a source file, T1, a named T2, a named T3, a result table)."""
    return "circle" if node.kind == "P" else "square"


def unfollowed_sentence(node: LineageNode) -> str:
    """The plain sentence of a red place ("" for any other node). PROVISIONAL words."""
    if not node.unfollowed:
        return ""
    return (f"Red: this place holds a {node.unfollowed} join. The app cannot YET follow a column through this kind of join (anti, right, full or cross), "
            "so the tables behind it may change in a way the app cannot describe.")


def _source_node(ds: str, t1: str, shown: str) -> LineageNode:
    table = ds[len(SOURCE_ID):]
    return LineageNode(ds, "source", 0, table, "source",
                       f"As received: the file of table {shown} as the pipeline delivered it. It cannot be changed. It can be viewed (read-only); no audit step can be written at it.",
                       "", "", False, 'an "As received" file is read-only: it is viewed here and is never a place for a step', False, 0, None, "", shown)


def layout(ids: Sequence[str], edges: Sequence[Tuple[str, str]], group_of: Optional[Dict[str, int]] = None, dy: int = DY) -> Tuple[Dict[str, Tuple[int, int]], Tuple[int, int]]:
    """The place of each node of `ids` (in graph order) as pixels, and the size of the map: `({id: (x, y)}, (width, height))`.

    Only the arrows between nodes of `ids` count. A node with no arrow in is at level 0. Within a level the nodes are grouped by `group_of` (the independent graph, in the order of
    their first node), then ordered by the mean position of their parents (a stable sort: a tie keeps the order of `ids`). Deterministic. An empty `ids` gives an empty map of size (0, 0)."""
    shown = list(ids)
    if not shown:
        return {}, (0, 0)
    inside = set(shown)
    parents: Dict[str, List[str]] = {i: [] for i in shown}
    for p, c in edges:
        if p in inside and c in inside:
            parents[c].append(p)
    level: Dict[str, int] = {}
    for i in shown:                                             # graph order lists a parent before its children
        level[i] = 1 + max((level[p] for p in parents[i]), default=-1)
    order = {i: k for k, i in enumerate(shown)}
    group_rank: Dict[int, int] = {}
    for i in shown:
        g = (group_of or {}).get(i, 0)
        group_rank.setdefault(g, len(group_rank))
    slot: Dict[str, int] = {}
    by_level: Dict[int, List[str]] = {}
    for i in shown:
        by_level.setdefault(level[i], []).append(i)
    for lv in sorted(by_level):
        members = by_level[lv]
        def key(i: str) -> Tuple[int, float, int]:
            mean = sum(slot[p] for p in parents[i]) / len(parents[i]) if parents[i] else float(order[i])
            return (group_rank[(group_of or {}).get(i, 0)], mean, order[i])
        for k, i in enumerate(sorted(members, key=key)):
            slot[i] = k
    pos = {i: (MARGIN + level[i] * DX, MARGIN + slot[i] * dy) for i in shown}
    width = MARGIN * 2 + max(level.values()) * DX
    height = MARGIN * 2 + max(slot.values()) * dy
    return pos, (width, height)


_KIND_WORDS = {      # (one, several)
    ("T1", "original"): ("T1 of an original table", "T1 of original tables"), ("T1", "joined"): ("T1 of a joined table", "T1 of joined tables"),
    ("result", "original"): ("result table", "result tables"), ("result", "joined"): ("result table", "result tables"),
    ("T2", "original"): ("named T2 of an original table", "named T2 of original tables"), ("T2", "joined"): ("named T2 of a joined table", "named T2 of joined tables"),
    ("T3", "original"): ("named T3 of an original table", "named T3 of original tables"), ("T3", "joined"): ("named T3 of a joined table", "named T3 of joined tables"),
    (recipe_tiers.PLOT_STEPS, "original"): ("steps for one plot of an original table", "steps for one plot each, of original tables"),
    (recipe_tiers.PLOT_STEPS, "joined"): ("steps for one plot of a joined table", "steps for one plot each, of joined tables"),
    ("source", "source"): ("file as received", "files as received"), ("P", "plot"): ("figure of a plot", "figures of plots"),
}


def column_headings(nodes: Sequence[LineageNode], pos: Dict[str, Tuple[int, int]]) -> List[Dict[str, Any]]:
    """One heading for each column (each x of `pos`), left to right: `{"x", "text", "short", "title"}` (`short` is used when the columns are drawn close together). A level is not a tier (see the module text), so the text is "Original tables" only for a column that
    holds nothing but the tier 1 of original tables (those that nothing reads included), else "Level N" (N = the number of the column, 0 at the left); `title` lists what the column holds,
    with the number of each kind, so the heading is true for any recipe. PROVISIONAL words."""
    by = {n.id: n for n in nodes}
    columns: Dict[int, List[LineageNode]] = {}
    for i, (x, _y) in pos.items():
        columns.setdefault(x, []).append(by[i])
    out: List[Dict[str, Any]] = []
    for level, x in enumerate(sorted(columns)):
        held: Dict[Tuple[str, str], int] = {}
        for n in columns[x]:
            held[(n.kind, n.table_kind)] = held.get((n.kind, n.table_kind), 0) + 1
        only_original_t1 = all(n.tier == 1 and n.kind in ("T1", "result") and n.table_kind == "original" for n in columns[x])      # a `result` is also a T2 or T3 that nothing reads
        only_sources = all(n.kind == "source" for n in columns[x])
        text, short = (("As received", "Recv.") if only_sources else ("App start (T1)", "T1") if only_original_t1 else (f"Level {level}", f"L{level}"))      # D-1281, D-1282
        title = HEAD_HOVER.get(text, "") + (" " if text in HEAD_HOVER else "") + "Holds: " + ", ".join(f"{count} {_KIND_WORDS[kind][0 if count == 1 else 1]}" for kind, count in sorted(held.items())) + ". A level is one arrow further from the original tables; it is not a tier (T1, T2, T3)."
        out.append({"x": x, "text": text, "short": short, "title": title})
    return out


def graph_labels(pos: Dict[str, Tuple[int, int]], group_of: Dict[str, int]) -> Dict[str, Dict[str, Any]]:
    """Where the number of each independent graph is drawn: `{"<graph number>": {"x", "y", "node"}}`, the place of the first dot of that graph among the nodes of `pos` (the lowest x, then the
    lowest y: its original table at the top of the first column) and that node. The number shown is the graph's id plus one, the same as the list heading "Independent graph N". The browser
    uses this rule again, on the dots shown, for "around my selection" with several chosen places (their dots keep the places of the whole map and a graph's first dot may be hidden)."""
    top: Dict[int, Tuple[int, int, str]] = {}
    for i, (x, y) in pos.items():
        g = group_of.get(i, 0)
        if g not in top or (x, y) < top[g][:2]:
            top[g] = (x, y, i)
    return {str(g + 1): {"x": x, "y": y, "node": i} for g, (x, y, i) in sorted(top.items())}


def around_ids(lineage: Lineage, place: str) -> List[str]:
    """The nodes of "around my selection": the lineage back from the place (everything it is built from), the place, and everything built from it (`reach[place].built_from`),
    in graph order. KeyError for an id that is not a node."""
    lineage.node(place)
    parents: Dict[str, List[str]] = {}
    for p, c in lineage.edges:
        parents.setdefault(c, []).append(p)
    back, stack = set(), list(parents.get(place, []))
    while stack:
        cur = stack.pop()
        if cur not in back:
            back.add(cur)
            stack.extend(parents.get(cur, []))
    forward = set(lineage.reach[place].built_from) if place in lineage.reach else set()
    keep = back | forward | {place}
    return [n.id for n in lineage.nodes if n.id in keep]


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def built_from_sentence(lineage: Lineage, place: str) -> str:
    """What is built from a chosen place, in plain words, with the caution that "built from" is not "changed" (PROVISIONAL words)."""
    reach = lineage.reach[place]
    names = {n.id: n for n in lineage.nodes}
    others = [i for i in reach.built_from if names[i].kind != "P"]
    plots = [i for i in reach.built_from if names[i].kind == "P"]
    if not others and not plots:
        return "Nothing else is built from here: this place is a result of its own, no plot reads it. A step written here changes this place, and no figure changes."
    parts = ([_count(len(others), "other place", "other places")] if others else []) + ([_count(len(plots), "plot", "plots")] if plots else [])
    return (f"Built from here: {' and '.join(parts)}. They are built again from this place; a step does not necessarily change the entity in each of them.")


def why_line(node: LineageNode) -> str:
    """The line of the recipe's own `why` at a place (D-1655); one line, as the author wrote it. "" when the recipe gives none. PROVISIONAL word "Why"."""
    return f"Why (written in the recipe): {' '.join(node.why.split())}" if node.why else ""


def node_detail(lineage: Lineage, node: LineageNode, shown_steps: int = 6) -> List[str]:
    """The plain lines of the text area for a node (the same for a hover, a focus and a choice): name and tier, what it is, why it exists (the recipe's own `why`, D-1655), the columns, the metadata tag, why it cannot be chosen,
    and, for a node that can be chosen, what is built from it with the steps between it and each result on every path. `shown_steps`: how many steps of a path are listed before "..."."""
    names = {n.id: n for n in lineage.nodes}
    lines = [line_text(node), node.what]
    if node.why:
        lines.append(why_line(node))
    def short(i: str) -> str:
        """A node in a path: the shown name, with "(T2)" or "(T3)" for a named place (the table's tier 1 and its named places do not share a name, but the tag says which tier)."""
        n = names[i]
        return f"{n.shown} (T{n.tier})" if n.kind in recipe_tiers.NAMED_KINDS else n.shown
    lines.extend(made_of_lines(node))
    lines.append(f"Id in the recipe: {node.name}")
    if node.columns is not None:
        lines.append(f"{len(node.columns)} columns at this place (the engine's plan).")
    elif node.columns_note:
        lines.append(f"Columns: {node.columns_note}.")
    if node.unfollowed:
        lines.append(unfollowed_sentence(node))
    if node.brings_metadata:
        lines.append("+ meta: this table takes the metadata in (the metadata is not drawn and cannot be chosen).")
    if not node.choosable:
        lines.append(f"Cannot be chosen: {node.not_choosable_reason}.")
        return lines
    lines.append(built_from_sentence(lineage, node.id))
    reach = lineage.reach[node.id]
    for result in reach.results:
        target = names[result]
        label = f"{target.shown} ({'plot' if target.kind == 'P' else 'result table'})"
        paths = reach.paths.get(result, ())
        for k, path in enumerate(paths, start=1):
            via = " -> ".join(short(n) for n in path.nodes) if path.nodes else "itself"
            head = f"To {label}" + (f", path {k} of {len(paths)}" if len(paths) > 1 else "") + f": {via}; "
            if not path.steps:
                lines.append(head + "no step on the way.")
            else:
                shown = [f"{short(s.node)} #{s.number}: {s.text}" for s in path.steps[:shown_steps]]
                lines.append(head + _count(len(path.steps), "step", "steps") + ": " + "; ".join(shown) + (" ..." if len(path.steps) > shown_steps else ""))
    return lines


def view_data(lineage: Lineage, dy: int = DY, only: Optional[set] = None) -> Dict[str, Any]:
    """The JSON of the panel: nodes (with their words and the dots they keep when the lineage is cut around them), arrows, groups (the independent graphs), and one layout for the
    whole recipe (key "") and one for each node that can be chosen (key: its id; the nodes of "around my selection"). Deterministic and JSON-serialisable.

    One kind of node is added to the map that is not a node of the lineage (Eve, 2026-12-01): the SOURCE FILE of every original table except the metadata (`DS:<table>`, an arrow into the tier 1
    of its table, first column). The FIGURE of a plot is a node of the lineage (`P:<plot>`, kind `P`, an arrow out of the place its `from:` names; FROM-KEYWORD-FORMAT S5). Both can be viewed and are
    never a place: `choosable` is false and the server's rule (`RecipeGraph.places()`, `chosen_places_problem`) refuses them. Each carries `show_place`: the id the button "Show" sends (itself: HOME
    shows the figure with the data of the place the plot reads)."""
    sources = [(_source_node(ds, t1, shown), t1) for ds, t1, shown in lineage.sources]
    nodes_all: List[LineageNode] = [s for s, _ in sources] + list(lineage.nodes)
    if only is not None:      # BLUEPRINT's focus: only these nodes are drawn, laid out among themselves; the words of a node still tell the whole recipe
        nodes_all = [n for n in nodes_all if n.id in only]
    ids = [n.id for n in nodes_all]
    shown_ids = set(ids)
    source_of = {t1: s.id for s, t1 in sources}
    edges_all = [(s.id, t1) for s, t1 in sources] + list(lineage.edges)
    group_of = {i: c.id for c in lineage.components for i in c.nodes}
    for s, t1 in sources:
        group_of[s.id] = group_of[t1]
    edges_all = [(p, c) for p, c in edges_all if p in shown_ids and c in shown_ids]
    edges = [list(e) for e in edges_all]
    layouts: Dict[str, Dict[str, List[int]]] = {}
    sizes: Dict[str, List[int]] = {}
    heads: Dict[str, List[Dict[str, Any]]] = {}
    glabels: Dict[str, Dict[str, Dict[str, Any]]] = {}

    def put(key: str, shown: Sequence[str]) -> None:
        """The layout of `shown` under `key`, every dot moved down by TOP (the headings sit above), with its headings and graph numbers."""
        p, (w, h) = layout(shown, edges_all, group_of, dy)
        p = {i: (x, y + TOP) for i, (x, y) in p.items()}
        layouts[key] = {i: list(v) for i, v in p.items()}
        sizes[key] = [w, h + TOP]
        heads[key] = column_headings(nodes_all, p)
        glabels[key] = graph_labels(p, group_of)

    def around_of(place: str) -> List[str]:
        """The nodes of "around my selection" for a place: the lineage back and forward (the figures of the plots included), the source files of the tables back of it, in map order."""
        base = set(around_ids(lineage, place))
        keep = base | {source_of[i] for i in base if i in source_of}
        return [i for i in ids if i in keep]

    put("", ids)
    out = []
    for n in nodes_all:
        synthetic = is_synthetic(n.id)
        around: List[str] = []
        if n.choosable:
            around = around_of(n.id)
            put(n.id, around)
        built = []
        if n.choosable:
            built = [i for i in lineage.reach[n.id].built_from if i in shown_ids]
        cls = tier_class(n)
        tag = SOURCE_TAG if n.kind == "source" else FIGURE_TAG if n.kind == "P" else RED_TAG if cls == "red" else NOT_A_PLACE_TAG if not n.choosable else ""
        out.append({
            "id": n.id, "name": n.name, "shown": n.shown, "kind": n.kind, "cls": cls, "shape": shape_of(n), "tag": tag, "tier": n.tier, "table_kind": n.table_kind,
            "label": n.ui_label, "made_of": made_of_tag(n), "line": line_text(n), "meta": n.brings_metadata, "choosable": n.choosable, "reason": n.not_choosable_reason,
            "viewable": synthetic or n.kind == "P", "show_place": n.id if (n.kind in ("source", "P")) else "",
            "unfollowed": n.unfollowed,
            "no_plot": n.kind == "result", "group": group_of[n.id], "detail": node_detail(lineage, n),
            "gnum": group_of[n.id] + 1, "summary": built_from_sentence(lineage, n.id) if n.choosable else "",
            "built_from": built, "around": around,
        })
    groups = [{"id": c.id, "nodes": [i for i in ids if group_of[i] == c.id], "parents": [i for i in ids if group_of[i] == c.id and i in source_of.values()] or [i for i in c.parents if i in shown_ids],
               "first_places": [i for i in c.first_places if i in shown_ids]} for c in lineage.components if any(group_of[i] == c.id for i in ids)]
    return {"nodes": out, "edges": edges, "groups": groups, "layouts": layouts, "sizes": sizes, "heads": heads, "glabels": glabels, "top": TOP, "legend": [{"kind": k, "cls": c, "text": t} for k, c, t in LEGEND], "metadata_table": lineage.metadata_table}
