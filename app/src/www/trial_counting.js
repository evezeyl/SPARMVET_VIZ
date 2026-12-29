// trial_counting.js - the line that says what "Try" counts appears at the click, not after the answer
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// Why: the trial of an audit step is computed by the server in one go (the engine builds the tables of the places), which can take seconds. The server cannot show a line while it works: its outputs go
// out when the work is done. So the page puts the words in itself, at the click, and takes them out when Shiny is idle again. Each button (a condition: `step_try`, a column drop: `step_try_drop`)
// has its own element in the step bar (`.spv-try-counting[data-spv-try]`, its words in `data-spv-say`); it stays in the page, empty, so that a screen reader hears what appears in it. The answer is the
// panel `trial_panel_ui`.
(function () {
  if (window.__spvTrialCounting) return;
  window.__spvTrialCounting = true;
  window.addEventListener("click", function (e) {
    var button = e.target && e.target.closest ? e.target.closest("#step_try, #step_try_drop") : null;
    if (!button || button.disabled) return;
    var line = document.querySelector(".spv-try-counting[data-spv-try='" + button.id + "']");
    if (line) line.textContent = line.getAttribute("data-spv-say");
  }, true);
  function idle() {
    Array.prototype.forEach.call(document.querySelectorAll(".spv-try-counting"), function (line) { line.textContent = ""; });
  }
  if (window.jQuery) window.jQuery(document).on("shiny:idle", idle);
  else document.addEventListener("shiny:idle", idle);
})();
