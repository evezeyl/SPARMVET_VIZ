// drawing_sign.js - while a figure is drawn, the page says what takes long and how long it has taken (item 657)
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// Why: a large figure can take minutes and others wait. The page keeps its own clock and shows the sentence itself, after 3 seconds:
//   - a figure of the page: the server sends a note before the draw (app/shared/drawing_note.py) with the output, the figure's name and
//     the number of rows; the sign goes when the figure arrives, when the app is idle, when the figure leaves the page, or at a disconnection;
//   - a click that gets no answer: "Your click is waiting", counted from that click;
//     any message of the server takes it away;
//   - a progress bar (the opening, the export, BLUEPRINT's check) gets the time passed beside it.
// The clock is hidden from screen readers, so that the sentence is read once when it appears and not every second. Words PROVISIONAL.
(function () {
  if (window.__spvDrawingSign) return;
  window.__spvDrawingSign = true;

  var AFTER_MS = 3000;
  var GESTURE_MS = 1500;          // an input sent this long after a click or a key is that click
  var SENTENCE = "A large figure can take minutes and others wait.";
  var recalculating = {};         // output id -> when the server started to work on it
  var drawing = null;             // {id, name, rows, since}: the newest note, that is the figure being drawn
  var waiting = null;             // when the first click with no answer was made
  var gesture = 0;
  var box = null;

  function now() { return Date.now(); }

  function clock(since) {
    var s = Math.round((now() - since) / 1000);
    return s >= 60 ? Math.floor(s / 60) + " min " + (s % 60) + " s" : s + " s";
  }

  function element(tag, cls, parent) {
    var el = document.createElement(tag);
    el.className = cls;
    if (parent) parent.appendChild(el);
    return el;
  }

  function setText(el, text) { if (el.textContent !== text) el.textContent = text; }

  function line(parent, cls) {
    var row = element("div", cls, parent);
    var words = element("span", "spv-draw-words", row);
    var time = element("span", "spv-draw-time", row);
    time.setAttribute("aria-hidden", "true");
    return { row: row, words: words, time: time };
  }

  function sign() {
    if (box) return box;
    var el = element("div", "spv-drawing-sign", document.body);
    el.id = "spv-drawing-sign";
    el.setAttribute("role", "status");
    el.setAttribute("aria-live", "polite");
    box = { el: el, draw: line(el, "spv-draw-line"), wait: line(el, "spv-wait-line") };
    return box;
  }

  function show(part, text, time) {
    setText(part.words, text);
    setText(part.time, time);
    part.row.hidden = !text;
  }

  function figureShown(id) {
    var el = document.getElementById(id);
    return !!el && el.getClientRects().length > 0;
  }

  function drawWords() {
    var from = drawing.rows ? " (from " + Number(drawing.rows).toLocaleString("en-US") + " rows)" : "";
    var name = drawing.name ? " '" + drawing.name + "'" : "";
    return "Drawing the figure" + name + from + ". " + SENTENCE + " Time passed: ";
  }

  function onBars() {
    var bars = document.querySelectorAll(".shiny-progress-notification, .shiny-progress-container");
    for (var i = 0; i < bars.length; i++) {
      var bar = bars[i];
      if (!bar.__spvSince) bar.__spvSince = now();
      if (now() - bar.__spvSince < AFTER_MS) continue;
      var note = bar.querySelector(".spv-bar-clock");
      if (!note) {
        var made = line(bar, "spv-bar-clock");
        setText(made.words, SENTENCE + " Time passed: ");
        note = made.row;
      }
      setText(note.querySelector(".spv-draw-time"), clock(bar.__spvSince));
    }
  }

  function tick() {
    onBars();
    var drawn = drawing && now() - drawing.since >= AFTER_MS && figureShown(drawing.id);
    var waits = waiting !== null && now() - waiting >= AFTER_MS;
    if (!drawn && !waits) { if (box) box.el.style.display = "none"; return; }
    var s = sign();
    show(s.draw, drawn ? drawWords() : "", drawn ? clock(drawing.since) : "");
    show(s.wait, waits ? "The app is busy. Your click is waiting (" : "", waits ? clock(waiting) + ")." : "");
    s.el.style.display = "block";
  }

  function clear() {
    drawing = null;
    waiting = null;
    recalculating = {};
    tick();
  }

  function takeNote(el) {
    var id = el.getAttribute("data-output");
    drawing = { id: id, name: el.getAttribute("data-name"), rows: el.getAttribute("data-rows"), since: recalculating[id] || now() };
    el.parentNode.removeChild(el);
  }

  function readNotes(holder) {
    var notes = holder.querySelectorAll(".spv-drawing-note");
    for (var i = 0; i < notes.length; i++) takeNote(notes[i]);
  }

  function done(id) {
    delete recalculating[id];
    if (drawing && drawing.id === id) drawing = null;
    tick();
  }

  function start() {
    var holder = document.getElementById("spv_drawing_notes");
    if (!holder || !window.jQuery) return;
    new MutationObserver(function () { readNotes(holder); }).observe(holder, { childList: true, subtree: true });
    ["pointerup", "click", "change", "keydown"].forEach(function (type) {
      window.addEventListener(type, function () { gesture = now(); }, true);
    });
    var $ = window.jQuery;
    $(document).on("shiny:recalculating", function (e) {
      if (e.target && e.target.id) recalculating[e.target.id] = now();
    });
    $(document).on("shiny:value shiny:error", function (e) { if (e.name) done(e.name); });
    $(document).on("shiny:inputchanged", function (e) {
      if (waiting === null && e.name && e.name.indexOf(".client") !== 0 && now() - gesture < GESTURE_MS) waiting = now();
    });
    $(document).on("shiny:message shiny:busy", function () { waiting = null; tick(); });
    $(document).on("shiny:idle shiny:disconnected", clear);
    window.setInterval(tick, 1000);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
