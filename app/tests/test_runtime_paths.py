"""D-1115: the paths the app writes while it runs stay short enough for Windows (260 characters), and a folder that is too deep is told at the start.

The Windows retest of 2026-12-08 (defect D1): `my_data\\SPARMVET-VIZ_APP\\session_intake\\<32 hex>\\data\\.<64 hex>.tsv.<32 hex>.tmp` was 184 characters, so the app folder could be at most
74 characters long and "Continue" on the demo failed with "No such file or directory" in an ordinary Documents folder. The names are short now (session_data.py, anchor.py, ...); this file
computes the longest path of every kind the app writes, from the REAL naming functions and the recipes the release ships, and fails when one is longer than the budget in
`utils.path_length.USER_DATA_RELATIVE_BUDGET`. A test that cannot fail is no test: `test_the_old_names_would_have_broken_the_budget` builds the names of before.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_runtime_paths.py -q
"""
from __future__ import annotations

import hashlib
import importlib.util
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

from app.modules import recipe_copy, session_data, session_register
from app.modules.app_root import APP_ROOT_NAME, FOLDERS, app_folder
from app.shared.build import named_place_path_for, tier1_path_for
from app.modules.session_manager import INTAKE_TOKEN_HEX
from utils import path_length
from utils.recipe_guide import guide_name
from utils.recipe_loader import load_recipe
from utils.recipe_tiers import named_place_index, place_kind, schema_bodies

ROOT = Path(__file__).resolve().parents[2]
USER = Path("/U")                     # a user data folder of no length: every path below is measured after it
SESSION_ID = "s_20261208T120417_4b13fa"
SESSION_ID_LONGEST = SESSION_ID       # `s_` + 15 characters of time + `_` + 6 hex: always this long (session_register.new_session_id)


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


build = _load("build_portable_release", ROOT / "assets" / "scripts" / "build_portable_release.py")


def _release_recipes() -> list[Path]:
    settings = yaml.safe_load((ROOT / "release" / "sparmvet_settings.yaml").read_text(encoding="utf-8"))
    return [ROOT / "testing" / "recipes" / f"{name}.yaml" for name in settings["listed_data_analysis_recipes"]]


def _after_user(path: Path) -> str:
    """The path as it is counted by the budget: the characters after the user data folder, without the separator that follows it."""
    return str(path)[len(str(USER)) + 1:]


def _table_paths(recipe_file: Path) -> list[tuple[str, str]]:
    """(what, path after the user data folder) of every table and plot table the app stores for one recipe, from the real naming functions."""
    raw, problems = load_recipe(recipe_file)
    assert raw is not None, problems
    rid = recipe_file.stem
    found: list[tuple[str, str]] = []
    collections = list(schema_bodies(raw)) + list((raw.get("joins") or {}))
    for folder_key in ("tables", "audit_tables", "audit_trial"):
        folder = app_folder(USER, folder_key)
        if folder_key == "audit_trial":
            folder = folder / ("0" * 12)                    # the trial folder of a session: `audit_trial/<12 hex>/` (steps_effect.new_token)
        for collection in collections:
            t1 = tier1_path_for(folder, rid, collection)
            found.append((f"{folder_key} T1 of {rid}@{collection}", _after_user(t1)))
        for place_id, (_tier, table, _place) in named_place_index(raw).items():
            kind = place_kind(raw, place_id)
            if kind != "T2" and folder_key != "tables":
                continue                                    # the table the plot reads of an audit copy and of a trial is stored nowhere (`orchestrator.materialize_tier3`: `store = handed is None`)
            path = named_place_path_for(raw, folder, rid, place_id)
            found.append((f"{folder_key} {kind} of {rid}@{table}: {place_id}", _after_user(path)))
    return found


# the longest owner part a Windows process can have (pid up to 2**32, a creation time far in the future), D-1115
INTAKE_NAME = session_data.intake_owner_prefix(2**32 - 1, "z" * 8) + "0" * INTAKE_TOKEN_HEX


