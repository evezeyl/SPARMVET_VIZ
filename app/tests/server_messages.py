"""Read what the app sends to the page over the websocket, parsed: a test must not search the text of a message for JSON, whose spacing is Shiny's choice (compact since Shiny 1.10).

# @deps
# consumed_by: app/tests/test_mode_row_redraw_browser.py, app/tests/test_home_strip_click_browser.py, app/tests/test_server_messages.py
# @end_deps
"""
import json


def drawn(messages: list, output_id: str) -> bool:
    """True when one of the messages carries the value of the output `output_id`. A progress line that only names the output does not count."""
    for message in messages:
        if not isinstance(message, str):
            continue
        try:
            data = json.loads(message)
        except ValueError:
            continue
        if isinstance(data, dict) and output_id in data.get("values", {}):
            return True
    return False
