"""A trend line never ignores a weight in silence (FOR_EVE item 428, D-1842).

The straight line and its band are compared with a calculation written here by the matrix formula, not with plotnine. The last part fails
when an installed plotnine changes which method reads a mapped weight: the rule of `utils.smooth_weight` is then to be looked at again.
"""
import copy
import inspect

import numpy as np
import pandas as pd
import polars as pl
import pytest
from plotnine import aes, geom_quantile, geom_smooth, ggplot
from plotnine.stats import smoothers
from plotnine.stats.stat_smooth import stat_smooth
from scipy import stats
from skmisc.loess import loess
from utils.errors import VisualizationError
from utils.recipe_check import check_recipe
from utils.smooth_weight import IGNORES_WEIGHT, STRAIGHT_LINE, USES_WEIGHT, draws_smooth, ignored_weight_words
from viz_factory.checked_plot import draw_checked, plot_warnings
from viz_factory.registry import PLOT_COMPONENTS
from viz_factory.viz_factory import VizFactory

X = [float(v) for v in range(1, 11)] * 2
Y = [2.0 * v + (v * 7) % 5 for v in X[:10]] + [30.0 - v + (v * 3) % 4 for v in X[10:]]
W = [1.0, 2.0, 1.0, 0.5, 1.0, 9.0, 8.0, 9.0, 12.0, 20.0, 5.0, 1.0, 1.0, 2.0, 1.0, 1.0, 3.0, 1.0, 7.0, 1.0]
G = ["a"] * 10 + ["b"] * 10
MAPPING = {"x": "x", "y": "y", "color": "g", "weight": "w"}


def table(w=W):
    return pl.DataFrame({"x": X, "y": Y, "g": G, "w": pl.Series(w, dtype=pl.Float64)})


def smooth(method="lm", name="plotnine_geom_smooth", **params):
    return {"name": name, "params": {**({} if method is None else {"method": method}), **params}}


def plot(layers, mapping=MAPPING, df=None, **recipe):
    return VizFactory().render(table() if df is None else df, {"plots": {"p": {"mapping": mapping, "layers": layers}}, **recipe}, "p")


def built(figure, layer=0):
    """What the statistic of one layer of the plot gives, group by group."""
    other = copy.deepcopy(figure)
    other._build()
    return other.layers[layer].data


def weighted_line(x, y, w, at, level):
    """Weighted least squares by the matrix formula: the line at `at` and the half width of the confidence band of the mean there (residual
    variance with n - 2 degrees of freedom, t quantile). A row with an empty weight or a weight of 0 is not used and does not count in n."""
    keep = ~np.isnan(w) & (w > 0)
    x, y, w = x[keep], y[keep], w[keep]
    design = np.column_stack([np.ones_like(x), x])
    weights = np.diag(w)
    inverse = np.linalg.inv(design.T @ weights @ design)
    beta = inverse @ design.T @ weights @ y
    residual = y - design @ beta
    variance = residual @ weights @ residual / (len(x) - 2)
    points = np.column_stack([np.ones_like(at), at])
    of_the_mean = np.sum(points @ (variance * inverse) * points, axis=1)
    quantile = stats.t.ppf(1 - (1 - level) / 2, len(x) - 2)
    return points @ beta, quantile * np.sqrt(of_the_mean)


def with_weight(index, value):
    w = list(W)
    w[index] = value
    return w


