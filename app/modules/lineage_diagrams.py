"""The Data Lineage diagrams of the report, made to fit a page (D-1116; defect D3 of the Windows retest of 2026-12-08).

The report drew ONE Mermaid diagram for the whole recipe. With 20 plots that is a picture 3,076 x 10,394 pixels: in the PDF it was 13 x 45 inches on a page of 8.5 x 11, in the Word file 5.8 x 19.7 inches
in a text area about 9 inches tall, so the reader saw one corner. The web form of the report showed it whole (it scrolls and zooms), so the fault was seen only in the PDF and the Word file.

Now there is one diagram per analysis group, and a group with more than `PLOTS_PER_DIAGRAM` plots is cut into parts of that size (each part says it is a part): a diagram reads left to right, so its height grows
with its number of plots and its width with the number of steps between a data file and a plot (4), which are both small for a group. The nodes a plot needs are drawn in each diagram it is in (a table that two groups
read appears in both); the step summary table below the diagrams lists every node once. The spacing is tightened by an `init` line so that the text stays readable when the picture is scaled to the page.

Pure: no Shiny, no Quarto. Consumed by: app/handlers/export_handlers.py (the section "Data Lineage"), app/tests/test_lineage_diagrams.py (which also renders a real report when the release's Quarto is at hand).
If deleted: the report holds no Data Lineage diagram.
"""
from __future__ import annotations

# @deps
# provides: function:diagrams_for, function:cell_lines, function:estimated_width_px, function:fig_width_inches, constant:FIG_WIDTH_INCHES, constant:PLOTS_PER_DIAGRAM, constant:INIT_LINE, class:LineageDiagram
# consumes: app/modules/qmd_text.py (mermaid_label), libs/utils/src/utils/portable_names.py (ascii_token: the id of a node)
# consumed_by: app/handlers/export_handlers.py, app/tests/test_lineage_diagrams.py
# @end_deps

from dataclasses import dataclass
from typing import Callable, Iterable, Mapping, Sequence

from utils import portable_names

# The width of a diagram on the page, in inches. Quarto draws a Mermaid diagram as a picture 3,136 pixels wide whatever its content, and places it at that size in the PDF (10 inches on a page whose text
# is 6.9 inches wide: the right of every diagram was cut off, found by the Windows retest and reproduced with the release's own Quarto, Chromium and TinyTeX); `fig-width` sets the size it is placed at
# (the PDF, 482 pixels per inch) and Word fits the picture to the page by itself (5.8 inches). The page of the PDF holds 6.9 inches, the Word page 6.5.
FIG_WIDTH_INCHES = 6.5

PLOTS_PER_DIAGRAM = 6      # PROVISIONAL (the builder's): the most plots one diagram holds; a group of 7 plots is two diagrams of 4 and 3 (the parts are made equal)

# A diagram must also be low enough for the page (the text area of Word is 9 inches tall, of the PDF 9.4). Its height cannot be known before the browser draws it, so it is ESTIMATED from the
# graph (the lines of text of each node, the tallest rank) and the group is cut into more parts while the estimate is above MAX_HEIGHT_INCHES. PROVISIONAL numbers (D-1117), CALIBRATED
# 2026-12-09 on diagrams drawn with the release's own Quarto and Chromium: the 7 groups of the demo recipe and the 3-plot group of figshare_integration (the real size of each in the
# test), 16 single-type stacks (the height of a node by type and lines of text) and the 8 diagrams of the earlier measurement. The estimate of a node and of a rank follows these; HEIGHT_SAFETY
# lifts it above the measured height of every diagram (the largest ratio measured/estimated was 1.43, the demo's Quality Control group, in 2026-12-09; measured again 2026-12-20 on the diagrams of the export as it is now: 0.95, never above 1) so a diagram is cut only when it would be too tall, a
# little early at most. The cut can still be wrong for a recipe with labels or shapes unlike these: the smoke test checks the real size in the PDF and the Word file (`current_limits.md`).
MAX_HEIGHT_INCHES = 8.0
NODE_HEIGHT_PX = {"data_source": (30, 265), "wrangling": (-31, 192), "plot_spec": (-31, 192)}      # (fixed, per line of text), image pixels
NODE_HEIGHT_DEFAULT_PX = (-31, 192)      # a shape not listed above: as the rounded rectangle
JOIN_HEIGHT_PX = (603, 1988)      # the rhombus of a join with 1 and 2 lines of text; more lines add JOIN_HEIGHT_EXTRA_PX each
JOIN_HEIGHT_EXTRA_PX = 1385
HEIGHT_SAFETY = 1.5
NODE_GAP_PX = 64      # the space between two nodes of a rank (Mermaid's nodeSpacing 18 at 3.56 image pixels per pixel of text)


