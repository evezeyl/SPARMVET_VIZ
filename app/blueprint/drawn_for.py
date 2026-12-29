"""What a text box or a form of BLUEPRINT was drawn for, carried back by the browser with what the user does in it. Shiny-free but for the script tag.

Purpose: a recipe is the method, so the app never puts text into a file or a part other than the one it was shown for. The names of the boxes and buttons stay the same
while the file or the part they stand for changes, and the server can have drawn the next one before the browser shows it. So:

- the box of the tab "Recipe text" carries the number of its drawing (`TextBoxes`): what is typed and "Apply this text" come back with that number, and the server
  knows the draft, the file and the file's text of that drawing;
- every other form carries a `data-drawn` value (`stamp`; a form of the right panel adds the content of what it writes) on its wrapper: a click or a change inside it sends that value first, and the
  server writes only when the form is still the one it would draw now and its part was changed by nobody else since (writes made from the screen itself are no change).

# @deps
# provides: class:TextBoxes, function:stamp, function:kind_of, function:script
# consumes: app/blueprint/open_forms.py (mark)
# consumed_by: app/blueprint/screen.py, app/tests/test_blueprint_drawn_for.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 2.2)
# @end_deps
"""
from __future__ import annotations

import json
from collections import OrderedDict
from typing import Any, Optional, Tuple

from shiny import ui

from app.blueprint.open_forms import mark

KEPT_BOXES = 200      # how many drawings of the text box are remembered; only one that is older than this cannot be told any more


def stamp(kind: str, *what: Any) -> str:
    """The `data-drawn` value of a form of kind `kind` that stands for `what`."""
    return f"{kind}:{mark(list(what))}"


def kind_of(value: str) -> str:
    return value.partition(":")[0]


class TextBoxes:
    """The drawings of the box of the tab "Recipe text": the number of a drawing -> (the draft, the file, the file's text the box was drawn with). Plain memory."""

    def __init__(self) -> None:
        self._drawn: "OrderedDict[int, Tuple[Any, str, str]]" = OrderedDict()
        self._last = 0
        self.shown: Optional[int] = None      # the newest drawing; None while the tab holds no box

    def new_drawing(self, owner: Any, name: str, base: str) -> int:
        self._last += 1
        self._drawn[self._last] = (owner, name, base)
        while len(self._drawn) > KEPT_BOXES:
            self._drawn.popitem(last=False)
        self.shown = self._last
        return self._last

    def none_shown(self) -> None:
        self.shown = None

    def get(self, number: Any) -> Optional[Tuple[Any, str, str]]:
        return self._drawn.get(number)


