// session_groups.js - the groups of the Session panel that the person opened or closed stay as she left them when the panel is drawn again (FULL-RUN-FLAKY-FOUR, D-0502;
// ui_implementation_contract.md section 14, R4).
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// The server draws the panel from the open groups the page LAST REPORTED. A click made after the server drew but before the new HTML arrived is reported too late, and the new HTML
// replaces the page's accordion with the older state. The page therefore remembers what the person did (a click on a group's button) and, when a new accordion appears, puts back
// each remembered group that it shows differently. A group the person never touched keeps the server's choice. Clicks made by this script are not remembered.
(function () {
  if (window.__spvSessionGroups) return;
  window.__spvSessionGroups = true;
  var ACC = "session_groups_accordion";
  var wanted = {};          // data-value of a group -> true (the person left it open) or false (shut)
  var restoring = false;
  var lastAcc = null;

  function itemOf(button) { return button.closest(".accordion-item"); }

  document.addEventListener("click", function (ev) {
    if (restoring) return;
    var button = ev.target.closest ? ev.target.closest("#" + ACC + " .accordion-button") : null;
    if (!button) return;
    // Bootstrap toggles the class "collapsed" of the button in its own handler, which runs after this one: read it one tick later
    window.setTimeout(function () {
      var item = itemOf(button);
      var key = item && item.getAttribute("data-value");
      if (key) wanted[key] = !button.classList.contains("collapsed");
    }, 0);
  }, true);

  function apply(acc) {
    restoring = true;
    try {
      Array.prototype.forEach.call(acc.querySelectorAll(".accordion-item"), function (item) {
        var key = item.getAttribute("data-value");
        if (!key || !Object.prototype.hasOwnProperty.call(wanted, key)) return;
        var button = item.querySelector(".accordion-button");
        if (button && !button.classList.contains("collapsed") !== wanted[key]) button.click();
      });
    } finally {
      restoring = false;
    }
  }

  function check() {
    var acc = document.getElementById(ACC);
    if (acc && acc !== lastAcc) apply(acc);
    lastAcc = acc;
  }

  function register() {
    new MutationObserver(check).observe(document.body, { childList: true, subtree: true });
    check();
  }
  if (document.body) register(); else document.addEventListener("DOMContentLoaded", register);
})();