# Tighter than Mermaid's default (50 and 50), so that a diagram that is scaled to the width of a page keeps text that can be read. The font is FIXED (16 px, Mermaid's own default written out) so
# that no diagram has its own: Quarto draws every diagram at its natural size, so the text of a diagram of one small plot was drawn at the same size as a big one and then ENLARGED to the 6.5 inches
# of the page (the Windows retest round 3, observation 2: a huge font on a one-plot diagram). The width on the page now follows the natural width (`fig_width_inches`), so the text of every diagram
# has the same size on paper.
FONT_SIZE_PX = 16
# diagramPadding: Mermaid computes the size of the picture from its measure of the text, which is a little too small for nodes whose text wraps, so the right edge of the widest boxes and the tip of
# the last diamond were cut off (the diagram "QA canaries part 1" of the Windows retest of 2026-12-09, reproduced on Linux with the release's own Quarto and Chromium: the same cut; no font
# problem). A margin of 32 px of text (Mermaid's default is 8) around the drawing keeps everything inside; PROVISIONAL (D-1117), measured on that diagram (24 was enough, 32 has room).
DIAGRAM_PADDING_PX = 32
INIT_LINE = ('%%{init: {"themeVariables": {"fontSize": "' + f"{FONT_SIZE_PX}px" + '"}, "flowchart": {"nodeSpacing": 18, "rankSpacing": 30, "padding": 6, "diagramPadding": ' + f"{DIAGRAM_PADDING_PX}" + ', "htmlLabels": true}}}%%')
EXTRA_PADDING_IMAGE_PX = 171      # the margin above Mermaid's default (2 x (32 - 8) px of text, 3.56 image pixels per pixel of text), added to the estimated width and height

# The natural width of a diagram, ESTIMATED from its labels (the browser draws it later): a node is as wide as its text, up to the width at which Mermaid wraps the text, plus its padding; a
# diagram is as wide as its widest node in each rank, added up. PROVISIONAL numbers (the builder's): fitted to 12 single nodes drawn with the release's own Quarto and Chromium (a rectangle, a
# cylinder and a rhombus with 8, 16, 30 and 60 characters: 30.6 image pixels per character, the padding of each shape, the width where the text wraps) and checked on real diagrams (the estimate is
# 10 to 20 percent above the picture, which is the safe side: a diagram placed a little narrower than its picture only makes the text a little smaller). The smoke test measures the real result.
PX_PER_CHAR = 30.6
SHAPE_PADDING_PX = {"data_source": 107, "wrangling": 287, "join": 263, "plot_spec": 287}
SHAPE_CAP_PX = {"data_source": 924, "wrangling": 1104, "join": 1272, "plot_spec": 1104}
PX_PER_INCH = 460            # image pixels per inch on the page for text of 9 points with the font above (57 image pixels per 16 px text, 0.125 inch)
MIN_FIG_WIDTH_INCHES = 2.0

_SHAPES = {"data_source": ('[("', '")]'), "wrangling": ('("', '")'), "join": ('{"', '"}'), "plot_spec": ('["', '"]')}      # cylinder = source, rounded = wrangling, rhombus = join, rectangle = plot
_TYPE_LABELS = {"data_source": "source", "wrangling": "wrangling", "join": "join", "plot_spec": "plot"}


@dataclass(frozen=True)
class LineageDiagram:
    """One diagram: a title (the group, and the part when the group was cut), the plots in it and the Mermaid text (without the fence)."""
    title: str
    plot_ids: tuple
    mermaid: str
    fig_width: float = FIG_WIDTH_INCHES      # the width on the page, in inches


