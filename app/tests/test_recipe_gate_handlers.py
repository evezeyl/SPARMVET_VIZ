"""GATE-GAP-1: what HOME's recipe selector does when the load gate changes (pure parts; the browser tests run the whole)."""
from types import SimpleNamespace

from app.modules.data_analysis_recipe_validator import DataStatus
from app.handlers.recipe_gate_handlers import follow_gate, follow_step, gate_notes, notice_after_pick, usable_config

# W2: a view's orchestrator, as `usable_config` asks it: the session's copy of the template is the file loaded (`recipe_file`), checked on its run path
VIEW = SimpleNamespace(run_path=lambda r: f"/copies/{r}.yaml", recipe_file=lambda r: f"/copies/{r}.yaml", session_files=lambda r: {},
                       example_offer=lambda r: False, reads_only_session=lambda r: False, is_copy_only=lambda r: False)      # W4b: no example data in these tests


def test_the_selector_keeps_the_recipe_that_is_still_available():
    assert follow_gate(["a", "b"], "b", "b") == (["a", "b"], "b", None)


def test_the_selector_moves_to_the_first_available_and_says_so_when_the_open_recipe_dropped():
    assert follow_gate(["a", "b"], "z", "z") == (["a", "b"], "a", ("z", "a"))


def test_the_selector_off_the_page_still_says_which_recipe_was_replaced():
    """Blueprint is open, the selector is not on the page (current None): the remembered choice is the recipe that was open."""
    assert follow_gate(["a"], None, "z") == (["a"], "a", ("z", "a"))


def test_nothing_is_said_when_no_recipe_was_open_or_none_is_left():
    assert follow_gate(["a"], None, None) == (["a"], "a", None)
    assert follow_gate([], "z", "z") == ([], None, None)


def test_a_repaired_recipe_returns_to_the_choices_without_moving_the_selection():
    assert follow_gate(["a", "z"], "a", "a") == (["a", "z"], "a", None)


def test_the_first_screen_still_says_which_recipe_was_replaced_when_the_selector_value_has_not_reached_the_server():
    """The opening refused the recipe on the first screen: current is None, the recipe HOME opened is the remembered one (it was not before the fix: the notice was
    None and the recipe was switched silently)."""
    assert follow_step(["other"], None, "A", None) == (["other"], "other", ("A", "other"), True)
    assert follow_step(["other"], None, None, None) == (["other"], "other", None, False), "no recipe was ever shown: nothing to say"


def test_the_follower_remembers_into_the_value_the_opening_also_writes(monkeypatch):
    """`recipe_gate_handlers.define_server` keeps the recipe HOME shows in the `shown_recipe` it is given (shared with the opening), not in a private value."""
    from shiny import reactive
    from app.handlers import recipe_gate_handlers as handlers
    effects = {}
    monkeypatch.setattr(handlers.reactive, "Effect", lambda fn: effects.setdefault(fn.__name__, fn) and fn)
    monkeypatch.setattr(handlers, "render", SimpleNamespace(ui=lambda fn: fn))
    boot = SimpleNamespace(available_data_analysis_recipes={"A": 1}, data_analysis_recipe_gate_version=0)
    shown = reactive.Value(None)
    handlers.define_server(None, lambda fn: fn, None, bootloader=boot, safe_input=lambda i, k, d: "A", recipe_gate_version=reactive.Value(0), shown_recipe=shown)
    with reactive.isolate():
        effects["_remember_choice"]()
        assert shown.get() == "A"


def _handlers_with(monkeypatch, boot, values):
    """`define_server` over a fake bootloader and fake inputs: returns (the effects by name, the shown recipe, the shared gate version)."""
    from shiny import reactive
    from app.handlers import recipe_gate_handlers as handlers
    effects = {}
    monkeypatch.setattr(handlers.reactive, "Effect", lambda fn: effects.setdefault(fn.__name__, fn) and fn)
    monkeypatch.setattr(handlers, "render", SimpleNamespace(ui=lambda fn: fn))
    shown, version = reactive.Value(None), reactive.Value(0)
    handlers.define_server(None, lambda fn: fn, None, bootloader=boot, safe_input=lambda i, k, d: values.get(k, d), recipe_gate_version=version, shown_recipe=shown)
    return effects, shown, version


