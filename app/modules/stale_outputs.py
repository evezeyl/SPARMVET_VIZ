"""A value worked out for an output that the server has since told the page is out of date is not sent.

# @deps
# provides: function:send_no_stale_output
# consumes: shiny (private parts of the session; pinned to 1.10.0)
# consumed_by: app/src/server.py, app/tests/test_no_stale_output.py
# @end_deps

The fault this stops is in Shiny (py-shiny 1.10.0). Values go to the page together, at the end of a round. An output that is off the page (hidden) is not worked out again when it goes out
of date; Shiny tells the page at once that it is out of date, but keeps the value it worked out earlier in the same round and sends it at the end. The page refuses a value for an output
that is out of date, and drops the WHOLE message: every other output in it is lost and never sent again. In HOME the answer "Continue" was processed and the recipe never appeared.

It happens when one message of the page both changes what an output reads and reports it hidden (the output is queued before it is stopped, so it still runs), and something later in the
same round changes what it reads once more.

It reads private parts of the Shiny session (`_send_progress`, `_outbound_message_queues`, `output._outputs`, `effect._suspended`): `app/tests/test_no_stale_output.py` runs a real session
and fails when an upgrade changes them.

Only an output that is off the page is dropped. One on the page is worked out again in the same round and may then keep its value (`req(..., cancel_output=True)`): the earlier value is the
one the page must get. An output that was dropped is worked out again when it is back on the page: Shiny does that for every output that went out of date while hidden.
"""
from __future__ import annotations


def send_no_stale_output(session) -> None:
    """Called once per browser session, before the outputs are registered or after: it wraps the one place where Shiny says "out of date"."""
    root = session.root_scope()
    outputs = root.output._outputs          # one dictionary for the whole session, the modules included
    queued = root._outbound_message_queues
    send_progress = root._send_progress

    def _send_progress(type, message):
        if type == "binding" and not message.get("persistent"):
            output = outputs.get(message["id"])
            if output is not None and output.effect._suspended:
                queued.values.pop(message["id"], None)
                queued.errors.pop(message["id"], None)
        send_progress(type, message)

    root._send_progress = _send_progress