def script(typed_text_id: str, drawn_id: str, typed_in_id: str, file_id: str, boxes_id: str, lost_id: str) -> Any:
    """The script of the screen. The ids are those of the inputs that receive: what is typed in the text box (with its number), the `data-drawn` value of the form
    clicked or changed, that of the form typed in, that of the form whose file box took a file, what is typed in the boxes of the form clicked (`[[label, text]]`), and
    what was typed in a box that was drawn again with a value somebody else wrote.

    A form is drawn again after the server changed something, sometimes long after the click. What the person typed meanwhile is put back into the box of the new drawing
    when that is the same form (the value up to the last colon of `data-drawn`) and the box was drawn with the same value as before, or with what was sent from it and not
    drawn yet. When the value in the recipe changed for another reason (Undo, Redo, another form, another writer), the box shows it and the typed text is kept below: an
    old text never stands over it; this holds also when another button's click sent it without writing it. A value that was sent is forgotten when a drawing shows it, and everything remembered of a box when a drawing shows another value.
    Only what a person typed is listed, and no longer once its own Save wrote it."""
    names = json.dumps({"text": typed_text_id, "drawn": drawn_id, "typed": typed_in_id, "file": file_id, "boxes": boxes_id, "lost": lost_id})
    return ui.tags.script(f"""(function () {{
  var ids = {names};
  function send(id, value, priority) {{ if (window.Shiny && Shiny.setInputValue) Shiny.setInputValue(id, value, priority ? {{priority: priority}} : undefined); }}
  function drawnOf(node) {{ var form = node && node.closest ? node.closest('[data-drawn]') : null; return form ? form.getAttribute('data-drawn') : null; }}
  var BOXES = 'input[type=text], input[type=number], textarea:not([data-box])';
  // by box: what was sent from it and no drawing has shown yet, what the person last typed in it, the value it was last drawn with
  var sent = {{}}, typed = {{}}, shown = {{}}, waiting = {{}};
  function contentOf(box) {{ var stampOf = drawnOf(box); return stampOf.slice(stampOf.lastIndexOf(':') + 1); }}
  function valuesSent(key) {{ return (sent[key] || []).map(function (one) {{ return one.value; }}); }}
  function nameOf(box) {{ return box.id && !/-selectized$/.test(box.id) ? box.id : box.getAttribute('aria-label'); }}
  function keyOf(box) {{
    var stampOf = drawnOf(box), name = nameOf(box);
    return stampOf === null || !name ? null : stampOf.slice(0, stampOf.lastIndexOf(':')) + '|' + name;
  }}
  function labelOf(box) {{
    var label = box.id ? document.querySelector('label[for="' + CSS.escape(box.id) + '"]') : null;
    return box.getAttribute('aria-label') || (label ? label.textContent.trim() : box.id);
  }}
  function boxesOf(root) {{ return Array.prototype.filter.call(root.querySelectorAll(BOXES), function (box) {{ return keyOf(box) !== null; }}); }}
  function clicked(target) {{
    // the boxes of the whole panel, not only of the part clicked: each is judged by the stamp of its own part (`drawnOf`)
    var form = target && target.closest ? target.closest('[data-drawn]:not([data-sub])') : null;
    var boxes = form ? boxesOf(form) : [], listed = [], button = target && target.closest ? target.closest('button') : null;
    function partOf(node) {{ return node.parentElement.closest('[data-part]'); }}
    // the click writes a box when it is the Save button of the box's part, or the box itself (format, scale); another button leaves what is typed unsaved
    function writes(box) {{ return button ? button.classList.contains('spv-bp-primary') && partOf(button) === partOf(box) : box === target; }}
    boxes.forEach(function (box) {{
      var key = keyOf(box);
      if (box.value !== '' && box.value === typed[key]) listed.push([labelOf(box), box.value]);
      (sent[key] = sent[key] || []).push({{value: box.value, content: contentOf(box), writes: writes(box)}});
    }});
    send(ids.boxes, listed);
  }}
  $(document).on('shiny:value', function (event) {{
    boxesOf(event.target).forEach(function (box) {{
      var key = keyOf(box);
      var values = valuesSent(key);
      if (box.value === box.defaultValue || box.value === values[values.length - 1]) return;
      waiting[key] = {{node: box, label: labelOf(box), value: box.value, base: box.defaultValue, sent: values, focus: document.activeElement === box,
                      start: box.selectionStart, end: box.selectionEnd}};
    }});
  }});
  // a box seen for the first time: what was remembered of it is judged against the value it is drawn with
  function drawnAnew(box) {{
    var key = keyOf(box), now = box.defaultValue, i = valuesSent(key).indexOf(now);
    box.spvSeen = true;
    if (i >= 0) {{
      if (sent[key][i].writes && contentOf(box) !== sent[key][i].content) delete typed[key];   // saved by its own click
      sent[key].splice(0, i + 1);
    }} else if (key in shown && now !== shown[key]) {{                   // the value changed for another reason
      // typed, then sent by a click that does not write this box: nobody else lists it, so it is kept below here
      var mine = typed[key], ways = (sent[key] || []).filter(function (one) {{ return one.value === mine; }});
      if (mine && mine !== now && mine !== shown[key] && ways.length && !ways.some(function (one) {{ return one.writes; }}))
        send(ids.lost, [[labelOf(box), mine]], 'event');
      delete sent[key];
      if (typed[key] !== now) delete typed[key];
    }}
    shown[key] = now;
  }}
  function putBack() {{
    boxesOf(document).forEach(function (box) {{
      if (!box.spvSeen) drawnAnew(box);
      var key = keyOf(box), held = waiting[key];
      if (!held || held.node === box) return;
      delete waiting[key];
      if (box.value === held.value) return;
      if (box.defaultValue !== held.base && held.sent.indexOf(box.defaultValue) < 0) {{ send(ids.lost, [[held.label, held.value]], 'event'); return; }}
      box.value = held.value;
      $(box).trigger('input');
      if (held.focus) {{ box.focus(); if (held.start !== null) box.setSelectionRange(held.start, held.end); }}
    }});
  }}
  new MutationObserver(putBack).observe(document.documentElement, {{childList: true, subtree: true}});
  function note(event) {{
    var type = event.type, target = event.target;
    // the help "?" (help_view.py) changes nothing of a form: a click on it or in its box is not a click on the form, and a box that waits to be put back stays waiting
    if (target.closest && target.closest('[data-aside]')) return;
    var isBox = target.matches && target.matches(BOXES);
    if (type === 'input' && isBox && keyOf(target) !== null) typed[keyOf(target)] = target.value;
    if (type === 'click') waiting = {{}};
    // a box that sends its own change (format, scale) is a click on it
    if (type === 'click' && !isBox || type === 'change' && (!isBox || target.getAttribute('onchange'))) clicked(target);
    if (type === 'input' && target.matches && target.matches('textarea[data-box]')) {{
      send(ids.text, {{box: Number(target.getAttribute('data-box')), text: target.value}}, 'event');
      return;
    }}
    var value = drawnOf(target);
    if (value === null) return;
    var isFile = target.matches && target.matches('input[type=file]');
    if (type === 'input') {{ send(ids.typed, value, 'event'); }}
    else if (type === 'drop' || (isFile && type === 'change')) {{ send(ids.file, value, 'event'); }}
    // No priority: the value waits for the click or the change it belongs to and travels in the same message. Sent on its own (on focus, or at once) it makes the
    // server busy and idle once more before the click, and the page then looks ready while the next form is still to come.
    else {{ send(ids.drawn, value); }}
  }}
  ['click', 'change', 'input', 'drop'].forEach(function (type) {{ document.addEventListener(type, note, true); }});
  // A choice made in a list of choices (selectize) is announced by jQuery only, which the listener above does not hear.
  $(document).on('change', note);
}})();""")


__all__ = ["KEPT_BOXES", "TextBoxes", "kind_of", "script", "stamp"]
