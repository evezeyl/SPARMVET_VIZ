// adding_step.js - from the click on "Confirm and add" until the app has answered, the buttons are off, the page says that it works, and nothing typed or focused is lost
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// Why: adding a step is computed in one go and can take many seconds. The server cannot change the page while it works, so the buttons stayed
// enabled and nothing was said; a press on the button of another place was then dropped without a word, because the places still pending are
// drawn again under a new number when the first one is written. So the page holds the buttons itself, at the click, and lets go when the server
// says so. It says so for every held click, also when nothing was added (a refusal has its own notification or dialog): the page sends an event
// right after the click, and the server answers that event after it has handled the click (app/handlers/trial_handlers.py, `_add_asked`).
// "Try again" after the audit log could not be written is the same add, so it holds the buttons too.
//
// While it works:
//   - the reason and the note of the place clicked cannot be changed (they go into the step as they were at the click);
//   - a note of another place and the initials can be typed; their boxes are drawn again by the answer, so the page puts the text into the new
//     box of the same place and the same decision (`data-spv-carry`), never into another one;
//   - the line is put into an element that is in the page already, so that a screen reader hears it.
// Afterwards the keyboard focus goes back to the button that had it; after a taken add (that button is gone) to the note of the first place still
// pending, else to the Pipeline Audit panel. Never when the person moved it meanwhile, and never to a button that writes or removes.
(function () {
  if (window.__spvAddingStep) return;
  window.__spvAddingStep = true;
  var on = "spv-step-adding-on";
  var PLACES = "button[id^='place_add_']";
  var NOTE = "#trial_entry_ui .spv-trial-place input[type='text']";
  var clicked = null;        // the button of the click being answered
  var moved = false;         // the person put the focus somewhere else since the click
  var typed = {};            // carry key -> {value, box}: typed while the app worked
  var inBox = null;          // {key, box}: the box the person is in
  var wantNote = false;      // the focus waits for the note box of the first place still pending

  function root() { return document.documentElement.classList; }
  function each(selector, f) { Array.prototype.forEach.call(document.querySelectorAll(selector), f); }
  function carryKey(el) {
    var holder = el && el.closest ? el.closest("[data-spv-carry]") : null;
    return holder ? holder.getAttribute("data-spv-carry") : null;
  }
  function focusLost() { return !document.activeElement || document.activeElement === document.body; }
  function userActs(e) {      // a click elsewhere or Tab: the person moved the focus
    if (e.type === "keydown" && e.key !== "Tab") return;
    if (clicked && e.target === clicked) return;      // a double click on the button is no move
    wantNote = false;
    if (root().contains(on)) moved = true;
  }

  // capture phase on the window: before Shiny's handler on the button and before button_count.js
  window.addEventListener("click", function (e) {
    var button = e.target && e.target.closest ? e.target.closest(PLACES + ", #log_wait_retry") : null;
    if (!button || button.disabled || !window.Shiny || !window.Shiny.setInputValue) return;
    if (root().contains(on) && button.matches(PLACES)) {      // a double click, or a button drawn while the app works
      e.preventDefault();
      e.stopImmediatePropagation();
      return;
    }
    root().add(on);
    clicked = button;
    moved = false;
    fillBoxes();      // a box drawn after the answer and not yet filled: the press must read what the page shows the person typed
    typed = {};
    inBox = null;
    wantNote = false;
    each(".spv-step-adding", function (line) { line.textContent = line.getAttribute("data-spv-say"); });
    // after the click has reached Shiny: a button that is off before that would not count the click
    window.setTimeout(function () {
      each(PLACES, function (b) {
        if (b.disabled) return;
        b.disabled = true;
        b.setAttribute("data-spv-held", "");
      });
      var place = button.closest(".spv-trial-place");
      var boxes = Array.prototype.slice.call(document.querySelectorAll("#trial_entry_ui input[id^='trial_reason_']"));
      if (place) boxes = boxes.concat(Array.prototype.slice.call(place.querySelectorAll("input[type='text']")));
      boxes.forEach(function (box) {
        box.readOnly = true;
        box.setAttribute("data-spv-readonly", "");
      });
      window.Shiny.setInputValue("place_add_asked", Date.now(), {priority: "event"});
    }, 0);
  }, true);

  window.addEventListener("pointerdown", userActs, true);
  window.addEventListener("keydown", userActs, true);
  document.addEventListener("focusin", function (e) {
    if (!root().contains(on)) return;
    var key = carryKey(e.target);
    inBox = key ? {key: key, box: e.target} : null;
    if (e.target !== clicked) moved = true;
  }, true);
  document.addEventListener("input", function (e) {
    var key = carryKey(e.target);
    if (!key) return;
    if (root().contains(on)) typed[key] = {value: e.target.value, box: e.target};
    else delete typed[key];      // typed after the answer: it is the newer text
  }, true);

  // what was typed while the app worked goes into the boxes that are on the page now and are not the ones typed in. `bound` still runs for a new box afterwards
  // and sends the text once more, so an initial value that Shiny sends late does not stay the app's value
  function fillBoxes() {
    each("[data-spv-carry] input", function (box) {
      var key = carryKey(box);
      if (!typed[key] || typed[key].box === box || box.value === typed[key].value) return;
      box.value = typed[key].value;
      window.jQuery(box).trigger("change");
    });
  }

  // a box that is drawn again gets what was typed into the one before it, and the focus the person had there. The answer can draw it more than once, so
  // the text stays remembered and follows the newest box until the person types there or presses the button again
  // one timer turn after Shiny has bound the box: Shiny reads a new box's first value before it says it is bound and sends it after, so a text put in at
  // once would be shown on the page and then overwritten by the empty first value in the app
  function bound(box) {
    if (!box.isConnected) return;
    var key = carryKey(box);
    if (key && typed[key] && typed[key].box !== box) {
      box.value = typed[key].value;
      window.jQuery(box).trigger("change");      // also when the page filled it already: see `fillBoxes`
      typed[key].box = box;
    }
    if (key && inBox && inBox.key === key && inBox.box !== box) {
      inBox.box = box;
      if (focusLost()) box.focus();
    }
    if (wantNote && box.matches && box.matches(NOTE)) {
      wantNote = false;
      if (focusLost()) box.focus();
    }
  }

  function giveFocusBack() {
    if (moved || !focusLost() && document.activeElement !== clicked) return;
    if (document.querySelector(".modal.show")) return;      // a dialog that opened has the focus
    if (clicked && clicked.isConnected && clicked.id !== "log_wait_retry") {      // refused: the button is still there
      clicked.focus();
      return;
    }
    var note = document.querySelector(NOTE);
    if (note) {
      note.focus();
    } else if (document.querySelector("#trial_entry_ui .spv-trial-entry")) {
      wantNote = true;      // places are still pending and are drawn in the next round
    } else {
      var panel = document.getElementById("audit_sidebar");
      if (!panel) return;
      panel.setAttribute("tabindex", "-1");
      panel.focus();
    }
  }

  function release(_message) {      // Shiny refuses a handler that does not take one argument
    fillBoxes();      // before the buttons work again: a press reads the boxes
    root().remove(on);
    each(".spv-step-adding", function (line) { line.textContent = ""; });
    each("[data-spv-held]", function (b) {
      b.disabled = false;
      b.removeAttribute("data-spv-held");
    });
    each("[data-spv-readonly]", function (box) {
      box.readOnly = false;
      box.removeAttribute("data-spv-readonly");
    });
    // the initials are one for the session: the app gets them here, also when no box for them is left. They stay remembered: the new box can be filled after this answer
    // (`bound` runs one timer turn after Shiny bound it, and the answer can be handled before that turn), and it was drawn with the older initials
    if (typed.initials) window.Shiny.setInputValue("place_add_initials", typed.initials.value, {priority: "event"});
    giveFocusBack();
  }

  function listen() {
    if (!window.Shiny || !window.Shiny.addCustomMessageHandler || !window.jQuery) return;
    window.Shiny.addCustomMessageHandler("place_add_done", release);
    window.jQuery(document).on("shiny:bound", function (e) { if (e.target && e.target.tagName === "INPUT") window.setTimeout(bound, 0, e.target); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", listen);
  else listen();
})();