@pytest.mark.parametrize("method", STRAIGHT_LINE)
@pytest.mark.parametrize("name", ["plotnine_geom_smooth", "plotnine_stat_smooth"])
@pytest.mark.parametrize("level", [0.95, 0.8])
@pytest.mark.parametrize("w", [W, with_weight(9, 0.0), with_weight(9, None)], ids=["uneven", "a_zero", "an_empty"])
def test_the_line_and_its_band_are_the_weighted_fit(method, name, level, w):
    data = built(plot([smooth(method, name, level=level)], df=table(w)))
    weights = np.array([np.nan if v is None else v for v in w])
    for group, part in zip((1, 2), (slice(0, 10), slice(10, 20))):
        found = data[data["group"] == group]
        line, half = weighted_line(np.array(X[part]), np.array(Y[part]), weights[part], found["x"].to_numpy(), level)
        assert len(found) == 80
        np.testing.assert_allclose(found["y"], line, rtol=1e-9)
        np.testing.assert_allclose(found["ymin"], line - half, rtol=1e-9)
        np.testing.assert_allclose(found["ymax"], line + half, rtol=1e-9)


@pytest.mark.parametrize("rows, weighted", [(20, 10), (20, 3), (100, 3)], ids=["10_of_20", "17_of_20_zero", "3_of_100"])
def test_rows_of_weight_0_do_not_narrow_the_band(rows, weighted):
    """The cases of the statistical review: counted in n, rows of weight 0 made the band too narrow, down to a small part of the right width."""
    x = np.arange(1.0, rows + 1)
    y = 2.0 * x + (x * 7) % 5 + (x % 3) * 4
    w = np.zeros(rows)
    w[:weighted] = 1.0 + np.arange(weighted) % 2
    data = built(plot([smooth()], {"x": "x", "y": "y", "weight": "w"}, pl.DataFrame({"x": x, "y": y, "w": w})))
    line, half = weighted_line(x, y, w, data["x"].to_numpy(), 0.95)
    np.testing.assert_allclose(data["ymax"] - data["ymin"], 2 * half, rtol=1e-9)
    np.testing.assert_allclose(data["y"], line, rtol=1e-9)
    assert data["x"].min() == 1 and data["x"].max() == rows   # the line spans all rows, as with an empty weight


@pytest.mark.parametrize("formula", [{}, {"formula": "y ~ x + I(x**2)"}], ids=["straight", "written"])
def test_too_few_weighted_rows_for_a_band_are_refused_and_the_line_without_a_band_is_drawn(formula):
    few = 2 if not formula else 3
    w = [1.0] * few + [0.0] * (10 - few) + W[10:]
    with pytest.raises(VisualizationError, match="1 of the groups .* no band can be calculated"):
        draw_checked(plot([smooth(**formula)], df=table(w)))
    draw_checked(plot([smooth(se=False, **formula)], df=table(w)))
    draw_checked(plot([smooth(**formula)], df=table([1.0] * (few + 1) + [0.0] * (9 - few) + W[10:])))


@pytest.mark.parametrize("mapping", [{"color": "g"}, {}], ids=["colour", "facet"])
@pytest.mark.parametrize("method", ["lm", "loess"])
@pytest.mark.parametrize("w", [1.0, 0.0, None], ids=["weighted", "zero", "empty"])
def test_a_group_of_one_row_gets_no_line_and_refuses_nothing(mapping, method, w):
    """Without a weight plotnine draws the other group and skips this one; with a weight it must be the same figure."""
    frame = pl.DataFrame({"x": [*X[:10], 3.0], "y": [*Y[:10], 7.0], "g": [*G[:10], "alone"], "w": pl.Series([*W[:10], w], dtype=pl.Float64)})
    layers = [smooth(method)] if mapping else [smooth(method), {"name": "plotnine_facet_wrap", "params": {"facets": "g"}}]
    data = built(plot(layers, {"x": "x", "y": "y", "weight": "w", **mapping}, frame))
    alone = built(plot(layers, {"x": "x", "y": "y", "weight": "w", **mapping}, frame.head(10)))
    np.testing.assert_allclose(data[["y", "ymin", "ymax"]], alone[["y", "ymin", "ymax"]], rtol=1e-9)


def test_the_weighted_line_differs_from_the_line_without_a_weight():
    unweighted = built(plot([smooth()], {key: value for key, value in MAPPING.items() if key != "weight"}))
    assert np.max(np.abs(built(plot([smooth()]))["y"] - unweighted["y"])) > 0.5