def test_there_is_no_periodic_check_of_the_gate(monkeypatch):
    """D-0768. MUTATION: putting `reactive.poll` back (the old 2-second poll) makes `define_server` call it and this fails."""
    from app.handlers import recipe_gate_handlers as handlers
    def refuse(*a, **k):
        raise AssertionError("a periodic check was registered")
    monkeypatch.setattr(handlers.reactive, "poll", refuse, raising=False)
    boot = SimpleNamespace(available_data_analysis_recipes={"A": 1}, data_analysis_recipe_gate_version=0)
    _handlers_with(monkeypatch, boot, {"data_analysis_recipe_id": "A"})
    assert not hasattr(handlers, "POLL_SECONDS")


def test_the_gate_is_checked_when_the_user_chooses_or_enters_and_the_version_is_published(monkeypatch):
    from shiny import reactive
    calls = []
    boot = SimpleNamespace(available_data_analysis_recipes={"A": 1}, data_analysis_recipe_gate_version=3,
                           recheck_changed_data_analysis_recipes=lambda: calls.append(1) or [])
    effects, _, version = _handlers_with(monkeypatch, boot, {"data_analysis_recipe_id": "A"})
    with reactive.isolate():
        effects["_check_gate"]()
        assert calls == [1] and version.get() == 3
        boot.data_analysis_recipe_gate_version = 4
        effects["_check_gate"]()
        assert calls == [1, 1] and version.get() == 4


def test_going_back_to_the_empty_choice_forgets_the_recipe_shown(monkeypatch):
    """D-0765: the user chose nothing again, so HOME shows no recipe; the notes under the selector stop speaking of the earlier one."""
    from shiny import reactive
    boot = SimpleNamespace(available_data_analysis_recipes={"A": 1}, data_analysis_recipe_gate_version=0)
    values = {"data_analysis_recipe_id": "A"}
    effects, shown, _ = _handlers_with(monkeypatch, boot, values)
    with reactive.isolate():
        effects["_remember_choice"]()
        assert shown.get() == "A"
        values["data_analysis_recipe_id"] = ""
        effects["_remember_choice"]()
        assert shown.get() is None


def test_the_notes_list_the_unavailable_recipes_the_reason_the_contact_and_the_replacement():
    html = str(gate_notes({"r": {"problems": ["[ST02] unknown action", "p2", "p3"], "contact": None}}, ("r", "a")))
    assert "'r' was open and no longer passes its checks" in html and "shows 'a' instead" in html
    assert "1 recipe(s) unavailable" in html and "[ST02] unknown action" in html and " ..." in html
    assert "not configured for this deployment" in html


def test_the_notes_are_empty_when_everything_passes():
    assert "unavailable" not in str(gate_notes({}, None))


def test_a_recipe_that_is_not_available_gives_an_empty_stand_in_and_is_never_read():
    boot = SimpleNamespace(available_data_analysis_recipes={"ok": "p"}, get_location=lambda k: __import__("pathlib").Path("/x"), data_status=lambda name, session_files=None, recipe_path=None, session_only=False, kept_for=None: DataStatus())
    called = []
    for recipe in ("gone", None):
        assert usable_config(boot, recipe, lambda p: called.append(p), VIEW).raw_config == {}
    assert called == []


def test_a_recipe_broken_since_the_last_check_gives_an_empty_stand_in():
    boot = SimpleNamespace(available_data_analysis_recipes={"ok": "p"}, get_location=lambda k: __import__("pathlib").Path("/x"), data_status=lambda name, session_files=None, recipe_path=None, session_only=False, kept_for=None: DataStatus())

    def load(path):
        raise ValueError("cannot be loaded")

    assert usable_config(boot, "ok", load, VIEW).raw_config == {}


def test_an_available_recipe_is_read():
    boot = SimpleNamespace(available_data_analysis_recipes={"ok": "p"}, get_location=lambda k: __import__("pathlib").Path("/x"), data_status=lambda name, session_files=None, recipe_path=None, session_only=False, kept_for=None: DataStatus())
    assert usable_config(boot, "ok", lambda p: SimpleNamespace(config=SimpleNamespace(raw_config={"k": 1})), VIEW).raw_config == {"k": 1}


# -- the notice "recipe X was open and no longer passes its checks" (CONTROLS-FIX-1, B; ADR-104: never switch silently) --------

def _ticks(steps, notice=None):
    """Run follow_step over a list of (available, selector value now, remembered) polls; returns the notice after each and
    how many times it was announced (written to the Alerts log)."""
    seen, announced = [], 0
    for available, current, remembered in steps:
        _, _, notice, announce = follow_step(available, current, remembered, notice)
        announced += bool(announce)
        seen.append(notice)
    return seen, announced


