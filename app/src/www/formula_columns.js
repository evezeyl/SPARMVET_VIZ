// formula_columns.js - while the caret stands inside pl.col('...' in a formula box of BLUEPRINT, the column names of that step are offered in a short list
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset. Put into the page by app/blueprint/screen.py.
//
// Why: a column name must be typed exactly, and a wrong letter is told only after the Save (D-1790). The names come with the box (`data-formula-columns`, the
// columns of the table BEFORE the step as the form was drawn), so nothing is asked of the server while a letter is typed and no form is drawn again.
// The box is changed only when the person takes a name, never by itself: by a click, or by Enter or Tab after an arrow key chose a line. No line is chosen
// when the list opens, so a name that is right is never replaced by another one that the list happens to show first.
//
// The box holds YAML, and the formula inside it is Python text, so a name is written for both: Python escapes first, then the quoting of the YAML scalar the
// caret stands in. A name that an unquoted YAML value cannot hold (a comma inside brackets, ": ", " #") is shown but not taken, with the way out.
//
// @deps
// provides: global:spvFormulaColumns
// consumed_by: app/blueprint/screen.py, app/tests/test_blueprint_formula_columns_browser.py
// @end_deps
(function () {
  if (window.spvFormulaColumns) return;

  // ---- reading the text (no page needed) -----------------------------------------------------------------------------------------------------------------
  // The YAML scalar that the end of `text` stands in: {mode: plain|single|double|literal, flow, chars, ends}; `ends[i]` is the place in `text` after chars[i].
  // null between scalars and in a comment.
  function scalarAt(text, whole) {
    var mode = "node", depth = 0, chars = "", ends = [], lineStart = 0, blockIndent = 0;
    function open(kind) { mode = kind; chars = ""; ends = []; }
    function add(ch, end) { chars += ch; ends.push(end); }
    function blank(ch) { return ch === undefined || ch === " " || ch === "\t" || ch === "\n" || ch === "\r"; }
    function indentAt(start) { var n = 0; while (text[start + n] === " ") n++; return n; }
    for (var i = 0; i < text.length; i++) {
      var c = text[i], next = whole[i + 1];
      if (mode === "single") {
        if (c !== "'") add(c, i + 1);
        else if (next === "'") { if (i + 1 < text.length) { add("'", i + 2); i++; } }
        else mode = "after";
      } else if (mode === "double") {
        if (c === "\\") { if (i + 1 < text.length) { add(text[i + 1], i + 2); i++; } }
        else if (c === '"') mode = "after";
        else add(c, i + 1);
      } else if (mode === "literal") {
        add(c, i + 1);
        if (c === "\n") {
          lineStart = i + 1;
          var n = indentAt(i + 1), first = text[i + 1 + n];
          if (n <= blockIndent && first !== undefined && first !== "\n") mode = "node";
        }
      } else if (c === "\n") {
        lineStart = i + 1; mode = "node";
      } else if (mode === "comment") {
        continue;
      } else if (c === "#" && (i === 0 || blank(text[i - 1]))) {
        mode = "comment";
      } else if (depth > 0 && c === ",") {
        mode = "node";
      } else if (depth > 0 && (c === "]" || c === "}")) {
        depth--; mode = "after";
      } else if (c === ":" && (blank(next) || (depth > 0 && ",[]{}".indexOf(next) >= 0) || mode === "after")) {
        mode = "node";
      } else if (mode === "plain") {
        add(c, i + 1);
      } else if (mode === "node" && !blank(c)) {
        if (c === "'") open("single");
        else if (c === '"') open("double");
        else if (c === "[" || c === "{") depth++;
        else if ((c === "-" || c === "?") && blank(next)) continue;
        else if ((c === "|" || c === ">") && /^[-+0-9]*[ \t]*\r?\n/.test(whole.slice(i + 1))) {
          blockIndent = indentAt(lineStart);
          var end = text.indexOf("\n", i);
          if (end < 0) return null;
          open("literal"); i = end; lineStart = end + 1;
        } else { open("plain"); add(c, i + 1); }
      }
    }
    if (mode !== "plain" && mode !== "single" && mode !== "double" && mode !== "literal") return null;
    return {mode: mode, flow: depth > 0, chars: chars, ends: ends};
  }

  // The Python string of pl.col( that is still open at the end of `code`: {quote, from, typed}; `from` is the index of its quote. null anywhere else.
  function columnString(code) {
    for (var i = 0; i < code.length; i++) {
      var c = code[i];
      if (c === "#") { while (i < code.length && code[i] !== "\n") i++; continue; }
      if (c !== "'" && c !== '"') continue;
      var typed = "", j = i + 1;
      while (j < code.length && code[j] !== c) {
        if (code[j] === "\\" && j + 1 < code.length) j++;
        typed += code[j];
        j++;
      }
      if (j >= code.length)
        return /(^|[^\w.])pl\s*\.\s*col\s*\(\s*$/.test(code.slice(0, i)) ? {quote: c, from: i, typed: typed} : null;
      i = j;
    }
    return null;
  }

  // What the caret stands in: {yaml, quote, typed, start} (`start`: where the typed part of the name begins in the box), or null.
  function at(text, caret) {
    var yaml = scalarAt(text.slice(0, caret), text);
    var found = yaml && columnString(yaml.chars);
    if (!found) return null;
    return {yaml: yaml, quote: found.quote, typed: found.typed, start: yaml.ends[found.from]};
  }

  // The names to offer for what is typed: the exact name (capitals count) first, then those that begin with it, then those that contain it; capitals do not
  // matter for finding.
  function offered(names, typed) {
    var want = typed.toLowerCase(), exact = [], begin = [], inside = [];
    names.forEach(function (name) {
      var i = name.toLowerCase().indexOf(want);
      if (name === typed) exact.push(name); else if (i === 0) begin.push(name); else if (i > 0) inside.push(name);
    });
    return exact.concat(begin, inside);
  }

  // Why pl.col cannot name this column at all ("" when it can): Polars reads a name from ^ to $ as a pattern and would give another column without a word.
  function pattern(name) {
    return /^\^[\s\S]*\$$/.test(name) ? "Not taken: pl.col reads a name that begins with ^ and ends with $ as a pattern, not as this column." : "";
  }

  function pythonText(name, quote) {
    return name.replace(/[\\'"\x00-\x1f\x7f-\x9f\u2028\u2029]/g, function (c) {
      if (c === "\\" || c === quote) return "\\" + c;
      if (c === "'" || c === '"') return c;
      if (c === "\n") return "\\n";
      if (c === "\t") return "\\t";
      if (c === "\r") return "\\r";
      var n = c.charCodeAt(0);
      return n < 256 ? "\\x" + (n < 16 ? "0" : "") + n.toString(16) : "\\u" + n.toString(16);
    });
  }
  function yamlText(piece, mode) {
    if (mode === "single") return piece.replace(/'/g, "''");
    if (mode === "double") return piece.replace(/\\/g, "\\\\").replace(/"/g, '\\"');
    return piece;
  }

  // The change that takes `name` at the caret: {start, end, insert, caret}; null when the caret is in no pl.col, pl.col reads the name as a pattern or the YAML
  // value cannot hold the name.
  function change(text, caret, name) {
    var found = at(text, caret);
    if (!found || pattern(name)) return null;
    var mode = found.yaml.mode, q = found.quote, quoted = yamlText(q, mode), end = caret;
    var rest = /^[^'"()\n\\]*/.exec(text.slice(caret))[0];          // the rest of a name that is written already, up to its own closing quote
    if (rest && text.slice(caret + rest.length).indexOf(quoted + ")") === 0) end = caret + rest.length;
    var after = text.slice(end), written = yamlText(pythonText(name, q), mode), insert = written, move;
    if (after.indexOf(quoted) === 0) move = written.length + quoted.length;
    else { insert += /^\s*[),]/.test(after) ? quoted : quoted + ")"; move = insert.length; }
    if (mode === "plain" && (/: | #/.test(insert) || (found.yaml.flow && /[,\[\]{}?]/.test(written)))) return null;
    return {start: found.start, end: end, insert: insert, caret: found.start + move};
  }

  function taken(text, caret, name) {
    var c = change(text, caret, name);
    return c ? {text: text.slice(0, c.start) + c.insert + text.slice(c.end), caret: c.caret} : null;
  }

  window.spvFormulaColumns = {at: at, offered: offered, taken: taken};

  // ---- the list on the page --------------------------------------------------------------------------------------------------------------------------------
  var HOLDER = "[data-formula-columns]";
  var open = null;        // {box, panel, active, and the value and selection the list was drawn for}
  var drawn = 0;

  function boxOf(target) {
    if (!target || !target.matches || !target.matches("textarea, input[type='text']")) return null;
    return target.closest(HOLDER) ? target : null;
  }

  function close() {
    if (!open) return;
    open.box.setAttribute("aria-expanded", "false");
    open.box.removeAttribute("aria-activedescendant");
    open.box.removeAttribute("aria-controls");
    open.panel.remove();
    open = null;
  }

  function node(tag, className, text) {
    var el = document.createElement(tag);
    el.className = className;
    if (text !== undefined) el.textContent = text;          // a column name is text, never markup
    return el;
  }

  // One arrow key: from no line, down goes to the first and up to the last.
  function move(step) {
    var options = open.panel.querySelectorAll("[role='option']");
    open.active = open.active < 0 && step < 0 ? options.length - 1 : (open.active + step + options.length) % options.length;
    Array.prototype.forEach.call(options, function (option, i) { option.setAttribute("aria-selected", i === open.active ? "true" : "false"); });
    open.box.setAttribute("aria-activedescendant", options[open.active].id);
    options[open.active].scrollIntoView({block: "nearest"});
  }

  function show(box) {
    close();
    if (box.selectionStart !== box.selectionEnd) return;
    var found = at(box.value, box.selectionStart);
    if (!found) return;
    var holder = box.closest(HOLDER), names = offered(JSON.parse(holder.getAttribute("data-formula-columns")), found.typed);
    if (!names.length) return;
    // the name is written whole and closed: nothing to offer
    if (names.length === 1) {
      var same = taken(box.value, box.selectionStart, names[0]);
      if (same && same.text === box.value) return;
    }
    var id = "spv-formula-" + (++drawn), panel = node("div", "spv-formula-panel"), list = node("ul", "spv-formula-list");
    panel.setAttribute("data-aside", "columns");          // drawn_for.py: a click here is no click on the form
    list.id = id;
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-label", "Column names at this step");
    names.forEach(function (name, i) {
      var option = node("li", "spv-formula-option");
      option.id = id + "-" + i;
      option.setAttribute("role", "option");
      option.setAttribute("data-name", name);
      option.setAttribute("aria-selected", "false");
      option.appendChild(node("span", "spv-formula-name", name));
      if (!change(box.value, box.selectionStart, name)) {
        option.setAttribute("aria-disabled", "true");
        option.appendChild(node("span", "spv-formula-note", pattern(name) || "To write this name, put the whole formula between double quotation marks first."));
      }
      list.appendChild(option);
    });
    panel.appendChild(list);
    panel.appendChild(node("div", "spv-formula-note", "To take a name: click it, or choose it with an arrow key and press Enter or Tab."));
    if (holder.hasAttribute("data-formula-more"))
      panel.appendChild(node("div", "spv-formula-note", "There may be more columns: the app cannot know them all here."));
    box.insertAdjacentElement("afterend", panel);
    open = {box: box, panel: panel, active: -1, value: box.value, start: box.selectionStart, end: box.selectionEnd};
    box.setAttribute("role", "combobox");
    box.setAttribute("aria-autocomplete", "list");
    box.setAttribute("aria-expanded", "true");
    box.setAttribute("aria-controls", id);
  }

  // The box or its caret is no longer as when the list was drawn (a right click, PageDown): its lines are about another place, and none may be written.
  function moved() {
    return open.box.value !== open.value || open.box.selectionStart !== open.start || open.box.selectionEnd !== open.end;
  }

  function take(option) {
    var box = open.box;
    if (moved()) { close(); return; }
    if (option.getAttribute("aria-disabled") === "true") return;
    var c = change(box.value, box.selectionStart, option.getAttribute("data-name"));
    close();
    if (!c) return;
    box.focus();
    box.setSelectionRange(c.start, c.end);
    // as typing does it, so that Ctrl+Z takes it back and the app hears it
    if (!document.execCommand("insertText", false, c.insert)) {
      box.setRangeText(c.insert, c.start, c.end, "end");
      box.dispatchEvent(new Event("input", {bubbles: true}));
    }
    box.setSelectionRange(c.caret, c.caret);
    close();
  }

  document.addEventListener("input", function (e) { var box = boxOf(e.target); if (box) show(box); }, true);
  document.addEventListener("click", function (e) {
    var option = open && e.target.closest && e.target.closest(".spv-formula-option");
    if (option) { take(option); return; }
    var box = boxOf(e.target);
    if (box) show(box); else if (open && !open.panel.contains(e.target)) close();
  }, true);
  document.addEventListener("mousedown", function (e) { if (open && open.panel.contains(e.target)) e.preventDefault(); }, true);   // the box keeps the focus
  document.addEventListener("focusout", function (e) { if (open && e.target === open.box) close(); }, true);
  document.addEventListener("keydown", function (e) {
    if (!open || e.target !== open.box || e.isComposing || e.ctrlKey || e.altKey || e.metaKey) return;
    var key = e.key;
    if (moved()) { close(); return; }          // the key does what it does without a list
    if (key === "ArrowDown") move(1);
    else if (key === "ArrowUp") move(-1);
    else if (key === "Escape") close();
    else if ((key === "Enter" || key === "Tab") && !e.shiftKey) {
      var option = open.panel.querySelectorAll("[role='option']")[open.active];
      if (!option || option.getAttribute("aria-disabled") === "true") { close(); return; }      // the key does what it does without a list
      take(option);
    } else return;
    e.preventDefault();
    e.stopPropagation();
  }, true);
  document.addEventListener("keyup", function (e) {          // the caret moved with no letter typed
    var box = boxOf(e.target);
    if (box && ["ArrowLeft", "ArrowRight", "Home", "End"].indexOf(e.key) >= 0) show(box);
  }, true);
})();
