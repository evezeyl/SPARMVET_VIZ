"""A join step that its action refuses is named like a step of a table: its number in the recipe, its action, "failed:" once.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_join_step_number.py -q
"""
from app.blueprint.preview_service import Place, PreviewService
from app.tests.blueprint_recipe_fixture import CLEAN, JOIN_META
from app.tests.test_blueprint_preview_service import _fresh_cache, quiet, session_of  # noqa: F401 - the fixture empties the recipe cache


def test_a_refused_join_step_says_its_number_at_the_preview_the_steps_and_the_opening(tmp_path):
    service = PreviewService(session_of(tmp_path, dict(CLEAN, c1=[JOIN_META, {"action": "polars_cast", "columns": ["no_such"], "dtype": "Int64"}])))
    said = [quiet(service.step_rows, Place("C", 1)).failed.text, quiet(service.preview, Place("C", 1)).text, " ".join(f.text for f in quiet(service.opening).failures)]
    for text in said:
        assert "step 2 ('polars_cast') failed: " in text, text
        assert text.count("failed:") == 1 and "step polars_cast:" not in text, text
