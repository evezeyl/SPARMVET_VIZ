// return_state.js - HOME comes back as it was after a visit to another user space (HOME-RETURN-STATE, Eve 2026-12-02; ui_implementation_contract.md, Session and panel state rules)
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// When the user leaves HOME the page forgets the last value of the outputs listed in `window.__spvReturn.outputs` (app/modules/home_return.py says which and why): an output mounted again
// is otherwise given its last DRAW back, which can be older than what the user did since, and the control made from it reports that old choice to the app. The app draws these outputs again,
// from the choice as it is now, when HOME returns (they read the counter of returns), so nothing is lost: the page only stops showing an older draw first.
//
// The same for the plots at a change of mode (`window.__spvReturn.modeOutputs`): the last draw is the figure of the other mode. They read the mode, so the app draws them again.
//
// The groups of the session list (`#session_groups_accordion`) keep their open or closed state of the page when the panel is drawn again (`keepGroups`): the app draws from what it last
// heard, so during a long calculation a card closed by itself after the user's click. Test: app/tests/test_session_groups_stay_open_browser.py.
//
// The Alerts fold of each user space (`notification_log_*_ui`) is kept the same way: the app always draws it closed, at every new line and at a return, so the page remembers what the user opened
// or closed and sets it again on whatever is put into the page (a new draw or the browser's copy). Test: app/tests/test_alerts_fold_stays_browser.py.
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
  function keepGroups(ev) {
    if (ev.name !== "session_management_ui" || !ev.value || !ev.value.html) return;
    var open = {};
    document.querySelectorAll("#session_groups_accordion > .accordion-item").forEach(function (item) {
      open[item.getAttribute("data-value")] = item.querySelector(".accordion-button").getAttribute("aria-expanded") === "true";
    });
    if (!Object.keys(open).length) return;
    var drawn = document.createElement("template");
    drawn.innerHTML = ev.value.html;
    drawn.content.querySelectorAll("#session_groups_accordion > .accordion-item").forEach(function (item) {
      var was = open[item.getAttribute("data-value")];
      if (was === undefined) return;      // a new group is as the app drew it
      var button = item.querySelector(".accordion-button");
      button.classList.toggle("collapsed", !was);
      button.setAttribute("aria-expanded", String(was));
      item.querySelector(".accordion-collapse").classList.toggle("show", was);
    });
    ev.value.html = drawn.innerHTML;
  }
  var ALERTS = "[id^='notification_log_'][id$='_ui']";
  var alertsOpen = {};      // output id -> the fold as the user left it
  function setFold(item, open) {
    var button = item.querySelector(".accordion-button");
    var body = item.querySelector(".accordion-collapse");
    if (!button || !body || body.classList.contains("collapsing") || body.classList.contains("show") === open) return;
    button.classList.toggle("collapsed", !open);
    button.setAttribute("aria-expanded", String(open));
    body.classList.toggle("show", open);
  }
  function keepAlerts() {
    Object.keys(alertsOpen).forEach(function (id) {
      var output = document.getElementById(id);
      var item = output && output.querySelector(".accordion-item");
      if (item) setFold(item, alertsOpen[id]);
    });
  }
  function noteAlerts(open) {
    return function (ev) {
      var output = ev.target.closest && ev.target.closest(ALERTS);
      if (output && ev.target.classList.contains("accordion-collapse")) alertsOpen[output.id] = open;
    };
  }
  function register() {
    document.addEventListener("show.bs.collapse", noteAlerts(true));
    document.addEventListener("hide.bs.collapse", noteAlerts(false));
    new MutationObserver(keepAlerts).observe(document.documentElement, { childList: true, subtree: true });
    if (!window.jQuery) return;
    var mode;      // the mode of HOME as last reported: the radio reports the same value again when it is mounted again, and that is no change
    window.jQuery(document).on("shiny:value", keepGroups);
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