@pytest.mark.parametrize("size", [1.0, 5.0, 0.01])
def test_equal_weights_of_any_size_give_the_line_and_band_of_no_weight(size):
    none = built(plot([smooth()], {"x": "x", "y": "y", "color": "g"}))
    equal = built(plot([smooth()], df=table([size] * 20)))
    for column in ("y", "ymin", "ymax"):
        np.testing.assert_allclose(equal[column], none[column], rtol=1e-9)


@pytest.mark.parametrize("layer", [{"name": "plotnine_geom_point", "params": {"stat": "smooth", "method": "lm"}},
                                   {"name": "plotnine_geom_line", "params": {"stat": "stat_smooth", "method": "lm"}}])
def test_a_geom_with_the_smooth_statistic_uses_the_weight_too(layer):
    np.testing.assert_allclose(built(plot([layer]))["y"], built(plot([smooth()]))["y"])


def test_a_smooth_layer_of_plot_defaults_uses_the_weight():
    figure = plot([{"name": "plotnine_geom_point"}], plot_defaults={"layers": [smooth()]})
    index = next(i for i, layer in enumerate(figure.layers) if isinstance(layer.stat, stat_smooth))
    np.testing.assert_allclose(built(figure, index)["y"], built(plot([smooth()]))["y"])


def test_without_a_weight_the_app_changes_nothing():
    mapping = {"x": "x", "y": "y", "color": "g"}
    figure = plot([smooth()], mapping)
    plain = ggplot(table().to_pandas(), aes("x", "y", color="g")) + geom_smooth(method="lm")
    pd.testing.assert_frame_equal(built(figure), built(plain), check_exact=True)
    other = copy.deepcopy(figure)
    other._build()
    assert other.layers[0].stat.params["formula"] is None


def test_the_library_is_not_changed_for_another_plot_and_a_second_draw_is_the_same():
    figure = plot([smooth()])
    first = built(figure)
    draw_checked(figure)
    draw_checked(figure)
    pd.testing.assert_frame_equal(built(figure), first)
    assert stat_smooth.DEFAULT_PARAMS["formula"] is None and stat_smooth().params["formula"] is None
    test_plotnine_still_ignores_the_weight_of_a_straight_line_without_a_formula()


@pytest.mark.parametrize("method", [*IGNORES_WEIGHT, None])
def test_a_method_that_would_ignore_the_weight_is_refused_with_the_reason_and_the_way_out(method):
    with pytest.raises(VisualizationError) as refusal:
        draw_checked(plot([smooth(method)]))
    text = str(refusal.value)
    assert "plotnine_geom_smooth" in text and "ignore the weight 'w'" in text and "method: lm" in text and "method: loess" in text
    assert ("depends on the number of rows" in text) == (method in ("auto", None))
    assert (method or "auto") in text


@pytest.mark.parametrize("layer", [smooth("glm", "plotnine_stat_smooth"), smooth("rlm", formula="y ~ x"),
                                   {"name": "plotnine_geom_point", "params": {"stat": "smooth", "method": "glm"}}])
def test_every_way_to_draw_a_smooth_is_refused(layer):
    with pytest.raises(VisualizationError, match="would ignore the weight"):
        draw_checked(plot([layer]))


def test_loess_and_a_formula_draw_with_the_weight():
    for layer in (smooth("loess"), smooth("lm", formula="y ~ x + I(x**2)")):
        draw_checked(plot([layer]))


