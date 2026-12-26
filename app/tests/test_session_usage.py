"""`assets/scripts/session_usage.py`: sums on a small invented session, and nothing of its text in the output."""
import json
import os
import time

import pytest

from assets.scripts import session_usage as su

MARKER = "PRIVATE-TEXT-marker"
AGENT = "a0123456789abcdef"


def say(ident, ts, model="claude-opus-5-6", blocks=None, inp=10, read=1000, w5=0, w1h=100, out=50):
    usage = {"input_tokens": inp, "cache_read_input_tokens": read, "cache_creation_input_tokens": w5 + w1h,
             "cache_creation": {"ephemeral_5m_input_tokens": w5, "ephemeral_1h_input_tokens": w1h},
             "output_tokens": out}
    return {"type": "assistant", "timestamp": ts, "message": {
        "id": ident, "model": model, "usage": usage, "content": blocks or [{"type": "text", "text": MARKER}]}}


def tool(ident, name, **given):
    return {"type": "tool_use", "id": ident, "name": name, "input": given}


def result(ident, text):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": ident, "content": text}]}}


def message(text, origin=None, **more):
    return {"type": "user", "message": {"content": text}, "origin": origin, **more}


def write(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in records))
    return path


@pytest.fixture
def session(tmp_path):
    main = [
        message(f"{MARKER} please", {"kind": "human"}),
        say("m1", "2026-12-20T10:00:00Z", blocks=[tool("t1", "Bash", command=f"git log # {MARKER}")]),
        say("m1", "2026-12-20T10:00:00Z", blocks=[tool("t2", "Read", file_path=f"/{MARKER}/big.py")]),  # same message
        result("t1", MARKER * 10),
        result("t2", "line\n" * 500),
        say("m2", "2026-12-20T10:01:00Z"),
        message(f"<agent-message>{MARKER}</agent-message>", {"kind": "peer", "senderTaskId": AGENT}),
        say("m3", "2026-12-20T10:02:00Z"),
        message(f"<task-notification><event>{MARKER}</event></task-notification>", {"kind": "task-notification"}),
        say("m4", "2026-12-20T10:03:00Z", read=500_000),
    ]
    path = write(tmp_path / "11111111-aaaa.jsonl", main)
    worker = write(tmp_path / "11111111-aaaa" / "subagents" / f"agent-{AGENT}.jsonl", [
        say("m1", "2026-12-20T10:00:30Z"),  # already counted for the coordinator
        say("w1", "2026-12-20T10:00:40Z", model="claude-sonnet-5-6", inp=1_000_000, read=0, w1h=0, out=1_000_000),
    ])
    worker.with_suffix(".meta.json").write_text(json.dumps({"agentType": "builder", "description": MARKER}))
    old = time.time() - 3600
    os.utime(worker, (old, old))
    return path


def run(capsys, *argv):
    code = su.main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def test_a_message_on_two_lines_is_counted_once_and_the_tokens_add_up(session):
    read = su.read_session(session)
    assert len(read.main.calls) == 4
    assert sum(c.read for c in read.main.calls) == 3 * 1000 + 500_000
    assert sum(c.output for c in read.main.calls) == 200
    assert [len(w.log.calls) for w in read.workers] == [1]
    assert read.workers[0].cost() == pytest.approx(2 + 10)  # 1 M input at 2 USD, 1 M output at 10 USD
    first = read.main.calls[0]
    assert first.cost() == pytest.approx((10 * 4 + 100 * 8 + 1000 * 0.2 + 50 * 20) / 1e6)


def test_the_output_holds_no_text_of_the_session(session, capsys):
    code, out = run(capsys, "--session", str(session), "--breakdown")
    assert code == 0
    assert MARKER not in out and str(session.parent) not in out
    assert "builder" in out and "ESTIMATED" in out


def test_actions_are_sorted_into_kinds_and_shares_add_up(session):
    read = su.read_session(session)
    last = read.main.calls[-1]
    assert {"eve", "git", "read_large", "worker_reports", "notices", "text"} <= set(last.context)
    reading, writing = su.breakdown([read.main])
    assert sum(reading.values()) + sum(writing.values()) == pytest.approx(sum(c.cost() for c in read.main.calls))
    starts = su.turn_costs([read.main])
    assert starts["worker"][:2] == [1, 1] and starts["notice"][3] == 1  # the notice turn used no tool
    assert starts["eve"][:2] == [1, 2] and starts["eve"][3] == 0


