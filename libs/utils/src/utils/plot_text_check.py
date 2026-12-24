# engine: python-plotnine (reads the texts that plotnine evaluates: facet formulas and stat functions)
"""The texts of a plot that the check refuses before anything draws them: the ones that would run code, and the ones that would fail or be
misread only when the figure is drawn (PS06, D-0280).

plotnine evaluates three kinds of text that a recipe can write in a layer:
- the `formula` of a smoother or a quantile line (patsy runs it as Python);
- a facet variable (`facets`, `rows`, `cols`) that is not a column: plotnine evaluates it as an expression in its own
  environment (`facet_wrap(facets="len(open('/x').read())")` ran the call);
- the function string of `stat_function`: BLOCKED FOR NOW, any text is refused and nothing evaluates it (D-0274).
Every other text of a layer was tried (a marker file written from inside the text, evidence
`.claude/design/decisions_2026-11-14/evidence/plot_text_code_execution_2026-11-16.md`) and is not evaluated.

Two more texts of a layer are refused here: a `format_string` that is not a number format (`str.format` follows attributes and items), and an
unknown guide name in `plotnine_guides` or `modif_guides`. `guides_block_problems` does the same for the flat `guides:` block of a plot.

`layer_text_problems` is the one check of a layer. The recipe checker calls it without the data (a facet variable must then be
written as a plain column name); the plot factory calls it on every layer with the columns of the data (a facet
variable must then be a column, exactly).

# @deps
# provides: constant:STAT_FUNCTION_TEXT_BLOCKED, constant:STAT_FUNCTION_TEXT_SUGGESTION, function:layer_text_problems, function:guides_block_problems, function:facet_variable_problems, function:facet_variables, function:facet_sides, function:facet_wrap_spec, class:FacetTextError, constant:FACET_PARAMETERS
# consumes: libs/utils/src/utils/formula_check.py (smoother_formula_problems)
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/viz_factory/src/viz_factory/registry.py, libs/viz_factory/src/viz_factory/facets/core.py, libs/utils/tests/test_plot_text_check.py
# doc: .claude/design/recipe_format_spec.md (section 15; check PS06)
# @end_deps
"""
import re
from string import Formatter
from typing import Any, Iterable, List, Optional, Tuple

from utils.component_names import is_family


# One source of the refusal of a function curve written as text (D-0273, D-0274; PROVISIONAL wording, Eve may reword).
# The check and the drawing both read these two names.
STAT_FUNCTION_TEXT_BLOCKED = "A function curve written as text is blocked for now, because it would run text from the recipe as code"
STAT_FUNCTION_TEXT_SUGGESTION = "Suggestion: compute the values in a step of the recipe and draw them with a line layer"

# What a facet variable looks like when the columns are not known: a column name written with letters, digits,
# underscore, space, dot or dash. No bracket, quote or operator: nothing in it can call anything.
_PLAIN_NAME = re.compile(r"^[\w .\-]*$")

FACET_PARAMETERS = ("facets", "rows", "cols")

# A number format of `str.format`: [[fill]align][sign][z][#][0][width][grouping][.precision][type]
_NUMBER_SPEC = re.compile(r"(?:[^{}]?[<>=^])?[+\- ]?z?#?0?\d*[_,]?(?:\.\d+)?[bcdeEfFgGnoxX%]?")
NUMBER_FORMAT_SUGGESTION = 'Suggestion: write a number format such as "{:.1f}" or "n = {:d}"'

# The guide names a recipe can write for an aesthetic in `plotnine_guides` and `modif_guides` (besides false and null).
GUIDE_KIND_VALUES = ("legend", "colorbar", "colourbar", "none")
_GUIDE_COMPONENTS = ("plotnine_guides", "modif_guides")
# The guides of the flat `guides:` block of a plot.
BLOCK_GUIDE_NAMES = ("guide_legend", "guide_colorbar")
_BLOCK_SUGGESTION = ("Suggestion: write guides: {fill: {name: guide_legend or guide_colorbar, ...settings}}, or {fill: none} (or false) "
                     "to hide the legend of an aesthetic")

# (parameter, what happened, suggestion)
TextProblem = Tuple[str, str, str]


