// button_count.js - a click on a button that was just drawn again is not lost (RESTORE-CLICK-STALL)
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// Why: Shiny's action button sends the number of clicks of its ELEMENT. A button the server draws again is a new element and starts at 0. A click made before that 0 has
// left the page replaces it by 1; when the app holds 1 already (or more), nothing happens and nothing is said. Here the number is kept per button id for the whole page:
// every click gets a number higher than any this id had before. One click is still one message; nothing is sent by this script. It covers every action button and
// action link of the page (HOME, BLUEPRINT, TEST_LAB, the dialogs), also one added later, so no button has a way of its own.
(function () {
  if (window.__spvButtonCount) return;
  window.__spvButtonCount = true;
  var given = {};   // button id -> the highest number this page has given it

  // capture phase on the document: runs before Shiny's handler on the element, which adds 1 to what is set here
  document.addEventListener("click", function (e) {
    var button = e.target && e.target.closest ? e.target.closest(".action-button") : null;
    if (!button || !button.id || !window.jQuery) return;
    var box = window.jQuery(button);
    var count = box.data("val") || 0;
    if (given[button.id] > count) {
      count = given[button.id];
      box.data("val", count);
    }
    given[button.id] = count + 1;
  }, true);
})();