def _fixed_paths(template_ids: list[str]) -> list[tuple[str, str]]:
    sessions = app_folder(USER, "sessions") / SESSION_ID_LONGEST
    sha = hashlib.sha256(b"x").hexdigest()
    found: list[tuple[str, str]] = []
    for suffix in (".tsv", ".parquet"):
        copy = session_data.copy_rel(sha, suffix)
        found.append(("a data copy of a session", _after_user(sessions / copy)))
        found.append(("a data copy being written", _after_user((sessions / copy).with_name(f".{'0' * session_data.TEMPORARY_HEX}.tmp"))))
        intake_copy = app_folder(USER, "session_intake") / INTAKE_NAME / copy
        found.append(("a data copy of a view not yet a session", _after_user(intake_copy)))
        found.append(("a data copy of an unpacked session zip", _after_user(app_folder(USER, "sessions") / (".i" + "0" * 8) / SESSION_ID_LONGEST / copy)))
    found.append(("the register", _after_user(sessions / session_register.REGISTER_FILE)))
    found.append(("the register being written", _after_user(sessions / f".{'0' * 8}.tmp")))
    found.append(("a save of the audit steps", _after_user(sessions / "audits" / "a99" / "audit_20261208T121112314736.json")))
    found.append(("the index", _after_user(app_folder(USER, "sessions") / f".{'0' * 8}.tmp")))
    found.append(("the audit log", _after_user(app_folder(USER, "audit_logs") / f"{SESSION_ID_LONGEST}.audit_log.jsonl")))
    found.append(("the log of the ids", _after_user(app_folder(USER, "id_logs") / f"{SESSION_ID_LONGEST}.id_log.yaml")))
    exports = app_folder(USER, "exports")
    found.append(("the copy of a results export (the label is at most 40 characters, a number is added for a name that exists)", _after_user(exports / f"20261208_121112_{'x' * 40}_results_99.zip")))
    found.append(("the copy of an export being written", _after_user(exports / f".{'0' * 8}.tmp")))
    for template in template_ids:
        found.append((f"the copy of the session export of {template}", _after_user(exports / f"20261208_121112_{template}_session_99.zip")))
        found.append((f"the copy of {template} in a session", _after_user(sessions / recipe_copy.copy_file_name(template))))
        found.append((f"the guide of {template} in a session", _after_user(sessions / guide_name(template))))
        found.append((f"the copy of {template} in a view's intake", _after_user(app_folder(USER, "session_intake") / INTAKE_NAME / ("0" * 24) / recipe_copy.copy_file_name(template))))
    return found


def _all_paths() -> list[tuple[str, str]]:
    recipes = _release_recipes()
    found = _fixed_paths([r.stem for r in recipes])
    for recipe in recipes:
        found += _table_paths(recipe)
    return found


def test_the_longest_path_the_app_writes_for_the_recipes_of_the_release_is_within_the_budget():
    found = sorted(_all_paths(), key=lambda item: -len(item[1]))
    longest_what, longest = found[0]
    assert len(longest) <= path_length.USER_DATA_RELATIVE_BUDGET, \
        f"{len(longest)} characters: {longest_what}: {longest} (budget {path_length.USER_DATA_RELATIVE_BUDGET}); shorten the name or raise the budget with its consequence for the folder length of the guide"
    assert all(item[1].startswith(APP_ROOT_NAME + "/") for item in found), "everything the app writes is below its own folder"
    assert len(longest) >= 100, "the demo recipe has a table path of 116 characters: if this fell far, the measurement stopped reading the recipes"


def test_every_named_place_of_every_recipe_gets_its_path_and_stays_within_the_budget():
    """The measurement reads the recipes as they are written: every named T2 and named T3 of `testing/recipes` gives a path (a test that reads
    nothing passes anything), and none is too long for Windows."""
    written = {"T2": 0, "T3": 0}
    measured = {"T2": 0, "T3": 0}
    too_long = []
    for recipe in sorted((ROOT / "testing" / "recipes").glob("*.yaml")):
        if recipe.name.endswith(".data.yaml"):
            continue
        raw, _problems = load_recipe(recipe)
        if raw is None:
            continue
        for tier, _table, _place in named_place_index(raw).values():
            written["T2" if tier == "tier2" else "T3"] += 1
        for what, path in _table_paths(recipe):
            if what.startswith(("tables T2 ", "tables T3 ")):
                measured[what.split()[1]] += 1
            if len(path) > path_length.USER_DATA_RELATIVE_BUDGET:
                too_long.append((len(path), what, path))
    assert measured == written and written["T2"] >= 13 and written["T3"] >= 7, (written, measured)
    assert not too_long, sorted(too_long, reverse=True)[:5]