def _mmd_id(node_id: str) -> str:
    """The id of a node in the diagram source: an ASCII token of the node id, one to one (two table ids that differ only in letters are two nodes, D-1279); the user reads the label, never this."""
    return portable_names.ascii_token(node_id)


def _node_text(node: Mapping, label: Callable[[str], str]) -> str:
    """The text of a node: its label (one line, spaces collapsed), then its type, once: a label that already says ` / <type>` (the wrangling label of the lineage does) is not given it twice."""
    kind = node["type"]
    text = " ".join(label(node["label"]).split())
    type_label = _TYPE_LABELS.get(kind, kind)
    return text if f" / {type_label}" in text else f"{text} / {type_label}"


def estimated_width_px(keep: set, edges: Iterable[tuple[str, str]], nodes: Mapping[str, Mapping], label: Callable[[str], str]) -> float:
    """The estimated natural width, in image pixels, of the diagram of the nodes `keep` (see PX_PER_CHAR): the widest node of each rank, added up."""
    parents: dict[str, list[str]] = {n: [] for n in keep}
    for source, target in edges:
        if source in keep and target in keep:
            parents[target].append(source)
    depth: dict[str, int] = {}

    def of(node: str, path: frozenset = frozenset()) -> int:
        if node not in depth:
            depth[node] = 0 if (not parents[node] or node in path) else 1 + max(of(p, path | {node}) for p in parents[node])
        return depth[node]

    widest: dict[int, float] = {}
    for node_id in keep:
        kind = nodes[node_id]["type"]
        text = _node_text(nodes[node_id], label)
        width = min(PX_PER_CHAR * len(text) + SHAPE_PADDING_PX.get(kind, 287), SHAPE_CAP_PX.get(kind, 1104))
        widest[of(node_id)] = max(widest.get(of(node_id), 0.0), width)
    return sum(widest.values()) + EXTRA_PADDING_IMAGE_PX


def fig_width_inches(width_px: float) -> float:
    """The width on the page: the natural width at the fixed scale (PX_PER_INCH), never wider than the page (FIG_WIDTH_INCHES) and never narrower than MIN_FIG_WIDTH_INCHES."""
    return round(max(MIN_FIG_WIDTH_INCHES, min(FIG_WIDTH_INCHES, width_px / PX_PER_INCH)), 1)


