// scroll_keep.js - HOME keeps what the user looks at when she switches between Exploration and Audit (HOME-AUDIT-ENTRY-MOVE part 1, D-1488, D-1584; PROVISIONAL, design/spaces/HOME.md section 4)
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// WHY: the switch draws the theater again, opens or closes the right panel and mounts the step bar and the lineage panel. The centre column (#main_layout_inner) is the element that
// scrolls; its content is replaced, so the old scroll offset (a number of pixels) shows another part of the page, and the browser sets it back to 0 when the content is taller or
// shorter in between. WHAT IT DOES: at the user's change of the mode control it records the block at the top of the centre column (one of ANCHORS: its key and its distance from the
// top of the column) and the scroll offset of the left panel. Every animation frame until the server is idle again and the page has stopped changing, it puts the same block at the
// same distance from the top (the nearest block above it when that block is not in the other mode). It stops at once when the user scrolls, clicks or presses a key herself, when she
// changes user space, recipe or session, and when the page has settled. The record is never kept: a later change of recipe finds nothing to restore. No reactive writes, no Python side.
(function () {
  if (window.__spvScrollKeep) return;

  // Blocks that exist in the centre column, in the order of the page in each mode (Exploration: mode, plots, strip, data; Audit: mode, lineage, plots, step bar, data).
  // A block that does not exist in the other mode is replaced by the nearest one above it, in the order of ORDER.
  var ANCHORS = [
    { key: "mode", sel: "#home_mode" },
    { key: "lineage", sel: "#acc_lineage" },
    { key: "plots", sel: "[id^='plot_acc_']" },
    { key: "strip", sel: ".theater-header-strip" },
    { key: "stepbar", sel: ".spv-stepbar" },
    { key: "data", sel: "#acc_home_data" }
  ];
  var ORDER = ["mode", "lineage", "plots", "strip", "stepbar", "data"];
  var CENTRE = "#main_layout_inner";
  var LEFT_PANEL = "#nav_sidebar";
  var MODE_CONTROL = "#home_mode";
  var SLACK_PX = 1;            // a block whose top is at most this far below the top edge still counts as the block at the top
  var ALIGNED_PX = 1;          // the block is "in place" when it is this close to the wanted distance
  var SETTLE_MS = 600;         // the page must show no change (no correction, no change of the height of the column) for this long, after the server is idle: the right panel and the accordions move for about half a second
  var GIVE_UP_MS = 30000;      // the restore never outlasts this: a page that never settles is left alone
  var CANCEL_INPUTS = ["sidebar_nav", "data_analysis_recipe_id", "restore_session", "session_import_upload", "import_bundle_upload"];
  var USER_EVENTS = ["wheel", "touchstart", "keydown", "mousedown", "pointerdown"];

  var run = null;              // the running restore: { snap, idle, stillSince, height, startedAt, frame }

  function q(sel) { return document.querySelector(sel); }
  function centre() { return q(CENTRE); }

  function anchorsPresent() {
    var found = {};
    ANCHORS.forEach(function (a) {
      var el = q(a.sel);
      if (el && el.getBoundingClientRect().height > 0) found[a.key] = el;
    });
    return found;
  }

  // The scrolling ancestors of an element, the innermost first: where an offset is set.
  function scrollers(el) {
    var out = [];
    for (var n = el && el.parentElement; n; n = n.parentElement) {
      var oy = getComputedStyle(n).overflowY;
      if ((oy === "auto" || oy === "scroll") && n.scrollHeight > n.clientHeight + 1) out.push(n);
    }
    return out;
  }

  function leftScrollers() {
    var root = q(LEFT_PANEL);
    if (!root) return [];
    return [root].concat([].slice.call(root.querySelectorAll("*"))).filter(function (n) {
      var oy = getComputedStyle(n).overflowY;
      return (oy === "auto" || oy === "scroll") && n.scrollHeight > n.clientHeight + 1;
    });
  }

  function take() {
    var c = centre();
    if (!c) return null;
    var top = c.getBoundingClientRect().top;
    var present = anchorsPresent();
    var keys = ORDER.filter(function (k) { return present[k]; });
    var scrolled = c.scrollTop > 0 || scrollers(present[keys[0]] || c).some(function (n) { return n.scrollTop > 0; });
    var left = leftScrollers().map(function (n) { return { id: n.id, cls: n.className, top: n.scrollTop }; });
    var leftScrolled = left.some(function (l) { return l.top > 0; });
    if (!scrolled && !leftScrolled) return null;       // nothing is scrolled: nothing to keep
    var chosen = null;
    keys.forEach(function (k) { if (present[k].getBoundingClientRect().top <= top + SLACK_PX) chosen = k; });
    // the block that covers the top edge; when the last block above has ended before the edge (a gap), what she sees at the top is the next block
    var at = chosen ? keys.indexOf(chosen) : -1;
    if (chosen && present[chosen].getBoundingClientRect().bottom <= top && at + 1 < keys.length) chosen = keys[at + 1];
    if (!chosen) chosen = keys[0] || null;             // every block starts below the top edge: the first one keeps its distance
    var active = document.activeElement;
    var focusValue = active && active.closest && active.closest(MODE_CONTROL) && active.value ? active.value : null;
    return {
      block: chosen,
      order: keys,
      offset: chosen ? present[chosen].getBoundingClientRect().top - top : 0,
      centreScrolled: scrolled,
      left: left,
      focusValue: focusValue
    };
  }

  // One step of the restore: from the record only, never from what the last step did, so a page that is still being drawn converges.
  function apply(snap) {
    var changed = false;
    var c = centre();
    if (c && snap.block && snap.centreScrolled) {
      var present = anchorsPresent();
      var target = null;
      if (present[snap.block]) {
        target = snap.block;
      } else {
        // the nearest block above the missing one that the page has now
        var at = ORDER.indexOf(snap.block);
        for (var i = at - 1; i >= 0 && !target; i--) if (present[ORDER[i]] && snap.order.indexOf(ORDER[i]) >= 0) target = ORDER[i];
        if (!target) for (var j = 0; j < ORDER.length && !target; j++) if (present[ORDER[j]]) target = ORDER[j];
      }
      if (target) {
        var el = present[target];
        var want = c.getBoundingClientRect().top + (target === snap.block ? snap.offset : 0);
        var delta = el.getBoundingClientRect().top - want;
        if (Math.abs(delta) > ALIGNED_PX) {
          var chain = scrollers(el);
          for (var k = 0; k < chain.length && Math.abs(delta) > ALIGNED_PX; k++) {
            var before = chain[k].scrollTop;
            chain[k].scrollTop = before + delta;          // the browser keeps it between 0 and the end of the page
            var moved = chain[k].scrollTop - before;
            if (moved !== 0) { changed = true; delta -= moved; }
          }
        }
      }
    }
    // the left panel: its own offset, when it scrolls by itself
    var now = leftScrollers();
    snap.left.forEach(function (l, idx) {
      if (!l.top) return;
      var n = (l.id && document.getElementById(l.id)) || now.filter(function (m) { return m.className === l.cls; })[0] || now[idx];
      if (n && Math.abs(n.scrollTop - l.top) > ALIGNED_PX) {
        var b = n.scrollTop;
        n.scrollTop = l.top;
        if (n.scrollTop !== b) changed = true;
      }
    });
    // keyboard focus stays on the mode control: the redraw may have taken it
    if (snap.focusValue) {
      var a = document.activeElement;
      if (!a || a === document.body) {
        var radio = q(MODE_CONTROL + " input[value='" + snap.focusValue + "']");
        if (radio) radio.focus({ preventScroll: true });
      }
    }
    return changed;
  }

  function stop() {
    if (!run) return;
    if (run.frame) cancelAnimationFrame(run.frame);
    USER_EVENTS.forEach(function (e) { document.removeEventListener(e, onUser, true); });
    run = null;
  }

  function onUser(ev) {
    // the keystroke or click that changes the mode comes before the record; every later one is hers and wins
    stop();
  }

  function tick() {
    if (!run) return;
    var changed = apply(run.snap);
    var c = centre();
    var height = c ? c.scrollHeight + "/" + c.clientHeight : "";
    var now = performance.now();
    if (changed || height !== run.height || !run.idle) run.stillSince = now;
    run.height = height;
    if ((run.idle && now - run.stillSince >= SETTLE_MS) || now - run.startedAt > GIVE_UP_MS) { stop(); return; }
    run.frame = requestAnimationFrame(tick);
  }

  function begin() {
    stop();
    var snap = take();
    if (!snap) return;
    run = { snap: snap, idle: false, stillSince: performance.now(), height: "", startedAt: performance.now(), frame: 0 };
    USER_EVENTS.forEach(function (e) { document.addEventListener(e, onUser, true); });
    run.frame = requestAnimationFrame(tick);
  }

  function register() {
    if (!window.jQuery) return;
    var $ = window.jQuery;
    // only a change the user made: a native event that is trusted (a value set by the server is not)
    $(document).on("change", MODE_CONTROL + " input", function (ev) {
      var native = ev.originalEvent;
      if (native && native.isTrusted) begin();
    });
    $(document).on("shiny:busy", function () { if (run) run.idle = false; });
    $(document).on("shiny:idle", function () { if (run) run.idle = true; });
    $(document).on("shiny:inputchanged", function (ev) {
      if (run && CANCEL_INPUTS.indexOf(ev.name) >= 0) stop();
    });
  }

  window.__spvScrollKeep = { take: take, apply: apply, active: function () { return !!run; } };
  register();
})();
