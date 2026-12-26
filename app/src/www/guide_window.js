// guide_window.js - "Open larger" of the recipe guide: a movable window that does not block the page (item 321, Eve 2026-12-23)
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN, nothing vendored). First-party script.
//
// The window is the browser's own <dialog id="recipe_guide_window"> (a static element of the page shell, so no redraw of an output removes it), opened with show(), not showModal():
// the page behind stays usable. A non-modal dialog does not close on Escape by itself and has no handle, so this script adds: drag by the title bar, arrow keys on the title bar move it,
// Escape (while the focus is inside) closes it, the focus goes into it when it opens and back to the button that opened it when it closes (if that button was drawn again: to the button of what the window shows,
// "?Recipe" or "?Recipe guide"). The position lives in the browser only.
// Under NARROW px wide the button is hidden by the CSS and the folding panel is the way to read the guide; the guard here is a second net.
(function () {
  if (window.__spvGuideWindow) return;
  window.__spvGuideWindow = true;
  var NARROW = 900, STEP = 20, BIG_STEP = 100, EDGE = 40;
  var opener = null;
  function win() { return document.getElementById("recipe_guide_window"); }
  function clamp(dlg, left, top) {
    var w = dlg.offsetWidth, h = dlg.offsetHeight;
    // always keep EDGE px of the window, and the whole title bar row, inside the page, so that it can be grabbed again
    left = Math.min(Math.max(left, EDGE - w), window.innerWidth - EDGE);
    top = Math.min(Math.max(top, 0), window.innerHeight - EDGE);
    dlg.style.left = left + "px";
    dlg.style.top = top + "px";
  }
  function open(button) {
    var dlg = win();
    if (!dlg || window.innerWidth < NARROW) return;
    opener = button || null;
    if (!dlg.open) dlg.show();
    if (!dlg.dataset.placed) {
      dlg.dataset.placed = "1";
      clamp(dlg, window.innerWidth - dlg.offsetWidth - 24, 90);
    }
    var title = dlg.querySelector(".spv-guide-win-title");
    if (title) title.focus();
  }
  // the button of the line that is on screen: the one of the left panel, or its copy on the centre while that panel is folded (display: none takes the other out of the layout)
  function lineButton(id) {
    return [id, id + "_folded"].map(function (i) { return document.getElementById(i); }).find(function (b) { return b && b.getClientRects().length > 0; });
  }
  function close(giveBack) {
    var dlg = win();
    if (!dlg || !dlg.open) return;
    dlg.close();
    if (giveBack === false) return;
    var back = opener && document.body.contains(opener) ? opener : lineButton(dlg.querySelector(".spv-recipe-text") ? "btn_recipe_text" : "btn_recipe_guide");
    if (back) back.focus();
    opener = null;
  }
  document.addEventListener("click", function (e) {
    var t = e.target && e.target.closest ? e.target.closest("#recipe_guide_larger") : null;
    if (t) { open(t); return; }
    if (e.target && e.target.closest && e.target.closest("#recipe_guide_window .spv-guide-win-close")) close();
  });
  document.addEventListener("keydown", function (e) {
    var dlg = win();
    if (!dlg || !dlg.open || !dlg.contains(document.activeElement)) return;
    if (e.key === "Escape") { e.preventDefault(); close(); return; }
    if (!e.target.classList || !e.target.classList.contains("spv-guide-win-title")) return;
    var d = e.shiftKey ? BIG_STEP : STEP, dx = 0, dy = 0;
    if (e.key === "ArrowLeft") dx = -d; else if (e.key === "ArrowRight") dx = d;
    else if (e.key === "ArrowUp") dy = -d; else if (e.key === "ArrowDown") dy = d;
    else return;
    e.preventDefault();
    clamp(dlg, dlg.offsetLeft + dx, dlg.offsetTop + dy);
  });
  document.addEventListener("pointerdown", function (e) {
    var bar = e.target && e.target.closest ? e.target.closest("#recipe_guide_window .spv-guide-win-title") : null;
    if (!bar || e.button !== 0 || e.target.closest(".spv-guide-win-close")) return;
    var dlg = win(), dx = e.clientX - dlg.offsetLeft, dy = e.clientY - dlg.offsetTop;
    function move(ev) { clamp(dlg, ev.clientX - dx, ev.clientY - dy); }
    function stop() { bar.removeEventListener("pointermove", move); bar.removeEventListener("pointerup", stop); bar.removeEventListener("pointercancel", stop); }
    bar.setPointerCapture(e.pointerId);
    bar.addEventListener("pointermove", move);
    bar.addEventListener("pointerup", stop);
    bar.addEventListener("pointercancel", stop);
    bar.focus();
    e.preventDefault();
  });
  window.addEventListener("resize", function () {
    var dlg = win();
    if (!dlg || !dlg.open) return;
    if (window.innerWidth < NARROW) close(false); else clamp(dlg, dlg.offsetLeft, dlg.offsetTop);
  });
  function register() {
    if (!window.jQuery) return;
    // the guide belongs to HOME: the window goes when the user leaves HOME (the user's choice, nothing is hidden by the app on its own)
    window.jQuery(document).on("shiny:inputchanged", function (ev) {
      if (ev.name !== "sidebar_nav") return;
      var home = (window.__spvReturn || {}).home;
      if (ev.value !== home) close(false);
    });
  }
  register();
})();
