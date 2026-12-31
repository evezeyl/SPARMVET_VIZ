"""The words under a line, a step, a path, an area or a band agree with the drawn figure (D-1511, D-1508).

"Broken" is said exactly where the drawn shape has a gap. The gaps are counted on the figure that matplotlib holds, artist by artist
(one group is one artist), so that a change of plotnine that draws otherwise fails here.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_rows_not_drawn_words.py -q
"""
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import polars as pl
import pytest
from matplotlib.collections import LineCollection

from app.shared.plot_rows_line import plot_lines
from viz_factory.viz_factory import VizFactory

matplotlib.use("Agg")

N = 6
PLACES = {"first": [0], "middle": [2], "last": [5], "two at the end": [4, 5], "two at the start": [0, 1], "two in the middle": [2, 3]}
GEOMS = {"line": {}, "step": {}, "step vh": {"direction": "vh"}, "step mid": {"direction": "mid"}, "path": {}, "area": {}, "ribbon": {}, "polygon": {},
         "smooth": {"method": "lm", "se": False}}


def _spans(artist, flip: bool) -> list:
    """The stretches of the x axis (of the y axis after coord_flip) that the artist covers."""
    spans = []

    def segment(a, b):
        if np.isfinite([*a, *b]).all():
            u, v = (a[1], b[1]) if flip else (a[0], b[0])
            spans.append((min(u, v), max(u, v)))

    if isinstance(artist, LineCollection):
        for piece in artist.get_segments():
            for a, b in zip(piece[:-1], piece[1:]):
                segment(a, b)
    elif hasattr(artist, "get_xydata"):
        xy = artist.get_xydata()
        for a, b in zip(xy[:-1], xy[1:]):
            segment(a, b)
    else:
        for path in artist.get_paths():
            vertices = path.vertices[np.isfinite(path.vertices).all(axis=1)]
            if len(vertices):
                u = vertices[:, 1 if flip else 0]
                spans.append((u.min(), u.max()))
    return spans


def _gaps(spans) -> int:
    merged = []
    for a, b in sorted(span for span in spans if span[1] > span[0]):
        if merged and a <= merged[-1][1] + 1e-6:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return max(len(merged) - 1, 0)


def _figure(geom: str, data: dict, mapping: dict, extra=()):
    """The lines under the figure and the number of gaps the figure shows."""
    name = geom.split()[0]
    layers = [{"name": f"plotnine_geom_{name}", "params": GEOMS[geom]}, *extra]
    plot = VizFactory().render(pl.DataFrame(data, strict=False).lazy(), {"plots": {"p": {"mapping": mapping, "layers": layers}}}, "p")
    texts = [line.text for line in plot_lines(plot)]
    flip = any(layer["name"] == "plotnine_coord_flip" for layer in extra)
    figure = plot.draw(show=False)
    gaps = sum(_gaps(_spans(artist, flip)) for axes in figure.axes for artist in [*axes.collections, *axes.lines])
    drawn = sum(len(_spans(artist, flip)) for axes in figure.axes for artist in [*axes.collections, *axes.lines])
    plt.close(figure)
    assert drawn, "nothing of the figure was measured: the test would say 'no gap' for everything"
    return texts, gaps


def _data(geom: str, column: str, rows: list):
    data = {"x": [float(i) for i in range(1, N + 1)], "y": [float(i) for i in range(1, N + 1)]}
    for i in rows:
        data[column][i] = None
    mapping = {"x": "x", "y": "y"}
    if geom == "ribbon":
        data["low"] = [None if value is None else value - 1 for value in data["y"]]
        mapping = {"x": "x", "ymin": "low", "ymax": "y"}
    return data, mapping


def _agrees(texts: list, gaps: int):
    assert texts, "rows without a value are never silent (D-1508)"
    assert any("broken" in text for text in texts) == (gaps > 0), (gaps, texts)


@pytest.mark.parametrize("flip", [False, True], ids=["as written", "flipped"])
@pytest.mark.parametrize("place", PLACES)
@pytest.mark.parametrize("column", ["x", "y"])
@pytest.mark.parametrize("geom", GEOMS)
def test_broken_is_said_where_the_figure_has_a_gap(geom, column, place, flip):
    data, mapping = _data(geom, column, PLACES[place])
    extra = ({"name": "plotnine_coord_flip", "params": {}},) if flip else ()
    texts, gaps = _figure(geom, data, mapping, extra)
    _agrees(texts, gaps)
    if geom == "smooth":
        assert "the curve is calculated without" in texts[0], texts
    elif gaps == 0 and "straight across" not in texts[0]:      # the general sentence of D-1508
        assert " not drawn: " in texts[0], texts


@pytest.mark.parametrize("place, across", [("middle", True), ("two in the middle", True), ("first", False), ("two at the end", False)])
def test_an_area_is_drawn_straight_across_only_between_two_rows_that_are_drawn(place, across):
    data, mapping = _data("area", "y", PLACES[place])
    [text], gaps = _figure("area", data, mapping)
    assert gaps == 0 and ("the area is drawn straight across" in text) == across, text


def _groups(missing: dict) -> dict:
    """Two groups a and b with the same x; `missing` names, by group, the places of the group that have no y."""
    y = {group: [float(i + shift) for i in range(N)] for group, shift in (("a", 1), ("b", 11))}
    for group, rows in missing.items():
        for i in rows:
            y[group][i] = None
    return {"x": [float(i) for i in range(1, N + 1)] * 2, "y": y["a"] + y["b"], "g": ["a"] * N + ["b"] * N}


@pytest.mark.parametrize("geom", ["line", "step", "path"])
@pytest.mark.parametrize("missing", [{"a": [2]}, {"a": [5]}, {"a": [0], "b": [5]}, {"a": [2], "b": [0]}, {"a": [2], "b": [3]}],
                         ids=["one group in the middle", "one group at the end", "both at an end", "one middle one end", "both in the middle"])
@pytest.mark.parametrize("split", ["groups", "facets"])
def test_a_figure_with_several_lines_says_broken_for_the_rows_that_break_one(geom, split, missing):
    mapping = {"x": "x", "y": "y", "color" if split == "groups" else "facet_by": "g"}
    texts, gaps = _figure(geom, _groups(missing), mapping)
    _agrees(texts, gaps)
    total = sum(len(rows) for rows in missing.values())
    if 0 < gaps < total:
        assert f"broken at {gaps} of them" in texts[0], texts


# Known and left so: a gap with two causes keeps the general sentence of D-1508, which does not say "broken" (D-1511 has a sentence of its own for one cause only).
@pytest.mark.parametrize("geom, empty_x, empty_y, said", [
    ("path", [], [2, 4], "no neighbouring value to draw a line to"),
    ("step", [3], [4], "no value in the column x; 1 has no value in the column y"),
    ("path", [3], [4], "no value in the column x; 1 has no value in the column y"),
], ids=["path, empty value and lone point", "step, x empty and y empty", "path, x empty and y empty"])
def test_a_gap_with_two_causes_keeps_the_general_sentence(geom, empty_x, empty_y, said):
    data = {"x": [float(i) for i in range(1, 9)], "y": [float(i) for i in range(1, 9)]}
    for column, rows in (("x", empty_x), ("y", empty_y)):
        for i in rows:
            data[column][i] = None
    [text], gaps = _figure(geom, data, {"x": "x", "y": "y"})
    assert gaps > 0 and "broken" not in text and " not drawn: " in text and said in text, (gaps, text)
