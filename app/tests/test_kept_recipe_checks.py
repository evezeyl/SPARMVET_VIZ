"""A check that passed is not made again for the same bytes in the same browser session, and IS made again when anything it reads changes (`app.modules.check_key`,
`Bootloader.data_status`, `Bootloader.copy_gate`). A refusal is never kept. The verdict equals the one of a check from the beginning, for the shipped recipes.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_kept_recipe_checks.py -q
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

import app.src.bootloader as bootloader_module
from app.handlers.recipe_gate_handlers import view_data_status
from app.modules import recipe_copy as rc
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_data import SessionFile, sha256_of
from app.shared.reuse import computing_everything_anew
from app.tests.register_seed import tiny_recipe_text
from app.tests.test_session_flat_copy import DEMO, _boot, _fresh_cache, _sync, _view, world  # noqa: F401 - fixtures

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
ID = "tiny"
GOOD = "sample_id\tgroup\ns1\ta\ns2\tb\n"


@pytest.fixture
def counted(monkeypatch):
    """{"data": n, "structure": n}: how many times each whole check was really made."""
    made = {"data": 0, "structure": 0}

    def count(name, real):
        def wrapped(*args, **kwargs):
            made[name] += 1
            return real(*args, **kwargs)
        return wrapped

    monkeypatch.setattr(bootloader_module, "check_data_analysis_recipe_data", count("data", bootloader_module.check_data_analysis_recipe_data))
    monkeypatch.setattr(bootloader_module, "validate_data_analysis_recipe", count("structure", bootloader_module.validate_data_analysis_recipe))
    return made


class Place:
    """One copy of the tiny recipe and its data file in a folder of its own, as a session holds them."""

    def __init__(self, folder: Path, recipe: str = "", data: str = GOOD, name: str = "mine.tsv"):
        folder.mkdir(parents=True)
        self.recipe = folder / f"{ID}.yaml"
        self.recipe.write_text(recipe or tiny_recipe_text(ID), encoding="utf-8")
        self.data = folder / "t.tsv"
        self.data.write_text(data, encoding="utf-8")
        self.files = {"T": SessionFile(self.data, "data/t.tsv", sha256_of(self.data), name)}

    def change(self, path: Path, old: str, new: str) -> None:
        """Change bytes of the same length and put the modification time back."""
        assert len(old) == len(new)
        before = path.stat()
        text = path.read_text(encoding="utf-8")
        assert old in text
        path.write_text(text.replace(old, new, 1), encoding="utf-8")
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        assert path.stat().st_size == before.st_size


def boot_of(place: Place, **flags):
    """The real checks of the bootloader over `place` as the template; `flags`: the app features that are on."""
    boot = _boot(place.recipe)
    boot._all_data_analysis_recipes = boot.available_data_analysis_recipes = {ID: str(place.recipe)}
    boot.is_enabled = lambda name: flags.get(name, False)
    return boot


def ask(boot, place: Place, owner):
    return boot.data_status(ID, session_files=place.files, recipe_path=str(place.recipe), session_only=True, kept_for=owner)


def owner():
    return SimpleNamespace()


def test_the_same_bytes_at_another_place_are_not_checked_again(tmp_path, counted):
    first, second = Place(tmp_path / "intake"), Place(tmp_path / "session")
    boot, me = boot_of(first), owner()
    a = ask(boot, first, me)
    b = ask(boot, second, me)
    assert a.usable and a == b
    assert counted == {"data": 1, "structure": 1}


def test_without_a_browser_session_every_place_is_checked(tmp_path, counted):
    first, second = Place(tmp_path / "intake"), Place(tmp_path / "session")
    boot = boot_of(first)
    ask(boot, first, None)
    ask(boot, second, None)
    assert counted == {"data": 2, "structure": 2}


def test_inside_computing_everything_anew_nothing_is_reused(tmp_path, counted):
    first, second = Place(tmp_path / "intake"), Place(tmp_path / "session")
    boot, me = boot_of(first), owner()
    ask(boot, first, me)
    with computing_everything_anew():
        ask(boot, second, me)
    assert counted == {"data": 2, "structure": 2}


@pytest.mark.parametrize("what, expected", [
    ("recipe", {"data": 2, "structure": 2}),
    ("data", {"data": 2, "structure": 1}),
    ("name of the data file", {"data": 2, "structure": 1}),
    ("setting of the uploads", {"data": 2, "structure": 1}),
    ("setting of the session panel", {"data": 2, "structure": 1}),
])
def test_a_change_of_what_is_checked_is_checked_again(tmp_path, counted, what, expected):
    first, second = Place(tmp_path / "intake"), Place(tmp_path / "session")
    boot, me = boot_of(first), owner()
    assert ask(boot, first, me).usable
    if what == "recipe":
        second.change(second.recipe, "ui_label: Tiny", "ui_label: Tina")
    elif what == "data":
        second.change(second.data, "s2\tb", "s2\tc")
    elif what == "name of the data file":
        second.files = {"T": SessionFile(second.data, "data/t.tsv", sha256_of(second.data), "other.tsv")}
    elif what == "setting of the uploads":
        boot = boot_of(first, data_ingestion_enabled=True)
    else:
        boot = boot_of(first, session_management_enabled=True)
    ask(boot, second, me)
    assert counted == expected


def test_a_recipe_with_an_included_file_is_never_kept(tmp_path, counted):
    text = tiny_recipe_text(ID).replace("    tier1: {steps: []}\njoins:", "    tier1: !include steps.yaml\njoins:")
    first, second = Place(tmp_path / "intake", text), Place(tmp_path / "session", text)
    for place in (first, second):
        (place.recipe.parent / "steps.yaml").write_text("steps: []\n")
    boot, me = boot_of(first), owner()
    assert ask(boot, first, me).usable and ask(boot, second, me).usable
    assert counted == {"data": 2, "structure": 2}
    (second.recipe.parent / "steps.yaml").write_text("steps: [{action: no_such_action}]\n")
    assert not ask(boot, second, me).usable, "an included file that changed is judged"


def test_a_refused_file_is_checked_each_time_and_named_as_it_is(tmp_path, counted):
    bad = GOOD.replace("group", "gruop")
    first, second = Place(tmp_path / "intake", data=bad, name="one.tsv"), Place(tmp_path / "session", data=bad, name="two.tsv")
    boot, me = boot_of(first), owner()
    a, b = ask(boot, first, me), ask(boot, second, me)
    assert "one.tsv" in " ".join(a.wrong) and "two.tsv" in " ".join(b.wrong) and "one.tsv" not in " ".join(b.wrong)
    third = Place(tmp_path / "third", data=bad, name="two.tsv")
    ask(boot, third, me)
    assert counted["data"] == 3


def test_a_copy_that_is_faulty_after_copying_is_found(tmp_path, counted):
    first, second = Place(tmp_path / "intake"), Place(tmp_path / "session")
    boot, me = boot_of(first), owner()
    assert ask(boot, first, me).usable
    second.change(second.data, "group", "gruup")      # one byte of the copy; its record still holds the hash taken when it was copied in
    assert second.files["T"].sha256 == first.files["T"].sha256
    status = ask(boot, second, me)
    assert not status.usable and "mine.tsv" in " ".join(status.wrong)


def test_a_file_changed_while_it_is_checked_is_not_kept(tmp_path, counted, monkeypatch):
    first, second, third = Place(tmp_path / "a"), Place(tmp_path / "b"), Place(tmp_path / "c")
    real = bootloader_module.check_data_analysis_recipe_data

    def changes_it(*args, **kwargs):
        result = real(*args, **kwargs)
        second.change(second.data, "s2\tb", "s2\tc")
        return result

    boot, me = boot_of(first), owner()
    monkeypatch.setattr(bootloader_module, "check_data_analysis_recipe_data", changes_it)
    ask(boot, second, me)
    monkeypatch.setattr(bootloader_module, "check_data_analysis_recipe_data", real)
    ask(boot, third, me)      # the bytes `second` had when its check began
    assert counted["data"] == 2


def test_a_check_that_could_not_be_made_in_full_is_not_kept(tmp_path, counted, monkeypatch):
    first, second = Place(tmp_path / "intake"), Place(tmp_path / "session")

    def fails(*args, **kwargs):
        raise OSError("the disk did not answer")

    monkeypatch.setattr(DataOrchestrator, "repeated_lines_of", fails)
    boot, me = boot_of(first), owner()
    status = ask(boot, first, me)
    assert status.usable and "could not be checked" in " ".join(status.warnings)
    ask(boot, second, me)
    assert counted["data"] == 2


def test_the_kept_checks_are_bounded_and_the_oldest_goes_first(tmp_path, counted):
    places = [Place(tmp_path / str(i), data=GOOD + f"s{i + 3}\ta\n") for i in range(bootloader_module._KEPT_CHECKS + 1)]
    boot, me = boot_of(places[0]), owner()
    for place in places:
        ask(boot, place, me)
    assert len(me._kept_data_checks) == bootloader_module._KEPT_CHECKS
    made = counted["data"]
    again = Place(tmp_path / "again_last", data=places[-1].data.read_text())
    ask(boot, again, me)
    assert counted["data"] == made, "the newest is still kept"
    oldest = Place(tmp_path / "again_first", data=places[0].data.read_text())
    ask(boot, oldest, me)
    assert counted["data"] == made + 1, "the oldest was dropped"


def test_two_browser_sessions_keep_their_own_and_other_data_is_checked(tmp_path, counted):
    mine, yours = Place(tmp_path / "mine"), Place(tmp_path / "yours", data=GOOD.replace("s2\tb", "s2\tc"))
    boot, me, you = boot_of(mine), owner(), owner()
    ask(boot, mine, me)
    ask(boot, yours, you)
    assert counted["data"] == 2
    ask(boot, Place(tmp_path / "mine_again"), you)
    assert counted["data"] == 3, "what one browser session checked is not the other's"


def test_home_checks_the_intake_copy_and_the_sessions_copy_once(world, counted):
    """The flow of "Continue": the view reads its intake copy, the session is made with the view's copies, the view reads the session's own copy."""
    view = _view(world.recipes, world.manager)
    boot = _boot(world.template)
    boot.is_enabled = lambda name: True
    intake = view.run_path(DEMO)
    assert view_data_status(boot, view, DEMO).usable
    register = _sync(view, world.manager)
    other = _view(world.recipes, world.manager)      # a view of the session's own copy, with its own files
    assert other.run_path(DEMO) != intake and register["session_id"] in other.run_path(DEMO)
    view.set_recipe_run(DEMO, other.recipe_run(DEMO))
    assert view_data_status(boot, view, DEMO).usable
    assert counted == {"data": 1, "structure": 1}


def _shipped() -> list:
    found = sorted(RECIPES.glob("*.data.yaml")) + sorted((RECIPES / "retest").glob("*.data.yaml"))
    return [p.with_name(p.name[: -len(".data.yaml")] + ".yaml") for p in found]


def _session_like(template: Path, folder: Path) -> tuple[Path, dict]:
    """The flat copy of a shipped template and copies of its example files, as a session holds them."""
    listed = DataOrchestrator(template.parent, allowed_data_folders=[ROOT]).get_source_files(template.stem)
    copy = rc.import_template(template)
    (folder / "data").mkdir(parents=True)
    run = folder / f"{template.stem}.yaml"
    run.write_text(copy.text, encoding="utf-8")
    files = {}
    for table, source in listed.items():
        held = folder / "data" / f"{sha256_of(Path(source))[:12]}{Path(source).suffix}"
        shutil.copyfile(source, held)
        files[table] = SessionFile(held, f"data/{held.name}", sha256_of(held), Path(source).name)
    return run, files


@pytest.mark.parametrize("template", _shipped(), ids=lambda p: p.stem)
def test_the_kept_verdict_is_the_verdict_of_a_check_from_the_beginning(template, tmp_path, counted):
    boot = _boot(template)
    boot._all_data_analysis_recipes = boot.available_data_analysis_recipes = {template.stem: str(template)}
    boot.is_enabled = lambda name: True
    me = owner()
    statuses = []
    for folder, kept_for in (("intake", me), ("session", me), ("anew", None)):
        run, files = _session_like(template, tmp_path / folder)
        statuses.append(boot.data_status(template.stem, session_files=files, recipe_path=str(run), session_only=True, kept_for=kept_for))
    assert statuses[0] == statuses[1] == statuses[2]
    assert counted["data"] == (2 if statuses[0].usable else 3)


def test_a_change_of_the_metadata_of_a_joined_recipe_is_checked_again(tmp_path, counted):
    template = RECIPES / f"{DEMO}.yaml"
    boot = _boot(template)
    boot.is_enabled = lambda name: True
    me = owner()
    run, files = _session_like(template, tmp_path / "intake")
    assert boot.data_status(DEMO, session_files=files, recipe_path=str(run), session_only=True, kept_for=me).usable
    run, files = _session_like(template, tmp_path / "session")
    meta = files["metadata_schema"].path
    before = meta.stat()
    text = meta.read_bytes()
    meta.write_bytes(text[:-2] + bytes([text[-2] ^ 1]) + text[-1:])      # one byte, same size
    os.utime(meta, ns=(before.st_atime_ns, before.st_mtime_ns))
    boot.data_status(DEMO, session_files=files, recipe_path=str(run), session_only=True, kept_for=me)
    assert counted["data"] == 2


def test_the_same_bytes_under_another_suffix_are_checked_again(tmp_path, counted):
    first, second = Place(tmp_path / "intake"), Place(tmp_path / "session")
    boot, me = boot_of(first), owner()
    assert ask(boot, first, me).usable
    renamed = second.data.rename(second.data.with_suffix(".parquet"))      # the suffix decides how a file is read
    second.files = {"T": SessionFile(renamed, "data/t.parquet", sha256_of(renamed), "mine.tsv")}
    assert not ask(boot, second, me).usable
    assert counted["data"] == 2


def test_a_refused_copy_is_checked_again(tmp_path, counted):
    broken = tiny_recipe_text(ID).replace("tier1: {steps: []}", "tier1: {steps: [{action: no_such_action}]}")
    assert broken != tiny_recipe_text(ID)
    first, second = Place(tmp_path / "intake", broken), Place(tmp_path / "session", broken)
    boot, me = boot_of(first), owner()
    assert boot.copy_gate(str(first.recipe), kept_for=me)
    assert boot.copy_gate(str(second.recipe), kept_for=me)
    assert counted["structure"] == 2


def test_another_set_of_allowed_folders_is_checked_again(tmp_path, counted):
    first, second = Place(tmp_path / "intake"), Place(tmp_path / "session")
    boot, me = boot_of(first), owner()
    assert ask(boot, first, me).usable
    other = boot_of(first)
    other.allowed_data_folders = (tmp_path,)
    assert ask(other, second, me).usable
    assert counted["data"] == 2
