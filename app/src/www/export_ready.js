// export_ready.js - the Export button is ready only when the server holds the values on the screen and the link has its address (D-0270)
//
// Vanilla JS, no external dependencies, ADR-071 compliant (no CDN). First-party script, not a vendored asset.
//
// Why: Shiny applies the input messages of the page under the reactive lock, but it handles a download request without
// it. A tick or a label changed a moment before a press on Export could arrive after the download request and be lost.
// So the button is grey from each change of the Export panel until the server has echoed the values it holds and they
// are equal to the values now on the screen. The echo is a real round trip, not a delay.
//
// Grey also means: the link has no address yet. Shiny draws the button with an empty one, and a press then downloads the
// page's own address (`download.html`), not the bundle. Shiny sets the address and removes `aria-disabled` itself when the
// value of the output arrives, also on a button the page holds grey, so the page watches those attributes and puts the
// grey state back at once: a button that reads "Getting ready ..." is never one a press goes through.
// A press on a grey button is answered with the waiting text of the button, never silently.
//
// Contract with app/handlers/export_handlers.py (system_tools_ui, _confirm_export_inputs, _tell_the_page_its_session):
//   - the panel block has id "export_ready_panel" and the attributes data-ready-fields (JSON list of input ids: the Export
//     fields and the recipe selector), data-recipe-field (the id of the recipe selector), data-remember-fields (the fields the app remembers per session), data-text-waiting,
//     data-text-lost, data-text-unchecked, data-timeout-ms. The texts live only in Python (EXPORT_READY_TEXTS).
//   - the page sends the input "export_client_ping" (event priority) at each change, also at a change the server made
//     (Shiny's "shiny:inputchanged" event), and at each change of the recipe selector, so the button is grey from the switch.
//   - the server tells the page which session is shown with the custom message "export_session": {key, recipe, values?}. `recipe` is the recipe the key belongs to. With values
//     (the session changed) the page puts them in the panel itself, in the same step in which it takes the key, so the key
//     and the values it shows never part. The page keeps this key (pageKey).
//   - the page reports each change the USER makes with the input "export_field_change": {key: pageKey, field, value, n}. The
//     server remembers it under that key, never under the key that is current when the report arrives. A change made while
//     the page has no session of the recipe in the selector (from a switch until the new session is announced, the whole
//     opening of the recipe) belongs to neither session it knows: it is held and reported to none (`held` below).
//   - after an export that stopped on changed texts the server sends "export_texts_notice": {n}; the page answers with the input "export_notice_seen" = n (item 649).
//   - the server answers a ping with the custom message "export_ready_echo": {ping, key, values: {field id: value it holds}}.
//     The button opens only when the key of the echo is pageKey, the values equal the screen (the recipe selector included) and,
//     after the user or the server has switched the recipe selector to a recipe, the key is not empty (see onEcho).
//   - the page sends "export_page_ready" once its handlers exist, so that the server tells it the session it missed at load.
//   - "The session is changing" (D-0050, D-1799): from a switch of the recipe selector, or from the custom message "export_session_changing" (the server sends it when an
//     action that can change the session starts: Restore, import, Continue, new data, delete), the Export fields cannot be edited. They open again with the button: by the
//     echo, which the server sends after the action is done, also when it was refused or failed, or by the fallback below.
//     A screen reader is told when the fields wait and when they are open again (data-text-fields-wait, data-text-fields-open; a role="status" line).
//     A field that had the focus gets it back when the lock opens, unless the user has gone to something else.
//   - a value the user typed that the new session replaces is told in one notice that names the fields (data-text-replaced, data-field-names).
(function () {
  "use strict";

  var PANEL_ID = "export_ready_panel";
  var BUTTON_ID = "export_bundle_download";
  var PRESS_NOTICE_ID = "export_waiting_press";
  var pending = false;      // a change was made and the server has not confirmed it yet
  var pingCount = 0;
  var timer = null;
  var readyHtml = null;     // what the button shows when it is ready (its own text, set by the server)
  var observer = null;
  var pageKey = "";         // the session key the server last told this page (empty until it has told one)
  var pageRecipe = null;    // the recipe pageKey belongs to, as the server said it (null until it has said one)
  var held = {};            // field id -> the value the user chose while no session of the chosen recipe was shown (reported to none yet)
  var known = {};           // field id -> the value last reported by this page or put in the panel by the server
  var changeCount = 0;
  var awaitingSession = false;   // the recipe selector was switched to a recipe and the session of that recipe has not been announced yet
  var changing = false;          // the session is changing: the Export fields cannot be edited
  var typedIn = null;            // the field the user typed in last
  var userChanged = false;       // the user changed a field of the panel (not the recipe selector) and the server has not confirmed it
  var replacedTexts = null;      // the notice of a replaced value, as the panel last gave it: it is also shown when the panel has been left
  var focusBack = null;          // the locked control that had the focus, with its cursor, until the lock opens or the user goes to something else
  var lockSaid = false;          // the screen reader has been told that the fields wait
  var openText = "";             // what it is told when they open again, as the panel gave it (the panel may have been left by then)
  var STATUS_ID = "export_lock_status";

  function panel() { return document.getElementById(PANEL_ID); }
  function button() { return document.getElementById(BUTTON_ID); }

  function attr(name, fallback) {
    var p = panel();
    var v = p ? p.getAttribute(name) : null;
    return v === null || v === undefined ? fallback : v;
  }

  function fields() {
    try { return JSON.parse(attr("data-ready-fields", "[]")); } catch (e) { return []; }
  }

  function rememberFields() {
    try { return JSON.parse(attr("data-remember-fields", "[]")); } catch (e) { return []; }
  }

  // the id of the Export field an event came from (a radio's element has the name of its field)
  function fieldOf(target) {
    var list = fields();
    for (var el = target; el && el !== document; el = el.parentElement) {
      if (el.id && list.indexOf(el.id) >= 0) return el.id;
      if (el.name && list.indexOf(el.name) >= 0) return el.name;
    }
    return null;
  }

  // the value the page would send for a field now, read the way Shiny reads it
  function screenValue(id) {
    var el = document.getElementById(id);
    if (!el || !window.jQuery) return undefined;
    var binding = window.jQuery(el).data("shiny-input-binding");
    return binding ? binding.getValue(el) : undefined;
  }

  function same(a, b) { return JSON.stringify(a === undefined ? null : a) === JSON.stringify(b === undefined ? null : b); }

  // The line a screen reader reads out (a live region, as drawing_sign.js has). It is in the page before its first words, or they would not be read.
  function statusBox() {
    var el = document.getElementById(STATUS_ID);
    if (!el && document.body) {
      el = document.createElement("div");
      el.id = STATUS_ID;
      el.className = "visually-hidden";
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      document.body.appendChild(el);
    }
    return el;
  }

  function sayLock() {
    var el = statusBox();
    if (!el) return;
    if (changing && !lockSaid && panel()) {
      lockSaid = true;
      openText = attr("data-text-fields-open", "");
      el.textContent = attr("data-text-fields-wait", "");
    } else if (!changing && lockSaid) {
      lockSaid = false;
      el.textContent = openText;
    }
  }

  // Disabling a control takes the focus from it. It gets the focus and its cursor back when the lock opens, if the user has not gone to something else.
  function giveFocusBack() {
    var f = focusBack;
    focusBack = null;
    if (!f) return;
    var control = f.control.isConnected ? f.control : (f.control.id ? document.getElementById(f.control.id) : null);
    var active = document.activeElement;
    if (!control || control.disabled || (active && active !== document.body)) return;
    control.focus();
    // a number box or a radio button has no cursor position: it gives none and refuses one
    if (typeof f.start === "number") control.setSelectionRange(f.start, f.end);
  }

  // a press of the pointer or the focus on another element: the user has gone on
  function forgetFocus() { focusBack = null; }

  // The fields of the panel (not the recipe selector, which is how the user goes on) cannot be edited while the session is changing. Only what this script disabled is enabled again.
  function lockFields() {
    if (panel()) replacedTexts = [attr("data-text-replaced", ""), attr("data-field-names", "{}")];
    var recipe = attr("data-recipe-field", "");
    fields().forEach(function (id) {
      var el = document.getElementById(id);
      if (!el || id === recipe) return;
      var controls = el.matches("input, select, textarea") ? [el] : Array.prototype.slice.call(el.querySelectorAll("input, select, textarea"));
      controls.forEach(function (c) {
        if (changing && !c.disabled) {
          if (c === document.activeElement) focusBack = { control: c, start: c.selectionStart, end: c.selectionEnd };
          c.disabled = true;
          c.setAttribute("data-export-locked", "1");
        }
        else if (!changing && c.getAttribute("data-export-locked")) { c.disabled = false; c.removeAttribute("data-export-locked"); }
      });
    });
    if (!changing) giveFocusBack();
    sayLock();
  }

  // From here the fields cannot be edited. A field the user is typing in at this moment may hold a value the server has not got: it is held, and told if the new session replaces it.
  // A value already stored for the session being left is not one of these (that session shows it again), nor is an empty number box. The label is never stored.
  function startChanging() {
    var active = document.activeElement, id = active ? fieldOf(active) : null;
    if (id !== null && id === typedIn && id !== attr("data-recipe-field", "")) {
      var value = screenValue(id);
      var empty = value === undefined || value === null || (typeof value === "number" && isNaN(value));
      var stored = rememberFields().indexOf(id) >= 0 && same(known[id], value);
      if (!empty && !stored) held[id] = value;
    }
    changing = true;
    lockFields();
  }

  // grey: a change waits for the server's echo, or the link has no address yet
  function isGrey(b) { return pending || !b.getAttribute("href"); }

  function render() {
    lockFields();
    var b = button();
    if (!b) return;
    if (readyHtml === null && !b.classList.contains("export-not-ready")) readyHtml = b.innerHTML;
    var greyed = b.classList.contains("export-not-ready");
    // every write is guarded: the observer below watches these attributes and calls render again
    if (isGrey(b)) {
      if (!greyed) {
        if (readyHtml === null) readyHtml = b.innerHTML;
        b.classList.add("export-not-ready");
      }
      if (b.getAttribute("aria-disabled") !== "true") b.setAttribute("aria-disabled", "true");
      var waiting = attr("data-text-waiting", "");
      if (b.textContent.trim() !== waiting) b.textContent = waiting;
    } else if (greyed) {
      b.classList.remove("export-not-ready");
      b.removeAttribute("aria-disabled");
      if (readyHtml !== null) b.innerHTML = readyHtml;
      if (window.Shiny && window.Shiny.notifications) window.Shiny.notifications.remove(PRESS_NOTICE_ID);
    }
  }

  function settle() {
    pending = false;
    userChanged = false;
    changing = false;
    if (timer) { clearTimeout(timer); timer = null; }
    render();
  }

  // PROVISIONAL (no decision names it): "the server is busy" is the page's own signal, the class "shiny-busy" that Shiny sets on
  // the document while it works for this page, with the events "shiny:busy" and "shiny:idle". The other option, for Eve: a check
  // at download time that the values the download reads are the remembered values of the session it exports.
  function serverBusy() { return document.documentElement.classList.contains("shiny-busy"); }

  function giveUp() {
    timer = null;
    // the confirmation did not come: the button must not stay grey for ever
    if (!pending) return;
    awaitingSession = false;   // no session came for the recipe (no data yet, the recipe cannot be used): a press must reach the server, which says why
    lastSeen = {};   // the server's values are not known any more
    var typed = Object.keys(held);
    held = {};       // the notice below tells the user which fields to check
    var changedByUser = userChanged;
    settle();
    // "your change may not have been received" only when there was one: a session or a text notice of the server that is not confirmed is not a change of the user
    if (typed.length) showReplaced(typed); else if (changedByUser) showLost(); else showWarning(attr("data-text-unchecked", ""));
  }

  function showWarning(text) {
    if (text && window.Shiny && window.Shiny.notifications) {
      window.Shiny.notifications.show({ html: text, type: "warning", duration: 15000 });
    }
  }

  function showLost() { showWarning(attr("data-text-lost", "")); }

  // one notice that names every field whose typed value was not kept
  function showReplaced(ids) {
    if (!replacedTexts || !replacedTexts[0]) { showLost(); return; }
    var names = {};
    try { names = JSON.parse(replacedTexts[1]); } catch (e) { names = {}; }
    var list = ids.map(function (id) { return names[id] || id; }).join(", ");
    showWarning(replacedTexts[0].replace("{fields}", list));
  }

  // The wait of the fallback counts only time in which the server is NOT busy. While the server works (a long recipe switch) its
  // confirmation is late, not lost, and opening the button then would show the old fields beside the new recipe. The wait starts
  // again when the server becomes idle without having confirmed.
  function armTimer() {
    if (timer) { clearTimeout(timer); timer = null; }
    if (!pending || serverBusy()) return;
    var ms = parseInt(attr("data-timeout-ms", "5000"), 10) || 5000;
    timer = setTimeout(giveUp, ms);
  }

  function onBusy() { if (timer) { clearTimeout(timer); timer = null; } }

  function onIdle() { if (pending) armTimer(); }

  function startWaiting() {
    pending = true;
    render();
    if (window.Shiny && window.Shiny.setInputValue) {
      pingCount += 1;
      window.Shiny.setInputValue("export_client_ping", pingCount, { priority: "event" });
    }
    armTimer();
  }

  // The value of each field the last time this script saw it change. The browser fires "change" when a text field loses
  // focus, which happens at the mouse-down on the Export button itself: that is not a new value, and greying the button
  // between the mouse-down and the mouse-up would swallow the click.
  var lastSeen = {};
  var applying = false;     // the page is putting the server's values in the panel: those are not the user's changes

  // True when the page shows a session, and it is one of the recipe in the selector. After a switch of the selector pageKey is the session that was LEFT until the server announces the
  // new one, which takes as long as the opening of the recipe: a choice made then was stored for the session left, silently (EXPORT-CHOICE-LEFT-SESSION-1).
  function sessionIsOfTheChosenRecipe() {
    if (!pageKey) return false;
    var field = attr("data-recipe-field", "");
    if (!field || !document.getElementById(field)) return true;      // no selector on the page: the key is the answer
    var chosen = screenValue(field);
    if (!chosen) return false;      // the empty choice: no session belongs to it, whichever key the page still holds
    return pageRecipe === null || pageRecipe === chosen;      // a server that names no recipe: the key is the answer
  }

  // The session of the chosen recipe is confirmed. A held choice that is still on the screen is remembered for it; one the session's own value has replaced is told to the user (D-0050).
  function releaseHeld() {
    if (!sessionIsOfTheChosenRecipe()) return;
    var ids = Object.keys(held), replaced = [];
    // a field that is not on the page (another user space is open) is drawn again from the session's own values: what was typed in it is gone
    ids.forEach(function (id) { if (document.getElementById(id) && same(held[id], screenValue(id))) reportChange(id); else replaced.push(id); });
    held = {};
    if (replaced.length) showReplaced(replaced);
  }

  // A value the user typed is also reported to the server with the key of the session this page was showing at that moment.
  // An empty number box is not a choice (the user is retyping it).
  function reportChange(id) {
    if (id === attr("data-recipe-field", "") || !window.Shiny || !window.Shiny.setInputValue) return;
    var value = screenValue(id);
    if (value === undefined || value === null || (typeof value === "number" && isNaN(value))) return;
    if (changing || !sessionIsOfTheChosenRecipe()) {
      // a number box typed in BEFORE the switch fires "change" when it loses focus, which the cover of the opening causes: an old value, not a choice
      // the user's LAST choice is the one held: a value back at the one the page already knew replaces a choice held before, and is no choice when nothing was held
      if (!same(known[id], value) || Object.prototype.hasOwnProperty.call(held, id)) held[id] = value;
      return;
    }
    delete held[id];
    known[id] = value;
    if (rememberFields().indexOf(id) < 0) return;      // the label: held and told like the others, never remembered
    changeCount += 1;
    window.Shiny.setInputValue("export_field_change", { key: pageKey, field: id, value: value, n: changeCount }, { priority: "event" });
  }

  function noteValue(id, byUser) {
    var value = JSON.stringify(screenValue(id) === undefined ? null : screenValue(id));
    if (Object.prototype.hasOwnProperty.call(lastSeen, id) && lastSeen[id] === value) return;
    lastSeen[id] = value;
    // a switch to a recipe: its session is registered a moment later (when its data is known), until then the server announces no key
    if (id === attr("data-recipe-field", "") && screenValue(id)) { awaitingSession = true; startChanging(); }
    if (byUser) {
      if (id !== attr("data-recipe-field", "")) userChanged = true;
      reportChange(id);
    }
    startWaiting();
  }

  function onChange(event) {
    var id = fieldOf(event.target);
    if (id === null || applying) return;
    typedIn = id;
    noteValue(id, true);
  }

  // A value the SERVER sets (a recipe switch puts the fields of that session in the panel) raises no native "input" or "change"
  // event on the page, but Shiny announces every change of an input, whoever made it, with "shiny:inputchanged". The button is
  // grey from that moment until the server confirms that it holds the shown values, as for a value the user typed. (A custom
  // message from the server cannot do this: it is sent before the input messages and would arrive before the new values.)
  function onShinyInput(event) {
    var id = event && event.name;
    if (!id || fields().indexOf(id) < 0 || !document.getElementById(id)) return;
    noteValue(id, false);
  }

  // a press on a grey button starts nothing: not a click, not Enter, not Space. The page says why, in the words of the button.
  function blockIfGrey(event) {
    var b = button();
    if (!b || !isGrey(b)) return;
    if (event.target === b || b.contains(event.target)) {
      event.preventDefault();
      event.stopImmediatePropagation();
      var waiting = attr("data-text-waiting", "");
      if (event.type !== "keyup" && waiting && window.Shiny && window.Shiny.notifications) {
        window.Shiny.notifications.show({ id: PRESS_NOTICE_ID, html: waiting, type: "message", duration: 5000 });
      }
    }
  }

  function onKey(event) {
    if (event.key === "Enter" || event.key === " " || event.key === "Spacebar") blockIfGrey(event);
  }

  // Put the values of a session in the panel the way a server-side update does (the input's own binding), here, in the same
  // step as taking the key. A field that is not on the page now (another user space is open) is skipped: the panel is drawn
  // from the server's store when it comes back.
  function applyValues(values) {
    applying = true;
    try {
      Object.keys(values).forEach(function (id) {
        var el = document.getElementById(id);
        known[id] = values[id];
        var binding = el && window.jQuery ? window.jQuery(el).data("shiny-input-binding") : null;
        if (!binding || !binding.receiveMessage || same(screenValue(id), values[id])) return;
        binding.receiveMessage(el, { value: values[id] });
      });
    } finally {
      applying = false;
    }
  }

  function onSession(message) {
    pageKey = (message && message.key) || "";
    pageRecipe = (message && message.recipe) || null;
    var present = !!(panel() && button());
    if (message && message.values && present) applyValues(message.values);
    lastSeen = {};
    // the key changed: nothing the page showed before is confirmed for this session until the server echoes it
    if (present) startWaiting();
    else if (pageKey) { changing = false; releaseHeld(); }      // the panel was left before its session arrived: no echo will come for it
  }

  // The server is about to do something that can change the session. The ping is handled when that work is done, so the echo that answers it opens the fields again,
  // whether the session changed or not.
  function onSessionChanging(message) {      // Shiny refuses a handler that does not take one argument, and then none after it is registered
    if (!panel() || !button()) return;
    startChanging();
    startWaiting();
  }

  function onEcho(message) {
    if (!pending) return;
    var onServer = (message && message.values) || {};
    // the server must have seen the last ping: every input message sent before it was applied (the websocket is ordered)
    if (!message || typeof message.ping !== "number" || message.ping < pingCount) return;
    // the server must be showing the session the page was told about last: another key means a newer message is on its way
    if ((message.key || "") !== pageKey) return;
    // After a switch of the recipe selector to a recipe, an echo for NO session (an empty key) confirms nothing. During every recipe
    // switch the server shows the new recipe in the selector and has no session for it for a moment (the session is registered when
    // its data is known); the empty key it announces equals the empty key the page took, and the values on the screen are still the
    // old session's, so the echo would match and a press would export the new recipe with the old session's fields (found
    // 2026-12-12). The button then opens when the real key has been announced and echoed, or by the fallback below (a recipe that
    // never gets a session). Where no recipe was switched to (a hidden selector with no usable recipe, the empty choice, the page
    // at load) the empty key IS the answer: the button opens and a press reaches the server, which refuses it with its plain
    // message (D-0270, D-0050: never a press that does nothing).
    if (!pageKey && awaitingSession) return;
    var list = fields();
    for (var i = 0; i < list.length; i++) {
      var id = list[i];
      if (!document.getElementById(id)) continue;      // a field that is not on this page (for example Scope)
      if (!Object.prototype.hasOwnProperty.call(onServer, id)) return;
      if (!same(onServer[id], screenValue(id))) return;    // the server holds an older value; a newer echo will come
    }
    // what the server holds is now known: a later event with the same value is not a change
    awaitingSession = false;
    lastSeen = {};
    for (var j = 0; j < list.length; j++) {
      if (document.getElementById(list[j])) lastSeen[list[j]] = JSON.stringify(onServer[list[j]] === undefined ? null : onServer[list[j]]);
    }
    settle();
    releaseHeld();
  }

  // Tell the server that the handlers exist, so that it sends the session it may have announced before they did (at load).
  function announceReady(tries) {
    try {
      window.Shiny.setInputValue("export_page_ready", Date.now(), { priority: "event" });
    } catch (e) {
      if (tries < 100) setTimeout(function () { announceReady(tries + 1); }, 50);   // Shiny is not connected yet
    }
  }

  // Item 649: the export stopped because headings or sentences changed, and the notice that says which is on the page (the server sends this after it). The page tells the server the
  // number of the notice; only a press made with that number held exports. The button is grey until the server has applied it.
  var noticeShown = 0;

  function onTextsNotice(message) {
    noticeShown = (message && message.n) || 0;
    window.Shiny.setInputValue("export_notice_seen", noticeShown, { priority: "event" });
    startWaiting();
  }

  // the second click of a double click is not a press made after reading the notice (the browser counts the clicks of one double click in `detail`)
  function blockRepeatedClick(event) {
    var b = button();
    if (!noticeShown || !b || event.detail < 2) return;
    if (event.target === b || b.contains(event.target)) {
      event.preventDefault();
      event.stopImmediatePropagation();
    }
  }

  function registerHandler() {
    if (window.Shiny && window.Shiny.addCustomMessageHandler && window.jQuery) {
      window.Shiny.addCustomMessageHandler("export_ready_echo", onEcho);
      window.Shiny.addCustomMessageHandler("export_texts_notice", onTextsNotice);
      window.Shiny.addCustomMessageHandler("export_session", onSession);
      window.Shiny.addCustomMessageHandler("export_session_changing", onSessionChanging);
      window.jQuery(document).on("shiny:inputchanged", onShinyInput);
      window.jQuery(document).on("shiny:busy", onBusy);
      window.jQuery(document).on("shiny:idle", onIdle);
      announceReady(0);
      return true;
    }
    return false;
  }

  document.addEventListener("input", onChange, true);
  document.addEventListener("change", onChange, true);
  document.addEventListener("click", blockIfGrey, true);
  document.addEventListener("click", blockRepeatedClick, true);
  document.addEventListener("pointerdown", forgetFocus, true);
  document.addEventListener("focusin", forgetFocus, true);
  // a middle click does not fire "click" but "auxclick", and it also starts the download of a link
  document.addEventListener("auxclick", blockIfGrey, true);
  document.addEventListener("keydown", onKey, true);
  document.addEventListener("keyup", onKey, true);

  // The button may be drawn again by the server, and Shiny writes its address and `aria-disabled` itself: show the state on it again.
  // The server redraws the panel after a user-space switch: the new element is not the one whose values were remembered,
  // so a later change to the same value must count as a change again.
  var lastPanel = null;
  observer = new MutationObserver(function () {
    var p = panel();
    if (p !== lastPanel) { lastPanel = p; lastSeen = {}; }
    if (button()) render();
  });
  function observe() {
    statusBox();
    if (document.body) observer.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["href", "aria-disabled", "class"] });
    else document.addEventListener("DOMContentLoaded", observe);
  }
  observe();

  (function wait() { if (!registerHandler()) setTimeout(wait, 50); })();
})();