def _split(message: str) -> Tuple[str, str]:
    what, _, suggestion = message.partition(". Suggestion: ")
    return what, "Suggestion: " + suggestion.rstrip(".")


def _text_pieces(text: str, known: Optional[set]) -> List[str]:
    """The variables a facet text names: the whole text when it is a column, else its parts around `~` and `+`.

    This is our own reader of a facet formula (`a ~ b`, `~ a + b`). plotnine reads the same text with a pattern that
    stops at the first character that is not a letter, digit or underscore, so `~Collection year` became the column
    `Collection` (found 2026-11-16). The names it returns are exact; they are handed to plotnine as a list.
    """
    if known is not None and text in known:
        return [text]
    return [piece.strip() for side in text.split("~") for piece in side.split("+")]


def _pieces(value: Any, known: Optional[set] = None) -> List[Any]:
    """The variables named by a facet value: a text is read by `_text_pieces`, a list entry is one exact name."""
    if isinstance(value, str):
        return _text_pieces(value, known)
    if value is None:
        return []   # no variable on this side of a grid
    if isinstance(value, (list, tuple)):
        found: List[Any] = []
        for item in value:
            found.extend([item] if isinstance(item, str) else _pieces(item, known))
        return found
    return [value]


def facet_variables(value: Any, columns: Optional[Iterable[str]] = None) -> List[str]:
    """The exact column names a facet value names, in order; `.` and empty parts are no variable."""
    known = None if columns is None else set(columns)
    return [piece for piece in _pieces(value, known) if piece not in ("", ".")]


def facet_sides(text: str, columns: Optional[Iterable[str]] = None) -> Tuple[List[str], List[str]]:
    """(rows, columns) of a `facet_grid` formula text: `a + b ~ c` gives (['a', 'b'], ['c']); no `~` means rows only.

    Raises ValueError when the text holds more than one `~`.
    """
    known = None if columns is None else set(columns)
    if known is not None and text in known:
        return [text], []
    parts = text.split("~")
    if len(parts) > 2:
        raise ValueError("a facet formula has one ~, as in rows ~ columns")
    sides = [[piece.strip() for piece in part.split("+") if piece.strip() not in ("", ".")] for part in parts]
    return sides[0], (sides[1] if len(sides) == 2 else [])


class FacetTextError(ValueError):
    """A facet text that cannot be read; `what` says what happened, `suggestion` starts with `Suggestion:`."""

    def __init__(self, what: str, suggestion: str):
        super().__init__(what)
        self.what = what
        self.suggestion = suggestion


def facet_wrap_spec(spec: dict, columns: Optional[Iterable[str]] = None) -> dict:
    """A copy of the parameters of `facet_wrap` with `facets` as a list of exact column names (never as text).

    plotnine cut a text such as `~Collection year` at the space and faceted by `Collection`. Raises `FacetTextError`
    for a formula with a variable on the left of the `~` (facet_wrap takes `~ a + b`).
    """
    if spec.get("facets") is None:
        return dict(spec)
    text = spec["facets"]
    known = None if columns is None else set(columns)
    if isinstance(text, str) and "~" in text and not (known is not None and text in known):
        if text.partition("~")[0].strip() not in ("", "."):
            raise FacetTextError(f"facet_wrap reads `~ a + b`, with nothing on the left of the ~, and the text is {text!r}",
                                 "Suggestion: write the variables on the right of the ~ (~ a + b), or use facet_grid for rows ~ columns")
    return {**spec, "facets": facet_variables(text, columns)}


def facet_variable_problems(value: Any, columns: Optional[Iterable[str]] = None) -> List[str]:
    """The parts of a facet value that are not allowed: each is the text of a variable that is not a column."""
    known = None if columns is None else set(columns)
    refused = []
    for piece in _pieces(value, known):
        if not isinstance(piece, str):
            refused.append(repr(piece))
        elif piece in ("", "."):
            continue
        elif known is not None:
            if piece not in known:
                refused.append(piece)
        elif not _PLAIN_NAME.match(piece):
            refused.append(piece)
    return refused