def test_the_notice_stays_over_later_polls_while_the_recipe_that_was_left_is_still_failing():
    """The bug: the next check saw the selector on a valid recipe and cleared the notice, so the reason showed for about 2 s."""
    ticks = [(["b"], "x", "x"),          # the gate drops x: the selector moves to b
             (["b"], "b", "x"),          # a later version bump (another recipe changed), selector on b
             (["b", "c"], "b", "b"),
             (["b", "c"], "b", "b")]
    seen, announced = _ticks(ticks)
    assert seen == [("x", "b")] * 4
    assert announced == 1                # written to the Alerts log once, not at every poll


def test_the_notice_goes_when_the_recipe_that_was_left_passes_its_checks_again():
    seen, _ = _ticks([(["b"], "x", "x"), (["b"], "b", "x"), (["b", "x"], "b", "b")])
    assert seen == [("x", "b"), ("x", "b"), None]


def test_a_second_replacement_replaces_the_notice_and_is_announced_again():
    seen, announced = _ticks([(["b", "c"], "x", "x"), (["c"], "b", "b")])
    assert seen == [("x", "b"), ("b", "c")]
    assert announced == 2

def test_the_same_replacement_found_again_while_the_selector_has_not_moved_is_announced_once():
    """GATE-NOTICE-TESTS-1: the selector still holds x on two checks in a row; the second check finds the same replacement
    (equal to the notice) and must not write a second line to the Alerts log."""
    seen, announced = _ticks([(["b"], "x", "x"), (["b"], "x", "x")])
    assert seen == [("x", "b"), ("x", "b")]
    assert announced == 1


def test_the_same_replacement_found_again_after_the_selector_showed_the_replacement_is_announced_once():
    """GATE-NOTICE-TESTS-1: x is dropped, a check sees the selector on b, a later check finds x in the selector again and
    the same replacement: the notice is unchanged and the Alerts log has one line in total."""
    seen, announced = _ticks([(["b"], "x", "x"), (["b"], "b", "x"), (["b"], "x", "x")])
    assert seen == [("x", "b")] * 3
    assert announced == 1


def test_one_check_that_finds_a_new_replacement_announces_and_the_same_one_again_does_not():
    """The announce flag itself, one call at a time: new notice True, the same notice False."""
    assert follow_step(["b"], "x", "x", None) == (["b"], "b", ("x", "b"), True)
    assert follow_step(["b"], "x", "x", ("x", "b")) == (["b"], "b", ("x", "b"), False)




def test_no_notice_without_a_replacement():
    assert _ticks([(["a", "b"], "a", "a"), (["a", "b"], "a", "a")]) == ([None, None], 0)


def test_choosing_a_recipe_by_hand_clears_the_notice():
    # the selector held 'b' (the replacement) and the user picks 'c'
    assert notice_after_pick(("x", "b"), "b", "c", ["b", "c"]) == (None, False)


def test_the_update_the_app_makes_itself_is_not_a_pick():
    for previous in ("x", None, "b"):
        assert notice_after_pick(("x", "b"), previous, "b", ["b"]) == (("x", "b"), False)


def test_the_selector_off_the_page_keeps_the_notice():
    assert notice_after_pick(("x", "b"), "b", None, ["b"]) == (("x", "b"), False)


def test_a_selector_rebuilt_on_another_recipe_makes_the_notice_name_the_recipe_that_is_open():
    """Back from Blueprint the selector is built again (previous None): the notice must still say what is open."""
    assert notice_after_pick(("x", "b"), None, "c", ["b", "c"]) == (("x", "c"), False)


def test_a_replacement_the_poll_has_not_announced_yet_is_announced_when_the_selector_shows_it():
    """The race of the browser test: the sidebar was built again from the new list (x gone) before the poll ticked, so the
    selector moved from x to b by itself and no notice existed."""
    assert notice_after_pick(None, "x", "b", ["b", "c"]) == (("x", "b"), True)
    # the poll then finds the selector already on b: nothing is lost, the notice stays
    seen, announced = _ticks([(["b", "c"], "b", "b")], notice=("x", "b"))
    assert seen == [("x", "b")] and announced == 0


def test_a_replacement_already_announced_is_not_announced_twice():
    assert notice_after_pick(("x", "b"), "x", "b", ["b"]) == (("x", "b"), False)


def test_no_notice_stays_no_notice_after_a_pick_between_available_recipes():
    assert notice_after_pick(None, "a", "b", ["a", "b"]) == (None, False)
    assert notice_after_pick(None, None, "b", ["a", "b"]) == (None, False)


