// tab_reclick.js - a click on the tab of the plot that is already open tells the app (D-1415)
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// Why: Shiny reports a tab only when its value CHANGES, so a click on the open tab is invisible to the server. The click listener runs in the capture phase on the window, before Bootstrap
// switches the tab, and sends the input `tab_reclick` (priority event) only when the link was already active. The server ends the pick of a table in the Tables section and brings the plot back.
(function () {
  if (window.__spvTabReclick) return;
  window.__spvTabReclick = true;
  window.addEventListener("click", function (e) {
    var t = e.target;
    var link = t && t.closest ? t.closest('a.nav-link[data-value^="subtab_"]') : null;
    if (!link || !link.classList.contains("active")) return;
    if (window.Shiny && Shiny.setInputValue) Shiny.setInputValue("tab_reclick", Date.now(), {priority: "event"});
  }, true);
})();