def test_a_long_named_place_id_is_over_the_budget(tmp_path):
    """The T2 and T3 paths are really built from the id of the place."""
    long_id = "a_very_long_named_place_id_" * 8
    recipe = tmp_path / "r.yaml"
    recipe.write_text(f"data_schemas:\n  t:\n    tier1: {{steps: []}}\n    tier2:\n      {long_id}2: {{steps: []}}\n    tier3:\n      {long_id}3: {{from: {long_id}2, steps: []}}\n")
    lengths = {what.split()[1]: len(path) for what, path in _table_paths(recipe) if what.startswith("tables ")}
    assert lengths["T2"] > path_length.USER_DATA_RELATIVE_BUDGET and lengths["T3"] > path_length.USER_DATA_RELATIVE_BUDGET, lengths


def test_the_names_of_what_is_copied_into_a_session_are_short_and_never_the_whole_hash(tmp_path):
    """The real writer, with every file name it makes while it writes (the temporary one too)."""
    import os
    made: list[str] = []
    real_replace = os.replace
    import app.modules.session_data as module

    def spy(src, dst, *a, **k):
        made.append(Path(src).name)
        made.append(Path(dst).name)
        return real_replace(src, dst, *a, **k)

    source = tmp_path / "upload.tsv"
    source.write_text("id\nx\n")
    module.os.replace = spy
    try:
        stored, new = session_data.put(tmp_path / "session", source, "upload.tsv", ".tsv")
    finally:
        module.os.replace = real_replace
    assert new and stored.path.is_file()
    assert stored.path.name == stored.sha256[:session_data.SHORT_HASH_LENGTH] + ".tsv"
    assert all(len(name) <= session_data.SHORT_HASH_LENGTH + len(".parquet") for name in made), made
    assert any(name.startswith(".") and name.endswith(".tmp") and len(name) == 1 + session_data.TEMPORARY_HEX + 4 for name in made), made


def test_the_old_names_would_have_broken_the_budget():
    """The check can fail: the names of before D-1115 (64 hex characters, a temporary name that repeats it and 32 more: 176 characters after the user data folder, 184 with `my_data\\` before them, as the retest measured) are over the budget."""
    sha = hashlib.sha256(b"x").hexdigest()
    old_temporary = app_folder(USER, "session_intake") / ("0" * 32) / "data" / f".{sha}.tsv.{'0' * 32}.tmp"
    assert len(_after_user(old_temporary)) == 176 and len(_after_user(old_temporary)) > path_length.USER_DATA_RELATIVE_BUDGET


def test_a_longer_id_in_a_recipe_of_the_user_is_told_where_the_table_is_written_not_as_no_such_file(monkeypatch, tmp_path):
    """The budget holds the recipes of the release; a recipe with very long ids is caught where the stored table is written, in plain words."""
    import polars as pl
    from transformer import anchor
    from utils.errors import TransformationError
    monkeypatch.setattr(anchor, "path_problem", lambda path, what: path_length.path_problem(path, what, windows=True, limit=60))
    long_name = tmp_path / ("a_very_long_recipe_id@a_very_long_table_id__T3_a_very_long_plot_id" + ".parquet")
    with pytest.raises(TransformationError) as raised:
        anchor.write_anchor(pl.DataFrame({"a": [1]}).lazy(), str(long_name))
    text = str(raised.value)
    assert "Windows stops at 60" in text and "a stored table" in text and "shorter place" in text and not long_name.exists()