def _node_lines(node: Mapping, label: Callable[[str], str]) -> int:
    """The number of text lines of a node: the text wraps where the shape is as wide as its cap (SHAPE_CAP_PX less its padding)."""
    kind = node["type"]
    room = SHAPE_CAP_PX.get(kind, 1104) - SHAPE_PADDING_PX.get(kind, 287)
    return max(1, -(-int(PX_PER_CHAR * len(_node_text(node, label))) // room))


def _node_height_px(node: Mapping, label: Callable[[str], str]) -> float:
    """The estimated height, in image pixels, of one node (see NODE_HEIGHT_PX): a rhombus (join) grows much faster than the other shapes with the lines of its text."""
    kind, lines = node["type"], _node_lines(node, label)
    if kind == "join":
        return JOIN_HEIGHT_PX[min(lines, len(JOIN_HEIGHT_PX)) - 1] + max(0, lines - len(JOIN_HEIGHT_PX)) * JOIN_HEIGHT_EXTRA_PX
    fixed, per_line = NODE_HEIGHT_PX.get(kind, NODE_HEIGHT_DEFAULT_PX)
    return fixed + per_line * lines


def estimated_height_inches(keep: set, edges: Iterable[tuple[str, str]], nodes: Mapping[str, Mapping], label: Callable[[str], str]) -> float:
    """The estimated height, in inches, of the diagram of the nodes `keep` as placed on the page (`fig_width_inches` wide): the tallest rank (its nodes one above the other, with the
    gap between them) divided by the estimated natural width (`estimated_width_px`), times the width on the page."""
    parents: dict[str, list[str]] = {n: [] for n in keep}
    for source, target in edges:
        if source in keep and target in keep:
            parents[target].append(source)
    depth: dict[str, int] = {}

    def of(node: str, path: frozenset = frozenset()) -> int:
        if node not in depth:
            depth[node] = 0 if (not parents[node] or node in path) else 1 + max(of(p, path | {node}) for p in parents[node])
        return depth[node]

    ranks: dict[int, float] = {}
    for node_id in keep:
        r = of(node_id)
        ranks[r] = ranks.get(r, 0.0) + _node_height_px(nodes[node_id], label) + NODE_GAP_PX
    if not ranks:
        return 0.0
    width = estimated_width_px(keep, edges, nodes, label)
    return (max(ranks.values()) + EXTRA_PADDING_IMAGE_PX) / width * fig_width_inches(width) * HEIGHT_SAFETY


def _parts(plot_ids: Sequence[str], count: int) -> list[list[str]]:
    """The plots cut into `count` parts, made as equal as possible (7 into 2 parts: 4 + 3, not 6 + 1)."""
    count = max(1, min(count, len(plot_ids)))
    base, extra = divmod(len(plot_ids), count)
    parts, start = [], 0
    for n in range(count):
        end = start + base + (1 if n < extra else 0)
        parts.append(list(plot_ids[start:end]))
        start = end
    return parts


def cell_lines(diagram: LineageDiagram, yaml_string: Callable[[str], str]) -> list[str]:
    """The lines of the Quarto cell of one diagram: its caption (under the picture, so the title and the picture stay together on a page) and its width on the page, then the Mermaid text.
    `yaml_string` makes the caption a safe double-quoted YAML text."""
    return ["```{mermaid}", f"%%| fig-cap: {yaml_string(diagram.title)}", f"%%| fig-width: {diagram.fig_width:g}", *diagram.mermaid.split("\n"), "```", ""]


def diagram_text(nodes: Mapping[str, Mapping], edges: Iterable[tuple[str, str]], keep: set, label: Callable[[str], str]) -> str:
    """The Mermaid text of the nodes `keep` (ids of `nodes`) and the edges between them, left to right. `label` makes a node label safe for the quotes of Mermaid."""
    lines = [INIT_LINE, "flowchart LR"]
    for node_id, node in nodes.items():
        if node_id not in keep:
            continue
        opener, closer = _SHAPES.get(node["type"], ('["', '"]'))
        lines.append(f"    {_mmd_id(node_id)}{opener}{_node_text(node, label)}{closer}")
    for source, target in sorted(edges):
        if source in keep and target in keep:
            lines.append(f"    {_mmd_id(source)} --> {_mmd_id(target)}")
    return "\n".join(lines)


def diagrams_for(nodes: Mapping[str, Mapping], edges: Iterable[tuple[str, str]], per_plot: Mapping[str, Sequence[str]],
                 groups: Sequence[tuple[str | None, Sequence[str]]], label: Callable[[str], str], size: int = PLOTS_PER_DIAGRAM) -> list[LineageDiagram]:
    """The diagrams of a report: `nodes` {id: {type, label, ...}}, `edges` (from, to), `per_plot` {plot id: node ids of its lineage}, `groups` [(group label, [plot ids])] in the order of the recipe.

    A group with no plot that has a lineage gives no diagram. A recipe with no groups (label None) is one group named "all plots"."""
    edge_list = list(edges)
    out: list[LineageDiagram] = []
    for group_label, plot_ids in groups:
        drawn = [p for p in plot_ids if per_plot.get(p)]
        if not drawn:
            continue
        name = " ".join((group_label or "all plots").split())      # an emoji dropped from the name leaves two spaces: one space only
        parts = _parts(drawn, -(-len(drawn) // size))          # the fewest parts of at most `size` plots
        while len(parts) < len(drawn):        # more, smaller parts while one of them would be taller than the page (a part of one plot is the last resort)
            heights = [estimated_height_inches({n for p in part for n in per_plot[p]}, edge_list, nodes, label) for part in parts]
            if max(heights) <= MAX_HEIGHT_INCHES:
                break
            parts = _parts(drawn, len(parts) + 1)
        for number, part in enumerate(parts, 1):
            keep = {node_id for p in part for node_id in per_plot[p]}
            title = name if len(parts) == 1 else f"{name} (part {number} of {len(parts)})"
            out.append(LineageDiagram(title=title, plot_ids=tuple(part), mermaid=diagram_text(nodes, edge_list, keep, label),
                                      fig_width=fig_width_inches(estimated_width_px(keep, edge_list, nodes, label))))
    return out