def test_loess_leaves_out_the_rows_with_an_empty_weight():
    """The oracle is skmisc's loess on the used rows alone, not plotnine."""
    x = np.arange(1.0, 31)
    y = 2.0 * x + (x * 7) % 11
    w = np.array([np.nan if v % 7 == 0 else 1.0 + v % 3 for v in range(30)])
    keep = ~np.isnan(w)
    frame = pl.DataFrame({"x": x, "y": y, "w": pl.Series([None if np.isnan(v) else v for v in w], dtype=pl.Float64)})
    figure = plot([smooth("loess")], {"x": "x", "y": "y", "weight": "w"}, frame)
    data = built(figure)
    model = loess(x[keep], y[keep], w[keep], span=0.75)
    model.fit()
    expected = model.predict(data["x"].to_numpy(), stderror=True)
    np.testing.assert_allclose(data["y"], expected.values, rtol=1e-9)
    np.testing.assert_allclose(data["ymax"], expected.confidence(alpha=0.05).upper, rtol=1e-9)
    assert data["x"].min() == x[keep].min() and data["x"].max() == x[keep].max()
    [said] = [warning.problem for warning in plot_warnings(figure)]
    assert "5 of 30 rows have no weight in 'w': the loess line" in said and "only over the x values of the other rows" in said


@pytest.mark.parametrize("w, words", [(with_weight(0, 0.0), "1 of 20 rows hold a weight of 0 in 'w'"), (with_weight(0, -1.0), "below 0 or infinite"),
                                      (with_weight(0, float("inf")), "below 0 or infinite"), ([None] * 10 + W[10:], "fewer than 2 values of x")],
                         ids=["zero", "negative", "infinite", "all_empty_group"])
def test_loess_refuses_what_it_cannot_draw_and_never_points_to_auto(w, words):
    with pytest.raises(VisualizationError, match=words) as refusal:
        draw_checked(plot([smooth("loess")], df=table(w)))
    assert "use its default" not in str(refusal.value)


def test_loess_without_a_band_keeps_the_row_of_weight_0():
    """As skmisc (and R's loess) does: the row stays, at weight 0. The oracle is skmisc with that row."""
    x = np.arange(1.0, 21)
    y = 2.0 * x + (x * 7) % 5
    w = np.ones(20)
    w[1] = 0.0
    figure = plot([smooth("loess", se=False)], {"x": "x", "y": "y", "weight": "w"}, pl.DataFrame({"x": x, "y": y, "w": w}))
    data = built(figure)
    model = loess(x, y, w, span=0.75)
    model.fit()
    np.testing.assert_allclose(data["y"], model.predict(data["x"].to_numpy(), stderror=False).values, rtol=1e-9)
    assert "ymin" not in data and not plot_warnings(figure)
    with pytest.raises(VisualizationError, match="write se: false"):
        draw_checked(plot([smooth("loess")], {"x": "x", "y": "y", "weight": "w"}, pl.DataFrame({"x": x, "y": y, "w": w})))


@pytest.mark.parametrize("params, needed", [({}, 8), ({"span": 0.5}, 12), ({"span": 1.0}, 6), ({"method_args": {"degree": 1}}, 7),
                                            ({"se": False}, 6), ({"se": False, "span": 0.5}, 8), ({"se": False, "method_args": {"degree": 1}}, 4)],
                         ids=["default", "span_0_5", "span_1", "degree_1", "no_band", "no_band_span_0_5", "no_band_degree_1"])
def test_too_few_weighted_rows_for_loess_are_said_in_our_words(params, needed):
    """Below the number skmisc stops, or can never end (with a band, 7 rows of this data with the default span do not); from it on it draws."""
    x = np.arange(1.0, 21) ** 1.5   # uneven steps: in even steps the fit without a band often fails at the smallest number
    y = 2.0 * x + (np.arange(1, 21) * 7) % 5

    def with_weighted(count):
        frame = pl.DataFrame({"x": x, "y": y, "w": pl.Series([1.0 + v % 2 if v < count else None for v in range(20)], dtype=pl.Float64)})
        return plot([smooth("loess", **params)], {"x": "x", "y": "y", "weight": "w"}, frame)

    for count in (2, needed - 1):
        with pytest.raises(VisualizationError, match=f"fewer than {needed} rows") as refusal:
            draw_checked(with_weighted(count))
        assert "use its default" not in str(refusal.value)
    draw_checked(with_weighted(needed if params.get("se", True) else needed + 4))   # without a band the smallest number is not enough for all data


