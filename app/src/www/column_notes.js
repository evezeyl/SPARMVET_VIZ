// Explanations of columns (items 645, 649). One box for the whole page: it shows the text of `data-column-note` on hover and on keyboard focus.
// A data grid writes its own headers, so the server sends the texts by column name (`data-column-notes-for`) and this script marks the headers.
// A text higher than the box scrolls: the box stays while the pointer is in it, and the keys below scroll it while the column name has the focus.
(function () {
  "use strict";
  var TIP_ID = "spv-colnote-tip";
  var shownFor = null;
  var SCROLL_KEYS = {
    ArrowDown: function (box) { return 20; }, ArrowUp: function (box) { return -20; },
    PageDown: function (box) { return box.clientHeight; }, PageUp: function (box) { return -box.clientHeight; },
    End: function (box) { return box.scrollHeight; }, Home: function (box) { return -box.scrollHeight; }
  };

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
    box.scrollTop = 0;
    var at = target.getBoundingClientRect();
    var left = Math.min(at.left, window.innerWidth - box.offsetWidth - 8);
    box.style.left = Math.max(8, left) + "px";
    var below = at.bottom - 1;      // no gap: the pointer moves from the name into the box without leaving both
    box.style.top = (below + box.offsetHeight > window.innerHeight ? Math.max(8, at.top - box.offsetHeight + 1) : below) + "px";
    target.setAttribute("aria-describedby", TIP_ID);
    shownFor = target;
  }

  function noted(event) {
    return event.target && event.target.closest ? event.target.closest("[data-column-note]") : null;
  }

  document.addEventListener("mouseover", function (event) { var t = noted(event); if (t && t !== shownFor) show(t); });
  document.addEventListener("focusin", function (event) { var t = noted(event); if (t) show(t); });
  document.addEventListener("mouseout", function (event) {
    if (!shownFor) return;
    var box = tip();
    if (!box.contains(event.target) && noted(event) !== shownFor) return;
    var to = event.relatedTarget;
    if (to && (box.contains(to) || shownFor.contains(to))) return;
    if (document.activeElement !== shownFor) hide();
  });
  // a click into the box (to scroll it or to select its words) takes the focus off the name; the box stays while the pointer is in it
  document.addEventListener("focusout", function (event) { if (noted(event) === shownFor && shownFor && !tip().matches(":hover")) hide(); });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") { hide(); return; }
    var box = shownFor ? tip() : null;
    if (!box || event.target !== shownFor || !SCROLL_KEYS.hasOwnProperty(event.key) || box.scrollHeight <= box.clientHeight) return;
    box.scrollTop += SCROLL_KEYS[event.key](box);
    event.preventDefault();      // neither the page nor the grid moves under the box
    event.stopPropagation();
  }, true);
  document.addEventListener("scroll", function (event) { if (event.target !== tip()) hide(); }, true);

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
