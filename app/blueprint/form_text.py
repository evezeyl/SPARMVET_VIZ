"""What a BLUEPRINT form shows for a value of the recipe, and what the text of a control stands for (no Shiny, no rule about recipes).

The rule that keeps a Save from changing a recipe on its own: each control is compared with what it showed. A control that still shows the same is not read at all,
so the value stays exactly as the recipe writes it (an empty text, a number written as text, a list the box cannot hold). Only a control the user changed is read.
For a changed control, the texts below can say every value:

- a list is written with commas or new lines; `(empty cell)` is the empty text; a value with a comma, with spaces at its ends or starting with a double quote is
  written between double quotes (words PROVISIONAL);
- a single text that is empty, has spaces at its ends or is itself between double quotes is written between double quotes (`" "` is one space);
- a list, a mapping or another value that a plain box cannot hold is shown as YAML and read as YAML.

# @deps
# provides: const:NOT_IN_LIST, class:Control, function:element_control, function:param_control, function:untouched, function:format_list, function:parse_list, function:parse_lines, function:parse_text, function:coerce_param, function:param_value
# consumes: libs/utils/src/utils/recipe_forms.py (Field), libs/utils/src/utils/strict_yaml.py (dump_plain), libs/utils/src/utils/step_values.py (float_text)
# consumed_by: app/blueprint/screen_model.py, app/blueprint/screen.py, app/blueprint/form_model.py, app/blueprint/form_panels.py, app/tests/test_blueprint_form_round_trip.py
# @end_deps
"""
from __future__ import annotations

import datetime
import json
import math
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from utils.plan_book import is_pattern
import yaml
from utils.step_values import float_text
from utils.strict_yaml import dump_plain, load_no_shortcuts

EMPTY_TOKEN = "(empty cell)"              # words PROVISIONAL
NOT_SET = "(not set)"                     # words PROVISIONAL
NOT_IN_LIST = "(not in the list)"      # words PROVISIONAL
NOT_A_COLUMN = "(not a column here)"                   # words PROVISIONAL: the app knows every column and this is none
UNKNOWN_COLUMN = "(the app cannot know this column)"   # words PROVISIONAL: the columns come from the data, or a step the app cannot follow
LIST_HELP = (f"Values are separated by commas. {EMPTY_TOKEN} stands for an empty cell. "
             "Put a value with a comma, or with spaces at its ends, between double quotes.")


@dataclass(frozen=True)
class Control:
    """One control of a form. `widget`: text, textarea, select or selectize. `read` says how a changed value is read: text (as typed), quoted (a single text of a
    step), list, yaml, choice (the chosen option, or the list of them) or param (the step's own rule, `screen_model.coerce_param`)."""
    widget: str
    shown: Any
    read: str
    choices: Optional[Dict[str, str]] = None
    multi: bool = False
    typed: bool = False         # a value that is not in the list can be typed


def _needs_quotes(text: str) -> bool:
    return text == "" or text != text.strip() or "\n" in text or "\r" in text or (len(text) >= 2 and text[0] == '"' and text[-1] == '"')


def format_text(value: str) -> str:
    return json.dumps(value, ensure_ascii=False) if _needs_quotes(value) else value


def literal_of(text: str) -> Any:
    """The number, true or false, date or date and time that a text reads as, written in its plain form; None for any other text. `007`, `1.50` and `yes` stay text."""
    if text in ("true", "false"):
        return text == "true"
    for read, write in ((int, str), (float, repr), (datetime.date.fromisoformat, str), (datetime.datetime.fromisoformat, str)):
        try:
            value = read(text)
        except ValueError:
            continue
        if isinstance(value, float) and not math.isfinite(value):
            continue
        if write(value) == text or (isinstance(value, float) and float_text(value) == text):
            return value
    return None


def _quoted_literal(text: str) -> Optional[str]:
    """The text inside quotation marks when that text alone would be read as a number, true or false or a date (the marks say: keep it text); None otherwise."""
    if len(text) < 2 or text[0] != '"' or text[-1] != '"':
        return None
    try:
        inside = json.loads(text)
    except ValueError:
        return None
    return inside if isinstance(inside, str) and literal_of(inside) is not None else None


def parse_text(text: str) -> str:
    """The text a box of a single step value stands for: a quoted form that needed its quotes is unquoted; anything else is taken as typed."""
    stripped = text.strip()
    if len(stripped) >= 2 and stripped[0] == '"' and stripped[-1] == '"':
        try:
            decoded = json.loads(stripped)
        except ValueError:
            return text
        if isinstance(decoded, str) and _needs_quotes(decoded):
            return decoded
    return text


def _format_item(item: str) -> str:
    if item == "":
        return EMPTY_TOKEN
    if item != item.strip() or item.startswith('"') or item == EMPTY_TOKEN or any(c in item for c in ",\r\n"):
        return json.dumps(item, ensure_ascii=False)
    return item


def format_list(items: Sequence[Any]) -> str:
    return ", ".join(_format_item(str(i)) for i in items)


