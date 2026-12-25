"""The page of a recipe with no usable data says "continue on its example data" only when the recipe has example data (release examples: the cgMLST recipe ships without data).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_data_message.py -q
"""
from app.modules.import_switch import Uploads
from app.modules.data_analysis_recipe_validator import NO_SESSION_FILE_WORDS, DataStatus, data_status_text

STATUS = DataStatus((f"The table 'hamming' {NO_SESSION_FILE_WORDS}.",), (), (), ())


def test_a_recipe_with_example_data_offers_to_continue_on_it():
    text = data_status_text("r", STATUS, "me", uploads=Uploads(True, True))
    assert "continue on its example data" in text


def test_a_recipe_without_example_data_does_not_and_says_to_upload():
    text = data_status_text("r", STATUS, "me", has_example_data=False, uploads=Uploads(True, True))
    assert "example data" in text and "continue on its example data" not in text
    assert "has no example data" in text and "Data Import" in text
