// Explanations of columns (items 645, 649). One box for the whole page: it shows the text of `data-column-note` on hover and on keyboard focus.
// A data grid writes its own headers, so the server sends the texts by column name (`data-column-notes-for`) and this script marks the headers.
(function () {
  "use strict";
  var TIP_ID = "spv-colnote-tip";
  var shownFor = null;

  function tip() {
    var box = document.getElementById(TIP_ID);
    if (!box) {
      box = document.createElement("div");
      box.id = TIP_ID;
      box.className = "spv-colnote-tip";
      box.setAttribute("role", "tooltip");
      box.hidden = true;
      document.body.appendChild(box);
    }
    return box;
  }

  function hide() {
    if (!shownFor) return;
    shownFor.removeAttribute("aria-describedby");
    shownFor = null;
    tip().hidden = true;
  }

  function show(target) {
    hide();
    var box = tip();
    box.textContent = target.getAttribute("data-column-note");
    box.hidden = false;
    var at = target.getBoundingClientRect();
    var left = Math.min(at.left, window.innerWidth - box.offsetWidth - 8);
    box.style.left = Math.max(8, left) + "px";
    var below = at.bottom + 4;
    box.style.top = (below + box.offsetHeight > window.innerHeight ? Math.max(8, at.top - box.offsetHeight - 4) : below) + "px";
    target.setAttribute("aria-describedby", TIP_ID);
    shownFor = target;
  }

  function noted(event) {
    return event.target && event.target.closest ? event.target.closest("[data-column-note]") : null;
  }

  document.addEventListener("mouseover", function (event) { var t = noted(event); if (t && t !== shownFor) show(t); });
  document.addEventListener("focusin", function (event) { var t = noted(event); if (t) show(t); });
  document.addEventListener("mouseout", function (event) {
    var t = noted(event);
    if (t && t === shownFor && !t.contains(event.relatedTarget) && document.activeElement !== t) hide();
  });
  document.addEventListener("focusout", function (event) { if (noted(event) === shownFor) hide(); });
  document.addEventListener("keydown", function (event) { if (event.key === "Escape") hide(); });
  document.addEventListener("scroll", hide, true);

  function markGrids() {
    var maps = document.querySelectorAll("[data-column-notes-for]");
    maps.forEach(function (map) {
      var grid = document.getElementById(map.getAttribute("data-column-notes-for"));
      if (!grid) return;
      var notes = JSON.parse(map.getAttribute("data-column-notes"));
      grid.querySelectorAll("thead th").forEach(function (head) {
        var name = head.textContent.trim();
        var note = Object.prototype.hasOwnProperty.call(notes, name) ? notes[name] : null;
        if (note === null) {
          if (head.classList.contains("spv-colnote")) {
            head.removeAttribute("data-column-note");
            head.removeAttribute("tabindex");
            head.classList.remove("spv-colnote");
          }
        } else if (head.getAttribute("data-column-note") !== note) {
          head.setAttribute("data-column-note", note);
          head.setAttribute("tabindex", "0");
          head.classList.add("spv-colnote");
        }
      });
    });
    if (shownFor && !document.contains(shownFor)) hide();
  }

  document.addEventListener("DOMContentLoaded", function () {
    new MutationObserver(markGrids).observe(document.body, { childList: true, subtree: true });
    markGrids();
  });
})();