def test_leaving_a_row_of_weight_0_out_changes_the_loess_line():
    """Why a weight of 0 is refused for loess and not left out (FOR_EVE: to be chosen)."""
    x = np.arange(1.0, 21)
    y = 2.0 * x + (x * 7) % 5
    w = np.ones(20)
    w[0:2] = 0.0, 1.0
    at = np.linspace(2, 20, 40)
    lines = []
    for keep in (w >= 0, w > 0):
        model = loess(x[keep], y[keep], w[keep], span=0.75, surface="direct")
        model.fit()
        lines.append(model.predict(at, stderror=False).values)
    assert np.max(np.abs(lines[0] - lines[1])) > 0.01


@pytest.mark.parametrize("values, kind", [(["low", "high"] * 10, "text"), (pl.Series(["low", "high"] * 10, dtype=pl.Categorical), "categories")])
@pytest.mark.parametrize("method", ["lm", "loess", "glm"])
def test_a_weight_that_holds_no_numbers_is_named_with_its_type(values, kind, method):
    with pytest.raises(VisualizationError, match=f"the weight 'w' holds {kind}, not numbers"):
        draw_checked(plot([smooth(method)], df=table().with_columns(pl.Series("w", values))))


@pytest.mark.parametrize("layer", [{"name": "plotnine_geom_quantile"}, {"name": "plotnine_stat_quantile"},
                                   {"name": "plotnine_geom_line", "params": {"stat": "quantile"}}])
def test_quantile_lines_with_a_weight_are_refused(layer):
    with pytest.raises(VisualizationError, match="the quantile lines would ignore the weight 'w'"):
        draw_checked(plot([layer]))
    draw_checked(plot([layer], {"x": "x", "y": "y"}))
    recipe = {"analysis_groups": {"g": {"plots": {"p": {"mapping": MAPPING, "layers": [layer]}}}}}
    [found] = [p for p in check_recipe(recipe).problems if p.code == "PS10"]
    assert "quantile lines would ignore the weight 'w'" in found.message


def test_plotnine_still_ignores_the_weight_of_quantile_lines():
    frame = table().to_pandas().iloc[:10]
    lines = [built(ggplot(frame, mapping) + geom_quantile())["y"].to_numpy() for mapping in (aes("x", "y", weight="w"), aes("x", "y"))]
    np.testing.assert_allclose(*lines, err_msg=LOOK_AGAIN)


def test_without_a_weight_every_method_draws():
    mapping = {"x": "x", "y": "y"}
    for method in ("auto", "glm", "lowess", None):
        draw_checked(plot([smooth(method)], mapping))


@pytest.mark.parametrize("w", [with_weight(0, -1.0), with_weight(0, float("inf"))], ids=["negative", "infinite"])
def test_a_weight_that_cannot_be_fitted_is_refused(w):
    with pytest.raises(VisualizationError, match="1 of 20 rows hold a weight in 'w' that is below 0 or infinite"):
        draw_checked(plot([smooth()], df=table(w)))


@pytest.mark.parametrize("w", [[0.0] * 10 + W[10:], [None] * 10 + W[10:], [3.0] + [0.0] * 9 + W[10:]], ids=["all_zero", "all_empty", "one_row"])
def test_a_group_with_no_two_weighted_values_of_x_is_refused(w):
    """plotnine draws a line at 0, a line through one point or stops with an error about an empty array."""
    with pytest.raises(VisualizationError, match="1 of the groups of the trend line have fewer than 2 values of x"):
        draw_checked(plot([smooth()], df=table(w)))


