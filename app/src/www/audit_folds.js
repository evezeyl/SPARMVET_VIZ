// audit_folds.js - tells the app when the user folds or unfolds a box of the right panel of Audit mode (app/modules/audit_sections.py) or the answer of Try (trial_handlers.py)
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// Only a real click or key press on a title is sent (Enter and Space on a `summary` arrive as a click). The `toggle` event is not used: it also fires when the app draws a box open.
(function () {
  if (window.__spvAuditFolds) return;
  window.__spvAuditFolds = true;
  document.addEventListener("click", function (ev) {
    var head = ev.target && ev.target.closest ? ev.target.closest("summary.spv-sec-head, summary.spv-trial-summary-line") : null;
    if (!head || !window.Shiny || !window.Shiny.setInputValue) return;
    var box = head.parentElement;
    window.Shiny.setInputValue("audit_fold", { key: box.getAttribute("data-fold"), open: !box.open }, { priority: "event" });
  });
})();