def test_d2_the_prompt_is_kept_by_the_gate_and_never_replaced_by_a_recipe():
    """D2: with no recipe named the selector holds the empty prompt; the gate must not pick a recipe for a user who chose nothing."""
    assert follow_gate(["a", "b"], "", None, keep_empty=True) == (["a", "b"], "", None)
    assert follow_gate(["a", "b"], None, None, keep_empty=True) == (["a", "b"], "", None)
    assert follow_step(["a"], "", None, None, keep_empty=True) == (["a"], "", None, False)
    # without the flag the old behaviour stands (a named default: nothing changes)
    assert follow_gate(["a"], None, None) == (["a"], "a", None)


def test_d2_leaving_the_prompt_for_a_recipe_is_not_a_replacement():
    assert notice_after_pick(None, "", "a", {"a": "x"}) == (None, False)
    assert notice_after_pick(None, "a", "", {"a": "x"}) == (None, False)


def test_d1_a_listed_recipe_whose_data_is_not_usable_is_never_read():
    """The recipe is listed and chosen, but its data is missing or refused: nothing is read from it, the stand-in is empty and the loader is not called."""
    status = {"ok": DataStatus(missing=("The file 'x' is needed for the table 'A' and is not there.",))}
    boot = SimpleNamespace(available_data_analysis_recipes={"ok": "p"}, data_status=lambda name, session_files=None, recipe_path=None, session_only=False, kept_for=None: status[name],
                           get_location=lambda k: __import__("pathlib").Path("/x"))
    called = []
    assert usable_config(boot, "ok", lambda p: called.append(p), VIEW).raw_config == {}
    assert called == []
    status["ok"] = DataStatus(wrong=("The file 'x' (table 'A') is refused: a column is not found.",))
    assert usable_config(boot, "ok", lambda p: called.append(p), VIEW).raw_config == {} and called == []
    status["ok"] = DataStatus()            # its data is found: it is read as before
    assert usable_config(boot, "ok", lambda p: SimpleNamespace(config=SimpleNamespace(raw_config={"k": 1})), VIEW).raw_config == {"k": 1}


def test_d1_the_notes_name_the_warnings_of_the_data_and_never_tell_a_data_problem():
    notes = str(gate_notes({}, None, {"empty": ["The table 'A' has no rows."]}))
    assert "Warnings about the data" in notes and "has no rows" in notes and "empty" in notes
    assert "Waiting for data" not in str(gate_notes({}, None))
    assert "opens by itself" not in notes


def test_d2_the_prompt_is_kept_for_any_user_who_went_back_to_it_also_when_a_recipe_was_named():
    """D-0765: the user can always go back to the empty choice and choose another recipe; the gate does not move them off it."""
    assert follow_step(["a", "b"], "", "a", None, keep_empty=True) == (["a", "b"], "", None, False)


def test_unusable_heading_pins_each_heading():
    from app.handlers.recipe_gate_handlers import COPY_PROBLEM, TEMPLATE_PROBLEM, unusable_heading

    assert unusable_heading((f"{TEMPLATE_PROBLEM} x",)) == "This data analysis recipe is not available: the template cannot be read"
    assert unusable_heading((f"{COPY_PROBLEM} y",)) == "This session cannot run: its copy of the template cannot be used"
    assert unusable_heading(()) == "This data analysis recipe has no usable data yet"
    assert unusable_heading(("some other problem",)) == "This data analysis recipe has no usable data yet"
    # the template problem wins when both are present
    assert unusable_heading((f"{COPY_PROBLEM} y", f"{TEMPLATE_PROBLEM} x")).startswith("This data analysis recipe is not available")


def test_a_recipe_that_runs_only_on_a_session_copy_is_read_through_the_session_copy_not_the_deployments_list():
    """D-1252: a recipe that is not in the deployment's list but that this view runs on a session's own copy is usable and read from the copy; without that mark it stays an empty stand-in."""
    boot = SimpleNamespace(available_data_analysis_recipes={}, get_location=lambda k: __import__("pathlib").Path("/x"),
                           data_status=lambda name, session_files=None, recipe_path=None, session_only=False, kept_for=None: DataStatus())
    view = SimpleNamespace(**{**VIEW.__dict__, "is_copy_only": lambda r: r == "gone"})
    loaded = []
    cfg = usable_config(boot, "gone", lambda f: loaded.append(f) or SimpleNamespace(config=SimpleNamespace(raw_config={"x": 1})), view)
    assert cfg.raw_config == {"x": 1} and loaded == ["/copies/gone.yaml"]
    assert usable_config(boot, "other", lambda f: None, view).raw_config == {}      # not listed and not a session copy: nothing is read