def parse_lines(text: str) -> List[str]:
    """One item per line (the sentences of `figure_remarks`); an empty line is no item."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def parse_list(text: str) -> List[str]:
    out: List[str] = []
    decoder = json.JSONDecoder()
    at, n = 0, len(text)
    while at < n:
        while at < n and text[at] in " \t\r\n,":
            at += 1
        if at >= n:
            break
        if text[at] == '"':
            try:
                value, end = decoder.raw_decode(text, at)
            except ValueError:
                value, end = None, at
            rest = end
            while rest < n and text[rest] in " \t":
                rest += 1
            if isinstance(value, str) and (rest >= n or text[rest] in ",\r\n"):
                out.append(value)
                at = rest
                continue
        end = at
        while end < n and text[end] not in ",\r\n":
            end += 1
        word = text[at:end].strip()
        out.append("" if word == EMPTY_TOKEN else word)
        at = end
    return out


def format_yaml(value: Any) -> str:
    text = dump_plain(value, default_flow_style=True, sort_keys=False, allow_unicode=True, width=10_000).strip()
    return text[:-3].rstrip() if text.endswith("\n...") else text


def _text(shown: str, read: str = "text") -> Control:
    return Control("textarea" if "\n" in shown else "text", shown, read)


def _labels(held: Sequence[str], offered: Sequence[str], mark: str = NOT_IN_LIST, accepted: Callable[[str], bool] = lambda v: False) -> Dict[str, str]:
    """{value: label} of a list: the values the recipe holds first (the browser returns them in the order of the list), each one the list does not offer marked, unless it is
    `accepted` without being in the list."""
    every = list(dict.fromkeys(list(held) + list(offered)))
    return {v: v if v in offered or accepted(v) else f"{v} {mark}" for v in every}


# the forms of a mapping value that the plot library computes (not a column name)
FORMULA_STARTS = ("after_stat(", "after_scale(", "stage(", "factor(", "reorder(")


def _not_a_name(value: str) -> bool:
    """A value that is no column name and that the check takes as written: all columns, a column pattern or a formula."""
    return value == "*" or is_pattern(value) or "pl." in value or value.startswith(FORMULA_STARTS)


def _select(shown: str, options: Sequence[str]) -> Control:
    """A one-choice list: `(not set)` first, and the value the recipe holds even when it is none of the options (it would be lost otherwise)."""
    choices = {"": NOT_SET} | {o: o for o in options}
    if shown not in choices:
        choices[shown] = f"{shown} {NOT_IN_LIST}"
    return Control("select", shown, "choice", choices)


def _plain_scalar(value: Any) -> str:
    return "" if value is None else str(value)


def palette_control(value: Any, palettes: Sequence[Tuple[str, Optional[int]]]) -> Optional[Control]:
    """The list of the palettes for the key `palette`, each with its number of colours. A name that is not in the list stays as written."""
    if isinstance(value, (list, dict)):
        return None
    shown = _plain_scalar(value)
    labels = {"": NOT_SET} | {name: f"{name} (continuous, no fixed number of colours)" if count is None
                             else f"{name} ({count} colour{'' if count == 1 else 's'})" for name, count in palettes}
    if shown not in labels:
        labels[shown] = f"{shown} {NOT_IN_LIST}"
    return Control("select", shown, "choice", labels)


def element_control(kind: str, value: Any, options: Sequence[Any] = ()) -> Optional[Control]:
    """The control of one key of an element, or None when the value cannot be edited in a box (a list or a mapping where a text is expected)."""
    if kind == "text_list":
        if value is not None and not isinstance(value, list):
            return None
        return _text(format_list(value or []), "list")
    if kind == "line_list":   # one sentence per line: a comma belongs to the sentence
        if value is not None and not (isinstance(value, list) and all(isinstance(item, str) and "\n" not in item for item in value)):
            return None
        return Control("textarea", "\n".join(value or []), "lines")
    if isinstance(value, (list, dict)):
        return None
    if kind == "bool":
        return _select(str(value).lower() if isinstance(value, bool) else _plain_scalar(value), ("true", "false"))
    if kind == "choice":
        return _select(_plain_scalar(value), [str(o) for o in options])
    shown = _plain_scalar(value)
    if kind == "long_text":
        return Control("textarea", shown, "text")
    return _text(shown)


def param_control(widget: str, multi: bool, value: Any, options: Sequence[Any] = (), columns: Sequence[str] = (), *, complete: bool = True) -> Control:
    """The control of one parameter of a step, from its registry widget and the value the step holds (None: not written). `columns`: the columns of the table before the step;
    `complete`: the app knows all of them (else a value that is not among them may be right, and the mark says that the app cannot know it)."""
    words = isinstance(value, list) and all(isinstance(v, str) for v in value)
    picked = ([value] if isinstance(value, str) else list(value)) if (isinstance(value, str) or words) else None
    if multi and picked and "" in picked:
        picked = None                        # a list in the browser drops an empty value: such a list is shown in a text box, which can say it
    if widget == "bool":
        if value is None or isinstance(value, bool):
            return _select("" if value is None else str(value).lower(), ("true", "false"))
    elif widget == "enum" and options:
        allowed = [str(o) for o in options]
        if multi and (value is None or picked is not None):
            chosen = picked or []
            return Control("select", tuple(chosen), "choice", _labels(chosen, allowed), True)
        if not multi and (value is None or isinstance(value, str)):
            return _select(value or "", allowed)
    elif widget == "column_selector" and columns:
        if value is None or (picked is not None and (multi or isinstance(value, str))):
            chosen = list(dict.fromkeys(picked or []))
            labels = _labels(chosen, list(columns), NOT_A_COLUMN if complete else UNKNOWN_COLUMN, _not_a_name)
            if multi:
                return Control("selectize", tuple(chosen), "choice", labels, True, typed=True)
            return Control("selectize", chosen[0] if chosen else "", "choice", {"": NOT_SET} | labels, typed=True)
    if value is None:
        return Control("text", "", "param")
    if widget == "column_or_literal":       # a value of a step: without quotation marks a number is a number, with them it is a text (item 660)
        if isinstance(value, str) and literal_of(value) is not None:
            return _text(json.dumps(value), "param")
        plain = str(value).lower() if isinstance(value, bool) else str(value)
        if isinstance(value, (bool, int, float, datetime.date)) and literal_of(plain) is not None:
            return _text(plain, "param")
    number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if widget == "number":
        other_type = not number and not isinstance(value, list)          # a number written as text stays text
    else:
        other_type = not isinstance(value, (str, list))                  # a number or true/false where a text is asked stays what it is
    if widget in ("list", "mapping", "any") or isinstance(value, dict) or (isinstance(value, list) and not (multi and words)) or other_type:
        shown = format_yaml(value)                             # also a number where a text box is (or the reverse): YAML keeps its type
        return Control("textarea", shown, "yaml")
    if isinstance(value, list):
        return _text(format_list(value), "list")
    if isinstance(value, str):
        if multi:
            return _text(format_list([value]), "list")
        if widget == "expression" and "\n" in value and "\r" not in value:
            return _text(value, "param")                                # a formula of several lines is read and written as it is
        if widget in ("string", "expression", "color", "column_or_literal"):
            return _text(format_text(value), "param")
        return _text(value, "param")
    return _text(str(value), "param")                                 # a number in a number box


def _as_sent(widget: str, value: Any) -> Any:
    """What a browser sends back for a shown value that nobody touched: a one-line box drops new lines, a text area uses one kind of new line and drops a first one."""
    if isinstance(value, (list, tuple)):
        return tuple(value)
    text = "" if value is None else str(value)
    if widget == "text":
        return text.replace("\r", "").replace("\n", "")
    if widget == "textarea":
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        return text[1:] if text.startswith("\n") else text
    return text


def as_browser(control: Control) -> Any:
    """The value the control holds when the user does nothing (for tests of the round trip)."""
    return _as_sent(control.widget, control.shown)


def untouched(control: Control, got: Any) -> bool:
    if control.multi:
        return tuple(got or ()) == tuple(control.shown)
    got = "" if got is None else got
    return _as_sent(control.widget, got) == _as_sent(control.widget, control.shown)


def coerce_param(widget: str, multi: bool, text: Any) -> Any:
    """The value a widget's text stands for, or None when nothing was written (the parameter is then left out; the checker says what is missing, D-0009). A list or a
    mapping is written as YAML text. A text that is not valid YAML for such a widget is returned as the text, and the checker judges it."""
    if isinstance(text, (list, tuple)):
        items = [str(i) for i in text if str(i).strip()]
        return items if multi else (items[0] if items else None)
    if text is None:
        return None
    if isinstance(text, bool):
        return text
    if not isinstance(text, str):
        return text
    if widget == "bool":
        return {"true": True, "false": False}.get(text.strip().lower())
    if not text.strip():
        return None
    if widget in ("column_selector", "enum", "dtype_picker"):
        return parse_list(text) if multi else text.strip()
    if widget == "number":
        try:
            return int(text)
        except ValueError:
            try:
                return float(text)
            except ValueError:
                return text.strip()
    if widget in ("list", "mapping", "any"):
        try:
            return load_no_shortcuts(text)
        except yaml.YAMLError:
            return text
    if widget == "column_or_literal":
        stripped = text.strip()
        quoted, plain = _quoted_literal(stripped), literal_of(stripped)
        if quoted is not None:
            return quoted
        if plain is not None:
            return plain
    if widget in ("string", "expression", "color", "column_or_literal"):
        exact = parse_text(text)
        return exact if exact != text else text.strip()                 # a quoted text keeps the spaces inside its quotes
    return text


def param_value(control: "Control", widget: str, multi: bool, got: Any) -> Any:
    """The value a changed box of a step or layer parameter stands for; None: nothing is written there (the parameter is removed)."""
    if control.read == "choice":
        value = (list(got or ()) or None) if control.multi else (got or None)
        if widget == "bool" and value is not None:
            value = value == "true"
        return value
    if control.read == "list":
        return parse_list(str(got or "")) or None
    if control.read == "yaml":
        return coerce_param("any", False, got)
    return coerce_param(widget, multi, got)
