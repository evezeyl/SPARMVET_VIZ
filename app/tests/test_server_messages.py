"""`server_messages.drawn` sees the value of an output in any JSON spacing, and nothing else.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_server_messages.py -q
"""
import json

import pytest

from app.tests.server_messages import drawn


@pytest.mark.parametrize("separators", [(",", ":"), (", ", ": ")])
def test_the_value_is_found_in_any_spacing(separators):
    message = json.dumps({"errors": {}, "values": {"dynamic_tabs": {"html": "<div></div>"}}}, separators=separators)
    assert drawn(["{}", message], "dynamic_tabs")


@pytest.mark.parametrize("message", [
    '{"recalculating":{"name":"dynamic_tabs","status":"recalculating"}}',
    '{"values":{"other":{"html":"dynamic_tabs"}}}',
    '{"values":{"dynamic_tabs_more":1}}',
    '["dynamic_tabs"]',
    'dynamic_tabs, not JSON',
    b'{"values":{"dynamic_tabs":1}}',
])
def test_a_message_without_the_value_does_not_count(message):
    assert not drawn([message], "dynamic_tabs")


def test_no_message_is_not_a_draw():
    assert not drawn([], "dynamic_tabs")