def test_a_compaction_empties_the_history_and_is_estimated(tmp_path):
    path = write(tmp_path / "s.jsonl", [
        say("m1", "2026-12-20T10:00:00Z"),
        {"type": "system", "subtype": "compact_boundary", "timestamp": "2026-12-20T10:01:00Z",
         "compactMetadata": {"preTokens": 500_000, "postTokens": 20_000}},
        message("summary " * 10, isCompactSummary=True),
        say("m2", "2026-12-20T10:02:00Z"),
    ])
    log = su.read_log(path)
    assert log.compactions == [(pytest.approx((500_000 * 0.2 + 20_000 * 20) / 1e6), 500_000, 20_000)]
    assert set(log.calls[1].context) == {"summary"}


def test_loaded_instructions_are_a_kind_of_their_own(tmp_path, capsys):
    attached = {"type": "attachment", "attachment": {"type": "instructions"},
                "rendered": [{"content": MARKER * 100}]}
    listed = {"type": "attachment", "attachment": {"type": "skill_listing"}, "rendered": [{"content": "x" * 10}]}
    path = write(tmp_path / "s.jsonl", [attached, listed, say("m1", "2026-12-20T10:00:00Z"),
                                        say("m2", "2026-12-20T10:01:00Z")])
    assert su.read_log(path).calls[0].context == {"instructions": 100 * len(MARKER), "lists": 10}
    out = run(capsys, "--session", str(path), "--breakdown")[1]
    assert "instruction files loaded" in out and MARKER not in out


def test_since_leaves_out_older_calls(session):
    assert len(su.read_session(session, since="2026-12-21").main.calls) == 0


def test_an_unknown_model_is_said_and_not_priced(tmp_path, capsys):
    path = write(tmp_path / "s.jsonl", [say("m1", "2026-12-20T10:00:00Z", model="claude-new-9")])
    with path.open("a") as handle:
        handle.write("{broken\n")
    code, out = run(capsys, "--session", str(path))
    assert code == 0
    assert "no price known" in out and "claude-new-9 1 calls" in out
    assert "lines that could not be read: 1" in out


def test_haiku_costs_more_for_a_long_prompt():
    assert su.price_of("claude-haiku-5-5", 100_000)[0] == 0.10
    assert su.price_of("claude-haiku-5-5", 100_001)[0] == 0.50
    assert su.price_of("claude-opus-5-6[1m]", 10)[0] == 4


def test_the_good_moment_needs_a_large_history_and_quiet_workers(session, capsys):
    assert "new coordinator session: yes" in run(capsys, "--session", str(session))[1]
    worker = next((session.parent / session.stem / "subagents").glob("*.jsonl"))
    os.utime(worker)
    assert "new coordinator session: no" in run(capsys, "--session", str(session))[1]


def test_a_small_history_is_no_good_moment(tmp_path, capsys):
    path = write(tmp_path / "s.jsonl", [say("m1", "2026-12-20T10:00:00Z")])
    assert "new coordinator session: no" in run(capsys, "--session", str(path))[1]


def test_the_newest_session_is_the_default_and_coordinators_are_found_by_their_marker(tmp_path, capsys):
    folder = tmp_path / "sessions"
    old = write(folder / "aaaaaaaa-1.jsonl", [say("m1", "2026-12-20T10:00:00Z")])
    write(folder / "bbbbbbbb-2.jsonl", [say("m2", "2026-12-20T10:00:00Z")])
    past = time.time() - 60
    os.utime(old, (past, past))
    assert "bbbbbbbb" in run(capsys, "--sessions-dir", str(folder))[1]
    marker = tmp_path / "tmpAI" / "coordinator"
    marker.mkdir(parents=True)
    (marker / old.stem).write_text("")
    out = run(capsys, "--sessions-dir", str(folder), "--project-root", str(tmp_path), "--coordinators")[1]
    assert "aaaaaaaa" in out and "bbbbbbbb" not in out


def test_no_session_is_an_error(tmp_path, capsys):
    assert run(capsys, "--sessions-dir", str(tmp_path))[0] == 1
    assert run(capsys, "--sessions-dir", str(tmp_path), "--session", "nothing")[0] == 1
