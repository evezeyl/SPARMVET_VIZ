"""`figure_caption` and `figure_remarks` stand outside the picture (D-1961): the drawn bytes are the same with and without them.

# @deps
# consumes: libs/viz_factory/src/viz_factory/viz_factory.py, libs/utils/src/utils/recipe_check.py (plot_keys)
# @end_deps
"""
import hashlib
import io

import matplotlib
import polars as pl

matplotlib.use("Agg")

from viz_factory.viz_factory import VizFactory


def png(entry) -> str:
    table = pl.DataFrame({"g": ["a", "b", "c"], "v": [1.0, 2.0, 3.0]})
    plot = VizFactory().render(table, {"plots": {"p": entry}}, "p")
    buf = io.BytesIO()
    plot.draw().savefig(buf, format="png", dpi=60)
    return hashlib.sha256(buf.getvalue()).hexdigest()


def test_the_texts_beside_a_figure_do_not_change_the_picture():
    plain = {"mapping": {"x": "g", "y": "v"}, "layers": [{"name": "plotnine_geom_col"}]}
    with_texts = dict(plain, ui_label="P", figure_caption="Caption <b>x</b>.", figure_remarks=["A remark, with a comma.", "<img src=x onerror=alert(1)>"])
    assert png(with_texts) == png(plain)
    inside = dict(plain, layers=[*plain["layers"], {"name": "plotnine_labs", "params": {"caption": "Caption."}}])
    assert png(inside) != png(plain), "the comparison sees a text that is drawn"