@pytest.mark.parametrize("value", [None, 0.0])
def test_a_row_the_line_is_fitted_without_is_told(value):
    [said] = [warning.problem for warning in plot_warnings(plot([smooth()], df=table(with_weight(3, value))))]
    assert said.removeprefix("Plot 'p': ").startswith("1 of 20 rows have no weight, or a weight of 0, in 'w': the straight trend line is fitted without them.")
    assert "other layers of the plot still show these rows" in said and "whole x range" in said
    assert not plot_warnings(plot([smooth()]))


def test_the_recipe_check_and_the_draw_refuse_the_same_methods():
    for method in (*IGNORES_WEIGHT, *USES_WEIGHT, None):
        recipe = {"analysis_groups": {"g": {"plots": {"p": {"mapping": MAPPING, "layers": [smooth(method)]}}}}}
        found = [p for p in check_recipe(recipe).problems if p.code == "PS10"]
        assert bool(found) == (method is None or method in IGNORES_WEIGHT), method


def test_the_rule_knows_every_layer_that_computes_a_smooth():
    layers = {}
    for name, component in PLOT_COMPONENTS.items():
        figure = ggplot()
        try:
            figure = component(figure, {})
            layers[name] = figure.layers
        except Exception:   # noqa: BLE001 - a component that needs an argument draws no smooth by default
            continue
    found = {name for name, made in layers.items() if any(isinstance(layer.stat, stat_smooth) for layer in made)}
    assert found == {name for name in layers if draws_smooth(name, {})} == {"plotnine_geom_smooth", "plotnine_stat_smooth"}


# -- what plotnine does with a weight (FOR_EVE item 428, part C: look again at every new release) --------------------------------
LOOK_AGAIN = ("plotnine no longer treats a mapped weight as `utils.smooth_weight` says. Read plotnine/stats/smoothers.py, then change the "
              "rule, `false_plot.weigh_the_straight_line`, the help text of the two smooth components and current_limits.md (FOR_EVE item 428).")


def _plotnine_line(method, weighted, **params):
    frame = table().to_pandas().iloc[:10]
    mapping = aes("x", "y", weight="w") if weighted else aes("x", "y")
    return built(ggplot(frame, mapping) + geom_smooth(method=method, **params))["y"].to_numpy()


def test_plotnine_still_ignores_the_weight_of_a_straight_line_without_a_formula():
    for method in STRAIGHT_LINE:
        np.testing.assert_allclose(_plotnine_line(method, True), _plotnine_line(method, False), err_msg=LOOK_AGAIN)
        assert np.max(np.abs(_plotnine_line(method, True, formula="y ~ x") - _plotnine_line(method, False))) > 0.1, LOOK_AGAIN
    assert np.max(np.abs(_plotnine_line("loess", True) - _plotnine_line("loess", False))) > 0.1, LOOK_AGAIN


def test_no_other_method_of_plotnine_began_to_read_a_weight():
    with pytest.raises(Exception, match="Method should be one of") as refusal:
        smoothers.predictdf(None, None, {"method": "no such method"})
    methods = {word.strip("' ") for word in str(refusal.value).split("[")[1].split("]")[0].split(",")}
    assert methods | {"auto"} == set(USES_WEIGHT) | set(IGNORES_WEIGHT), LOOK_AGAIN
    for method in set(IGNORES_WEIGHT) - {"auto"}:
        for function in (method, f"{method}_formula"):
            if hasattr(smoothers, function):
                assert "weight" not in inspect.getsource(getattr(smoothers, function)), f"{function}: {LOOK_AGAIN}"


def test_plotnine_still_chooses_by_the_number_of_rows():
    for rows, chosen in ((999, "loess"), (1000, "glm")):
        stat = stat_smooth()
        stat.setup_params(pd.DataFrame({"x": range(rows), "y": range(rows), "group": [1] * rows}))
        assert stat.params["method"] == chosen, LOOK_AGAIN


def test_the_words_of_the_rule():
    assert ignored_weight_words("lm", "w") is None and ignored_weight_words("no such method", "w") is None
    assert ignored_weight_words(None, "w") == ignored_weight_words("auto", "w")
