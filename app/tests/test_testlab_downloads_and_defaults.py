"""The lab's three downloads have one form, and a value the lab uses because a box was emptied is told to the user (the fallbacks of the prefix and format boxes).

# @deps
# consumes: app/testlab/choices.py, app/testlab/words.py, app/handlers/test_lab_handlers.py (read as text)
# @end_deps
"""
import re
from pathlib import Path

from app.testlab import choices, words

ROOT = Path(__file__).resolve().parents[2]


def _reader(values: dict):
    return lambda name: values.get(name)


def _tsv(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return {"name": name, "datapath": str(path)}


def test_the_three_download_labels_have_one_form_and_say_what_is_in_the_zip():
    labels = (words.DOWNLOAD_COPIES, words.DOWNLOAD_DUMMY, words.DOWNLOAD_ANON)
    assert all(re.fullmatch(r"Download the .+ \(\.zip\)", text) for text in labels), labels
    assert "record" in words.DOWNLOAD_COPIES and "record" in words.DOWNLOAD_DUMMY and "mapping" in words.DOWNLOAD_ANON


def test_the_dummy_and_anonymise_buttons_use_the_labels_and_the_class_of_the_copies_button():
    handlers = (ROOT / "app/handlers/test_lab_handlers.py").read_text(encoding="utf-8")
    screen = (ROOT / "app/testlab/screen.py").read_text(encoding="utf-8")
    for source, name in ((handlers, "DOWNLOAD_DUMMY"), (handlers, "DOWNLOAD_ANON"), (screen, "DOWNLOAD_COPIES")):
        assert re.search(rf'words\.{name},\s*class_="spv-tl-btn spv-tl-primary"', source), name


def test_an_emptied_box_is_told_with_the_value_used():
    assert choices.used_value("", "ID") == ("ID", True)
    assert choices.used_value(None, "ID") == ("ID", True)
    assert choices.used_value("S", "ID") == ("S", False)
    assert words.used_default("A fake id starts with", "ID") == "A fake id starts with: ID (the box is empty, so this is used)."


def test_dummy_choices_say_the_prefix_used_when_the_box_is_empty(tmp_path):
    a = _tsv(tmp_path, "a.tsv", "sample\tfarm\ns1\tA\n")
    empty = choices.choices_of("dummy", _reader({"tl_dummy_files": [a], "tl_dummy_prefix": ""}))
    assert words.used_default("A fake id starts with", "ID") in empty
    typed = choices.choices_of("dummy", _reader({"tl_dummy_files": [a], "tl_dummy_prefix": "S"}))
    assert "A fake id starts with S." in typed and not any("box is empty" in line for line in typed)


def test_anonymise_choices_say_the_prefix_or_format_used_when_the_box_is_empty(tmp_path):
    f = _tsv(tmp_path, "p.tsv", "id\n1\n")
    prefix = choices.choices_of("anonymise", _reader({"tl_anon_file": [f], "tl_anon_pattern": "sequential", "tl_anon_prefix": ""}))
    assert words.used_default("A new id starts with", "ANON") in prefix
    custom = choices.choices_of("anonymise", _reader({"tl_anon_file": [f], "tl_anon_pattern": "custom", "tl_anon_custom_fmt": ""}))
    assert words.used_default("Format of the new ids", "SUBJ_{:05d}") in custom
