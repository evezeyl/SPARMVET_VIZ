// result_lines.js - a new result line is not removed together with the line it replaces
//
// Vanilla JS with the page's own jQuery, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// Why: each panel writes its result under one fixed notification id (app/shared/notices.py). When the old line is fading out (the user closed it, or its time ran out), Shiny writes the new
// message into that same element, and the end of the fade removes the element with the new text: the user sees no answer to her action. `shiny:message` fires before Shiny handles a message,
// so the fading element is taken away here (`stop` also cancels the removal waiting at the end of the fade) and Shiny makes a new one.
(function () {
  if (window.__spvResultLines) return;
  window.__spvResultLines = true;
  function register() {
    var $ = window.jQuery;
    if (!$) return;
    $(document).on("shiny:message", function (ev) {
      var note = ev.message && ev.message.notification;
      if (!note || note.type !== "show" || !note.message || !note.message.id) return;
      var old = document.getElementById("shiny-notification-" + note.message.id);
      if (old && $(old).is(":animated")) $(old).stop(true, false).remove();
    });
  }
  register();
})();