def test_the_budget_of_the_zip_is_the_limit_of_the_build_minus_its_top_folder():
    profile = tomllib.loads((ROOT / "release" / "profile.toml").read_text(encoding="utf-8"))
    top = profile["release"]["folder"]
    assert path_length.APP_FOLDER_RELATIVE_BUDGET == build.MAX_PATH_IN_ZIP - len(top) - 1


def test_the_default_user_data_folder_fits_where_the_zip_does_not_make_it_the_tighter_limit():
    """With `my_data` beside start.bat the user data folder is `<release folder>\\my_data`: its limit may cost at most 4 characters of the release folder against what the zip allows."""
    zip_folder_limit = path_length.longest_allowed_folder(path_length.APP_FOLDER_RELATIVE_BUDGET)
    data_folder_limit = path_length.longest_allowed_folder(path_length.USER_DATA_RELATIVE_BUDGET) - len("\\my_data")
    assert 0 <= zip_folder_limit - data_folder_limit <= 4, (zip_folder_limit, data_folder_limit)


# ---- the check at the start --------------------------------------------------------------------------------------------------------------------------------------

launch = _load("release_launch_paths", ROOT / "release" / "launch.py")


def test_a_release_folder_that_is_too_deep_stops_the_start_with_a_plain_sentence_that_says_where_to_move_it():
    deep = Path("C:\\" + "x" * 140)
    text = launch.path_budget_problem(deep, {"user_data": deep / "my_data"}, windows=True)
    assert text and "too deep for Windows" in text and "C:\\sparmvet" in text and "user_data" in text and "may be at most" in text
    assert "ADR" not in text


def test_a_short_folder_starts_and_so_does_any_folder_off_windows():
    short = Path("C:\\sparmvet")
    assert launch.path_budget_problem(short, {"user_data": short / "my_data"}, windows=True) is None
    deep = Path("/home") / ("x" * 400)
    assert launch.path_budget_problem(deep, {"user_data": deep}, windows=False) is None


def test_a_short_user_data_folder_lets_a_deep_release_folder_start_as_far_as_the_zip_allows():
    """The advice of the guide: user_data set to a short place. The release folder is then limited only by what is written inside it."""
    here = Path("C:\\" + "y" * 128)                            # 131 characters: more than the 130 allowed with my_data inside it (138 for user_data, less 8), under the 132 of the zip
    assert launch.path_budget_problem(here, {"user_data": here / "my_data"}, windows=True), "with my_data inside it, this folder is too deep"
    assert launch.path_budget_problem(here, {"user_data": Path("C:\\Users\\me\\sparmvet_data")}, windows=True) is None, "with a short user_data it starts"


def test_the_longest_folder_numbers_the_guide_gives_are_computed_not_typed():
    assert path_length.longest_allowed_folder(path_length.USER_DATA_RELATIVE_BUDGET) == 259 - 1 - path_length.USER_DATA_RELATIVE_BUDGET


def test_the_folder_lengths_of_the_guide_are_computed_from_the_budgets():
    """The guide says how long the folder you choose may be; the numbers come from the two budgets, the folder Explorer makes from the zip name and the top folder of the zip."""
    profile = tomllib.loads((ROOT / "release" / "profile.toml").read_text(encoding="utf-8"))
    zip_name = f"{profile['release']['name']}-0.1.0-12345678-windows"          # the zip's name as built: <name>-<version>-<commit>-<system>
    top = profile["release"]["folder"]
    explorer_and_top = 1 + len(zip_name) + 1 + len(top)                          # \<zip name>\<top folder>
    with_my_data = path_length.longest_allowed_folder(path_length.USER_DATA_RELATIVE_BUDGET) - len("\\my_data") - explorer_and_top
    short_user_data = path_length.longest_allowed_folder(path_length.APP_FOLDER_RELATIVE_BUDGET) - explorer_and_top
    guide = (ROOT / "docs" / "deployment" / "_tester_guide.md").read_text(encoding="utf-8")
    assert f"**{with_my_data} characters**" in guide, with_my_data
    assert f"may then have {short_user_data} characters" in guide, short_user_data
    assert with_my_data <= short_user_data
