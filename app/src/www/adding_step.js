// adding_step.js - from the click on "Confirm and add" until the app has answered, the buttons are off and the page says that it works
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// Why: adding a step is computed in one go and can take many seconds. The server cannot change the page while it works, so the buttons stayed
// enabled and nothing was said; a press on the button of another place was then dropped without a word, because the places still pending are
// drawn again under a new number when the first one is written. So the page holds the buttons itself, at the click, and lets go when the server
// says so. It says so for every held click, also when nothing was added (a refusal has its own notification or dialog): the page sends an event
// right after the click, and the server answers that event after it has handled the click (app/handlers/trial_handlers.py, `_add_asked`).
// "Try again" after the audit log could not be written is the same add, so it holds the buttons too.
(function () {
  if (window.__spvAddingStep) return;
  window.__spvAddingStep = true;
  var on = "spv-step-adding-on";
  var PLACES = "button[id^='place_add_']";

  // capture phase on the window: before Shiny's handler on the button and before button_count.js
  window.addEventListener("click", function (e) {
    var button = e.target && e.target.closest ? e.target.closest(PLACES + ", #log_wait_retry") : null;
    if (!button || button.disabled || !window.Shiny || !window.Shiny.setInputValue) return;
    var root = document.documentElement;
    if (root.classList.contains(on) && button.matches(PLACES)) {      // a double click, or a button drawn while the app works
      e.preventDefault();
      e.stopImmediatePropagation();
      return;
    }
    root.classList.add(on);
    // after the click has reached Shiny: a button that is off before that would not count the click
    window.setTimeout(function () {
      Array.prototype.forEach.call(document.querySelectorAll(PLACES), function (b) {
        if (b.disabled) return;
        b.disabled = true;
        b.setAttribute("data-spv-held", "");
      });
      window.Shiny.setInputValue("place_add_asked", Date.now(), {priority: "event"});
    }, 0);
  }, true);

  function release(_message) {      // Shiny refuses a handler that does not take one argument
    document.documentElement.classList.remove(on);
    Array.prototype.forEach.call(document.querySelectorAll("[data-spv-held]"), function (b) {
      b.disabled = false;
      b.removeAttribute("data-spv-held");
    });
  }

  function listen() {
    if (window.Shiny && window.Shiny.addCustomMessageHandler) window.Shiny.addCustomMessageHandler("place_add_done", release);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", listen);
  else listen();
})();
