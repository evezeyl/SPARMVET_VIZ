""""All keys" on a table that a change of the recipe file has removed says so, like the other buttons of the form.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_field_open_gone.py -q

# @deps
# consumes: app/blueprint/form_panels.py (FormPanels.register: field_open), app/blueprint/open_forms.py (CHANGED_MEANWHILE)
# @end_deps
"""
import asyncio

import pytest
from shiny import reactive

from app.blueprint.form_panels import FormPanels
from app.blueprint.open_forms import CHANGED_MEANWHILE


class _Selection:
    key = "fields:T"


@pytest.mark.parametrize("sel, said", [(None, [CHANGED_MEANWHILE]), (_Selection(), [])], ids=["table removed", "table there"])
def test_all_keys_on_a_removed_table_says_so_and_draws_again(sel, said):
    async def play():
        click = reactive.Value(None)
        values = {"field_open": click}
        inputs = type("Inputs", (), {"__getattr__": lambda _self, name: values.setdefault(name, reactive.Value(None))})()
        lines, drawn = [], []
        forms = FormPanels(inputs, lambda name: name, current=lambda: object(), sel_of=lambda _m: sel, val=None, finish=None, say=lines.append,
                           changed=lambda: drawn.append(True), box=None, typed=None, from_another_form=None, part_div=None, of_paths=None)
        forms.register()
        await reactive.flush()
        with reactive.isolate():
            click.set("a_field")
        await reactive.flush()
        return lines, drawn, forms

    lines, drawn, forms = asyncio.run(play())
    assert lines == said
    assert drawn == [True]
    with reactive.isolate():
        assert forms.field.get() == (None if sel is None else ("fields:T", "a_field"))
