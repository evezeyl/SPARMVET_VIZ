"""The warning that the stored sessions and data are growing (S3, D-0722): it tells, it never blocks or deletes.

Mutation index (each seen failing):
  MUTATION G1  the warning limit is off by one (>= instead of >)
  MUTATION G2  an unreadable `last_used` counts as old
  MUTATION G3  the panel does not show the warning

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_growth.py -q
"""
from datetime import datetime, timedelta, timezone

import pytest

from app.modules.session_growth import GB, LIMITS, MB, GrowthLimits, app_folder_bytes, growth_limits_from, growth_report
from app.tests.register_seed import seed_session
from app.tests.test_session_errors_visible import Screen

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def _index(n, last_used=NOW.isoformat(), size=1):
    return {"sessions": {f"s{i}": {"last_used": last_used, "size": size} for i in range(n)}}


def test_nothing_to_say_below_every_limit():
    assert growth_report(_index(3), 10 * MB, NOW) == {"level": None, "lines": []}
    assert growth_report({"sessions": {}}, 0, NOW) == {"level": None, "lines": []}


def test_the_folder_size_has_one_warning_level():
    over = growth_report(_index(1), LIMITS.folder_limit + 1, NOW)
    assert over["level"] == "warning" and "10.0 GB" in over["lines"][0]      # MUTATION G1 fails at the exact limit below
    assert growth_report(_index(1), LIMITS.folder_limit, NOW)["level"] is None      # the limit itself is not over it
    assert growth_report(_index(1), 3 * GB + 1, NOW)["level"] is None      # the old strong level is gone


def test_the_number_of_sessions_has_one_warning_level():
    assert growth_report(_index(LIMITS.sessions_limit), 0, NOW)["level"] is None
    over = growth_report(_index(LIMITS.sessions_limit + 1), 0, NOW)
    assert over["level"] == "warning" and over["lines"] == ["There are 21 stored sessions, more than the 20 set for this app. Delete the ones you no longer need."]
    assert growth_report(_index(11), 0, NOW)["lines"] == []      # the old levels (5, 10) are gone


def test_both_over_gives_two_lines_and_one_level():
    r = growth_report(_index(25), 11 * GB, NOW)
    assert r["level"] == "warning" and len(r["lines"]) == 2


def test_idle_sessions_are_named_with_their_size_only_above_the_limit_and_never_raise_the_level():
    old = (NOW - timedelta(days=200)).isoformat()
    big = growth_report(_index(2, old, 80 * MB), 0, NOW)
    assert big["level"] is None and "2 session(s) not used for 6 months take 160 MB" in big["lines"][0]
    assert growth_report(_index(2, old, 10 * MB), 0, NOW)["lines"] == []
    recent = (NOW - timedelta(days=10)).isoformat()
    assert growth_report(_index(2, recent, 80 * MB), 0, NOW)["lines"] == []


def test_an_unknown_last_used_is_not_old():
    for stamp in ("", None, "not a date"):
        assert growth_report(_index(2, stamp, 80 * MB), 0, NOW)["lines"] == [], stamp      # MUTATION G2 fails here


def test_limits_are_one_named_place_and_can_be_changed():
    tiny = GrowthLimits(folder_limit=1, sessions_limit=1)
    assert growth_report(_index(1), 3, NOW, tiny)["level"] == "warning"
    assert LIMITS.folder_limit == 10 * GB and LIMITS.sessions_limit == 20


def test_app_folder_bytes_counts_files_and_an_empty_folder_is_zero(tmp_path):
    assert app_folder_bytes(tmp_path) == 0
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "x").write_bytes(b"12345")
    (tmp_path / "y").write_bytes(b"123")
    assert app_folder_bytes(tmp_path) == 8
    assert app_folder_bytes(tmp_path / "missing") == 0


def test_the_panel_shows_the_warning_and_nothing_is_deleted(tmp_path, monkeypatch):
    import app.modules.session_growth as sg
    monkeypatch.setattr(sg, "LIMITS", GrowthLimits(folder_limit=1))
    screen = Screen(tmp_path, monkeypatch, {})
    text = str(screen.run("session_management_ui"))
    assert "spv-growth-warning" in text and "set for this app" in text, text      # MUTATION G3 fails here
    assert len(screen.manager.scan_sessions()[0]) == 1, "the warning deletes nothing"


def test_the_defaults_are_10_gb_and_20_sessions():
    assert (LIMITS.folder_limit, LIMITS.sessions_limit) == (10 * GB, 20)
    assert growth_limits_from({}) == LIMITS and growth_limits_from({"session_growth": None}) == LIMITS


def test_a_deployment_can_set_each_key():
    got = growth_limits_from({"session_growth": {"folder_limit_gb": 0.5}}, "/x/dep.yaml")
    assert got.folder_limit == GB // 2 and got.sessions_limit == 20
    got = growth_limits_from({"session_growth": {"sessions_limit": 2}})
    assert got.sessions_limit == 2 and got.folder_limit == 10 * GB
    assert growth_report(_index(3), 0, NOW, got)["level"] == "warning" and growth_report(_index(2), 0, NOW, got)["level"] is None


@pytest.mark.parametrize("block, key", [
    ({"folder_limit_gb": 0}, "session_growth.folder_limit_gb"),
    ({"folder_limit_gb": -1}, "session_growth.folder_limit_gb"),
    ({"folder_limit_gb": "big"}, "session_growth.folder_limit_gb"),
    ({"sessions_limit": "many"}, "session_growth.sessions_limit"),
    ({"sessions_limit": True}, "session_growth.sessions_limit"),
    ({"sessions_limit": 2.5}, "session_growth.sessions_limit"),
    ({"sessions_limit": 0}, "session_growth.sessions_limit"),
    ({"folder_strong_gb": 4}, "session_growth.folder_strong_gb"),          # the replaced two-level keys are refused, not ignored
    ({"sessions_notice": 4}, "session_growth.sessions_notice"),
    ({"idle_days": 3}, "session_growth.idle_days"),
])
def test_wrong_values_are_refused_naming_the_key(block, key):
    with pytest.raises(ValueError) as e:
        growth_limits_from({"session_growth": block}, "/x/dep.yaml")
    assert key in str(e.value) and "/x/dep.yaml" in str(e.value)      # MUTATION G4: dropping the value check fails here


def test_a_block_that_is_not_a_mapping_is_refused():
    with pytest.raises(ValueError, match="session_growth"):
        growth_limits_from({"session_growth": [1, 2]})


def test_the_bootloader_refuses_a_bad_deployment_at_start(tmp_path):
    from app.src.bootloader import Bootloader
    b = Bootloader.__new__(Bootloader)
    b.deployment_config, b.deployment_path = {"session_growth": {"sessions_limit": 0}}, tmp_path / "dep.yaml"
    with pytest.raises(ValueError, match="session_growth.sessions_limit"):
        b.get_session_growth_limits()
    b.deployment_config = {"session_growth": {"sessions_limit": 4}}
    assert b.get_session_growth_limits().sessions_limit == 4


def test_the_session_manager_uses_the_deployment_limits(tmp_path):
    from app.modules.session_manager import SessionManager
    sm = SessionManager(tmp_path, growth_limits=GrowthLimits(folder_limit=1))
    seed_session(sm, tmp_path)
    assert sm.growth()["level"] == "warning"
    assert SessionManager(tmp_path).growth()["level"] is None
