"""The card of a session in the Session panel shows enough to decide (S1, owner's direction 2026-11-28): the data names with their dates and size, the audit (steps, saves),
and when the session was last used. The recipe is the title of the group. PROVISIONAL words; the sortable panel with a multi-select delete is slice S2 and later.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_card_shows_what_it_holds.py -q
"""
from app.tests.register_seed import a_step
from app.tests.test_session_errors_visible import KEY, Screen


def _card_text(screen):
    return str(screen.run("session_management_ui"))


def test_a_session_with_no_audit_says_so_and_shows_its_data(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {})
    text = _card_text(screen)
    assert "amr.tsv (" in text and "bytes" in text, "the data names with their date and size"
    assert "Audit of " in text and ": none yet" in text and "last changed" in text and "(who: not recorded)" in text and "by not recorded" not in text


def test_a_session_with_saved_steps_shows_how_many(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {})
    screen.manager.write_t3_ghost(KEY, [a_step(reason="a"), a_step(place="T3:q", reason="b")], {})
    screen.manager.write_t3_ghost(KEY, [a_step(reason="a")], {})
    text = _card_text(screen)
    assert "step(s), saved 2 time(s)" in text, text


def test_the_audit_is_named_audit_of_the_session_label_on_the_card(tmp_path, monkeypatch):
    """D-0728: the name of the audit on screen is automatic, "Audit of <session label>"; the screen text is read, not only the function."""
    screen = Screen(tmp_path, monkeypatch, {})
    screen.manager.set_session_label(KEY, "My run of May")
    screen.manager.write_t3_ghost(KEY, [a_step(reason="a")], {})
    text = _card_text(screen)
    assert "Audit of My run of May: 1 step(s), saved 1 time(s)" in text, text
    screen.manager.set_session_label(KEY, "Renamed")
    assert "Audit of Renamed: 1 step(s)" in _card_text(screen), "the name follows the label, it is not stored twice"


def test_two_sessions_of_one_template_on_the_same_data_show_their_session_id_and_say_why(tmp_path, monkeypatch):
    """W2 (review B3): the cards of two sessions that hold the same template on the same data carry the session id (what the message of HOME and of the export names) and one line that says
    says that they are identical and that either can be continued (D-1339); a session on other data does not carry it."""
    from app.tests.register_seed import write_register
    screen = Screen(tmp_path, monkeypatch, {})
    second = "s_20261128T100299_dddddd"
    write_register(screen.manager, second, screen.files)       # the same template, the same data files, another id
    text = _card_text(screen)
    assert f"Session id: {KEY}" in text and f"Session id: {second}" in text, text
    assert text.count("same recipe, data and audit steps. You can continue either one.") == 2 and "delete the ones you do not need" not in text


def test_a_session_alone_on_its_data_shows_no_duplicate_line(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {})
    assert "Same as" not in _card_text(screen)