def _is_number_format(text: Any) -> bool:
    """True when `text` only formats the value as a number: each field is the value itself (empty or 0), without conversion, with a
    format of the number mini-language."""
    if not isinstance(text, str):
        return False
    try:
        fields = list(Formatter().parse(text))
    except ValueError:
        return False
    return all(field is None or (field in ("", "0") and conversion is None and _NUMBER_SPEC.fullmatch(spec))
               for _literal, field, spec, conversion in fields)


def guides_block_problems(block: Any) -> List[Tuple[str, str]]:
    """(what happened, suggestion) for every entry of a plot's `guides:` block that names no guide; empty when none.

    An entry is `none` or false (hide) or the settings of a guide, with `name` one of `BLOCK_GUIDE_NAMES` (a legend without it).
    """
    if block is None:
        return []
    if not isinstance(block, dict):
        return [(f"guides: {block!r} is not a mapping of aesthetics to guides.", _BLOCK_SUGGESTION)]
    problems = []
    for aesthetic, guide in block.items():
        if isinstance(guide, dict):
            name = guide.get("name", "guide_legend")
            if name not in BLOCK_GUIDE_NAMES:
                problems.append((f"guides.{aesthetic}: {name!r} is not a guide.", _BLOCK_SUGGESTION))
        elif guide is not False and guide != "none" and guide is not None:
            problems.append((f"guides.{aesthetic}: {guide!r} is not a guide.", _BLOCK_SUGGESTION))
    return problems


def layer_text_problems(component: str, params: Any, columns: Optional[Iterable[str]] = None) -> List[TextProblem]:
    """Every text of a layer that the check refuses; empty when none.

    `component` is the plot component name, `params` the layer's parameters, `columns` the columns of the plot's data
    (None when they are not known, as in the recipe checker).
    """
    if not isinstance(params, dict):
        return []
    problems: List[TextProblem] = []
    if "formula" in params:
        # imported here: formula_check imports Polars, and the recipe graph and the lineage walk read the facet functions of this
        # module and must import no Polars (test_L076); only a smoother formula needs it
        from utils.formula_check import smoother_formula_problems
        for message in smoother_formula_problems(params["formula"]):
            what, suggestion = _split(message)
            problems.append(("formula", f"the formula {params['formula']!r} is refused: {what}" if isinstance(params["formula"], str)
                             else f"the formula is refused: {what}", suggestion))
    if is_family(component, "facet"):
        column_list = None if columns is None else list(columns)
        for key in FACET_PARAMETERS:
            if key not in params:
                continue
            refused = facet_variable_problems(params[key], column_list)
            if refused:
                shown = ", ".join(repr(r) for r in refused)
                what = (f"the facet variable {shown} in '{key}' is not a column of the data" if column_list is not None
                        else f"the facet variable {shown} in '{key}' is not a plain column name")
                suggestion = ("Suggestion: write a column of the data" + (": " + ", ".join(column_list[:12]) + (", ..." if len(column_list) > 12 else "")
                              if column_list is not None else " (letters, digits, underscore, space, dot or dash)")
                              + "; to facet by a computed value, add a recipe step that makes the column first")
                problems.append((key, what, suggestion))
    if params.get("format_string") is not None and not _is_number_format(params["format_string"]):
        problems.append(("format_string", f"format_string {params['format_string']!r} is refused: only a number format is allowed",
                         NUMBER_FORMAT_SUGGESTION))
    if component in _GUIDE_COMPONENTS:
        for aesthetic, value in params.items():
            if value is None or value is False or (isinstance(value, str) and value in GUIDE_KIND_VALUES):
                continue
            problems.append((aesthetic, f"{value!r} is not a guide (given for {aesthetic})",
                             "Suggestion: write one of " + ", ".join(GUIDE_KIND_VALUES)))
    # The component itself, or any layer that names the stat (plotnine takes `stat_function` and `function`).
    names_stat = component == "modif_stat_function" or (isinstance(params.get("stat"), str)
                                                  and params["stat"].strip() in ("stat_function", "function"))
    if names_stat and isinstance(params.get("fun"), str):
        problems.append(("fun", STAT_FUNCTION_TEXT_BLOCKED, STAT_FUNCTION_TEXT_SUGGESTION))
    return problems
