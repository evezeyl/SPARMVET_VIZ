# engine: python-polars (the recipe checker; holds a Polars type check and a Polars row-order rule)
"""`check_recipe`: the one function that judges a recipe in format version 1 (spec sections 3 to 11).

Pure: it reads the recipe (a dictionary) and the data of the specification file `recipe_spec.yaml`, and never the data
files, the registries or the disk. What it cannot know it is given:
- `catalogs`: the registries as plain data (`actions`: name -> ui_schema, `components`: name -> allowed argument names or
  None for free-form, `themes`: a set of names, `component_kinds`: component name -> exact, modified or own, what it is to
  plotnine, named in the messages about its arguments; `component_refused`: name -> {parameter: (why, fix)}, never writable). Without them the checks of actions and components are not run, and
  `coverage` says so. `action_engines` and `component_engines` (name -> engine, the `engine` field of every registry entry,
  D-0238) let it refuse a step or a layer written in a block of another engine (EN02); without them `coverage` lacks `engines`;
- `graph`: an object with `columns_of(dataset_id)` (the columns of a table after its tier 1), for the checks of columns
  per node (J08, X7); without it they are not run;
- `bundle_dir`: the folder of a gallery example, for its companion files (GP05).
A recipe names no data file (W5, D-0967): a `source.path` is refused (S05); the data files of a template are named in its example-data file
(`utils.example_data`, D-1022), where the path check PA01 applies.
The caller reads `result.coverage` and asserts it when it must have every check (HOME's load gate does).

Every problem has a permanent code (the catalogue of spec section 11), a severity (E error, A advice), a path in the
recipe, what is wrong and the fix, in the message style of spec P5.

The `from:` form (FROM-KEYWORD-FORMAT, study `.claude/design/studies/from_keyword_2026-12/DESIGN.md` sections 3 and 6): a joined
table lists what it reads in `from:` (the first is the base, D-1454), a table's `tier2:` and `tier3:` hold named places (D-1452, D-1455,
D-1470), and a plot reads one place by its `from:` and holds no steps (D-1425, D-1426). Codes F01 to F09 judge it, and F12 the place "steps for this plot", which only the audit writes (D-1612); the form before it is
refused with F02 (old keys) and F06 (a plot that holds steps). F10 is built (D-1515: a source table writes no `from:`); F11 is a proposal and is not built.

# @deps
# provides: function:check_recipe, function:spec, function:plot_keys, function:actions_at, function:step_place_problems, function:engine_problems, class:Problem, class:Result, constant:RECIPE_ID_FORM, constant:NAME_RULE_CODES, constant:AU05_TEXT, constant:AU05_FIX
# consumes: libs/utils/src/utils/portable_names.py (id_problem, is_snake, collision_groups, IdForm: N01, N02, P03, I04), libs/utils/src/utils/id_completion.py (completion_problems: E04 to E07), libs/utils/src/utils/recipe_spec.yaml, libs/utils/src/utils/engines.py, libs/utils/src/utils/action_names.py, libs/utils/src/utils/ui_schema.py, libs/utils/src/utils/formula_check.py, libs/utils/src/utils/plot_text_check.py, libs/utils/src/utils/polars_types.py, libs/utils/src/utils/filter_values.py, libs/utils/src/utils/recipe_tiers.py, libs/utils/src/utils/fix_text.py (split_fix, with_fix), libs/utils/src/utils/key_drop.py (DropGate: the key-drop rule of an audit step, ST08)
# consumed_by: libs/blueprint_arch/src/blueprint_arch/draft_session.py (RECIPE_ID_FORM), libs/utils/src/utils/recipe_loader.py, libs/utils/src/utils/recipe_forms.py, libs/utils/src/utils/recipe_factory.py, libs/utils/src/utils/recipe_migration.py, libs/utils/src/utils/strict_form_migration.py, libs/ingestion/src/ingestion/declared.py, libs/viz_gallery/src/viz_gallery/gallery_manager.py, libs/viz_gallery/src/viz_gallery/example_recipe.py, libs/viz_gallery/src/viz_gallery/taxonomy.py, assets/scripts/create_data_analysis_recipe.py, libs/utils/tests/test_recipe_check.py
# doc: .claude/design/recipe_format_spec.md (sections 3 to 11, 14; S12), .claude/design/studies/from_keyword_2026-12/DESIGN.md (sections 3, 6: the codes F01 to F09)
# @end_deps
"""
import difflib
import re
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import resources
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

import polars as pl
import yaml

from utils import action_names, recipe_tiers, step_effects
from utils.entity_words import entity_words
from utils.action_names import TIER1_ONLY
from utils.plot_settings import setting_advices
from utils.scale_labels import label_list_refusal
from utils.axis_zoom import zoom_refusals
from utils.component_names import is_family, old_name_sentence, plotnine_name_of, scale_aesthetic
from utils.plot_looks import unshown_looks
from utils.list_params import text_for_list
from utils.random_layers import SEED_WORDS, is_random_layer, is_seed_value, position_of, unseeded_exact
from utils.weight_use import ignored_weights, statistic_of
from utils.smooth_weight import draws_quantile, draws_smooth, ignored_weight_words, quantile_weight_words
from utils.engines import ENGINES
from utils.filter_values import FilterValueError, check_filter, reversed_range
from utils.fix_text import split_fix, with_fix
from utils.formula_check import LOOSE_CHANGE_FIX, LOOSE_CHANGE_WHAT, cast_problems, exponent_columns, formula_problems, integer_casts, quantiles_without_interpolation, text_cast_message, written_ranges
from utils.plot_text_check import facet_variable_problems, layer_text_problems
from utils import audit_place_id, id_completion, join_keys, key_drop, portable_names
from utils.action_names import AUDIT_ACTIONS
from utils.polars_types import FORMAT_EXAMPLES, PARAMETER_KEYS, columns_named, decimal_cast_refusal, decimal_problem, dtype_with_parameters, format_problem, is_cast_type, is_dtype_name, text_dtype_names
from utils.step_values import column_value_problems, filter_formula_text, formula_text_problems
from utils.recipe_uses import RecipeUses
from utils.step_texts import COLUMN_TEXTS, FIELD_TEXT, STEP_WORD_KEYS, TEXT_KEYS
from utils.ui_schema import STEP_KEYS, step_problems
from utils.plot_text_check import guides_block_problems

# Tier-1 actions that only remove or reorder rows: they cannot change the columns or their types (exact names).
JOIN_KEEPS_COLUMNS = join_keys.JOIN_KEEPS_COLUMNS

# Steps whose `maintain_order` says whether the order of the rows is fixed (ST13).
_ORDER_STEPS = frozenset({action_names.SORT, action_names.UNIQUE, action_names.GROUP_BY, action_names.JOIN})

# The declared types that hold whole numbers (ST17).
WHOLE_NUMBER_TYPES = frozenset({"Int8", "Int16", "Int32", "Int64", "Int128", "UInt8", "UInt16", "UInt32", "UInt64"})

_SUM_OF_COLUMN = re.compile(r"pl\.col\(\s*['\"]([^'\"]+)['\"]\s*\)\.sum\(\)")

PROFILES = ("run", "build", "gallery", "audit")

# AU05 (D-1290; PROVISIONAL words): an audit recipe, the audit steps and `info.audit_of` live inside a session only
AU05_TEXT = "{what}, and a recipe with audit steps exists only inside a session (its working copy, a restore or an import), never in the recipes folder or in BLUEPRINT"
AU05_FIX = "remove it: the app writes audit steps and info.audit_of, in the session, and you do not"
# What an id may be (D-1279, D-1286): the portable set, Latin letters with or without accents (the Nordic ones included), digits, underscore, hyphen; `utils.portable_names` is the one place.
# A recipe id starts with a letter or a digit and is the file name; a plot id starts with a letter and holds small letters, digits, underscores and hyphens (D-1344).
_RECIPE_ID = portable_names.IdForm()
NAME_RULE_CODES = ("F09", "AU05", "N01", "N02")      # the checks of the name rules for an id: told here, read by BLUEPRINT's rename (`recipe_branch`) through this name, so that a code is written in one file
RECIPE_ID_FORM = _RECIPE_ID      # the form of a recipe id (Latin letters, digits, underscore, hyphen): one place, read by the BLUEPRINT draft session too
_TIER1_ONLY_DEFAULT = TIER1_ONLY
# What Polars does when a recipe writes no interpolation (ST30; PROVISIONAL words; the numbers are tested against Polars)
QUANTILE_DEFAULT = ("Polars then takes one of the values ('nearest'), which can differ from what you expect with few values: for 1, 2, 3, 4, 5, 6 the "
                    "quantile 0.25 is 2.0, and 2.25 with 'linear', the usual way of numpy and pandas.")


def _formula_texts(step: dict, schema: dict) -> List[Tuple[str, List[str]]]:
    """(parameter, its formula texts) of a step: a parameter whose schema says `widget: expression` (one text) or `value_widget: expression` (the values of a mapping, the items of a list)."""
    found: List[Tuple[str, List[str]]] = []
    for name, definition in schema.get("params", {}).items():
        value = step.get(name)
        if value is None:
            continue
        if definition.get("widget") == "expression" and isinstance(value, str):
            found.append((name, [value]))
        elif definition.get("value_widget") == "expression" and definition.get("widget") == "mapping" and isinstance(value, dict):
            found.append((name, [v for v in value.values() if isinstance(v, str)]))
        elif definition.get("value_widget") == "expression" and definition.get("widget") == "list" and isinstance(value, list):
            found.append((name, [v for v in value if isinstance(v, str)]))
    return found


def old_type_word_fix(word: Any) -> Optional[str]:
    """What to write for an old type word (the three suggestions, or the one replacement), None when `word` is not one. The field check, the cast
    check, the action and the reader say it from here."""
    if not isinstance(word, str):
        return None
    advice = spec().get("type_suggestions", {}).get(word.lower())
    if advice:
        return " ".join(advice)
    new = spec().get("renamed_types", {}).get(word.lower())
    return f"write {new}" if new else None


def cast_type_refusal(dtype: Any) -> Tuple[str, str]:
    """(what is wrong, what to write) for a type of a polars_cast step that the step cannot give (ST28 and the run; `utils.polars_types.is_cast_type`)."""
    declare = ("declare the column as Enum with `categories:` in input_fields, or write a polars_with_columns step such as "
               "pl.col('a').cast(pl.Enum(['low', 'high'])).")
    if dtype == "Enum":
        return "polars_cast cannot give 'Enum': the step has no place for its categories", declare
    write = "write one of " + ", ".join(name for name in text_dtype_names() if is_cast_type(name))
    if is_dtype_name(dtype):
        return f"polars_cast cannot give {dtype!r}: the step holds the name of a type only", write
    fix = old_type_word_fix(dtype)
    if fix is None:
        fix = write
    elif "Enum" in fix:
        fix += " polars_cast has no place for `categories:`: " + declare
    return f"{dtype!r} is not a Polars dtype", fix


def _declared_dtype(field: Any) -> Optional[Any]:
    """The Polars dtype a field declares (type and its parameters), None when it cannot be read (the field checks report it)."""
    if not isinstance(field, dict) or not isinstance(field.get("type"), str):
        return None
    try:
        return dtype_with_parameters(field["type"], field)
    except Exception:  # unknown dtype name or missing parameters: FD02 and FD05 report them
        return None


@lru_cache(maxsize=1)
def spec() -> dict:
    """The recipe format as data (the packaged file `recipe_spec.yaml`, plus the engine names of `utils.engines`)."""
    data = yaml.safe_load(resources.files("utils").joinpath("recipe_spec.yaml").read_text(encoding="utf-8"))
    data["engines"] = {key: list(names) for key, names in ENGINES.items()}  # one source: utils/engines.py (ADR-106 V8)
    return data


def plot_defaults_keys() -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """`(allowed keys, removed keys)` of `plot_defaults`, read from the specification.

    The plot library reads its list from here, so the checker and the library cannot disagree on what `plot_defaults` may
    hold (D-0220, D-0242).
    """
    data = spec()
    return tuple(data["elements"]["plot_defaults"]["optional"]), tuple(data["removed"]["plot_defaults"])


def plot_keys() -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """`(entry keys, content keys)` of a plot entry, read from the specification (`elements.plot`).

    The entry keys (`ui_label`, `description`, `why`, `comment`, `taxonomy`, `plot_engine`, `from`) belong to the app;
    the content keys (`mapping`, `layers`, `theme`, ...) are what the plot library draws from. The plot
    library reads the two lists from here, so the checker and the library cannot disagree on what an entry may hold.
    """
    plot = spec()["elements"]["plot"]
    entry = tuple(plot["entry_keys"])
    content = tuple(key for key in [*plot["required"], *plot["optional"]] if key not in entry)
    return entry, content


def engine_problems(kind: str, name: Any, wanted: Any, catalogs: Optional[dict], what: str) -> List[Tuple[str, str, str]]:
    """`(code, message, fix)` of EN02 (a step or a layer written in a block of another engine) and EN03 (the registry gives no engine for a
    registered name), for the `kind` 'action' or 'component' named `name` in a block whose engine is `wanted`.

    Nothing is said when the catalogues give no engine table (the coverage then lacks `engines`), when the name is not registered (ST02 and
    PS04 report that), or when the block names no engine (T04 reports it).
    """
    table = (catalogs or {}).get(f"{kind}_engines")
    if table is None or not isinstance(wanted, str) or not isinstance(name, str):
        return []  # a block engine that is not text has its one message (T06)
    # PROVISIONAL (no decision names it; it follows the plain-message rule): a block whose engine is not an engine of this
    # app at all already has its one real message (T06). An EN02 per step or layer would compare with an engine that cannot
    # run here, so there is nothing true to compare, and it hid the T06 among dozens of lines. A plot engine written in a
    # data slot (or the reverse) is an engine of the app: it keeps its EN02.
    if wanted not in {engine for names in spec()["engines"].values() for engine in names}:
        return []
    registry = (catalogs or {}).get(f"{kind}s")
    if name not in table:
        if registry is not None and name in registry:
            return [("EN03", f"the registry gives no engine for the {what} {name!r}, so the check cannot tell which engine runs it. "
                     "This is a fault of the app, not of the recipe.", "Report it: every registered action and component carries an engine.")]
        return []
    if table[name] != wanted:
        return [("EN02", f"the {what} {name!r} belongs to the engine {table[name]}, but this block is written for the engine {wanted}",
                 f"move it to a block of the engine {table[name]}, or write the engine of this block as {table[name]}")]
    return []


def step_place_problems(action: Any, tier: str, engine: Any, catalogs: Optional[dict]) -> List[Tuple[str, str, str]]:
    """`(code, message, fix)` of the problems of an action at a place: ST05 (an action of tier 1 only, written in tier 2 or 3), then EN03 and EN02
    (the engine of the action against `engine`, the engine of the block). The checker's rule of where a step may go (D-1140: the checker is the
    only judge); `actions_at` reads the same function, so the actions a form offers are the ones the check accepts there."""
    found: List[Tuple[str, str, str]] = []
    tier1_only = (catalogs or {}).get("tier1_only", _TIER1_ONLY_DEFAULT)
    if tier in ("tier2", "tier3") and isinstance(action, str) and action in tier1_only:
        found.append(("ST05", f"{action} is only allowed in tier1", "move it to tier1"))
    found.extend(engine_problems("action", action, engine, catalogs, "step"))
    return found


def actions_at(tier: str, engine: Any, catalogs: dict) -> Tuple[str, ...]:
    """The registered actions the check accepts at a place: tier `tier` (`tier1`, `tier2`, `tier3`) of a block whose engine is `engine`, in the
    order of the registry (`catalogs['actions']`, the catalogues the checker gets: an engine brings its own actions, D-1198).

    One rule with the checker (`step_place_problems`, D-1140): nothing here reads the registry's own hints of where an action belongs. Raises
    ValueError for a tier that is not a tier of the format and when the catalogues hold no actions (nothing could be offered truthfully).
    """
    tiers = {name for names in spec()["elements"]["tiers"].values() for name in names}
    if tier not in tiers:
        raise ValueError(f"{tier!r} is not a tier of the recipe format (the tiers: {', '.join(sorted(tiers))})")
    actions = (catalogs or {}).get("actions")
    if actions is None:
        raise ValueError("the catalogues hold no actions: the actions of a place come from the registry the checker reads")
    return tuple(name for name in actions if not step_place_problems(name, tier, engine, catalogs))


def _plotnine_note(name: str, kinds: dict) -> str:
    """What a plot component is to plotnine (ADR-106 V1), added to a message about its arguments so the maker knows where to look."""
    kind = kinds.get(name)
    name = plotnine_name_of(name)   # plotnine's own name of the object, not the prefixed name of the component
    if kind == "exact":
        return f" (exactly plotnine's {name}: its arguments are plotnine's)"
    if kind == "modified":
        return f" (changes plotnine's {name}: read its description for what is different)"
    if kind == "own":
        return " (is not in plotnine: read its description for its arguments)"
    return ""


def _fixed_axes(name: str, params: dict) -> list:
    """(argument, "limits" or "zoom", axis, value) of each number that a layer writes as an end of the x or y axis. A list of categories or dates is none, and so are the limits of a range that has a meaning."""
    if plotnine_name_of(name) == "lims":
        found = [(key, "limits", key) for key in ("x", "y")]
    elif scale_aesthetic(name) in ("x", "y"):
        found = [("limits", "limits", scale_aesthetic(name))]
    elif is_family(name, "coord"):
        found = [(f"{axis}lim", "zoom", axis) for axis in ("x", "y")]
    else:
        return []
    written = [(key, kind, axis, params[key]) for key, kind, axis in found if isinstance(params.get(key), (list, tuple)) and len(params[key]) == 2]
    return [(key, kind, axis, ends) for key, kind, axis, ends in written if any(isinstance(end, (int, float)) and not isinstance(end, bool) for end in ends)
            and not (kind == "limits" and tuple(ends) in _RANGES_WITH_A_MEANING)]


_RANGES_WITH_A_MEANING = ((0, 1), (0, 100), (-1, 1))   # a share, a percentage, a correlation: such limits get no advice (FOR_EVE item 484)


def _fixed_axis_words(kind: str, axis: str, ends) -> tuple:
    """(what the numbers do, the suggestion) for one axis. An axis with one free end is no complaint: it follows the data there. PROVISIONAL words."""
    first, last = ("bottom", "top") if axis == "y" else ("left end", "right end")
    if kind == "zoom":
        shown = f"from {ends[0]} to {ends[1]}" if None not in ends else f"from {ends[0]}" if ends[1] is None else f"up to {ends[1]}"
        return (f"The plot is a zoom: it shows the {axis} axis {shown}. What lies outside is not seen, and a bar can be cut without a sign.",
                "Suggestion: say in the subtitle that the figure is a zoom, or leave the limits out.")
    lost = "Data past a limit make the app refuse the plot when a bar, a calculated shape (boxplot, mean, smooth line) or a shape with a size (area, tile, error bar) loses them, and a point past it is not drawn."
    if None in ends:
        what = f"The {axis} axis starts at {ends[0]}; its {last} follows the data." if ends[1] is None else f"The {axis} axis ends at {ends[1]}; its {first} follows the data."
        return (what if 0 in ends else f"{what} {lost}"), ""
    return (f"The {axis} axis is fixed from {ends[0]} to {ends[1]}, whatever the data are. {lost}",
            "Suggestion: leave the limits out, so that the axis follows the data, unless the range itself has a meaning (0 to 100 for a percentage).")


_UNEVEN_AXES = ("log10", "log2", "log", "log1p", "sqrt", "pseudo_log", "symlog", "reciprocal", "exp")   # the same step in the data is not the same length everywhere
_BARS = ("geom_bar", "geom_col", "geom_histogram", "stat_count", "stat_bin")
_AREAS = ("geom_area", "geom_density", "geom_ribbon", "stat_density")


