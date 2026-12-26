// return_state.js - HOME comes back as it was after a visit to another user space (HOME-RETURN-STATE, Eve 2026-12-02; ui_implementation_contract.md, Session and panel state rules)
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// When the user leaves HOME the page forgets the last value of the outputs listed in `window.__spvReturn.outputs` (app/modules/home_return.py says which and why): an output mounted again
// is otherwise given its last DRAW back, which can be older than what the user did since, and the control made from it reports that old choice to the app. The app draws these outputs again,
// from the choice as it is now, when HOME returns (they read the counter of returns), so nothing is lost: the page only stops showing an older draw first.
//
// The same for the plots at a change of mode (`window.__spvReturn.modeOutputs`): the last draw is the figure of the other mode. They read the mode, so the app draws them again.
(function () {
  if (window.__spvReturnState) return;
  window.__spvReturnState = true;
  function covered(list, id) {
    return (list || []).some(function (p) {
      return id === p || (p.charAt(p.length - 1) === "_" && id.indexOf(p) === 0);
    });
  }
  function forget(list) {
    var app = window.Shiny && Shiny.shinyapp;
    if (!app || !app.$values) return;
    Object.keys(app.$values).forEach(function (id) { if (covered(list, id)) delete app.$values[id]; });
  }
  function register() {
    if (!window.jQuery) return;
    var mode;      // the mode of HOME as last reported: the radio reports the same value again when it is mounted again, and that is no change
    window.jQuery(document).on("shiny:inputchanged", function (ev) {
      var cfg = window.__spvReturn || {};
      if (ev.name === "sidebar_nav" && ev.value !== cfg.home) forget(cfg.outputs);
      if (ev.name.split(":")[0] === "home_mode") {
        if (mode !== undefined && ev.value !== mode) forget(cfg.modeOutputs);
        mode = ev.value;
      }
    });
  }
  register();
})();
