"""The readers of HOME that took `!include` from the global YAML loader by accident (INCLUDE-PRIVATE-LOADER-1, D-0282).

`read_data_analysis_recipe_header` gives the id and the `info:` (name, contact) of a recipe that may be broken, so it must not
depend on what the process read before. A text typed into a BLUEPRINT form must never read a file.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_header_include.py -q
"""
import textwrap

from app.blueprint.screen_model import coerce_param
from app.modules.data_analysis_recipe_validator import read_data_analysis_recipe_header


def write(folder, name, text):
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text))
    return path


def test_the_header_is_read_of_a_recipe_that_includes_other_files(tmp_path):
    main = write(tmp_path, "main.yaml", """
        id: main
        info: {contact: someone@example.org}
        data_schemas: !include main/not_there.yaml
    """)
    assert read_data_analysis_recipe_header(main) == {"id": "main", "info": {"contact": "someone@example.org"}}


def test_an_info_block_that_is_included_is_read_from_the_folder_of_that_recipe(tmp_path):
    for name in ("one", "two"):
        write(tmp_path / name, "info.yaml", f"contact: {name}@example.org\n")
        write(tmp_path / name, "main.yaml", "id: main\ninfo: !include info.yaml\n")
    for name in ("one", "two", "one"):
        header = read_data_analysis_recipe_header(tmp_path / name / "main.yaml")
        assert header["info"] == {"contact": f"{name}@example.org"}


def test_an_included_info_block_outside_the_recipe_folder_is_not_read(tmp_path):
    write(tmp_path, "secret.yaml", "contact: secret@example.org\n")
    main = write(tmp_path / "recipes", "main.yaml", "id: main\ninfo: !include ../secret.yaml\n")
    assert read_data_analysis_recipe_header(main) == {"id": "main", "info": {}}


def test_a_missing_included_info_block_leaves_the_id(tmp_path):
    main = write(tmp_path, "main.yaml", "id: main\ninfo: !include nothing.yaml\n")
    assert read_data_analysis_recipe_header(main) == {"id": "main", "info": {}}


def test_a_text_typed_into_a_form_stays_text_when_it_looks_like_an_include():
    assert coerce_param("mapping", False, "!include /etc/hostname") == "!include /etc/hostname"