def _bars_on_an_uneven_axis(layers: list, mapping: Any) -> list:
    """(number of the layer, what it does, the suggestion) of each layer with bars or a stack, when the y axis of the plot does not keep lengths (PS08; FOR_EVE item 485; PROVISIONAL words)."""
    named = [(index, plotnine_name_of(one["name"]), one["params"] if isinstance(one.get("params"), dict) else {}) for index, one in enumerate(layers, start=1)
             if isinstance(one, dict) and isinstance(one.get("name"), str)]
    axis = next((kind for _, name, params in named
                 for kind in ((params.get("y"),) if name == "coord_trans" else (params.get("trans"), name.split("_", 2)[-1]) if scale_aesthetic(name) == "y" else ())
                 if kind in _UNEVEN_AXES), None)
    in_logarithm = axis in ("log10", "log2", "log")
    from_0 = in_logarithm and any(name == "coord_trans" and params.get("y") == axis for _, name, params in named)   # a bar starts at 0, which this coordinate has no place for
    found: list = []
    for place, (index, name, params) in enumerate(named if axis else []):
        if name not in _BARS + _AREAS:
            continue
        position = position_of(params) or ("position_stack" if name in (*_BARS, "geom_area") else None)   # plotnine's own position when the recipe writes none
        for _, after, _ in named[place + 1:]:   # a position layer moves the layer before it
            if is_family(after, "geom", "stat"):
                break
            position = after if is_family(after, "position") else position
        own = params.get("mapping")
        maps = {**(mapping if isinstance(mapping, dict) else {}), **(own if isinstance(own, dict) else {})}
        stacked = position in ("position_stack", "position_fill") and any(maps.get(key) not in (None, maps.get("x")) for key in ("fill", "color", "colour", "group"))
        marks = [] if maps.get("y") is None else ["draw points"] if name in _BARS else ["draw a line for each group (plotnine_geom_line" + (", with `color` in the place of `fill`)" if maps.get("fill") is not None else ")")]   # no column holds a number that a statistic makes
        if stacked:
            ways = (["draw bars side by side (`position: dodge`)"] if name in _BARS and not from_0 else []) + marks
            found.append((index, f"This layer is a stack on a {axis} axis: a stack adds up lengths, which this axis does not keep. The app refuses the plot when two pieces lie on one another.",
                          "Suggestion: " + ", ".join([*ways, "or use a plain axis for the stack." if ways else "use a plain axis for the stack."])))
        elif name in _BARS:
            starts = "" if not in_logarithm else ", and the app refuses the plot: a bar starts at 0, which plotnine_coord_trans has no place for here." if from_0 else ", and the bar starts at 1 and not at 0."
            found.append((index, f"On a {axis} axis the length of a bar does not show its value{starts or '.'}",
                          "Suggestion: " + ", ".join([*marks, "or use a plain axis for the bars." if marks else "use a plain axis for the bars."])))
    return found


@dataclass(frozen=True)
class Problem:
    code: str
    severity: str  # "E" or "A"
    path: str
    message: str
    fix: str = ""

    def text(self, recipe: str = "") -> str:
        """`recipe : path : what is wrong. Fix: what to write.` (spec P5)."""
        head = " : ".join(part for part in (recipe, self.path) if part)
        body = with_fix(self.message, self.fix)
        return f"{head} : [{self.code}] {body}" if head else f"[{self.code}] {body}"


