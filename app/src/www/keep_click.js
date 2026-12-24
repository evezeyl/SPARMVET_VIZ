// keep_click.js - a choice clicked in HOME while the server is drawing the control again is not lost (STRIP-CLICK-1)
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// Why: "Table to view", the list of source tables and "All rows" are drawn by the server with the choice it knew when it drew. A draw already on its way when the user clicks
// puts the older choice back, and the new control sends it to the app. Each click is counted and sent with the choice; the server writes on each control the count it had
// taken (data-seen-click). A draw that had not taken the last click gets that click before it is put on the page. A draw that had taken it is left as it is, so a choice the
// app changes itself still shows; so is a draw that no longer offers the clicked value.
(function () {
  if (window.__spvKeepClick) return;
  window.__spvKeepClick = true;
  var CONTROLS = {data_view: true, source_table: true, preview_all_rows: true};
  var count = 0;
  var clicked = {};

  document.addEventListener("change", function (e) {
    var t = e.target;
    if (!t || !window.Shiny || !window.Shiny.setInputValue) return;
    var id = t.type === "radio" ? t.name : t.id;
    if (!CONTROLS[id]) return;
    count += 1;
    clicked[id] = {count: count, value: t.type === "checkbox" ? t.checked : t.value};
    window.Shiny.setInputValue(id + "_click", count);
  }, true);

  function mark(element, attribute, on) {
    if (on) element.setAttribute(attribute, attribute);
    else element.removeAttribute(attribute);
  }

  // puts `value` on the control `id` of the drawn but not yet shown piece of page; false when there is nothing to change
  function put(piece, id, value) {
    if (id === "data_view") {
      var radios = Array.prototype.slice.call(piece.querySelectorAll('input[type="radio"][name="data_view"]'));
      if (!radios.some(function (r) { return r.value === value; })) return false;
      radios.forEach(function (r) { mark(r, "checked", r.value === value); });
      return true;
    }
    var control = piece.querySelector("#" + id);
    if (!control) return false;
    if (id === "preview_all_rows") {
      mark(control, "checked", value);
      return true;
    }
    var options = Array.prototype.slice.call(control.querySelectorAll("option"));
    if (!options.some(function (o) { return o.value === value; })) return false;
    options.forEach(function (o) { mark(o, "selected", o.value === value); });
    return true;
  }

  // shiny:value comes before the output is put on the page, and what it holds can be changed there
  window.jQuery(document).on("shiny:value", function (e) {
    var html = e.value && typeof e.value.html === "string" ? e.value.html : null;
    if (html === null || html.indexOf("data-seen-click") === -1) return;
    var template = document.createElement("template");
    template.innerHTML = html;
    var changed = false;
    Array.prototype.forEach.call(template.content.querySelectorAll("[data-seen-click]"), function (wrapper) {
      var id = wrapper.getAttribute("data-click-of");
      var last = clicked[id];
      if (last && last.count > Number(wrapper.getAttribute("data-seen-click"))) changed = put(wrapper, id, last.value) || changed;
    });
    if (changed) e.value.html = template.innerHTML;
  });
})();
