"""One way to bring a part of a tab of BLUEPRINT into view: the tabs lie below the map, so a button that only selects a tab changes nothing the user sees.

The script waits until `ready` is drawn and the app is idle, then scrolls `target` into view. It holds selectors and numbers of the app only, never text of a recipe or a guide.

# @deps
# provides: function:script, function:mount
# consumed_by: app/blueprint/screen.py, app/blueprint/guide_tab.py
# doc: .claude/design/spaces/BLUEPRINT.md (8.5)
# @end_deps
"""
from __future__ import annotations

from typing import Callable

from shiny import reactive, render, ui

OUTPUT = "into_view"


def script(target: str, ready: str, block: str = "start", once: str = ""):
    """The script tag that scrolls `target` into view (`block`: "start" or "center"). `once`: a mark of the click, for a script that is part of a content drawn again without a new click."""
    guard = f"if (window.spvSeen === '{once}') return; window.spvSeen = '{once}'; " if once else ""
    return ui.tags.script(
        f"(function () {{ {guard}(function look(left, calm) {{ var e = document.querySelector('{ready}'); "
        "calm = e && e.getClientRects().length && !document.documentElement.classList.contains('shiny-busy') ? calm + 1 : 0; "
        f"if (calm > 3) document.querySelector('{target}').scrollIntoView({{block: '{block}'}}); "
        "else if (left) setTimeout(function () { look(left - 1, calm); }, 50); })(200, 0); })();")


def mount(input, output, session) -> Callable[[str], None]:
    """Registers the output `into_view` (put it on the screen, always drawn) and returns `show(ready)`: bring the tab bar into view once `ready`, a selector inside the screen's ids, is drawn."""
    asked = reactive.Value(("", 0))      # (what must be drawn first, a count of the clicks: the same button pressed again scrolls again)

    def show(ready: str) -> None:
        with reactive.isolate():
            count = asked.get()[1]
        asked.set((ready, count + 1))

    @output(id=OUTPUT, suspend_when_hidden=False)
    @render.ui
    def _into_view():
        ready, count = asked.get()
        if not count:
            return ui.div()
        # the count is in the tag so that the same button gives a new content each time
        return ui.div(script(f"#{session.ns('centre_tab')}", ready), data_click=str(count))

    return show