@dataclass
class Result:
    problems: List[Problem] = field(default_factory=list)
    coverage: Set[str] = field(default_factory=set)

    @property
    def errors(self) -> List[Problem]:
        return [p for p in self.problems if p.severity == "E"]

    @property
    def advices(self) -> List[Problem]:
        return [p for p in self.problems if p.severity == "A"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def codes(self) -> List[str]:
        return [p.code for p in self.problems]


class _Check:
    def __init__(self, raw, profile, file_stem, catalogs, graph, bundle_dir, plans=None, home_gate=False) -> None:
        self.raw = raw
        # `plot_defaults: random_state` written (any value: a wrong one is told once, PD01) counts as the seed of the exact random layers
        defaults = raw.get("plot_defaults") if isinstance(raw, dict) else None
        self.recipe_seed_written = isinstance(defaults, dict) and "random_state" in defaults
        self.plans = plans   # the engine's plan book of the recipe without its audit steps, for the rule of a key drop of an audit step (None: the names the recipe declares)
        self._drop_gate: Optional[key_drop.DropGate] = None   # built on the first audit drop
        self.home_gate = home_gate   # the rules of HOME's gate only (S11); the generic check, BLUEPRINT and the writers leave it off
        self.profile = profile
        self.file_stem = file_stem
        self.catalogs = catalogs
        self.graph = graph
        self.bundle_dir = bundle_dir
        self.result = Result(coverage={"structure"})
        self.refused_zooms: set = set()   # the places of the zooms refused (`zoom`)
        self.spec = spec()
        self.schema_ids: Set[str] = set()
        self.join_ids: Set[str] = set()
        self.data_schema_ids: Set[str] = set()
        self.schema_bodies: Dict[str, Any] = {}
        self.audit_ids: Dict[str, str] = {}   # {audit id: where it stands}: an audit id is used once in the whole recipe
        # The places a `from:` may name (one name space, D-1463), read before the checks: {id: kind} (table, join, t2, t3, ps), {id: its table}, {id: its path},
        # {table: its named T2s}, and every (id, path) written, for the ids written twice (N02).
        self.place_kind: Dict[str, str] = {}
        self.place_table: Dict[str, str] = {}
        self.place_path: Dict[str, str] = {}
        self.named_t2_of: Dict[str, List[str]] = {}
        self.place_written: List[Tuple[str, str, str]] = []

    # -- helpers
    def is_audit_recipe(self) -> bool:
        """True in the profile `audit` only (D-1290, refining D-0354): an audit recipe exists inside a session (the working copy, a restore, an import), never in the recipes folder
        (profile `run`) or in BLUEPRINT (profile `build`). A recipe of `run` or `build` that holds an audit step or names an original in `info.audit_of` is refused (AU05)."""
        return self.profile == "audit"

    def add(self, code: str, path: str, message: str, fix: str = "", severity: str = "E") -> None:
        self.result.problems.append(Problem(code, severity, path, message, fix))

    def unknown_keys(self, element: str, mapping: dict, path: str, code: str, shape_codes: Optional[dict] = None,
                     skip: Iterable[str] = ()) -> None:
        wanted = self.spec["elements"][element]
        known = set(wanted["required"]) | set(wanted["optional"])
        renamed = self.spec["renamed"].get(element, {})
        old_shapes = self.spec["old_shapes"].get(element, {})
        for key in mapping:
            if key in known or key in skip:
                continue
            if key in old_shapes:
                self.add((shape_codes or {}).get(key, code), f"{path}.{key}" if path else str(key), f"{key} is not a key of this element any more (the form of the recipe changed)",
                         old_shapes[key])
            elif key in renamed:
                self.add(code, f"{path}.{key}" if path else str(key), f"{key} is not a key of this element", f"{renamed[key]}")
            else:
                close = difflib.get_close_matches(str(key), list(known), n=1, cutoff=0.6)
                fix = f"write {close[0]}" if close else "remove it, or write one of " + ", ".join(sorted(known))
                self.add(code, f"{path}.{key}" if path else str(key), f"{key} is not a key of this element", fix)

    def from_form_keys(self, element: str, mapping: dict, path: str, context: Dict[str, str]) -> Set[str]:
        """F02 and F06: the keys of the form before `from:` (`from_forms` of the specification: `ingredients`, `target_dataset`, `reads`, a plot's `tier3` and
        `steps`), each refused with what to write now. Returns the keys the specification lists, which `unknown_keys` then skips."""
        forms = self.spec["from_forms"].get(element, {})
        for key, rule in forms.items():
            if key in mapping:
                words = {**context, "value": _shown_value(mapping[key])}
                self.add(rule["code"], f"{path}.{key}", rule["text"].format(**words), rule["fix"].format(**words))
        return set(forms)

    def required_keys(self, element: str, mapping: dict, path: str, code: str) -> None:
        for key in self.spec["elements"][element]["required"]:
            if key not in mapping:
                self.add(code, path, f"{key} is required", f"add {key}")

    # -- the whole recipe
    def run(self) -> Result:
        raw = self.raw
        if not isinstance(raw, dict):
            self.add("T01", "", "the recipe is not a mapping", "a recipe is a YAML mapping of keys")
            return self.result
        self.top_level(raw)
        self.version(raw)
        self.engines(raw)
        self.info(raw.get("info"))
        self.entity(raw)
        self.index_places(raw)
        self.schemas(raw)
        self.completion(raw)
        self.joins(raw)
        self.from_cycles(raw)
        self.tier2_unseen_by_joins(raw)
        if self.home_gate:
            self.metadata_unused_rule(raw)
        self.groups(raw)
        self.id_names(raw)
        self.plot_defaults(raw)
        self.column_text_advice(raw)
        # the advice about a zoom says nothing next to its refusal
        self.result.problems = [p for p in self.result.problems if not (p.code == "PS07" and p.path in self.refused_zooms)]
        if self.profile == "gallery":
            self.gallery(raw)
        self.result.coverage.add("actions") if self.catalogs and "actions" in self.catalogs else None
        if self.catalogs and "components" in self.catalogs:
            self.result.coverage.add("components")
        if self.catalogs and "action_engines" in self.catalogs and "component_engines" in self.catalogs:
            self.result.coverage.add("engines")
        if self.graph is not None:
            self.result.coverage.add("columns")
        return self.result

    def top_level(self, raw: dict) -> None:
        for key in raw:
            if key == "plots":
                self.add("T08", "plots", "a root-level plots key is not allowed", self.spec["renamed"]["top"]["plots"])
        self.unknown_keys("top", {k: v for k, v in raw.items() if k != "plots"}, "", "T03")
        for key in self.spec["elements"]["top"]["required"]:
            if key not in raw and key != "spec_version":
                self.add("T04", key, f"{key} is required", f"add {key}")
        # compared in NFC: a macOS file name can arrive in the other Unicode form than the `id:` typed in the file (D-1283, D-1286); the id is kept as written
        if self.file_stem is not None and isinstance(raw.get("id"), str) and portable_names.nfc(raw["id"]) != portable_names.nfc(self.file_stem):
            self.add("T05", "id", f"id is {raw['id']!r} but the file is {self.file_stem!r}", f"write id: {self.file_stem}")

    def version(self, raw: dict) -> None:
        current = self.spec["format_version"]
        if "spec_version" not in raw:
            self.add("V01", "spec_version", "this recipe is in the old format 0", f"write the recipe in the current form: spec_version: {current} at the top, and the steps of each table under tier1: {{steps: [...]}}")
            return
        value = raw["spec_version"]
        if isinstance(value, bool) or not isinstance(value, int):
            self.add("V04", "spec_version", f"spec_version {value!r} is not an integer", f"write spec_version: {current}")
        elif value < current:
            self.add("V02", "spec_version", f"written for format {value}, this app reads {current}", f"write the recipe in the current form, with spec_version: {current}")
        elif value > current:
            self.add("V03", "spec_version", f"written for format {value}, this app reads {current}", "update the app")

    def engines(self, raw: dict) -> None:
        for key in self.spec["engines"]:
            if key in raw:
                self.engine_value(raw[key], key, key)

    def engine_value(self, value: Any, key: str, path: str) -> None:
        """T06 for an engine value at any level: the top of the recipe, a tier (`data_engine`) or a plot entry (`plot_engine`).

        D-0239: the engine names are an open list that an app release extends; an app without the library for a name refuses it
        and the message lists the engines of the app.
        """
        allowed = self.spec["engines"][key]
        if value not in allowed:
            self.add("T06", path, f"{value!r} is not a built {key}: no library for this engine in this app (the engines of this app: {', '.join(allowed)})",
                     "write one of " + ", ".join(allowed))

    def effective_engine(self, key: str, *levels: Any) -> Any:
        """The engine of a block: the first level that writes `key` (a tier, a plot entry), then the recipe's default (D-0219)."""
        for level in levels:
            if isinstance(level, dict) and level.get(key) is not None:
                return level[key]
        return self.raw.get(key) if isinstance(self.raw, dict) else None

    def check_engine_of(self, kind: str, name: Any, wanted: Any, path: str, what: str) -> None:
        """EN02: a step or a layer written in a block of another engine; EN03: the registry gives no engine for a registered name (`engine_problems`)."""
        for code, message, fix in engine_problems(kind, name, wanted, self.catalogs, what):
            self.add(code, path, message, fix)

    def info(self, info: Any) -> None:
        if info is None:
            return
        if not isinstance(info, dict):
            self.add("I01", "info", "info is not a mapping", "write info: {ui_label: ...}")
            return
        for old, fix in self.spec["renamed"]["info"].items():
            if old in info:
                self.add("I03", f"info.{old}", f"{old} is not the name of a recipe any more", f"write {fix}")
        # PROVISIONAL (D-0470: the recipe name is optional, with an advice; the words are an agent's, not decided): the file name is shown
        # where a name is needed, so a missing ui_label is an advice and never an error.
        if not info.get("ui_label") and not any(old in info for old in self.spec["renamed"]["info"]):
            self.add("I01", "info.ui_label", "info.ui_label is missing, so the file name is shown where the name of the recipe is needed",
                     "Suggestion: write a short ui_label (the HOME banner and the lists show it); a longer text goes in description.", "A")
        if "comment" in info and not isinstance(info["comment"], str):
            self.add("CM01", "info.comment", "a comment is text", "write text")
        self.audit_of(info)
        for key in ("description", "contact"):
            if not info.get(key):
                self.add("I02", f"info.{key}", f"info.{key} is missing", "Suggestion: write it (spec section 13).", "A")
        self.cut_description("info.description", info.get("description"))

    def audit_of(self, info: dict) -> None:
        """I04: `info.audit_of` names the original of an audit recipe (D-0354; the app writes it, never by hand). The check cannot know that a recipe is an audit recipe except through
        this key, so what it enforces is the value: the id of another recipe (text, an id of the form of a file name, not this recipe's own id). PROVISIONAL words."""
        if "audit_of" not in info:
            return
        if self.profile in ("run", "build"):   # the gallery profile refuses the key with its own code (GP07)
            self.add("AU05", "info.audit_of", AU05_TEXT.format(what="info.audit_of names the original of an audit recipe"), AU05_FIX)
        value = info["audit_of"]
        if not isinstance(value, str) or not value.strip():
            self.add("I04", "info.audit_of", "info.audit_of must be the id of the original recipe, written as text", "remove it: the app writes this key in an audit recipe, you do not")
        elif not _RECIPE_ID.match(value):
            self.add("I04", "info.audit_of", f"info.audit_of {value!r} is not the form of a recipe id (Latin letters, digits, underscore, hyphen)", "remove it: the app writes this key in an audit recipe, you do not")
        elif value in (self.raw.get("id"), self.file_stem):
            self.add("I04", "info.audit_of", "a recipe cannot be the audit recipe of itself: info.audit_of is this recipe's own id", "remove it, or write the id of the original recipe")

    def cut_description(self, path: str, text: Any, noun: str = "description") -> None:
        """Advice D01: a description with an open bracket is probably cut where an unquoted ' #' started a YAML comment."""
        if isinstance(text, str) and text.count("(") > text.count(")"):
            self.add("D01", path, f"The {noun} seems cut. An unquoted ' #' starts a comment in YAML, so the text after it is lost.",
                     "Suggestion: put the text in quotes.", "A")

    def entity(self, raw: dict) -> None:
        entity = raw.get("entity")
        if entity is None:
            return
        if not isinstance(entity, dict):
            self.add("E01", "entity", "entity is not a mapping", "write entity: {noun, plural, population}")
            return
        self.unknown_keys("entity", entity, "entity", "E01")
        self.required_keys("entity", entity, "entity", "E01")
        population = entity.get("population")
        schemas = self.all_schemas(raw)
        joins = raw.get("joins")
        if population is not None and not isinstance(population, str):
            self.add("E02", "entity.population", "population is not text", "write the id of one schema or join")
        elif population is not None and population not in schemas and not (isinstance(joins, dict) and population in joins):
            self.add("E02", "entity.population", f"population {population!r} is not a table of this recipe", "name a schema or a join")
        elif population in schemas and isinstance(schemas[population], dict):
            fields_ = schemas[population].get("input_fields")
            if isinstance(fields_, dict) and not any(isinstance(f, dict) and f.get("is_entity_id") for f in fields_.values()):
                self.add("E02", "entity.population", f"{population!r} has no field with is_entity_id: true", "write is_entity_id: true on the column that identifies the entity")

    # -- the places a `from:` names (D-1424, D-1463)
    def index_places(self, raw: dict) -> None:
        """Every place of the recipe by id, before the checks read a `from:`: the tables, the joined tables and the named places of tier 2 and tier 3 of each
        (`recipe_tiers.named_places`; a place in a form the check refuses is not a place). The first place of an id is kept; N02 refuses the second."""
        def write(name: Any, kind: str, table: str, path: str) -> None:
            if not isinstance(name, str):
                return
            self.place_written.append((name, kind, path))
            if name not in self.place_kind:
                self.place_kind[name], self.place_table[name], self.place_path[name] = kind, table, path
            if kind == "t2":
                self.named_t2_of.setdefault(table, []).append(name)

        owners: List[Tuple[str, str, Any]] = []
        for section in recipe_tiers.SCHEMA_SECTIONS:
            for sid, body in (raw[section].items() if isinstance(raw.get(section), dict) else []):
                owners.append((sid, f"{section}.{sid}", body))
        if recipe_tiers.METADATA_SCHEMA in raw:
            owners.append((recipe_tiers.METADATA_SCHEMA, recipe_tiers.METADATA_SCHEMA, raw[recipe_tiers.METADATA_SCHEMA]))
        joins = [(jid, f"joins.{jid}", body) for jid, body in (raw["joins"].items() if isinstance(raw.get("joins"), dict) else [])]
        for table, path, _body in owners:
            write(table, "table", table, path)
        for table, path, _body in joins:
            write(table, "join", table, path)
        for table, path, body in owners + joins:
            for_one_plot = recipe_tiers.plot_steps_places(body)
            for tier in recipe_tiers.NAMED_TIERS:
                for name in recipe_tiers.named_places(body, tier):
                    write(name, "t2" if tier == "tier2" else ("ps" if name in for_one_plot else "t3"), table, f"{path}.{tier}.{name}")

    def from_cycles(self, raw: dict) -> None:
        """F04 (a guard of the graph, D-1469): no place reads itself through `from:`. The arrows: a joined table reads each table of its `from:`, a named T2
        reads its table, a named T3 reads its `from:`. With F05 no cycle can be written; one written anyway (a joined table that names itself, two named T3s
        that read each other) is refused here as well. One message per cycle; the words are PROVISIONAL."""
        reads: Dict[str, List[str]] = {}
        for table, body in recipe_tiers.collection_bodies_in_order(raw).items():
            if isinstance(raw.get("joins"), dict) and table in raw["joins"]:
                reads.setdefault(table, []).extend(name for name in recipe_tiers.join_from(body) if name in self.place_kind)
            for name in recipe_tiers.named_places(body, "tier2"):
                reads.setdefault(name, []).append(table)
            for name, place in recipe_tiers.named_places(body, "tier3").items():
                if isinstance(place.get("from"), str) and place["from"] in self.place_kind:
                    reads.setdefault(name, []).append(place["from"])
        for cycle in _cycles(reads):
            words = ", which reads ".join(cycle[1:] + [cycle[0]])
            self.add("F04", self.place_path.get(cycle[0], cycle[0]), f"{cycle[0]} reads {words}: a place cannot read itself, so none of these can be built",
                     "change the from: of one of them so that the places read each other in one direction only")

    # -- schemas and fields
    def all_schemas(self, raw: dict) -> Dict[str, Any]:
        found: Dict[str, Any] = {}
        for section in ("data_schemas", "additional_datasets_schemas"):
            if isinstance(raw.get(section), dict):
                found.update(raw[section])
        if "metadata_schema" in raw:
            found["metadata_schema"] = raw["metadata_schema"]
        return found

    def schemas(self, raw: dict) -> None:
        seen: Dict[str, str] = {}
        for section in ("data_schemas", "additional_datasets_schemas"):
            body = raw.get(section)
            if body is None:
                continue
            if not isinstance(body, dict):
                self.add("S01", section, f"{section} is not a mapping", "write schema id: schema")
                continue
            for sid, schema in body.items():
                path = f"{section}.{sid}"
                if sid in self.spec["reserved_schema_ids"]:
                    self.add("S02", path, f"{sid!r} is a reserved id", "choose another id")
                if sid in seen:
                    self.add("S02", path, f"the id {sid!r} is also used in {seen[sid]}", "ids are shared by all schema sections: rename one")
                seen[sid] = section
                if section == "data_schemas":
                    self.data_schema_ids.add(sid)
                self.schema_ids.add(sid)
                self.schema_bodies[sid] = schema
                self.schema(schema, path)
        if "metadata_schema" in raw:
            if not self.data_schema_ids:
                # S10 (D-0636, D-0637): the metadata is the table that describes the samples of the other tables; declared alone it describes nothing. A recipe with the
                # metadata and only look-up tables (`additional_datasets_schemas`) is refused too (D-0637); the words of the message are PROVISIONAL.
                self.add("S10", "metadata_schema", "the recipe declares a metadata table and no table under data_schemas: a recipe with a single table declares it as a data table, "
                         "the metadata is declared only when the recipe has another table of data", "move it to data_schemas under its own id, or add the data table it describes")
            self.schema_ids.add("metadata_schema")
            self.schema_bodies["metadata_schema"] = raw["metadata_schema"]
            self.schema(raw["metadata_schema"], "metadata_schema")
            self.metadata_id_rule(raw["metadata_schema"])

    def metadata_id_rule(self, schema: Any) -> None:
        """S13 (D-1878): the metadata names its id column (`is_entity_id: true` on a field), so that an uploaded metadata file can be checked. Data tables and look-ups
        without an id column stay allowed. More than one marked field is left as it is. A schema whose fields cannot be read is refused by its own checks. PROVISIONAL words."""
        fields = schema.get("input_fields") if isinstance(schema, dict) else None
        if isinstance(fields, dict) and fields and not id_completion.declared_id_columns(schema):
            self.add("S13", "metadata_schema", "the metadata table (metadata_schema) does not name its id column, so an uploaded metadata file cannot be checked",
                     "write is_entity_id: true on the column of metadata_schema that identifies the entity, with its completion block")

    def schema(self, schema: Any, path: str) -> None:
        if not isinstance(schema, dict):
            self.add("S01", path, "a schema is a mapping", "write ui_label, source, null_values, strip, input_fields, tier1")
            return
        if "from" in schema:
            self.add("F10", f"{path}.from", f"{path.rsplit('.', 1)[-1]} is a source table: it reads its file (`source:`), so it writes no from:",
                     "remove from: (a source table keeps source:; a named T2 or T3 sits inside the table it reads)")
        self.unknown_keys("schema", schema, path, "S01", {"wrangling": "S06"}, skip={"from"})
        if "ui_label" not in schema and "label" not in schema:   # an old `label` is told as renamed (above), not also as missing
            self.add("S03", path, "the schema has no ui_label", "add ui_label")
        self.why(schema, path, "S01")
        if not schema.get("description"):
            self.add("S04", f"{path}.description", "The schema has no description, so the grain (what one row is) is not stated.", "Suggestion: write the grain: what one row is (spec section 13).", "A")
        self.cut_description(f"{path}.description", schema.get("description"))
        if "comment" in schema and not isinstance(schema["comment"], str):
            self.add("CM01", f"{path}.comment", "a comment is text", "write text")
        self.source(schema.get("source"), f"{path}.source", "source" in schema)
        self.missing_values(schema, path, required=True)
        fields_ = schema.get("input_fields")
        if fields_ is None:
            self.add("S08", f"{path}.input_fields", "input_fields is required", "write input_fields: {} or the fields")
        elif not isinstance(fields_, dict):
            self.add("S08", f"{path}.input_fields", "input_fields is not a mapping", "write column: {type: ...}")
        else:
            for slug, definition in fields_.items():
                self.field(definition, f"{path}.input_fields.{slug}")
                self.entity_key_type(definition, f"{path}.input_fields.{slug}.type", path.rsplit(".", 1)[-1], slug)
        table_id = path.rsplit(".", 1)[-1]
        tiers = self.tiers(schema, path, "S06", "schema", table_id)
        if isinstance(fields_, dict):
            self.sum_advices(tiers, fields_)
            self.exponent_advices(tiers, fields_)
            self.text_date_casts(tiers, self._declared_types(fields_), list(fields_))
        if isinstance(fields_, dict) and fields_:
            self.filter_value_problems(tiers, [(table_id, fields_)], joins=False)

    def completion(self, raw: dict) -> None:
        """E04 to E07 (D-0574, D-0586, D-0613; E06 is an advice since D-1347): every table that declares an entity id states in `completion` what a line added for an entity id it lacks
        means; a block where nothing is completed is refused. The rules are in `utils.id_completion` (the engine reads the same ones)."""
        for code, path, message, fix in id_completion.completion_problems(raw, self.spec):
            self.add(code, path, message, fix, "A" if code == "E06" else "E")   # E06 (D-1347): the app chooses a usable marker and says so; an advice, not a refusal

    def source(self, source: Any, path: str, present: bool) -> None:
        if not present:
            self.add("S05", path, "the schema has no source", "write source: {type: local_tsv}")
            return
        if not isinstance(source, dict):
            self.add("S05", path, "source is not a mapping", "write source: {type: local_tsv}")
            return
        if "path" in source:
            # W5 (D-0967, D-1022): a recipe holds no data path; the data files of a template are named in its example-data file. PROVISIONAL words.
            self.add("S05", f"{path}.path", "a recipe names no data file: the source holds only the type (how the file is read)",
                     "delete source.path and name the file in the example-data file of the template (<template id>.data.yaml, next to it), "
                     "or provide it in a session (Data Import)")
        self.unknown_keys("source", {k: v for k, v in source.items() if k != "path"}, path, "S05")
        types = self.spec["elements"]["source"]["types"]
        if source.get("type") not in types:
            self.add("S05", f"{path}.type", f"source type {source.get('type')!r} is not built", "write one of " + ", ".join(types))

    def entity_key_type(self, definition: Any, path: str, table: str, slug: str) -> None:
        """E03 (D-0225, D-0067): the declared entity key is a String or a Categorical, never another type.

        A number as an id loses leading zeros and makes 001, 1 and 1.0 one sample; a date, a time or a Boolean read from a name changes or
        loses it; and each gives join and type problems.
        Only a column marked is_entity_id is judged: nothing is guessed from a column name. A type that cannot be read is
        left to FD02 and FD05.
        """
        if not isinstance(definition, dict) or definition.get("is_entity_id") is not True:
            return
        declared = _declared_dtype(definition)
        if declared is not None and declared.base_type() not in (pl.String, pl.Categorical):
            entity = entity_words(self.raw).noun
            kind = (f"a number. A number as an id loses leading zeros, makes 001, 1 and 1.0 one {entity}, and gives join and type problems."
                    if declared.is_numeric() else
                    "not a text type. The id is a name: as another type it can be changed on reading, and it gives join and type problems.")
            self.add("E03", path,
                     f"The {entity} id {slug!r} of the table {table!r} is declared {declared.base_type()}, {kind}",
                     f"Suggestion: declare it as String (or Categorical) in input_fields of {table!r}.")

    def missing_values(self, mapping: dict, path: str, *, required: bool) -> None:
        for key, ok, fix in (
            ("null_values", lambda v: isinstance(v, list) and all(isinstance(i, str) for i in v), "a list of texts, [] allowed"),
            ("strip", lambda v: isinstance(v, bool), "true or false"),
        ):
            if key not in mapping:
                if required:
                    self.add("S09", f"{path}.{key}", f"{key} is required", f"write {key}: {fix}")
            elif not ok(mapping[key]):
                self.add("S09", f"{path}.{key}", f"{key} has the wrong form", f"write {fix}")

    def field(self, definition: Any, path: str) -> None:
        if isinstance(definition, str):
            self.add("FD06", path, "a field is a mapping, not a bare string", f"write {{type: {definition}}}")
            return
        if not isinstance(definition, dict):
            self.add("FD01", path, "a field is a mapping", "write {type: String}")
            return
        wanted = self.spec["elements"]["field"]
        known = set(wanted["required"]) | set(wanted["optional"])
        renamed = self.spec["renamed"]["field"]
        for key in definition:
            if key in known:
                continue
            code = "FD03" if key in ("is_primary_key", "is_entity_key") else "FD04" if key == "source_name" else "FD01"
            if key in renamed:
                self.add(code, f"{path}.{key}", f"{key} was {'removed' if renamed[key].startswith('removed') else 'renamed'}", renamed[key])
            else:
                close = difflib.get_close_matches(str(key), list(known), n=1, cutoff=0.6)
                self.add(code, f"{path}.{key}", f"{key} is not a field property", f"write {close[0]}" if close else "remove it")
        type_ = definition.get("type")
        if type_ is None:
            self.add("FD02", f"{path}.type", "type is required", "write a Polars dtype: " + ", ".join(text_dtype_names()))
        elif not isinstance(type_, str) or type_ not in text_dtype_names():
            fix = old_type_word_fix(type_) or "write one of " + ", ".join(text_dtype_names())
            advised = str(type_).lower() in self.spec.get("type_suggestions", {})
            self.add("FD02", f"{path}.type", f"{type_!r} is not a Polars dtype that a text file can hold (the old word is no longer read)" if advised
                     else f"{type_!r} is not a Polars dtype that a text file can hold", fix)
        elif isinstance(type_, str):
            for key, users in PARAMETER_KEYS.items():
                if key in definition and type_ not in users:
                    self.add("FD05", f"{path}.{key}", f"{key} is for {', '.join(users)}, not {type_}", f"remove {key}")
            if type_ in FORMAT_EXAMPLES:
                self.date_format(definition, type_, path)
            if type_ == "Decimal":
                self.decimal_scale(definition, path)
            if type_ == "Enum" and not (isinstance(definition.get("categories"), list) and definition["categories"]
                                         and all(isinstance(c, str) for c in definition["categories"])):
                self.add("FD05", f"{path}.categories", "an Enum needs its levels, in order", "write categories: [low, high]")
        if "is_entity_id" in definition and not isinstance(definition["is_entity_id"], bool):
            self.add("FD05", f"{path}.is_entity_id", "is_entity_id is true or false", "write true or false")
        if FIELD_TEXT in definition and (not isinstance(definition[FIELD_TEXT], str) or not definition[FIELD_TEXT].strip()):
            self.add("FD09", f"{path}.{FIELD_TEXT}", f"{FIELD_TEXT} is a text that is not empty", f"write what the column means, or remove {FIELD_TEXT}")
        else:
            self.cut_description(f"{path}.{FIELD_TEXT}", definition.get(FIELD_TEXT))
        self.missing_values(definition, path, required=False)

    def date_format(self, definition: dict, type_name: str, path: str) -> None:
        """FD07 (item 409): a Date, Datetime or Time column states how its text is written; nothing is guessed (`03/04/2024` is two different days)."""
        problem = format_problem(type_name, definition.get("format"))
        if problem is None:
            return
        table, _, column = path.rpartition(".input_fields.")
        first, second = FORMAT_EXAMPLES[type_name]
        self.add("FD07", f"{path}.format",
                 f"The column {column!r} of the table {table.rsplit('.', 1)[-1]!r} is declared {type_name}, and {problem}. The app does not guess how it is written.",
                 f"write format in the field, as the data is written: for example format: '{first}' or format: '{second}'")

    def decimal_scale(self, definition: dict, path: str) -> None:
        """FD08 (item 417): a Decimal column states how many digits it keeps after the point; no value is rounded without a word."""
        problem = decimal_problem(definition)
        if problem is None:
            return
        table, _, column = path.rpartition(".input_fields.")
        key = "precision" if problem.startswith("precision") else "scale"
        self.add("FD08", f"{path}.{key}",
                 f"The column {column!r} of the table {table.rsplit('.', 1)[-1]!r} is declared Decimal, and {problem}. The app does not choose how many to keep.",
                 "write scale in the field, the number of digits after the point: for example scale: 2 (1.25) or scale: 0 (whole numbers)")

    # -- steps
    def tiers(self, parent: Any, path: str, code: str, element: str, table_id: Any) -> "_Tiers":
        """The tiers of a table or a joined table: `tier1` (a mapping with an optional `data_engine` and `steps`, D-0250; required) and the NAMED places of
        `tier2` and `tier3` (D-1452). Returns what could be read; the problems of the rest are reported. The advices that follow the order of the rows
        (ST13) walk each chain of places as the engine runs it: tier 1, then a named T2, then a named T3 that reads it; each step is reported once, at its place."""
        found = _Tiers(path, table_id)
        if not isinstance(parent, dict):
            return found
        old_container = any(key in parent for key in self.spec["old_shapes"].get(element, {}))  # told once, as an old shape
        if "tier1" not in parent and not old_container:
            self.add(code, f"{path}.tier1", "tier1 is required", "write tier1: {steps: []}")
        if "tier1" in parent:
            found.tier1 = self.tier(parent["tier1"], f"{path}.tier1", code, "tier1")
        for tier in recipe_tiers.NAMED_TIERS:
            if tier in parent:
                self.named_tier(parent[tier], f"{path}.{tier}", code, tier, table_id, found)
        for chain, first in found.chains():
            self.order_advices(chain, first)
        for segment in found.segments():
            self.tie_advices(segment)
        return found

    def tier(self, body: Any, path: str, code: str, name: str) -> Optional[list]:
        """One tier 1: a mapping with `steps` and an optional `data_engine`. Returns its list of steps, None when it cannot be read."""
        if not isinstance(body, dict):
            self.add(code, path, f"{name} is written as a mapping with steps, not as {'a list' if isinstance(body, list) else 'a text or an empty value'} "
                     "(the form of the recipe changed)", f"write {name}: {{steps: [...]}}")
            return None
        wanted = self.spec["elements"]["tier"]
        known = set(wanted["required"]) | set(wanted["optional"])
        for key in body:
            if key in known:
                continue
            if key == recipe_tiers.OLD_AUDIT_LIST:   # the second list of the removed two-list form (D-1280): refused with the new form named
                self.add(code, f"{path}.{key}", f"{key} is not a key of a tier any more", recipe_tiers.TWO_LIST_REMOVED)
            elif key in ("tier1", "tier2", "tier3"):
                self.add(code, f"{path}.{key}", f"{key} is written inside {name}: each tier is a key of its own table or joined table, not of another tier",
                         f"write {key} next to {name}, and keep only data_engine and steps inside it")
            else:
                self.add(code, f"{path}.{key}", f"{key} is not a key of a tier", "a tier holds data_engine and steps only")
        if "data_engine" in body:
            self.engine_value(body["data_engine"], "data_engine", f"{path}.data_engine")
        if "steps" not in body:
            self.add(code, path, f"{name} has no steps", f"write {name}: {{steps: []}} (steps is the list of steps, empty when there are none)")
            return None
        steps = body["steps"]
        if not isinstance(steps, list):
            self.add(code, f"{path}.steps", f"{name}.steps is a list of steps", "write steps: [...]")
            return None
        self.steps(steps, f"{path}.steps", name, self.effective_engine("data_engine", body))
        return steps

    def named_tier(self, held: Any, path: str, code: str, tier: str, table_id: Any, found: "_Tiers") -> None:
        """The named places of one tier (`tier2` or `tier3`) of a table (D-1452): F02 (the old single-tier form, or not a mapping), F09 (a reserved word as
        a name), F07 (no `ui_label`, D-1451), F08 (no steps, D-1419), and for a named T3 its `from:` (F01, F03, F05). The words are PROVISIONAL."""
        named_t3 = tier == "tier3"
        example = f"{tier}: {{<name>: {{ui_label: ..., from: " + ("<a named T2 of this table>" if named_t3 else "<this table>") + ", steps: [...]}}"
        if recipe_tiers.is_old_tier_form(held) or not isinstance(held, dict):
            what = "a list" if isinstance(held, list) else ("one list of steps" if isinstance(held, dict) else "not a mapping")
            self.add("F02", path, f"`{tier}` now holds named places, each with its id, its ui_label and its steps; here it is {what}",
                     f"write {example}")
            return
        element = self.spec["named_places"][tier]
        for name, place in held.items():
            where = f"{path}.{name}"
            if name in recipe_tiers.RESERVED_PLACE_NAMES:
                self.add("F09", where, f"`{name}` is a reserved word and cannot name a place", "choose another id for the place")
                continue
            if isinstance(name, str) and name.lower().endswith(recipe_tiers.RESERVED_PLACE_ENDINGS):
                self.add("F09", where, f"`{name}` ends with a word the export adds to the file of an audited table, so the file of this place and the audited file of another place could be one",
                         f"choose another id for the place (it may not end with {', '.join(recipe_tiers.RESERVED_PLACE_ENDINGS)})")
                continue
            if audit_place_id.is_audit_place_id(name) and not self.is_audit_recipe():
                self.add("AU05", where, AU05_TEXT.format(what=f"{name} is the id of a place the audit makes for one plot (steps for this plot)"), AU05_FIX)
                continue
            if not isinstance(place, dict):
                self.add(code, where, "a named place is a mapping with ui_label and steps", f"write {name}: {{ui_label: ..., steps: [...]}}")
                continue
            self.unknown_keys(element, place, where, code)
            label = f"{name} (a named {'T3' if named_t3 else 'T2'} of {table_id})"
            if not isinstance(place.get("ui_label"), str) or not place["ui_label"].strip():
                self.add("F07", where, f"{label} has no ui_label" if "ui_label" not in place else f"the ui_label of {label} is not a text with words",
                         "add the readable name that HOME shows where a place is picked")
            self.why(place, where, code)
            self.cut_description(f"{where}.description", place.get("description"))
            if "data_engine" in place:
                self.engine_value(place["data_engine"], "data_engine", f"{where}.data_engine")
            steps = None
            if "steps" not in place or place["steps"] == []:
                self.add("F08", where if "steps" not in place else f"{where}.steps",
                         f"{label} has no steps: a named place is written only with steps; without steps the tier equals the one before it",
                         "remove it, or add its steps")
            elif not isinstance(place["steps"], list):
                self.add(code, f"{where}.steps", f"the steps of {name} are a list of steps", "write steps: [...]")
            else:
                steps = place["steps"]
                self.steps(steps, f"{where}.steps", tier, self.effective_engine("data_engine", place))
            if named_t3 and audit_place_id.is_audit_place_id(name) and isinstance(place.get("from"), str) and self.place_kind.get(place["from"], "t2") != "t2":
                self.plot_steps_place(place, where, name, table_id)
            elif named_t3:
                self.named_t3_from(place, where, name, table_id)
            else:
                self.named_t2_from(place, where, name, table_id)
            found.named[name] = (tier, steps, place.get("from") if named_t3 else None)

    def named_t2_from(self, place: dict, where: str, name: str, table_id: Any) -> None:
        """The `from:` of a named T2 (D-1515): required (F01); it names a place of the recipe (F03); that place is the table the named T2 sits in, never another
        table, a named place or the place itself (F05). The words are PROVISIONAL."""
        if "from" not in place:
            self.add("F01", where, f"{name} (a named T2 of {table_id}) does not say what it reads", f"add from: {table_id}")
            return
        source = place["from"]
        if not self.from_names_a_place(source, f"{where}.from", name):
            return
        if source != table_id:
            self.add("F05", f"{where}.from", f"{name} is a named T2 of {table_id}: it reads the tier 1 of {table_id}, and {source!r} is {self.kind_words(source)}",
                     f"write from: {table_id}")

    def named_t3_from(self, place: dict, where: str, name: str, table_id: Any) -> None:
        """The `from:` of a named T3 (D-1424, D-1470): required (F01); it names a place of the recipe (F03); that place is a named T2 of the same table, and a
        table with no named T2 has no named T3 (F05). The words are PROVISIONAL."""
        t2s = self.named_t2_of.get(table_id, [])
        if "from" not in place:
            self.add("F01", where, f"{name} (a named T3 of {table_id}) does not say what it reads",
                     f"add from: <a named T2 of {table_id}>" if t2s else f"write these steps as a named T2 of {table_id} (under tier2:, with from: {table_id})")
            return
        source = place["from"]
        if not self.from_names_a_place(source, f"{where}.from", name):
            return
        if not t2s:
            self.add("F05", f"{where}.from", f"{name} is a third-level place, and {table_id} has no second level: a named T3 reads a named T2 of its own table",
                     f"write these steps as a named T2 of {table_id} (under tier2:, with from: {table_id})")
        elif self.place_kind[source] != "t2" or self.place_table[source] != table_id:
            self.add("F05", f"{where}.from", f"{name} is a named T3 of {table_id}: it reads a named T2 of {table_id}, and {source!r} is {self.kind_words(source)}",
                     "write from: " + " or ".join(t2s))

    def plot_steps_place(self, place: dict, where: str, name: str, table_id: Any) -> None:
        """F12: the one shape of the place "steps for this plot" (D-1514, D-1612), judged in the profile `audit` only (AU05 refuses it everywhere else). Allowed: it reads a named T3 of its own
        table that two or more plots read, ONE plot reads it, its id is the id of that plot's place, and every step in it is an audit step. Called for a `tier3` place with the id of an audit
        place that does not read a named T2 (one that does is the plot's own empty T3, D-1469, judged as a named T3). One message for each place: the first thing that is wrong. No `ui_label` is
        F07, no step F08. The words are PROVISIONAL."""
        source = place["from"]
        label = f"{name} (the steps for one plot, made by the audit)"
        froms = {plot_id: recipe_tiers.plot_from(entry) for plot_id, entry in recipe_tiers.plot_entries(self.raw).items()}
        plots = [plot_id for plot_id, reads in froms.items() if reads == name]
        if self.place_kind[source] != "t3" or self.place_table[source] != table_id or audit_place_id.is_audit_place_id(source):
            what = "the place of another plot" if audit_place_id.is_audit_place_id(source) else self.kind_words(source)
            self.add("F12", f"{where}.from", f"{label} reads {source!r}, which is {what}; it may read only a named T3 of its own table {table_id}", "write the step through the audit, which makes the place")
            return
        if not plots:
            self.add("F12", where, f"no plot reads {label}", f"remove it, or write from: {name} in the plot it was made for")
            return
        if len(plots) > 1:
            self.add("F12", where, f"{label} is read by {len(plots)} plots: {', '.join(map(repr, plots))}; it holds the steps of ONE plot", f"write from: {source} in the other plots")
            return
        through = {own for own, parent in recipe_tiers.plot_steps_places(recipe_tiers.collection_body(self.raw, table_id)).items() if parent == source}
        if len([plot_id for plot_id, reads in froms.items() if reads == source or reads in through]) < 2:
            self.add("F12", where, f"{source!r} is read by the plot {plots[0]!r} only, so it needs no place of its own for that plot", f"write the steps in {source} itself, and from: {source} in the plot")
            return
        if not self.fits_the_plot(name, plots[0]):
            self.add("F12", where, f"the id {name!r} is not the id of the place of the plot {plots[0]!r}, which reads it", f"name it {audit_place_id.audit_place_id(plots[0])}")
            return
        steps = place.get("steps")
        if isinstance(steps, list) and any(not recipe_tiers.is_audit_step(step) for step in steps):
            self.add("F12", f"{where}.steps", f"{label} holds a step that is not an audit step", "write the recipe's own steps in a named T2 or a named T3")

    def fits_the_plot(self, name: str, plot_id: str) -> bool:
        """True when `name` is the id of the place of this plot (`audit_for_<plot>`), or that id with `_2`, `_3`, ... when something else of the recipe has it (`step_for_one_plot`)."""
        return audit_place_id.is_place_id_of_plot(name, plot_id, self.place_kind)

    def from_names_a_place(self, source: Any, where: str, who: str) -> bool:
        """F03: a `from:` value is the id of a place of the recipe (a table, a joined table, a named T2 or a named T3; one name space, D-1463). True when it is."""
        if not isinstance(source, str) or not source:
            self.add("F03", where, f"the from: of {who} is {source!r}: it is the id of a place of this recipe (text)", "write from: <a table, a named T2 or a named T3>")
            return False
        if source not in self.place_kind:
            close = difflib.get_close_matches(source, list(self.place_kind), n=1, cutoff=0.6)
            self.add("F03", where, f"{who} reads {source!r}, which is not a table or a named place of this recipe",
                     f"Suggestion: write {close[0]}." if close else "name a table, a joined table, a named T2 or a named T3 of this recipe")
            return False
        return True

    def kind_words(self, name: str) -> str:
        """What a place is, in words, for the messages of F05."""
        kind, table = self.place_kind.get(name), self.place_table.get(name)
        return {"table": "a table", "join": "a joined table", "t2": f"a named T2 of {table}", "t3": f"a named T3 of {table}", "ps": "the place with the steps of one plot, which nothing else may read"}.get(kind, "not a place")

    def why(self, mapping: dict, path: str, code: str) -> None:
        """`why` (D-1424; the key name is PROVISIONAL): one line of text, shown in the lineage."""
        if "why" in mapping and (not isinstance(mapping["why"], str) or not mapping["why"].strip()):
            self.add(code, f"{path}.why", "why is one line of text, saying why this place exists", "write why: <one line>, or remove it")

    def sum_advices(self, tiers: "_Tiers", fields: dict) -> None:
        """ST15 (advice, never blocks): a sum on a column declared Int32 or UInt32 (D43, PROVISIONAL).

        Only where the declared type is known: a step of this table's own places on a column of its input_fields, from the start of tier 1 along each chain of
        places (tier 1, a named T2, a named T3 that reads it) until a step that may change the columns (a cast is followed: its dtype becomes the type).
        Not seen: a sum inside another formula (with_columns, mutate), a type made 32-bit by an earlier step, a join result. Each step is reported once, at its place.
        """
        declared = {name: definition.get("type") for name, definition in fields.items() if isinstance(definition, dict)}
        for chain, first in tiers.chains():
            types = dict(declared)
            for position, (_place, steps_path, steps) in enumerate(chain):
                if not self._sum_segment(steps, steps_path, types, position >= first):
                    break

    def _sum_segment(self, steps: list, steps_path: str, types: Dict[str, Any], report: bool) -> bool:
        """One place of a chain for ST15; False when the columns after a step are not known (the walk of the chain stops)."""
        for index, step in enumerate(steps, start=1):
            if not isinstance(step, dict):
                return False
            name = step.get("action")
            where = f"{steps_path}[{index}]"
            if name == action_names.CAST:
                columns, dtype = step.get("columns"), step.get("dtype")
                if not isinstance(columns, list) or not isinstance(dtype, str):
                    return False
                for column in columns:
                    if not isinstance(column, str):
                        return False  # the parameter check (ST10, names must be text) refuses this step; no type is known for it here
                    types[column] = dtype
                continue
            if name == action_names.COMPLETE:       # it adds lines only: every column keeps its type
                continue
            wide = []
            if name == action_names.SUM:
                wide = list(types)
            elif name == action_names.CUM_SUM and isinstance(step.get("columns"), list):
                wide = [c for c in step["columns"] if isinstance(c, str)]
            elif name == action_names.GROUP_BY and isinstance(step.get("named_aggs"), dict):
                wide = [m for text in step["named_aggs"].values() if isinstance(text, str) for m in _SUM_OF_COLUMN.findall(text)]
            for column in dict.fromkeys(wide):
                if report and types.get(column) in ("Int32", "UInt32"):
                    self.add("ST15", where,
                             f"{name} of the column {column!r}, declared {types[column]}, can give a wrong total. A 32-bit whole-number total wraps around "
                             "above about 2 thousand million (4 for UInt32) with no error and can be negative "
                             "(the checker does not see a sum inside a formula, in a join result, or on a column made 32-bit by an earlier step).",
                             f"Suggestion: write a polars_cast step to Int64 (whole numbers) or Float64 (decimal numbers; it holds about 15 to 16 exact digits, so very large whole numbers lose their last digits) for {column!r} before this step.",
                             "A")
            if not isinstance(name, str) or name not in JOIN_KEEPS_COLUMNS and name not in (action_names.SUM, action_names.CUM_SUM):
                return False  # the columns after this step are not known from the declarations
        return True

    @staticmethod
    def _declared_types(fields: dict) -> Dict[str, Any]:
        found = {name: _declared_dtype(definition) for name, definition in fields.items()}
        return {name: dtype for name, dtype in found.items() if dtype is not None}

    def _types_after_tier1(self, table_id: Any) -> Optional[Tuple[Dict[str, Any], list]]:
        """({column: type}, [columns]) of a source table as a join reads it, after its tier 1; None when its declaration or its steps do not say."""
        schema = self.schema_bodies.get(table_id) if isinstance(table_id, str) else None
        fields = schema.get("input_fields") if isinstance(schema, dict) else None
        tier1 = schema.get("tier1") if isinstance(schema, dict) else None
        steps = tier1.get("steps") or [] if isinstance(tier1, dict) else []
        if not isinstance(fields, dict) or not fields or not isinstance(steps, list):
            return None
        types, known = self._declared_types(fields), list(fields)
        actions = (self.catalogs or {}).get("actions") or {}
        return (types, known) if self._text_date_segment(steps, "", types, known, actions, None) else None

    def text_date_casts(self, tiers: "_Tiers", types_at_start: Dict[str, Any], columns_at_start: list) -> None:
        """ST18 and ST06 (item 418): a type step or a formula that turns a text into a date without a written format, in a table or a join.

        The type of a column is its declared type, followed along each chain of places through a `polars_cast`, a select, a drop, a rename and a fill of
        empty values (the column keeps its type), and a join, which adds the columns of its right table. A column that a formula makes has no known type.
        Any other step that may change the columns ends the walk. What is not known here is refused when the step runs."""
        actions = (self.catalogs or {}).get("actions") or {}
        said: set = set()
        for chain, _first in tiers.chains():
            types, known = dict(types_at_start), list(columns_at_start)
            for _place, steps_path, steps in chain:
                if not self._text_date_segment(steps, steps_path, types, known, actions, said):
                    break

    def _text_date_segment(self, steps: list, steps_path: str, types: Dict[str, Any], known: list, actions: dict, said: Optional[set]) -> bool:
        """One place of a chain; False when the columns after a step are not known. `types` and `known` are changed as the steps change them; `said` None: nothing is reported."""
        def say(code: str, where: str, message: str) -> None:
            if said is not None and (where, message) not in said:
                said.add((where, message))
                what, fix = split_fix(message)
                self.add(code, where, what, fix)

        for index, step in enumerate(steps, start=1):
            if not isinstance(step, dict):
                return False
            name = step.get("action")
            where = f"{steps_path}[{index}]"
            if "right_ingredient" in step:      # a join: the columns of its right table are added (a column the left table already has keeps its type)
                right = self._types_after_tier1(step["right_ingredient"])
                if right is None:
                    return False
                if step.get("how") not in ("semi", "anti"):
                    suffix = step.get("suffix", "_right")
                    for column in right[1]:
                        named = column if column not in known else f"{column}{suffix}"
                        if named not in known:
                            known.append(named)
                            if column in right[0]:
                                types[named] = right[0][column]
                continue
            if name == action_names.CAST:
                columns, dtype = step.get("columns"), step.get("dtype")
                if not isinstance(columns, list) or not isinstance(dtype, str) or not all(isinstance(c, str) for c in columns):
                    return False
                for column in columns_named(columns, list(known)):
                    if dtype in FORMAT_EXAMPLES and types.get(column) in (pl.String, pl.Categorical, pl.Enum):
                        say("ST18", f"{where}.dtype", text_cast_message(f"polars_cast of the column {column!r}", dtype))
                    made = _declared_dtype({"type": dtype})
                    if made is not None and made.is_integer() and said is not None and not self._cast_to_text_next(steps, index, column):
                        self._integer_cast_advice(f"{where}.dtype", column, types.get(column), said)
                    if made is None:
                        types.pop(column, None)
                    else:
                        types[column] = made
                continue
            schema = actions.get(name) if isinstance(name, str) else None
            if isinstance(schema, dict):
                for param, texts in _formula_texts(step, schema):
                    for text in texts:
                        if not formula_problems(text):  # a formula that is refused already is told once (ST06)
                            for message in cast_problems(text, types):
                                say("ST06", f"{where}.{param}", message)
                            for column in integer_casts(text):
                                if said is not None:
                                    self._integer_cast_advice(f"{where}.{param}", column, types.get(column), said)
            for param, what, fix in column_value_problems(step, types, known):
                if said is not None and (f"{where}.{param}", what) not in said:
                    said.add((f"{where}.{param}", what))
                    self.add("ST22", f"{where}.{param}", what, fix)
            if name == action_names.WITH_COLUMNS and isinstance(step.get("named_exprs"), dict):
                for made in step["named_exprs"]:
                    types.pop(made, None)   # the type of a column made here is not known
                    if made not in known:
                        known.append(made)
                continue
            if isinstance(name, str) and name in JOIN_KEEPS_COLUMNS:
                continue
            if not self._follow_columns(step, types, known):
                return False
        return True

    @staticmethod
    def _cast_to_text_next(steps: list, position: int, column: str) -> bool:
        """True when the step after `steps[position - 1]` casts `column` to text: the known two-step cast of a whole number that was read as a decimal (a year), which is not warned."""
        following = steps[position] if position < len(steps) else None
        if not isinstance(following, dict) or following.get("action") != action_names.CAST or following.get("dtype") not in ("String", "Categorical"):
            return False
        columns = following.get("columns")
        return isinstance(columns, list) and column in columns

    def _integer_cast_advice(self, where: str, column: str, dtype: Any, said: set) -> None:
        """ST29 (advice, never blocks, D-0376): a column that is KNOWN to hold decimals is cast to whole numbers. Polars cuts off the decimals of a Float and rounds those of a Decimal
        with no message; the check cannot see the values, so it says when nothing is lost. A column of unknown type is not warned. Words PROVISIONAL."""
        if dtype is None or not (dtype.is_float() or dtype.is_decimal()) or (where, column) in said:
            return
        said.add((where, column))
        self.add("ST29", where,
                 f"the column {column!r} holds decimal numbers and is made whole numbers here: decimals are lost with no message (a Float is cut off, 2.7 becomes 2; a Decimal is rounded). "
                 "Nothing is lost if every value is already a whole number (a year, for example); the check does not read the values.",
                 "Suggestion: check the values of this column, or keep it as decimal numbers (round it in a step of your own if that is what you mean).", "A")

    @staticmethod
    def _follow_columns(step: dict, types: Dict[str, Any], known: list) -> bool:
        """`types` and `known` after a select, a drop, a rename, a fill of empty values or a completion of combinations; False when the step is another one or cannot be read."""
        if step.get("action") == action_names.COMPLETE:      # it adds lines only; its marker, when written, is a true/false column
            marker = step.get("new_column")
            if isinstance(marker, str) and marker not in known:
                known.append(marker)
                types[marker] = pl.Boolean
            return True
        if step.get("action") in (action_names.FILL_NULL, action_names.FILL_NAN, action_names.SHIFT, action_names.STR_REPLACE_ALL):
            # the values change, the type stays (a value of another type is refused, ST22); `target_column` gets the type of the column that is read
            columns, target = step.get("columns"), step.get("target_column")
            if target is None:
                return True
            if not isinstance(target, str) or not isinstance(columns, list) or len(columns) != 1 or not isinstance(columns[0], str):
                return False
            types.pop(target, None)
            if columns[0] in types:
                types[target] = types[columns[0]]
            if target not in known:
                known.append(target)
            return True
        effect = step_effects.effect_of(step)                # the one reading of these steps (`step_effects`)
        if effect.kind == step_effects.KEEPS:                # only rows are removed, reordered or picked
            return True
        if effect.kind == step_effects.RENAME:
            names = dict(effect.pairs)                       # all names change at once, so that two columns can swap
            renamed = {names.get(column, column): dtype for column, dtype in types.items()}
            types.clear()
            types.update(renamed)
            known[:] = [names.get(column, column) for column in known]
        elif effect.kind == step_effects.SELECT:
            known[:] = [column for column in effect.columns if column in known]
        elif effect.kind == step_effects.DROP:
            known[:] = [column for column in known if column not in effect.columns]
        else:
            return False
        for column in [c for c in types if c not in known]:
            del types[column]
        return True

    def exponent_advices(self, tiers: "_Tiers", fields: dict) -> None:
        """ST17 (advice, never blocks): a formula that uses a column as exponent (`2 ** -pl.col('dCt')`) where the column is KNOWN to hold whole numbers.

        With whole numbers a very large result can wrap around to a wrong number with no error; with decimal numbers it becomes infinite (decided 2026-12-20, item 284.1).
        The type is known only as in ST15: the declared type of a column of this schema's `input_fields`, along each chain of places, a `polars_cast` followed, and
        `polars_with_columns` making its own columns unknown; any other step that may change the columns ends the walk. When the type is not known, nothing is said.
        """
        actions = (self.catalogs or {}).get("actions") or {}
        declared = {name: definition.get("type") for name, definition in fields.items() if isinstance(definition, dict)}
        for chain, first in tiers.chains():
            types = dict(declared)
            for position, (_place, steps_path, steps) in enumerate(chain):
                if not self._exponent_segment(steps, steps_path, types, position >= first, actions):
                    break

    def _exponent_segment(self, steps: list, steps_path: str, types: Dict[str, Any], report: bool, actions: dict) -> bool:
        """One place of a chain for ST17; False when the columns after a step are not known (the walk of the chain stops)."""
        for index, step in enumerate(steps, start=1):
            if not isinstance(step, dict):
                return False
            name = step.get("action")
            where = f"{steps_path}[{index}]"
            if name == action_names.CAST:
                columns, dtype = step.get("columns"), step.get("dtype")
                if not isinstance(columns, list) or not isinstance(dtype, str):
                    return False
                for column in columns:
                    if not isinstance(column, str):
                        return False
                    types[column] = dtype
                continue
            if name == action_names.COMPLETE:       # it adds lines only: every column keeps its type
                continue
            schema = actions.get(name) if isinstance(name, str) else None
            if isinstance(schema, dict):
                for param, texts in _formula_texts(step, schema):
                    for text in texts:
                        for column in exponent_columns(text):
                            if report and types.get(column) in WHOLE_NUMBER_TYPES:
                                self.add("ST17", f"{where}.{param}",
                                         f"the exponent column {column!r} is declared {types[column]} (whole numbers): a very large result can wrap around to a wrong number with no error, "
                                         "where decimal numbers give infinite.",
                                         f"Suggestion: write a polars_cast step to Float64 (decimal numbers) for {column!r} before this step.",
                                         "A")
            if name == action_names.WITH_COLUMNS and isinstance(step.get("named_exprs"), dict):
                for made in step["named_exprs"]:
                    types.pop(made, None)   # the type of a column made here is not known
                continue
            if not isinstance(name, str) or name not in JOIN_KEEPS_COLUMNS:
                return False  # the columns after this step are not known from the declarations
        return True

    def tie_advices(self, segment: Tuple[str, str, list]) -> None:
        """ST14 (advice, never blocks): every top_k or bottom_k step of one place. The checker cannot know whether ties exist in the data."""
        _place, steps_path, steps = segment
        for index, step in enumerate(steps, start=1):
            if isinstance(step, dict) and step.get("action") in (action_names.TOP_K, action_names.BOTTOM_K):
                nan_place = "first" if step["action"] == action_names.TOP_K else "last"
                self.add("ST14", f"{steps_path}[{index}]",
                         f"Warning: {step['action']} keeps at most k rows: exactly k when the table has k rows or more. If several rows have the same value as the k-th row, only some of them fit, "
                         "and Polars does not promise which ones. "
                         f"A NaN comes {nan_place} ({'last' if nan_place == 'first' else 'first'} if `reverse` is true for that column). "
                         "Rows with no value fill the k rows when the real values run out.",
                         "Suggestion: to always keep the same rows, add a row number (`polars_with_row_index`) and use it as the last `by` column. "
                         "Suggestion: to keep every row that ties with the k best, use `polars_rank` (method `min`) and a filter; this can return more than k rows.",
                         "A")

    def order_advices(self, chain: List[Tuple[str, str, list]], first: int) -> None:
        """ST13 (advice, never blocks): a position action after a step that does not keep the row order.

        The checker knows an order only from what the recipe states: `maintain_order` of sort, unique, group_by and join
        (the form requires it, so it is always written). The steps are read in order along one chain of places (tier 1, a named T2, a named T3 that
        reads it); the last of these steps that comes before a position action decides. Nothing before it: the order is the file order, no advice.
        Only the steps of the places from `first` on are reported (the places before them are reported in their own chain).
        """
        unstated = None  # (path of the step, action) of the last step that does not keep the order
        for position, (_place, steps_path, steps) in enumerate(chain):
            for index, step in enumerate(steps, start=1):
                if not isinstance(step, dict):
                    continue
                name = step.get("action")
                if not isinstance(name, str):
                    continue  # reported by `steps` (ST01)
                if name in _ORDER_STEPS and "maintain_order" in step:
                    keeps = step["maintain_order"] not in (False, "none")
                    unstated = None if keeps else (f"{steps_path}[{index}]", name)
                elif name in action_names.POSITION_ACTIONS and unstated is not None and position >= first:
                    self.add("ST13", f"{steps_path}[{index}]",
                             f"{name} keeps rows by their position, but the order of the rows is not fixed by {unstated[1]} "
                             f"({unstated[0]}, maintain_order: {'none' if unstated[1] == action_names.JOIN else 'false'}), so Polars does not promise the same rows "
                             "(the checker looks only at steps with a stated order parameter; it can miss, for example, a pivot or an explode before).",
                             f"Suggestion: write maintain_order: {'left_right' if unstated[1] == action_names.JOIN else 'true'} in that step. "
                             "Suggestion: write a polars_sort step with maintain_order: true before this one.",
                             "A")

    def audit_step_rules(self, step: dict, where: str, steps_path: str) -> None:
        """What a step with an audit id must be (D-0322, D-0297, D-1280; the rules of the removed AU02 to AU04, now judged on the step itself): an action of `AUDIT_ACTIONS` (a filter or a column
        drop; a removal by key is the filter on the key column), a reason in `comment` (a text that is not empty), and a drop of no key column that a later join reads, as the audit copy refuses it
        (`utils.key_drop`, ONE rule; D-0358 "by place" is not built: the rule is the one `add_step` applies today). Judged only in the profile `audit`; elsewhere the id is refused above (AU05)."""
        action = step.get("action")
        if recipe_tiers.audit_subset_problem(step):
            self.add("ST08", f"{where}.subset", recipe_tiers.audit_subset_problem(step), "name the one column in subset")
        if isinstance(action, str) and action not in AUDIT_ACTIONS:
            self.add("ST08", f"{where}.action", f"the audit step is '{action}'; an audit step is a filter, a column drop or a removal by key: {', '.join(AUDIT_ACTIONS)} "
                     "(a removal by key is the filter on the key column)", f"use one of {', '.join(AUDIT_ACTIONS)}")
        reason = step.get("comment")
        if not isinstance(reason, str) or not reason.strip():
            self.add("ST08", f"{where}.comment", "the audit step has no reason (comment is a text that is not empty)", "write comment: <why the step was added>")
        # The lineage rule judges by the engine's plan when the caller gives one, else by the names the recipe declares (no app caller gives one). Audit steps reach this point in the profile `audit`
        # only (D-1290: the recipes folder and BLUEPRINT refuse an audit id above), so the rule no longer has a `run` or `build` case.
        if action == action_names.DROP:
            if self._drop_gate is None:
                self._drop_gate = key_drop.DropGate(self.raw, self.plans)
            place = self._drop_gate.place_of_steps_path(steps_path)
            problem = self._drop_gate.problem(place, step.get("columns")) if place else None
            if problem:
                self.add("ST08", f"{where}.columns", problem, "use a row filter or a removal by key instead")

    def step_text_rules(self, step: dict, where: str) -> None:
        """The heading (`ui_label`) and sentence (`description`) of a group of steps (item 579) and the explanations of columns (`column_descriptions`): words for the reader, on the
        recipe's own steps only."""
        given = [key for key in STEP_WORD_KEYS if key in step]
        if not given:
            return
        if recipe_tiers.is_audit_step(step):
            self.add("ST08", f"{where}.{given[0]}", "an audit step holds no heading, sentence or explanation of a column; its reason is written in comment", f"remove {', '.join(given)}")
            return
        texts = step.get(COLUMN_TEXTS)
        if COLUMN_TEXTS in step and not (isinstance(texts, dict) and texts and all(isinstance(t, str) and t.strip() for t in texts.values())):
            self.add("ST26", f"{where}.{COLUMN_TEXTS}", f"{COLUMN_TEXTS} maps a column to a text that is not empty", f"write {COLUMN_TEXTS}: {{<column>: <what it means>}}, or remove it")
        for key in (k for k in TEXT_KEYS if k in step):
            if not isinstance(step[key], str) or not step[key].strip():
                self.add("ST24", f"{where}.{key}", f"{key} is a text that is not empty", f"write the text, or remove {key}")
        if "description" in step and "ui_label" not in step:
            self.add("ST25", f"{where}.description", "a sentence stands under a heading; this step has a description and no ui_label",
                     "add ui_label: <heading> to this step, or move the sentence to the step that has the heading")

    def steps(self, steps: list, path: str, tier: str, engine: Any = None) -> None:
        """The steps of one list. A step with an `id` is an audit step only when it has the form `audit_<8 hex>_<k>` and the recipe is an audit recipe (profile `audit`, the one
        of a session; D-1280, D-1290); an audit id in any other profile is refused (AU05), and any other `id` is refused (the app writes ids, an author never does)."""
        actions = (self.catalogs or {}).get("actions")
        last_audit = None   # (number, id) of the last audit step seen in this list: an own step after it is refused (ST16)
        for index, step in enumerate(steps, start=1):
            where = f"{path}[{index}]"
            if not isinstance(step, dict) or "action" not in step:
                self.add("ST01", where, "a step is a mapping with an action", "write - {action: <name>, ...}")
                continue
            if "id" in step:
                step_id = step["id"]
                if recipe_tiers.is_audit_step(step) and self.is_audit_recipe():
                    if step_id in self.audit_ids:
                        self.add("ST08", f"{where}.id", f"the audit id {step_id} is used twice (also at {self.audit_ids[step_id]})", "ids are unique in the recipe")
                    else:
                        self.audit_ids[step_id] = where
                    self.audit_step_rules(step, where, path)
                elif recipe_tiers.is_audit_step(step):
                    self.add("AU05", f"{where}.id", AU05_TEXT.format(what=f"the audit id {step_id} marks an audit step"), AU05_FIX)
                else:
                    self.add("ST08", f"{where}.id", "authors write no step id (the app writes it)", "remove id")
            if last_audit is not None and not recipe_tiers.is_audit_step(step) and self.is_audit_recipe():
                self.add("ST16", where, f"the step {index} ({step.get('action')}) is one of the recipe's own steps and stands after the audit step {last_audit[1]} (step {last_audit[0]}); "
                         "an audit step stands after every one of the recipe's own steps of its tier",
                         "move the audit step to the end of the steps of its tier, or remove it")
            if recipe_tiers.is_audit_step(step):
                last_audit = (index, step.get("id"))
            if "comment" in step and not isinstance(step["comment"], str):
                self.add("CM01", f"{where}.comment", "a comment is text", "write text")
            self.step_text_rules(step, where)
            for code, message, fix in step_place_problems(step.get("action"), tier, engine, self.catalogs):   # ST05, EN03, EN02: one rule with `actions_at`
                self.add(code, where, message, fix)
            name = step["action"]
            if not isinstance(name, str):
                self.add("ST01", f"{where}.action", f"the action of a step is a name (text); it is {name!r}", "write - {action: <name>, ...}")
                continue
            for param, what, fix in formula_text_problems(step):
                self.add("ST21", f"{where}.{param}", what, fix)
            compared = filter_formula_text(step)
            if compared:
                self.add("ST23", f"{where}.value", compared, "Suggestion: keep it if the cells hold these letters. A filter cannot compare with another column.", "A")
            self.filter_range_order(name, step, where)
            if actions is None:
                continue
            if name not in actions:
                legacy = (self.catalogs or {}).get("old_action_names", {}).get(name)
                close = difflib.get_close_matches(str(name), list(actions), n=1, cutoff=0.6)
                why, use = "", None
                if isinstance(legacy, dict):  # a removed name: the replacement (when one is known) and the reason
                    why, use = (f" (removed: {legacy['why']})" if legacy.get("why") else ""), legacy.get("use")
                elif legacy:
                    use = legacy
                fix = (f"Suggestion: use {use}." if use else f"Suggestion: write {close[0]}." if close
                       else "Suggestion: choose a registered action.")
                self.add("ST02", f"{where}.action", f"{name!r} is not a registered action{why}", fix)
                continue
            schema = actions[name]
            if not isinstance(schema, dict):
                continue
            for problem in step_problems(name, step, schema):
                self.add(problem.code, f"{where}.{problem.param}" if problem.param else where, problem.message, problem.fix)
            if name == action_names.CAST:
                self.cast_type(step.get("dtype"), where)
            if name == action_names.CAST and step.get("dtype") == "Decimal":
                what, fix = decimal_cast_refusal(step.get("columns"))
                self.add("ST19", f"{where}.dtype", what, f"Suggestion: {fix}")
            if name == action_names.CAST and "strict" in step and step["strict"] is not True:
                # ST20: what `strict: false` empties is named nowhere (FOR_EVE item 558; PROVISIONAL words)
                self.add("ST20", f"{where}.strict", f"With strict not true, {LOOSE_CHANGE_WHAT}.", f"Suggestion: {LOOSE_CHANGE_FIX}.")
            self.formulas(step, schema, where)
            self.formula_range_order(name, step, schema, where)
            self.quantile_advice(name, step, where)

    def filter_range_order(self, name: str, step: dict, where: str) -> None:
        """ST31 (FOR_EVE item 704; words PROVISIONAL): a range whose first value is larger than the second keeps no row. Judged from what is written, so it needs no column type."""
        value = step.get("value")
        if name == action_names.FILTER and step.get("op") == "between" and isinstance(value, (list, tuple)) and len(value) == 2 and reversed_range(*value):
            named = f" [audit step {step.get('id')}]" if recipe_tiers.is_audit_step(step) else ""
            self.add("ST31", f"{where}.value", f"the step {name} on column {step.get('column')!r} has its range written the wrong way round: "
                     f"the first value {value[0]} is larger than the second {value[1]}{named}", "Suggestion: write the smaller value first, [low, high].")

    def formula_range_order(self, name: str, step: dict, schema: dict, where: str) -> None:
        """ST31 for an `is_between` of a formula whose two ends are numbers, dates or times written as such."""
        for param, texts in _formula_texts(step, schema):
            for text in texts:
                for first, second, low, high in written_ranges(text):
                    if reversed_range(low, high):
                        self.add("ST31", f"{where}.{param}", f"the step {name} has a range written the wrong way round in its formula: "
                                 f"the first value {first} of is_between is larger than the second {second}", "Suggestion: write the smaller value first.")

    def quantile_advice(self, name: str, step: dict, where: str) -> None:
        """ST30 (advice, never blocks, D-0278, D-0279): a quantile or percentile step that does not say its `interpolation`. A formula is judged in `formulas`."""
        if name == action_names.QUANTILE:
            what = "quantile is"
        elif name == action_names.DESCRIBE and step.get("percentiles") != []:
            what = "percentiles are"
        else:
            return
        if step.get("interpolation") is None:
            self.add("ST30", where, f"the step does not say how the {what} worked out. {QUANTILE_DEFAULT}",
                     "Suggestion: did you mean interpolation: linear? Write it in the step. To keep the numbers as they are now, write interpolation: nearest.", "A")

    def cast_type(self, dtype: Any, where: str) -> None:
        """ST28: a type polars_cast cannot give. No type is ST04, a list or a mapping is ST10 and Decimal is ST19."""
        if dtype is None or isinstance(dtype, (list, dict)) or dtype == "Decimal" or is_cast_type(dtype):
            return
        what, fix = cast_type_refusal(dtype)
        self.add("ST28", f"{where}.dtype", what, fix)

    def formulas(self, step: dict, schema: dict, where: str) -> None:
        """ST06 for every formula the step holds: a parameter that is a text, a mapping of texts or a list of texts.

        A parameter takes formulas when its schema says `widget: expression` (one text) or `value_widget: expression` (the
        values of a mapping, the items of a list). A formula parameter without that mark is not read, so the registry
        test `app/tests/test_checker_reads_every_formula_place.py` fails for an action that evaluates a formula in
        a parameter the schema does not mark (D-0030).
        """
        for name, values in _formula_texts(step, schema):
            for text in values:
                for message in formula_problems(text):
                    what, fix = split_fix(message)
                    self.add("ST06", f"{where}.{name}", what, fix)
                for call in quantiles_without_interpolation(text):   # ST30 (advice, never blocks)
                    self.add("ST30", f"{where}.{name}", f"the formula calls {call} without interpolation. {QUANTILE_DEFAULT}",
                             "Suggestion: did you mean interpolation='linear'? Write it in the call. To keep the numbers as they are now, write interpolation='nearest'.", "A")

    def filter_value_problems(self, tiers: "_Tiers", tables: List[Tuple[str, Dict[str, Any]]], *, joins: bool) -> None:
        """ST12: a `modif_filter` value does not have the declared type of its column (ADR-104 point 7).

        Walks each chain of places (tier 1, a named T2, a named T3 that reads it) with the tables known at each step: a step that only removes or reorders
        rows keeps them, a join (in a joined table) adds the declared columns of its right table, any other step may change a column and ends the check of that
        chain (silent: the engine is the judge there). A column absent from every known table is not judged either. Each step is reported once, at its place.

        A wrong-typed filter value of an audit step (a step with an audit id) is reported here, before the run, naming the audit step by its id and its place;
        an audit drop of plain column names takes those columns out of the known tables (a later filter on one of them is not judged: the engine is the judge there).
        """
        for chain, first in tiers.chains():
            known = list(tables)
            for position, (place, steps_path, steps) in enumerate(chain):
                known = self._filter_segment(steps, steps_path, place, known, joins, position >= first)
                if known is None:
                    break

    def _filter_segment(self, steps: list, steps_path: str, place: str, tables: List[Tuple[str, Dict[str, Any]]], joins: bool,
                        report: bool) -> Optional[List[Tuple[str, Dict[str, Any]]]]:
        """One place of a chain for ST12; the tables known after it, None when they are not known any more."""
        for index, step in enumerate(steps, start=1):
            where = f"{steps_path}[{index}]"
            audit_place = place if recipe_tiers.is_audit_step(step) else None
            if not isinstance(step, dict):
                return None
            action = step.get("action")
            if action == action_names.FILTER:
                if report:
                    self.filter_value_at(step, f"{where}.value", tables, audit_place)
            elif audit_place is not None and action == action_names.DROP and _is_column_names(step.get("columns")) and isinstance(step.get("columns"), list):
                gone = set(step["columns"])
                tables = [(name, {k: v for k, v in fields.items() if k not in gone}) for name, fields in tables]
            elif joins and "right_ingredient" in step:
                right = self.declared_fields(step["right_ingredient"])
                if right is None:
                    return None
                tables = tables + [(step["right_ingredient"], right)]
            elif action == action_names.COMPLETE:       # it adds lines only; its marker, when written, is a true/false column
                if isinstance(step.get("new_column"), str):
                    tables = tables + [(place, {step["new_column"]: {"type": "Boolean"}})]
            elif not isinstance(action, str) or action not in JOIN_KEEPS_COLUMNS:
                return None
        return tables

    def filter_value_at(self, step: dict, where: str, tables: List[Tuple[str, Dict[str, Any]]], audit_place: Optional[str] = None) -> None:
        column, op, value = step.get("column"), step.get("op"), step.get("value")
        if not isinstance(column, str) or value is None:
            return
        owner = next(((name, fields[column]) for name, fields in tables if column in fields), None)
        declared = _declared_dtype(owner[1]) if owner else None
        if declared is None:
            return
        try:
            check_filter(op, value, declared)  # the rule of the engine: the operator fits the type, each value has it
        except FilterValueError as exc:
            named = f" [audit step {step.get('id')} at {audit_place}]" if audit_place else ""
            self.add("ST12", where, f"{exc.problem} (column {column!r} of {owner[0]!r}){named}", exc.fix)

    # -- joins
    def joins(self, raw: dict) -> None:
        joins = raw.get("joins")
        if joins is None:
            return
        if not isinstance(joins, dict):
            self.add("J01", "joins", "joins is a mapping of id to join", "write join id: {...}")
            return
        for jid, join in joins.items():
            path = f"joins.{jid}"
            self.join_ids.add(jid)
            if jid in self.schema_ids:
                self.add("X1", path, f"the id {jid!r} is also a schema", "a from: must name one thing: rename one")
            if not isinstance(join, dict):
                self.add("J01", path, "a join is a mapping", "write ui_label, from, tier1")
                continue
            old = self.from_form_keys("join", join, path, {})
            self.unknown_keys("join", join, path, "J01", {"steps": "J07"}, skip=old)
            if "ui_label" not in join and "label" not in join:   # an old `label` is told as renamed (above), not also as missing
                self.add("J02", path, "the join has no ui_label", "add ui_label")
            self.why(join, path, "J01")
            if not join.get("description"):
                self.add("J03", f"{path}.description", "The join has no description, so its grain and its join type are not stated.", "Suggestion: write the grain and the join type (spec section 13).", "A")
            self.cut_description(f"{path}.description", join.get("description"))
            if "comment" in join and not isinstance(join["comment"], str):
                self.add("CM01", f"{path}.comment", "a comment is text", "write text")
            ingredient_ids = self.join_from(join, path, jid)
            tiers = self.tiers(join, path, "J07", "join", jid)
            self.join_steps(tiers, path, ingredient_ids)
            base = self._types_after_tier1(ingredient_ids[0]) if ingredient_ids else None
            if base is not None:
                self.text_date_casts(tiers, *base)
            self.metadata_join_rule(tiers, path, ingredient_ids)
            self.metadata_listed_not_joined_rule(tiers, path, ingredient_ids)
            first = self.declared_fields(ingredient_ids[0]) if ingredient_ids else None
            if first is not None:
                self.filter_value_problems(tiers, [(ingredient_ids[0], first)], joins=True)
            self.join_columns(join, path, ingredient_ids)

    def tier2_unseen_by_joins(self, raw: dict) -> None:
        """S12 (advice, never blocks; D-1367, D-1380): a table has a named T2 with steps and a joined table reads the table. A joined table reads the tier 1 of
        the tables of its `from:` (D-0344), so the steps change the table's own places only. One advice per table, however many joins read it. The words are `recipe_tiers.tier2_unseen_words` (BLUEPRINT's form shows the same)."""
        for table_id in recipe_tiers.tables_hidden_from_joins(raw):
            section = next((s for s in (*recipe_tiers.SCHEMA_SECTIONS, "metadata_schema") if isinstance(raw.get(s), dict) and (s == "metadata_schema" or table_id in raw[s])), "")
            where = "metadata_schema" if table_id == recipe_tiers.METADATA_SCHEMA else f"{section}.{table_id}"
            self.add("S12", f"{where}.tier2", recipe_tiers.tier2_unseen_words(table_id),
                     "Suggestion: write the step in tier 1 of this table if the joins should see it", "A")

    def metadata_unused_rule(self, raw: dict) -> None:
        """S11 (D-0773): a recipe that declares the metadata table when no joined table lists it among its ingredients is refused: the metadata adds nothing to any table.

        The other two halves of the same decision are S10 (no data table) and J17 (a joined table lists the metadata and does not join it). Only a metadata that is declared and has
        data tables is judged here (S10 says the rest). The check is on the recipe as written: BLUEPRINT may hold such a recipe while it is being built (D-0773: "in blueprint this will be authorized due to building process ongoing"), so the rule runs only
        with `home_gate=True`, which HOME's gate sets and nothing else does. The wording is PROVISIONAL.
        """
        meta = recipe_tiers.METADATA_SCHEMA
        if meta not in raw or not self.data_schema_ids:
            return
        joins = raw.get("joins")
        if any(meta in recipe_tiers.join_from(join) for join in (joins.values() if isinstance(joins, dict) else [])):
            return
        self.add("S11", meta, f"the recipe declares the metadata table ({meta}) and no joined table names it in its from: the metadata adds nothing to any table",
                 f"join it onto a data table (a joined table with the data table first and {meta} in its from:, and a left join in tier 1), or remove it from the recipe")

    def join_from(self, join: dict, path: str, jid: str) -> List[str]:
        """The `from:` of a joined table (D-1454): F01 when it is missing (and no old `ingredients` is told instead, F02), J04 when it is not a list of table ids,
        F03 for a name that is no place, F05 for a place that is not a source table (a joined table reads source tables only, D-0344). A name written twice is
        refused as before (J04; the proposal F11 of the study is not built). Returns the source tables, in the order written, each once."""
        if "from" not in join:
            if "ingredients" not in join and "reads" not in join:
                self.add("F01", path, f"the joined table {jid} does not say what it reads", "add from: [<the base table>, <the tables joined onto it>]")
            return []
        listed = join["from"]
        if not isinstance(listed, list) or not listed:
            self.add("J04", f"{path}.from", "from: of a joined table is a list of table ids, at least one; the first is the base", "write from: [Table] or from: [Table, Other]")
            return []
        ids: List[str] = []
        for index, name in enumerate(listed, start=1):
            where = f"{path}.from[{index}]"
            if not isinstance(name, str):
                self.add("J04", where, f"an entry of from: is the id of a table (text); it is {name!r}", "write from: [Table, Other]")
                continue
            if not self.from_names_a_place(name, where, jid):
                continue
            if self.place_kind[name] != "table":
                self.add("F05", where, f"{jid} is a joined table: it reads source tables only, and {name!r} is {self.kind_words(name)}",
                         "name a table of data_schemas, additional_datasets_schemas or metadata_schema")
                continue
            if name in ids:
                self.add("J04", where, f"{name!r} appears twice", "list each table once")
                continue
            ids.append(name)
        return ids

    def join_steps(self, tiers: "_Tiers", path: str, ingredient_ids: List[str]) -> None:
        tier1 = tiers.tier1 or []
        for place, steps_path, steps in tiers.segments():
            for index, step in enumerate(steps, start=1):
                if not isinstance(step, dict) or "right_ingredient" not in step:
                    continue
                where = f"{steps_path}[{index}]"
                right_is_text = isinstance(step["right_ingredient"], str)
                if place.startswith("T1:") and right_is_text:  # the key checks compare tables by id: they need a text id
                    self.join_key_problems(tier1, index - 1, where, ingredient_ids)
                    self.join_advices(tier1, index - 1, where, ingredient_ids)
                if not right_is_text:
                    self.add("J05", f"{where}.right_ingredient", f"right_ingredient of a join step is the id of a table of from: (text); it is {step['right_ingredient']!r}",
                             "write right_ingredient: Table")
                elif step["right_ingredient"] not in ingredient_ids:
                    self.add("J05", where, f"right_ingredient {step['right_ingredient']!r} is not a table of the from: of this join", "list it in from:")
                # a join on conditions has no key columns: its predicates say which rows match
                if step.get("action") == action_names.JOIN and step.get("how") == "cross":
                    self.add("J05", f"{where}.how", join_keys.CROSS_JOIN_PROBLEM, join_keys.CROSS_JOIN_FIX)  # no key to write, so nothing about on and left_on is said
                elif step.get("action") != action_names.JOIN_WHERE and ("on" in step or True in step) == ("left_on" in step or "right_on" in step):
                    self.add("J05", where, "write either on, or left_on with right_on", "choose one form")
                if True in step:
                    self.add("T07", where, "an unquoted on became the key true", "quote it: 'on'")
                for key_name in ("on", "left_on", "right_on", "by", "by_left", "by_right"):
                    value = step.get(True) if key_name == "on" and "on" not in step else step.get(key_name)
                    if value is not None and not _is_column_names(value):
                        self.add("J05", f"{where}.{key_name}", f"{key_name} of a join is a column name or a list of column names; it is {value!r}",
                                 "write the column names as text: on: sample_id, or on: [sample_id, gene_id]")

    def metadata_join_rule(self, tiers: "_Tiers", path: str, ingredient_ids: List[str]) -> None:
        """J16 (D-0633, D-0586): a join that brings in the metadata has the data table first and joins the metadata onto it with `how: left` in tier 1.

        Refused: a join whose first table of `from:` (D-1454) is the metadata while a data table is joined onto it, and a step that joins the metadata
        with any other `how`, or with the as-of or the on-conditions join. Not affected: a join of look-up tables (`additional_datasets_schemas`)
        and a join with no data table (the metadata alone, or the metadata with a look-up). A join outside tier 1 is refused by ST05.
        The message wording is PROVISIONAL (D-0633: not decided).
        """
        meta = recipe_tiers.METADATA_SCHEMA
        if meta not in ingredient_ids or not any(i in self.data_schema_ids for i in ingredient_ids):
            return
        fix = ("write the data table first (the first table of from:) and join the metadata onto it: "
               f"- {{action: {action_names.JOIN}, right_ingredient: {meta}, 'on': <id column>, how: left}}")
        if ingredient_ids[0] == meta:
            self.add("J16", f"{path}.from", f"the join starts from the metadata ({meta}) and joins a data table onto it: the metadata must come "
                     "after the data table, as its left join (a line with no metadata then stays, marked, and no line of the data is lost)", fix)
        for index, step in enumerate(tiers.tier1 or [], start=1):
            if not isinstance(step, dict) or step.get("right_ingredient") != meta:
                continue
            if step.get("action") != action_names.JOIN or step.get("how") != "left":
                what = step.get("how") if step.get("action") == action_names.JOIN and "how" in step else (
                    "no how (Polars then joins inner)" if step.get("action") == action_names.JOIN else step.get("action"))
                self.add("J16", f"{path}.tier1.steps[{index}]", f"the metadata ({meta}) is joined with {what}: a join with the metadata is a left join "
                         "from the data table, so that no line of the data is lost and a line with no metadata stays", fix)

    def metadata_listed_not_joined_rule(self, tiers: "_Tiers", path: str, ingredient_ids: List[str]) -> None:
        """J17 (D-0637): a joined table that names the metadata in its `from:` (D-1454) but has no join step in tier 1 that joins it is refused.

        The metadata that is the base of the join (the first and only table to start from) needs no join step; a join that starts from it and joins a
        data table onto it is refused by J16. A look-up listed and not joined is not this check's business. The wording is PROVISIONAL (D-0637 gives the rule, not the words).
        """
        meta = recipe_tiers.METADATA_SCHEMA
        if meta not in ingredient_ids or ingredient_ids[0] == meta:
            return
        if any(isinstance(step, dict) and step.get("right_ingredient") == meta for step in tiers.tier1 or []):
            return
        self.add("J17", f"{path}.from", f"the join names the metadata ({meta}) in its from: but no step in tier 1 joins it: the metadata would not be in the table",
                 f"join it with a left join from the data table: - {{action: {action_names.JOIN}, right_ingredient: {meta}, 'on': <id column>, how: left}}, "
                 "or remove it from from:")

    def join_advices(self, tier1: list, position: int, where: str, ingredient_ids: List[str]) -> None:
        """J12, J13 (advice, never block): a join of a table with itself; a join key declared as a float.

        J12 (D-0183, Eve 2026-11-16): the right table is the first table of the join or a table joined by an earlier step.
        Every kind of join, every `how`, the same or other key columns, and the as-of join and the join on conditions give
        it; none is an error, Polars reports nothing for it. `join_keys.self_join` decides, `join_keys.self_join_text` writes
        the text; the build asks the same two functions and adds the row numbers.

        J13: a key declared Float32 or Float64 turns identifiers written differently ("001", "1", "1.0") into one number,
        and a join then merges different samples without a message (JOIN-FLOAT-1). The engine keeps what the recipe
        declares; the advice says what it means.
        """
        step = tier1[position]
        if not isinstance(step.get("action"), str):
            return  # ST01 reports it
        if any(isinstance(b, dict) and "right_ingredient" in b and not isinstance(b["right_ingredient"], str) for b in tier1[:position]):
            return  # an earlier join step has no text id for its right table: J05 reports it, and the tables joined so far are not known
        if ingredient_ids and isinstance(step.get("how"), (str, type(None))):  # a `how` of another shape is refused by the parameter check (ST10)
            found = join_keys.self_join(ingredient_ids[0], tier1[:position], step)
            if found is not None:
                what, fix = join_keys.self_join_text(found)
                self.add("J12", where, what, fix, "A")
        on = step.get("on", step.get(True))
        left_keys = _as_list(on if on is not None else step.get("left_on"))
        right_keys = _as_list(on if on is not None else step.get("right_on"))
        right_id = step["right_ingredient"]
        if (on is None and ("left_on" not in step or "right_on" not in step)) or len(left_keys) != len(right_keys) or not ingredient_ids:
            return
        if not all(isinstance(k, str) for k in left_keys + right_keys):
            return
        left_tables = [ingredient_ids[0]]
        for before in tier1[:position]:
            if not isinstance(before, dict):
                return
            if "right_ingredient" in before:
                if not isinstance(before["right_ingredient"], str):
                    return  # J05 reports it
                left_tables.append(before["right_ingredient"])
        fields_by_table = {table: self.declared_fields(table) for table in set(left_tables) | {right_id}}
        for table, columns in ((None, left_keys), (right_id, right_keys)):
            tables = [t for t in dict.fromkeys(left_tables)] if table is None else [table]
            for column in columns:
                for name in tables:
                    fields = fields_by_table.get(name)
                    field = fields.get(column) if isinstance(fields, dict) else None
                    declared = _declared_dtype(field) if field is not None else None
                    if declared is not None and declared in (pl.Float32, pl.Float64):
                        self.add("J13", where,
                                 f"The join key {column!r} is declared {declared} in {name!r}. Identifiers written differently "
                                 "(for example 001, 1 and 1.0) become the same number, leading zeros are lost, and the join merges different ids without a message.",
                                 f"Suggestion: declare the key as a text type in input_fields of {name!r} (for example String or Categorical, as for other identifiers).",
                                 "A")
                        break

    def declared_fields(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        """The columns a table has after its ingestion and tier 1, from its declaration; None when a tier-1 step could change them.

        The ingestion keeps the declared columns only and gives each its declared type, so input_fields is the table
        when tier 1 has no step, or only steps that remove rows (JOIN_KEEPS_COLUMNS). Any other step may create, rename,
        drop or cast a column: then nothing is known here and the build check stays the judge.
        """
        schema = self.schema_bodies.get(dataset_id) if isinstance(dataset_id, str) else None
        if not isinstance(schema, dict) or not isinstance(schema.get("input_fields"), dict) or not schema["input_fields"]:
            return None  # an empty input_fields makes the ingestion keep every column of the file
        tier1 = schema.get("tier1")
        if tier1 is not None:
            if not isinstance(tier1, dict) or not isinstance(tier1.get("steps") or [], list):
                return None
        fields = schema["input_fields"]
        # the steps run in the order written: a step that only removes rows keeps the columns; an AUDIT step (an audit id) that drops plain column names takes them out;
        # anything else makes them unknown (the author's own drop stays "unknown", as before)
        for step in (tier1.get("steps") or []) if tier1 is not None else []:
            action = step.get("action") if isinstance(step, dict) else None
            if not isinstance(action, str):
                return None
            if action in JOIN_KEEPS_COLUMNS:
                continue
            if recipe_tiers.is_audit_step(step) and action == action_names.DROP and isinstance(step.get("columns"), list) and all(isinstance(c, str) for c in step["columns"]):
                fields = {k: v for k, v in fields.items() if k not in step["columns"]}
                continue
            return None
        return fields

    def join_key_problems(self, tier1: list, position: int, where: str, ingredient_ids: List[str]) -> None:
        """J11, J10, J09: the build refuses a join with unequal key lists, a missing key or keys of different types (JOIN-KEY-TYPES-1).

        Asks the same rule as DataAssembler._check_join_key_types (utils.join_keys, JOIN-KEY-ONE-1), and says nothing when the declarations cannot tell: a step before
        the join that is not a join or a row filter may change the left table, and a tier-1 step of a schema may change it.
        """
        step = tier1[position]
        on = step.get("on", step.get(True))
        left_keys = _as_list(on if on is not None else step.get("left_on"))
        right_keys = _as_list(on if on is not None else step.get("right_on"))
        right_id = step["right_ingredient"]
        if on is None and ("left_on" not in step or "right_on" not in step):
            return  # J05 reports it
        if join_keys.key_length_problem(left_keys, right_keys):  # the one rule (utils.join_keys, JOIN-KEY-ONE-1)
            self.add("J11", where, f"the key lists of the join differ in length: left_on has {len(left_keys)} column(s) {left_keys} "
                     f"and right_on has {len(right_keys)} column(s) {right_keys}",
                     "write left_on and right_on with the same number of columns, paired by position, or write 'on' when the columns have the same name in both tables")
            return
        if not all(isinstance(k, str) for k in left_keys + right_keys) or not ingredient_ids:
            return
        # The left table at this step: the first ingredient, plus the columns of the tables joined before.
        left_tables = [ingredient_ids[0]]
        for before in tier1[:position]:
            if not isinstance(before, dict):
                return
            if "right_ingredient" in before:
                if not isinstance(before["right_ingredient"], str):
                    return  # J05 reports it
                left_tables.append(before["right_ingredient"])
            elif not isinstance(before.get("action"), str) or before.get("action") not in JOIN_KEEPS_COLUMNS:
                return
        left_fields = [(table, self.declared_fields(table)) for table in left_tables]
        right_fields = self.declared_fields(right_id)
        if right_fields is None or any(fields is None for _, fields in left_fields) or right_id not in self.schema_bodies:
            return
        # The types the declarations give; a column a step before may have created is known by name only (None: no difference).
        left_types: Dict[str, Any] = {}
        for _, fields in left_fields:
            for column, declaration in fields.items():
                left_types.setdefault(column, _declared_dtype(declaration))
        for key in left_keys:
            if len(left_tables) > 1 and key.endswith("_right"):  # Polars names a clashing column of an earlier join name_right
                left_types.setdefault(key, None)
        right_types = {column: _declared_dtype(field) for column, field in right_fields.items()}
        problem = join_keys.join_key_problem(left_types, right_types, left_keys, right_keys)  # the one rule (utils.join_keys)
        if problem is None:
            return
        if problem["kind"] == "missing":
            missing = [f"{key!r} is not declared in the left table ({', '.join(table for table, _ in left_fields)})" for key in problem["missing_left"]]
            missing += [f"{key!r} is not declared in {right_id}" for key in problem["missing_right"]]
            self.add("J10", where, "a join key column is not declared in input_fields: " + "; ".join(missing),
                     "write the key column names as they are in each table: 'on' for a name that is the same in both, left_on and right_on for names that differ; "
                     "the left table is the table at this step, so a column of a table joined later is not in it yet")
            return
        for pair in problem["differing"]:
            left_col, right_col, left_type, right_type = pair["left_column"], pair["right_column"], pair["left_type"], pair["right_type"]
            names = f"column {left_col!r}" if left_col == right_col else f"column {left_col!r} (left) and {right_col!r} (right)"
            self.add("J09", where, f"the join key types differ: {names} is {left_type} in the left table and {right_type} in {right_id}",
                     f"declare the same type for this field in input_fields of both tables. A polars_cast step before the join changes only the left table "
                     f"(the table at this step); the type of {right_id} is changed in its own input_fields or by a polars_cast step in its own tier1. "
                     "The engine does not change the type of a join key for you")

    def every_action_is_text(self) -> bool:
        """True when every step of every tier-1 list of the schemas and the joins names its action in text (or is not a mapping)."""
        bodies = list(self.schema_bodies.values())
        joins = self.raw.get("joins") if isinstance(self.raw, dict) else None
        bodies += list(joins.values()) if isinstance(joins, dict) else []
        for body in bodies:
            tier1 = body.get("tier1") if isinstance(body, dict) else None
            steps = tier1.get("steps") if isinstance(tier1, dict) else None
            for step in steps if isinstance(steps, list) else []:
                if isinstance(step, dict) and not isinstance(step.get("action"), str):
                    return False
        return True

    def join_columns(self, join: dict, path: str, ingredient_ids: List[str]) -> None:
        """J08 needs the recipe graph: a column in both ingredients that is not a join key is renamed silently by Polars."""
        if self.graph is None or len(ingredient_ids) < 2:
            return
        tier1 = join.get("tier1")
        steps = tier1.get("steps") if isinstance(tier1, dict) else None
        if not isinstance(steps, list):
            return
        if not self.every_action_is_text():
            return  # the graph reads the columns through the action names; ST01 reports a step whose action is not text
        base_columns = self.graph.columns_of(ingredient_ids[0])
        for index, step in enumerate(steps, start=1):
            if not isinstance(step, dict) or "right_ingredient" not in step or not isinstance(step["right_ingredient"], str):
                continue
            right = self.graph.columns_of(step["right_ingredient"])
            if base_columns is None or right is None:
                continue
            if not all(_is_column_names(step.get(k)) for k in ("on", "left_on", "right_on", "by", "by_left", "by_right")) \
                    or not _is_column_names(step.get(True)):
                continue  # a join key that is not text is reported (J05) by join_steps; no column comparison is possible
            keys = set(_as_list(step.get("on", step.get(True)))) | set(_as_list(step.get("left_on"))) | set(_as_list(step.get("right_on")))
            keys |= set(_as_list(step.get("by"))) | set(_as_list(step.get("by_left"))) | set(_as_list(step.get("by_right")))  # the `by` columns of an as-of join are merged, not renamed
            clash = sorted((set(base_columns) & set(right)) - keys)
            if clash:
                self.add("J08", f"{path}.tier1.steps[{index}]",
                         f"the column {clash[0]!r} is in both {ingredient_ids[0]} and {step['right_ingredient']} and is not a join key; "
                         "Polars would rename the second one silently",
                         "rename or drop one of them before the join")

    # -- the names of the ids (D-1279, D-1286)
    def id_names(self, raw: dict) -> None:
        """N01 and N02: the ids become file and folder names (the stored tables, the export, the audit recipe), so each id is of the portable set (Latin letters with accents such as the Nordic ones,
        digits, `_`, `-`), is not a name Windows reserves and is not too long as a name (N01), and no two ids of one kind are the same id: they differ only by capitals or only by the Unicode form,
        which a file system that ignores capitals (Windows, macOS) or stores the other form (macOS) would put in one place (N02). The id is judged in NFC and never changed. PROVISIONAL words.
        The group id is the exception (D-1305, replaces D-1286 for group ids only): free text, so N01 refuses only a character no file name can hold, a space or dot at the end, a reserved name and
        a length over the limits; N02 still refuses two group ids that are one id by capitals or Unicode form. A `ui_label` is never checked here."""
        def judge(identifier: Any, path: str, kind: str) -> None:
            problem = portable_names.id_problem(identifier, kind=kind, free_text=kind == "group id")
            if problem:
                self.add("N01", path, problem[0].upper() + problem[1:], "rename it: the name of a thing in the data goes in ui_label, free text; the id only names a file")

        def clash(ids: Iterable[Any], where: str, kind: str) -> None:
            for group in portable_names.collision_groups(i for i in ids if isinstance(i, str)):
                self.add("N02", where, f"the {kind} ids {' and '.join(repr(i) for i in group)} are the same id: they differ only by capitals or by the Unicode form of a letter, and a file system "
                         "that ignores capitals (Windows, macOS) would put them in one file", "rename all but one of them")

        if "id" in raw:
            judge(raw["id"], "id", "recipe id")
        tables: List[Any] = []
        for section in ("data_schemas", "additional_datasets_schemas", "joins"):
            body = raw.get(section)
            if isinstance(body, dict):
                for tid in body:
                    judge(tid, f"{section}.{tid}", "join id" if section == "joins" else "table id")
                    tables.append(tid)
        # D-1463: tables, joined tables, named T2s and named T3s share ONE name space (a plot id does not: it has its own, P07); a named place id has the form
        # of a table id (D-1286). Two places with the very same id are refused here when one of them is a named place (two tables: S02; a table and a join: X1).
        named = ("t2", "t3", "ps")
        seen: Dict[str, Tuple[str, str]] = {}
        for name, kind, path in self.place_written:
            if kind in named:
                judge(name, path, "place id")
                tables.append(name)
            if name in seen and (kind in named or seen[name][0] in named):
                self.add("N02", path, f"the id {name!r} names two places, {seen[name][1]} and {path}: tables, joined tables and named places share one name space, "
                         "so a from: would not know which one it reads", "rename one of them")
            seen.setdefault(name, (kind, path))
        clash(tables, "data_schemas", "table and place")
        groups = raw.get("analysis_groups")
        if isinstance(groups, dict):
            plot_ids: List[Any] = []
            for gid, group in groups.items():
                judge(gid, f"analysis_groups.{gid}", "group id")
                plots = group.get("plots") if isinstance(group, dict) else None
                for pid in (plots if isinstance(plots, dict) else {}):
                    plot_ids.append(pid)
                    if portable_names.is_snake(pid):          # a plot id of the wrong form is P03's: it is not told twice
                        judge(pid, f"analysis_groups.{gid}.plots.{pid}", "plot id")
            clash(groups, "analysis_groups", "group")
            clash(plot_ids, "analysis_groups", "plot")

    # -- groups, plots, spec
    def groups(self, raw: dict) -> None:
        groups = raw.get("analysis_groups")
        if groups is None:
            return
        if not isinstance(groups, dict):
            self.add("G01", "analysis_groups", "analysis_groups is a mapping of id to group", "write group id: {ui_label, plots}")
            return
        plots_found = 0
        first_group: Dict[str, Any] = {}  # plot id -> the first group that wrote it (P07)
        for gid, group in groups.items():
            path = f"analysis_groups.{gid}"
            if not isinstance(group, dict):
                self.add("G01", path, "a group is a mapping", "write ui_label and plots")
                continue
            self.unknown_keys("group", group, path, "G01")
            if "ui_label" not in group and "label" not in group:  # an old `label` is told as renamed (above), not also as missing
                self.add("G01", path, "the group has no ui_label (the tab text)", "add ui_label")
            if not group.get("description"):
                self.add("G02", f"{path}.description", "The group has no description, so the question its plots answer is not stated.", "Suggestion: write the question its plots answer.", "A")
            self.cut_description(f"{path}.description", group.get("description"))
            if "comment" in group and not isinstance(group["comment"], str):
                self.add("CM01", f"{path}.comment", "a comment is text", "write text")
            plots = group.get("plots")
            if not isinstance(plots, dict):
                self.add("G01", f"{path}.plots", "plots is a mapping of id to plot", "write plot id: {ui_label, from, mapping, layers}")
                continue
            for pid, plot in plots.items():
                plots_found += 1
                if pid in first_group:
                    # P07: PROVISIONAL wording (the owner judges words later). Without it the app lists the plots by id and the later entry
                    # silently replaces the earlier one (`recipe_tiers.plot_entries`), D-0050.
                    self.add("P07", f"{path}.plots.{pid}",
                             f"the plot id {pid!r} is written in two groups, {first_group[pid]!r} and {gid!r}",
                             "give each plot its own id, or remove one of the two entries")
                else:
                    first_group[pid] = gid
                self.plot(plot, f"{path}.plots.{pid}", pid)
        if self.profile in ("run", "gallery", "audit") and plots_found == 0:
            self.add("T09", "analysis_groups", "profile run needs at least one group with one plot", "add a group with a plot")

    def plot(self, plot: Any, path: str, pid: str) -> None:
        """A plot entry (D-0237, D-0253): the content of the plot is written in the entry itself, there is no `spec:`. It says what it reads with `from:`
        (D-1425: a table, a named T2 or a named T3) and holds no steps (D-1426, F06)."""
        if not portable_names.is_snake(pid):
            self.add("P03", path, f"the plot id {pid!r} is not a valid plot id", "start with a lowercase letter (the Nordic ones too), then use lowercase letters, digits, underscores and hyphens; no space")
        if not isinstance(plot, dict):
            self.add("P01", path, "a plot is a mapping", "write ui_label, from, mapping and layers")
            return
        old = self.from_form_keys("plot", plot, path, self.plot_words(plot, pid))
        self.unknown_keys("plot", plot, path, "P01", skip=old)
        if "ui_label" not in plot and "label" not in plot:  # an old `label` is told as renamed (above), not also as missing
            self.add("P01", path, "ui_label is required", "add ui_label")
        self.why(plot, path, "P01")
        self.figure_texts(plot, path)
        if "from" in plot:
            self.from_names_a_place(plot["from"], f"{path}.from", f"plot {pid}")
        elif not any(key in plot for key in ("target_dataset", "reads")):   # an old key is told as F02, not also as missing
            self.add("F01", path, f"plot {pid} does not say what it reads", "add from: <a table, a named T2 or a named T3>")
        if not plot.get("description"):
            self.add("P02", f"{path}.description", "The plot has no description, so what is drawn and counted is not stated.", "Suggestion: write what is drawn and counted (spec section 13).", "A")
        self.cut_description(f"{path}.description", plot.get("description"))
        if "comment" in plot and not isinstance(plot["comment"], str):
            self.add("CM01", f"{path}.comment", "a comment is text", "write text")
        if "plot_engine" in plot:
            self.engine_value(plot["plot_engine"], "plot_engine", f"{path}.plot_engine")
        if "taxonomy" in plot and not isinstance(plot["taxonomy"], dict):
            self.add("P01", f"{path}.taxonomy", "taxonomy is a mapping of axis to term", "write taxonomy: {family: ..., ...}")
        if "spec" not in plot:  # an old `spec` holds the content: told once as an old shape, the content is judged after the rewrite
            self.plot_content(plot, path)

    def figure_texts(self, plot: dict, path: str) -> None:
        """`figure_caption` (one text) and `figure_remarks` (a list of sentences), the texts beside the picture (D-1961 to D-1963). Shown as text only."""
        if "figure_caption" in plot:
            caption = plot["figure_caption"]
            if not isinstance(caption, str) or not caption.strip():
                self.add("P01", f"{path}.figure_caption", "figure_caption is one text, the caption for a publication", "write figure_caption: <text>, or remove it")
            self.cut_description(f"{path}.figure_caption", caption, "figure_caption")
        if "figure_remarks" in plot:
            remarks = plot["figure_remarks"]
            if not isinstance(remarks, list) or not all(isinstance(item, str) and item.strip() for item in remarks):
                self.add("P01", f"{path}.figure_remarks", "figure_remarks is a list of sentences, each a text",
                         "write figure_remarks: with one '- <sentence>' per line, or remove it")
                return
            for index, item in enumerate(remarks, start=1):
                self.cut_description(f"{path}.figure_remarks[{index}]", item, "remark")

    def plot_words(self, plot: dict, pid: str) -> Dict[str, str]:
        """The words of F06 for one plot: its id, the table it reads (from `from:`, else an old `target_dataset`) and where its steps belong: a named T3 when
        that table has a named T2, else a named T2 (D-1470: no named T3 on a table without a named T2)."""
        source = plot.get("from", plot.get("target_dataset"))
        table = self.place_table.get(source) if isinstance(source, str) else None
        if table is None:
            return {"plot": pid, "table": "the table it reads", "named_place": "a named place"}
        place = ("a named T3 (under tier3:, with from: one of its named T2s)" if self.named_t2_of.get(table)
                 else f"a named T2 (under tier2:, with from: {table})")
        return {"plot": pid, "table": table, "named_place": place}

    def plot_content(self, plot: dict, path: str) -> None:
        """The content of a plot (mapping, layers, theme, ...): the checks PS03 to PS06, read from the entry (PS01, unknown key of a spec, is retired: an unknown key of
        the entry is P01; PS02, the old `target_dataset`, is retired: what a plot reads is its `from:`, F01 and F03)."""
        if "mapping" not in plot or "layers" not in plot:
            self.add("PS03", path, "mapping and layers are required", "add mapping and layers")
        layers = plot.get("layers")
        if isinstance(layers, list):
            self.layers(layers, f"{path}.layers", plot_engine=self.effective_engine("plot_engine", plot))
            for index, message, suggestion in _bars_on_an_uneven_axis(layers, plot.get("mapping")):
                self.add("PS08", f"{path}.layers[{index}]", message, suggestion, "A")
            self.zoom(layers, path)
        elif "layers" in plot:
            self.add("PS03", f"{path}.layers", "layers is a list", "write layers: [{name: plotnine_geom_point}]")
        mapping = plot.get("mapping")
        if isinstance(mapping, dict) and mapping.get("weight") is not None:
            self.smooth_weight(mapping["weight"], layers, path)
            self.weight_use(mapping["weight"], layers, path)
        if isinstance(mapping, dict):
            self.unshown(mapping, layers, path)
            self.numbers_on_categories(mapping, layers, plot.get("from"), path)
        if isinstance(mapping, dict) and "facet_by" in mapping and facet_variable_problems(mapping["facet_by"]):
            shown = ", ".join(repr(r) for r in facet_variable_problems(mapping["facet_by"]))
            self.add("PS06", f"{path}.mapping.facet_by", f"the facet variable {shown} is not a plain column name",
                     "Suggestion: write a column of the data (letters, digits, underscore, space, dot or dash); to facet by a computed value, add a recipe step that makes the column first")
        theme = plot.get("theme")
        themes = (self.catalogs or {}).get("themes")
        if theme is not None and themes is not None and (not isinstance(theme, str) or theme not in themes):
            self.add("PS05", f"{path}.theme", f"{theme!r} is not a registered theme" + ("" if isinstance(theme, str) else " (the theme is a name, text)"),
                     "write one of " + ", ".join(sorted(themes)))
        for what, suggestion in guides_block_problems(plot.get("guides")):
            self.add("PS06", f"{path}.guides", what, suggestion)
        self.lost_settings(plot, path)
        if "filters" in plot:
            self.add("P06", f"{path}.filters", "a plot holds no filters: a filter is a step, and a plot only draws",
                     "write the filters as steps of a named place of the table the plot reads, and set from: to that place")

    def zoom(self, layers: list, path: str) -> None:
        """PS04: a zoom that would show another part of an axis than its numbers say (`utils.axis_zoom`, FOR_EVE item 573); the coordinate or the scale may come
        from `plot_defaults`."""
        defaults = self.raw.get("plot_defaults")
        everywhere = defaults.get("layers") if isinstance(defaults, dict) else None
        everywhere = everywhere if isinstance(everywhere, list) else []
        for place, key, what, fix in zoom_refusals([*everywhere, *layers]):
            where = f"plot_defaults.layers[{place + 1}]" if place < len(everywhere) else f"{path}.layers[{place - len(everywhere) + 1}]"
            where = f"{where}.params.{key}"
            # the advice about a zoom says nothing next to the refusal; a coordinate of plot_defaults is told once for the recipe
            self.refused_zooms.add(where)
            self.result.problems = [p for p in self.result.problems if (p.code, p.path, p.message) != ("PS04", where, what)]
            self.add("PS04", where, what, fix)

    def lost_settings(self, plot: Optional[dict], path: str) -> None:
        """PS11 and PS13 (`utils.plot_settings`): a setting that is lost, or does nothing. Advices only: the figure is drawn."""
        if self.catalogs is not None:
            for code, where, what, fix in setting_advices(plot, self.raw.get("plot_defaults"), self.catalogs, path):
                self.add(code, where, what, fix, "A")

    def unshown(self, mapping: dict, layers: Any, path: str) -> None:
        """PS15: a column tied to a look that no layer of the plot can show (`utils.plot_looks`). Silent when a layer is not
        known here: the draw judges every figure."""
        catalog = (self.catalogs or {}).get("looks")
        if catalog is None:
            return
        defaults = self.raw.get("plot_defaults")
        everywhere = defaults.get("layers") if isinstance(defaults, dict) else None
        taken, shapes = set(), []
        for layer in [*(everywhere if isinstance(everywhere, list) else []), *(layers if isinstance(layers, list) else [])]:
            name = layer.get("name") if isinstance(layer, dict) else None
            if not isinstance(name, str) or not (is_family(name, "geom") or is_family(name, "stat")):
                continue
            params = layer["params"] if isinstance(layer.get("params"), dict) else {}
            drawn = plotnine_name_of(name)
            entry = catalog["objects"].get(drawn)
            if entry is None:
                return
            if params.get("inherit_aes", entry["inherits"]) is False:
                continue
            family, other = ("geom", "stat") if is_family(drawn, "geom") else ("stat", "geom")
            written = params.get(other) if isinstance(params.get(other), str) else entry[other]
            with_it = catalog["objects"].get(f"{other}_{str(written).split(f'{other}_')[-1]}")
            if with_it is None:
                return
            stat = drawn if family == "stat" else f"stat_{str(written).split('stat_')[-1]}"
            replaced = catalog["replaced"].get(stat, set()) if not (stat == "stat_bindot" and params.get("binaxis") == "y") else set()
            taken |= (entry["takes"] | with_it["takes"]) - replaced
            shapes.append(drawn if family == "geom" else f"geom_{str(written).split('geom_')[-1]}")
        if not shapes:
            return
        for look, what, fix in unshown_looks(mapping, taken, catalog["known"], ", ".join(dict.fromkeys(shapes))):
            self.add("PS15", f"{path}.mapping.{look}", what, fix)

    def numbers_on_categories(self, mapping: dict, layers: Any, source: Any, path: str) -> None:
        """PS16: a list of categories written as the limits of x or y, for a column of numbers. Judged when the plot reads a source table, whose
        types are declared; the draw judges every figure."""
        types = self._types_after_tier1(source)
        if types is None:
            return
        defaults = self.raw.get("plot_defaults")
        everywhere = defaults.get("layers") if isinstance(defaults, dict) else None
        for layer in [*(everywhere if isinstance(everywhere, list) else []), *(layers if isinstance(layers, list) else [])]:
            name = layer.get("name") if isinstance(layer, dict) else None
            axis = scale_aesthetic(name) if isinstance(name, str) else None
            if axis not in ("x", "y") or not plotnine_name_of(name).endswith("discrete"):
                continue
            params = layer.get("params")
            column = mapping.get(axis)
            dtype = types[0].get(column) if isinstance(column, str) else None
            if isinstance(params, dict) and isinstance(params.get("limits"), list) and dtype is not None and dtype.is_numeric():
                self.add("PS16", f"{path}.mapping.{axis}", f"the limits written for {axis} name categories, and the column '{column}' holds numbers: "
                         "each number would stand at the place with that number, under the name of another value",
                         f"make the column text, or ordered categories, in a step of the recipe, or take the layer {name} out")

    def weight_use(self, column: Any, layers: Any, path: str) -> None:
        """PS12: a weight that a layer of the plot would leave out (`utils.weight_use`); the layers of `plot_defaults` are drawn in every plot."""
        defaults = self.raw.get("plot_defaults")
        read = []
        for where, found in (("plot_defaults.layers", defaults.get("layers") if isinstance(defaults, dict) else None), (f"{path}.layers", layers)):
            for index, layer in enumerate(found if isinstance(found, list) else [], start=1):
                if not (isinstance(layer, dict) and isinstance(layer.get("name"), str)):
                    continue
                params = layer["params"] if isinstance(layer.get("params"), dict) else {}
                if params.get("inherit_aes") is not False:
                    read.append((f"{where}[{index}]", layer["name"], statistic_of(layer["name"], params)))
        for found, what, fix in ignored_weights([statistic for _, _, statistic in read], column):
            where, name, _ = read[found]
            what = f"{name}: {what}"
            self.add("PS12", where, what if where.startswith(path) else f"in {path}, {what}", fix)

    def smooth_weight(self, column: Any, layers: Any, path: str) -> None:
        """PS10: the weight of the plot's mapping reaches a trend line that ignores it (FOR_EVE item 428; PROVISIONAL words): a smooth layer by its method, quantile lines always. The layers of
        `plot_defaults` are drawn in every plot, so they are read with the mapping of each plot."""
        defaults = self.raw.get("plot_defaults")
        everywhere = defaults.get("layers") if isinstance(defaults, dict) else None
        for where, found in ((f"{path}.layers", layers), ("plot_defaults.layers", everywhere)):
            for index, layer in enumerate(found if isinstance(found, list) else [], start=1):
                if not (isinstance(layer, dict) and isinstance(layer.get("name"), str)):
                    continue
                params = layer["params"] if isinstance(layer.get("params"), dict) else {}
                if params.get("inherit_aes") is False:
                    continue
                key = "params.method"
                if draws_smooth(layer["name"], params):
                    words = ignored_weight_words(params.get("method"), column)
                elif draws_quantile(layer["name"], params):
                    words, key = quantile_weight_words(column), "name"
                else:
                    continue
                if words:
                    what = words[0] if where != "plot_defaults.layers" else f"in {path}, {words[0]}"
                    self.add("PS10", f"{where}[{index}].{key}", f"{layer['name']}: {what}", words[1])

    def layers(self, layers: list, path: str, *, needs_geom: bool = True, plot_engine: Any = None) -> None:
        components = (self.catalogs or {}).get("components")
        arguments = (self.catalogs or {}).get("component_arguments", {})
        kinds = (self.catalogs or {}).get("component_kinds", {})
        list_only = (self.catalogs or {}).get("component_list_only", {})
        refused = (self.catalogs or {}).get("component_refused", {})     # offered by plotnine, never writable: (why, how to get the effect)
        has_geom = False
        for index, layer in enumerate(layers, start=1):
            where = f"{path}[{index}]"
            if not isinstance(layer, dict) or "name" not in layer:
                self.add("PS04", where, "a layer is {name: <component>, params: {...}}", "write - {name: plotnine_geom_point}")
                continue
            self.unknown_keys("layer", layer, where, "PS04")
            if "comment" in layer and not isinstance(layer["comment"], str):
                self.add("CM01", f"{where}.comment", "a comment is text", "write text")
            name = layer["name"]
            self.check_engine_of("component", name, plot_engine, where, "layer")
            has_geom = has_geom or (isinstance(name, str) and is_family(name, "geom", "stat"))
            if isinstance(name, str) and isinstance(layer.get("params"), dict):
                # PS07: numbers fix an axis (FOR_EVE item 446; PROVISIONAL reading and words). The data decide whether something is lost, so this is an advice
                for key, kind, axis, value in _fixed_axes(name, layer["params"]):
                    message, suggestion = _fixed_axis_words(kind, axis, value)
                    if kind == "limits" and None in value and plotnine_name_of(name).endswith("_reverse"):   # FOR_EVE item 574
                        message += " On this reversed axis the app draws from the written number to the end of the data; plotnine alone reads the free end the other way."
                    self.add("PS07", f"{where}.params.{key}", message, suggestion, "A")
            if isinstance(name, str) and isinstance(layer.get("params"), dict) and plotnine_name_of(name) in ("labs", "ggtitle"):
                # PS17: allowed, and said (D-1962; PROVISIONAL words): a text inside the picture, where a caption or remarks can stand beside it
                written = [key for key in ("caption", "subtitle") if str(layer["params"].get(key) or "").strip()]
                if written:
                    self.add("PS17", f"{where}.params.{written[0]}", f"{name} writes a {' and a '.join(written)} inside the picture.",
                             "Suggestion: write a caption for the figure in figure_caption, and sentences on how to read it in figure_remarks: both stand "
                             "outside the picture. Or keep it and say why in the guide of the recipe.", "A")
            if isinstance(name, str):
                # PS06: a text that plotnine evaluates as Python (smoother formula, facet variable, function string); needs no catalogue
                for param, what, suggestion in layer_text_problems(name, layer.get("params"), None):
                    self.add("PS06", f"{where}.params.{param}", what, suggestion)
            if components is None:
                continue
            if not isinstance(name, str):
                self.add("PS04", f"{where}.name", "the name of a layer is a component name (text)", "write - {name: plotnine_geom_point}")
                continue
            if name not in components:
                close = difflib.get_close_matches(str(name), list(components), n=1, cutoff=0.6)
                removed = (self.catalogs or {}).get("removed_components", {}).get(name)
                if removed:
                    self.add("PS04", f"{where}.name", *removed)
                    continue
                renamed = (self.catalogs or {}).get("old_components", {}).get(name)
                if renamed:   # the old name of a renamed component: the new name comes from the table, not from text similarity (D-0091)
                    self.add("PS04", f"{where}.name", old_name_sentence(name, renamed), f"write {renamed}")
                    continue
                self.add("PS04", f"{where}.name", f"{name!r} is not a registered plot component", f"write {close[0]}" if close else "choose a registered component")
                continue
            allowed = arguments.get(name)
            params = layer.get("params") or {}
            if isinstance(params, dict):   # an advice, as the form says it: a number written as text stays text
                numbers = ((self.catalogs or {}).get("component_schemas", {}).get(name) or {}).get("params", {})
                for key, value in params.items():
                    if (numbers.get(key) or {}).get("widget") == "number" and isinstance(value, (str, bool)):
                        self.add("PS14", f"{where}.params.{key}", f"{value!r} is not a number: {key} of {name} takes a number (written as text it stays text).",
                                 "Suggestion: write the number without quotation marks.", "A")
            listed = label_list_refusal(name, params) if isinstance(params, dict) else None
            if listed:   # FOR_EVE item 557
                self.add("PS04", f"{where}.params.labels", listed[0], listed[1])
            if isinstance(params, dict) and params.get("fun_data") == "mean_se":
                # PS09: the standard error of plotnine is kept as it is, and said (D-0278 point 2; PROVISIONAL words)
                self.add("PS09", f"{where}.params.fun_data", "mean_se computes the standard deviation dividing by n instead of n minus 1, so its error bar is shorter "
                         "than the usual standard error: about 18 % shorter for 3 values and 2 % for 30.",
                         "Suggestion: did you mean the usual standard error, because it divides by n minus 1 (compute it in a step of the recipe as the standard "
                         "deviation divided by the square root of the count, and draw it with plotnine_geom_errorbar)? Suggestion: for a 95 % confidence interval "
                         "of the mean, which is wider and is not a standard error, write fun_data: mean_cl_normal.", "A")
            unseeded = unseeded_exact(name, params if isinstance(params, dict) else {}, self.recipe_seed_written)
            if unseeded:   # D-1603: an exact random component writes its seed; the modified one brings its own
                self.add("PS04", f"{where}.params.random_state", unseeded[0], unseeded[1])
            if allowed is not None and isinstance(params, dict):
                for key in params:
                    # a seed is accepted on a random layer even where plotnine's own list of the component does not
                    # hold it (a geom placed with position jitter, a geom with a bootstrapped summary stat), and
                    # only on a random layer (SEED-HOLDS-1, utils.random_layers)
                    if key == "random_state" and is_random_layer(name, params):
                        # PROVISIONAL (S1): a seed is a number; null, the word random and other text are refused
                        value = params[key]
                        if not is_seed_value(value) and not unseeded:
                            self.add("PS04", f"{where}.params.{key}", f"random_state is {value!r}, but a seed is {SEED_WORDS}",
                                     "write random_state: 0 (any whole number from 0 to 4294967295)")
                        continue
                    if key in refused.get(name, {}):
                        why, instead = refused[name][key]
                        self.add("PS04", f"{where}.params.{key}", f"'{key}' cannot be written for {name}: {why}", f"remove {key}; {instead}")
                        continue
                    if key not in allowed:
                        close = difflib.get_close_matches(str(key), sorted(allowed), n=1, cutoff=0.6)
                        self.add("PS04", f"{where}.params.{key}", f"{key} is not an argument of {name}{_plotnine_note(name, kinds)}",
                                 f"write {close[0]}" if close else "remove it")
                        continue
                    self.refuse_text_for_list(name, key, params[key], list_only, where)
            elif isinstance(params, dict):      # free names (plotnine_lims): the argument names cannot be judged, a text for a list still can
                for key in params:
                    self.refuse_text_for_list(name, key, params[key], list_only, where)
        if needs_geom and not has_geom:
            self.add("PS03", path, "no geom or stat layer", "add a layer such as {name: plotnine_geom_point}")

    def refuse_text_for_list(self, name: str, key: str, value: Any, list_only: dict, where: str) -> None:
        """A text where plotnine takes a list (same rule as the plot factory, `utils.list_params`)."""
        text = text_for_list(name, key, value, list_only.get(name, ()))
        if text:
            self.add("PS04", f"{where}.params.{key}", *text)

    def column_text_advice(self, raw: dict) -> None:
        """ST27 (advice, never refuses): an explanation of a column (`column_descriptions`) that its step neither makes nor changes. Silent when the app cannot tell the columns of the step,
        and when the recipe cannot be read as connected places (the other checks say why)."""
        uses = RecipeUses(raw, ())
        if uses.graph is None:
            return
        for node_id in uses.graph.nodes():
            node = uses.graph.node(node_id)
            for index, step in enumerate(node.steps):
                texts = step.get(COLUMN_TEXTS) if isinstance(step, dict) else None
                changed = uses.changed_by(node_id, index) if isinstance(texts, dict) else None
                if changed is None:
                    continue
                for name in texts:
                    if str(name) not in changed:
                        self.add("ST27", f"{node.steps_path}[{index + 1}].{COLUMN_TEXTS}.{name}", f"this step neither makes nor changes a column {name}",
                                 "Suggestion: write the explanation on the step that makes or changes the column, or on the column of the file.", "A")

    def plot_defaults(self, raw: dict) -> None:
        defaults = raw.get("plot_defaults")
        if defaults is None:
            return
        if not isinstance(defaults, dict):
            self.add("PD01", "plot_defaults", "plot_defaults is a mapping", "write plot_defaults: {palette: ...}")
            return
        self.lost_settings(None, "")
        dead = self.spec["removed"]["plot_defaults"]
        self.unknown_keys("plot_defaults", defaults, "plot_defaults", "PD01", skip=dead)
        for key, why in dead.items():
            if key in defaults:
                self.add("PD02", f"plot_defaults.{key}",
                         f"{key} was removed from plot_defaults (removed on {why['date']}): the key did nothing, and a key that does nothing is "
                         f"removed from the recipe. {why['why']}.",
                         f"Remove the key. "
                         f"Tombstone expires: {self.spec['removed']['tombstone_expires']}")
        # PROVISIONAL (S3): the one seed of the whole recipe, a whole number
        if "random_state" in defaults:
            value = defaults["random_state"]
            if not is_seed_value(value):
                self.add("PD01", "plot_defaults.random_state", f"random_state is {value!r}, but a seed is {SEED_WORDS}",
                         "write random_state: 0 (any whole number from 0 to 4294967295)")
        # D-0050: the layers of plot_defaults are judged by the same function as a plot's layers (same codes);
        # only the "needs a geom" rule does not apply, the defaults are added to every plot
        if "layers" in defaults:
            if isinstance(defaults["layers"], list):
                self.layers(defaults["layers"], "plot_defaults.layers", needs_geom=False, plot_engine=self.raw.get("plot_engine"))
            else:
                self.add("PS03", "plot_defaults.layers", "layers is a list", "write layers: [{name: modif_theme_bw}]")

    # -- gallery profile
    def gallery(self, raw: dict) -> None:
        gallery = self.spec["gallery"]
        groups = raw.get("analysis_groups") or {}
        plots = [p for g in groups.values() if isinstance(g, dict) for p in (g.get("plots") or {}).values()] if isinstance(groups, dict) else []
        if len(groups) != 1 or len(plots) != 1:
            self.add("GP01", "analysis_groups", "a gallery example has exactly one group and one plot", "keep one group with one plot")
        if isinstance(raw.get("info"), dict) and "audit_of" in raw["info"]:
            self.add("GP07", "info.audit_of", "a gallery example is never an audit recipe, so it may not carry info.audit_of (PROVISIONAL words)", "remove info.audit_of")
        info = raw.get("info") if isinstance(raw.get("info"), dict) else {}
        for key in gallery["required_info"]:
            value = info.get(key)
            # a date written without quotes is read by YAML as a date, not as text: it counts
            if not (value.strip() if isinstance(value, str) else value):
                self.add("GP08", f"info.{key}", f"a gallery example needs info.{key} (PROVISIONAL words): the Gallery shows it so that a user can find who to contact",
                         f"write info.{key}")
        if self.file_stem is not None and not (isinstance(raw.get("id"), str) and portable_names.nfc(raw["id"]) == portable_names.nfc(self.file_stem)):
            self.add("GP04", "id", f"the id must equal the example's folder name {self.file_stem!r}", f"write id: {self.file_stem}")
        for plot in plots:
            taxonomy = plot.get("taxonomy") if isinstance(plot, dict) else None
            if not isinstance(taxonomy, dict):
                self.add("GP02", "taxonomy", "a gallery plot needs a taxonomy with " + ", ".join(gallery["axes"]), "add taxonomy")
                continue
            for axis in gallery["axes"]:
                if axis not in taxonomy:
                    self.add("GP02", f"taxonomy.{axis}", f"the axis {axis} is missing", f"add {axis}")
                elif taxonomy[axis] not in gallery["terms"][axis]:
                    self.add("GP03", f"taxonomy.{axis}", f"{taxonomy[axis]!r} is not a term of {axis}", "write one of " + "; ".join(gallery["terms"][axis]))
            for key in taxonomy:
                if key not in gallery["axes"]:
                    self.add("GP02", f"taxonomy.{key}", f"{key} is not an axis", "write one of " + ", ".join(gallery["axes"]))
        if self.bundle_dir is not None:
            from pathlib import Path
            for companion in gallery["companion_files"]:
                if not (Path(self.bundle_dir) / companion).exists():
                    self.add("GP05", companion, f"the companion file {companion} is missing in the example's folder", f"add {companion}")


@dataclass
class _Tiers:
    """What the check could read of the tiers of one table or joined table: the steps of tier 1 and of each named place, in the order written.

    `named`: {place id: (tier, its steps or None when they cannot be read, its `from:` for a named T3)}. A segment is (place, path of its steps, its steps),
    the place written as a node of the recipe graph (`T1:<table>`, `T2:<id>`, `T3:<id>`, `PS:<id>` for the steps of one plot)."""
    path: str
    table: Any
    tier1: Optional[list] = None
    named: Dict[str, Tuple[str, Optional[list], Any]] = field(default_factory=dict)

    def tier1_segment(self) -> Tuple[str, str, list]:
        return (f"T1:{self.table}", f"{self.path}.tier1.steps", self.tier1 or [])

    def own_segment(self, name: str) -> Optional[Tuple[str, str, list]]:
        tier, steps, _source = self.named[name]
        kind = recipe_tiers.PLOT_STEPS if self.shared_t3_of(name) is not None else f"T{tier[-1]}"
        return None if steps is None else (f"{kind}:{name}", f"{self.path}.{tier}.{name}.steps", steps)

    def shared_t3_of(self, name: str) -> Optional[str]:
        """The named T3 a place "steps for this plot" reads (`recipe_tiers.plot_steps_places`), None for any other place."""
        tier, _steps, source = self.named[name]
        parent = self.named.get(source) if tier == "tier3" and isinstance(source, str) else None
        ids = audit_place_id.is_audit_place_id(name) and not audit_place_id.is_audit_place_id(source)
        return source if ids and parent is not None and parent[0] == "tier3" else None

    def segments(self) -> List[Tuple[str, str, list]]:
        """Every place once: tier 1, then each named place whose steps can be read."""
        found = [self.tier1_segment()]
        found.extend(segment for segment in (self.own_segment(name) for name in self.named) if segment is not None)
        return found

    def chains(self) -> List[Tuple[List[Tuple[str, str, list]], int]]:
        """(chain, first): each chain of places as the engine runs it, and the position of the place whose steps are reported in it. Tier 1 alone; tier 1 then
        a named T2; tier 1, the named T2 a named T3 reads, then the named T3, and after it the place "steps for this plot" that reads that T3 (a named T3 whose `from:` is not a named T2 of the table follows tier 1: F05 refuses it)."""
        start = self.tier1_segment()
        found: List[Tuple[List[Tuple[str, str, list]], int]] = [([start], 0)]
        for name in self.named:
            own = self.own_segment(name)
            if own is None:
                continue
            before: List[Tuple[str, str, list]] = []
            shared = self.shared_t3_of(name)
            if shared is not None:
                before = [segment for segment in (self._named_t2_before(shared), self.own_segment(shared)) if segment is not None]
            elif self._named_t2_before(name) is not None:
                before = [self._named_t2_before(name)]
            found.append(([start, *before, own], 1 + len(before)))
        return found

    def _named_t2_before(self, name: str) -> Optional[Tuple[str, str, list]]:
        """The segment of the named T2 a named T3 reads; None when it reads no named T2 of the table or its steps cannot be read."""
        tier, _steps, source = self.named[name]
        parent = self.named.get(source) if tier == "tier3" and isinstance(source, str) else None
        return self.own_segment(source) if parent is not None and parent[0] == "tier2" else None

def _shown_value(value: Any) -> str:
    """A value of an old key as the text of its replacement: the ids of `ingredients` (`{dataset_id: A}`) joined by commas, any other value as written."""
    if isinstance(value, list) and all(isinstance(item, dict) and "dataset_id" in item for item in value):
        return ", ".join(str(item["dataset_id"]) for item in value)
    return str(value)


def _cycles(reads: Dict[str, List[str]]) -> List[List[str]]:
    """The cycles of a mapping {name: the names it reads}: one list per strongly connected part that holds a cycle, each list a path in reading order
    starting at the first name of the part in the order of `reads` (a name that reads itself is a cycle of one)."""
    order = {name: index for index, name in enumerate(reads)}
    index_of: Dict[str, int] = {}
    low: Dict[str, int] = {}
    stack: List[str] = []
    on_stack: Set[str] = set()
    parts: List[List[str]] = []

    def visit(name: str) -> None:   # Tarjan's strongly connected parts; recipes are small, so recursion depth is no concern
        index_of[name] = low[name] = len(index_of)
        stack.append(name)
        on_stack.add(name)
        for other in reads.get(name, []):
            if other not in index_of:
                visit(other)
                low[name] = min(low[name], low[other])
            elif other in on_stack:
                low[name] = min(low[name], index_of[other])
        if low[name] == index_of[name]:
            part = []
            while True:
                top = stack.pop()
                on_stack.discard(top)
                part.append(top)
                if top == name:
                    break
            parts.append(part)

    for name in reads:
        if name not in index_of:
            visit(name)
    found: List[List[str]] = []
    for part in parts:
        members = set(part)
        if len(part) == 1 and part[0] not in reads.get(part[0], []):
            continue
        start = min(part, key=lambda n: order.get(n, len(order)))
        path, current = [start], start
        while True:
            following = next(n for n in reads.get(current, []) if n in members)
            if following == start or following in path:
                break
            path.append(following)
            current = following
        found.append(path)
    return sorted(found, key=lambda p: order.get(p[0], len(order)))


def _is_column_names(value: Any) -> bool:
    """A join key: nothing, a column name, or a list of column names (text only)."""
    if value is None or isinstance(value, str):
        return True
    return isinstance(value, (list, tuple)) and all(isinstance(item, str) for item in value)


def _as_list(value: Any) -> list:
    if value is None:
        return []
    return list(value) if isinstance(value, (list, tuple)) else [value]


def check_recipe(raw: Any, profile: str = "run", *, file_stem: Optional[str] = None, catalogs: Optional[dict] = None,
                 graph: Any = None, bundle_dir: Any = None, plans: Any = None, home_gate: bool = False) -> Result:
    """Judge one recipe (a dictionary) in a profile; see the module text for the arguments and the spec for the checks.

    `plans`: the engine's plan book of the recipe WITHOUT its audit steps (a `utils.plan_book.PlanBook`), for the rule of a key drop of an audit step (ST08, `utils.key_drop`); without it the rule reads
    only the names the recipe declares.
    `home_gate`: also run the rules that only HOME's gate applies (S11, D-0773: a metadata table that no joined table uses is refused in HOME and allowed in BLUEPRINT while a recipe
    is built). Off for every other caller: the Bootstrapper and the writers produce such a recipe on purpose, BLUEPRINT's Validate holds it."""
    if profile not in PROFILES:
        raise ValueError(f"profile {profile!r} is not one of {PROFILES}")
    return _Check(raw, profile, file_stem, catalogs, graph, bundle_dir, plans, home_gate).run()
