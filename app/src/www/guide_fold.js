// guide_fold.js - the user's fold or unfold of the recipe guide panel tells the app (item 302)
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// Why: the value of the accordion input also changes when Shiny takes the panel away (a visit to another user space), and the app cannot tell that from a fold by the user. Bootstrap's own events
// (`show.bs.collapse`, `hide.bs.collapse`, which fire at the START of the move, so that a click followed at once by another action is not lost) fire only for a real open or close, so the app keeps its state from them (input `recipe_guide_fold`, priority event).
(function () {
  if (window.__spvGuideFold) return;
  window.__spvGuideFold = true;
  function tell(open) {
    return function (e) {
      var t = e.target;
      if (!t || !t.closest || !t.closest(".spv-guide-accordion")) return;
      if (window.Shiny && Shiny.setInputValue) Shiny.setInputValue("recipe_guide_fold", {open: open, at: Date.now()}, {priority: "event"});
    };
  }
  document.addEventListener("show.bs.collapse", tell(true));
  document.addEventListener("hide.bs.collapse", tell(false));
})();
