#!/usr/bin/env python3
"""Where the usage of a Claude Code session goes: the coordinator and its workers.

Reads the session files (*.jsonl) of this project and their subagents/ folders, line by line, and prints counts only:
calls, tokens, estimated cost and, with --breakdown, what fills the history the coordinator reads again at every call.

Privacy: the output holds numbers, model names, kinds, agent types, the start of session and agent ids and times. No
text of a message, a prompt, a command or a file, and no path, is printed. To sort an action into a kind the script
looks, in memory only, at the name of the tool, the first program of a shell command, and whether a command or path
names the reports folder, the agent channel or the questions file. Nothing is written or sent.

Every cost is ESTIMATED: tokens times the list prices below. A subscription may count usage differently. The split of the
history into kinds is ESTIMATED from text lengths; what cannot be traced (system prompt, tool definitions, earlier
thinking) is shown as one rest.

A call is counted once per message id (a message stands on several lines of the file). A compaction is not recorded as a
call, so its cost is estimated from the sizes the file gives and shown on its own line.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

PRICE_SOURCE = "platform.claude.com/docs/en/about-claude/pricing, read 2026-12-26"
# USD per million tokens: input, cache write 5 min, cache write 1 hour, cache read, output.
PRICES = {
    "claude-fable-5-2": (8, 10, 16, 0.20, 40),
    "claude-fable-5-1": (10, 12.5, 20, 0.25, 50),
    "claude-fable-5": (10, 12.5, 20, 1.0, 50),
    "claude-opus-5-6": (4, 5, 8, 0.20, 20),
    "claude-opus-5-5": (4, 5, 8, 0.20, 20),
    "claude-opus-5": (5, 6.25, 10, 0.50, 25),
    "claude-sonnet-5-6": (2, 2.5, 4, 0.10, 10),
    "claude-sonnet-5-5": (2, 2.5, 4, 0.10, 10),
    "claude-sonnet-5": (2, 2.5, 4, 0.20, 10),
    "claude-haiku-5-5": (0.10, 0.125, 0.20, 0.01, 0.50),
    "claude-haiku-4-5": (1, 1.25, 2, 0.10, 5),
}
HAIKU_LONG = (0.50, 0.625, 1.0, 0.05, 2.50)  # claude-haiku-5-5, prompts over 100,000 tokens

# PROVISIONAL. In the sessions measured a call just after a start or a compaction already reads about 200,000 tokens
# (mostly the loaded instruction files), and each restart writes that again to the cache. By list prices a restart pays
# off only when the history has grown well past that start.
HISTORY_LIMIT = 400_000
# PROVISIONAL. A worker whose file has not changed for this long is taken as not running (a worker that only waits for a
# long test is silent too: look at the agent list before acting on a "yes").
QUIET_MINUTES = 10
LARGE_FILE_LINES = 100
# PROVISIONAL. Not measurable from the files (thinking is not stored as text). The start of a worker (its instruction
# files and lists in about 150,000 tokens, with system prompt and tools) needs about 3 or more.
CHARS_PER_TOKEN = 3.0
IMAGE_CHARS = 5000

KINDS = {
    "instructions": "instruction files loaded in every session (CLAUDE.md, rules, memory)",
    "lists": "lists of tools, skills, agents and reminders added by the harness",
    "rest": "not traced (system prompt, tool definitions, thinking, kept messages)",
    "worker_reports": "reports and messages of workers",
    "report_files": "reading report files (tmpAI/reports)",
    "read_small": f"reading files, up to {LARGE_FILE_LINES} lines",
    "read_large": f"reading files, more than {LARGE_FILE_LINES} lines",
    "git": "git commands",
    "briefs": "briefs and messages written to agents and sessions",
    "channel": "agent channel, questions for Eve, other sessions",
    "eve": "messages of the person",
    "notices": "automatic notices (monitor, timer, background command)",
    "summary": "summaries left by compactions",
    "text": "own answers and notes",
    "files_written": "files written or edited",
    "other": "other commands and tools",
}
TRIGGERS = {
    "eve": "a message of the person",
    "worker": "a report or end of a worker",
    "session": "a message of another session",
    "notice": "an automatic notice (monitor, timer, background command)",
    "start": "start, summary or not known",
}


def price_of(model: str, prompt_tokens: int) -> tuple | None:
    name = re.sub(r"\[.*?\]|-\d{8}$", "", model or "")
    if name == "claude-haiku-5-5" and prompt_tokens > 100_000:
        return HAIKU_LONG
    return PRICES.get(name)


@dataclass
class Call:
    model: str
    ts: str
    input: int = 0
    read: int = 0
    write_5m: int = 0
    write_1h: int = 0
    output: int = 0
    context: dict = field(default_factory=dict)  # kind -> characters in the history at this call
    made: Counter = field(default_factory=Counter)  # kind -> characters this call produced
    turn: int = 0
    used_tool: bool = False

    @property
    def history(self) -> int:
        return self.input + self.read + self.write_5m + self.write_1h

    def costs(self) -> tuple[float, float] | None:
        """(cost of reading the history, cost of the output), or None for a model with no price."""
        price = price_of(self.model, self.history)
        if price is None:
            return None
        p_in, p_5m, p_1h, p_read, p_out = price
        reading = self.input * p_in + self.write_5m * p_5m + self.write_1h * p_1h + self.read * p_read
        return reading / 1e6, self.output * p_out / 1e6

    def cost(self) -> float:
        parts = self.costs()
        return sum(parts) if parts else 0.0


@dataclass
class Log:
    """What one session file holds: its calls, its compactions and what started each turn."""
    calls: list = field(default_factory=list)
    compactions: list = field(default_factory=list)  # (estimated cost, tokens before, tokens after)
    turns: dict = field(default_factory=lambda: {0: "start"})
    bad_lines: int = 0
    marked_coordinator: bool = False


def _length(content) -> int:
    if isinstance(content, str):
        return len(content)
    total = 0
    for block in content or []:
        if isinstance(block, dict):
            if block.get("type") == "image":
                total += IMAGE_CHARS
            else:
                total += len(block.get("text") or "")
    return total


def _lines(content) -> int:
    if isinstance(content, str):
        return content.count("\n") + 1
    return sum((b.get("text") or "").count("\n") + 1 for b in content or [] if isinstance(b, dict))


def _program(command: str) -> str:
    """The first program of a shell command, past a `cd` and variable assignments."""
    for part in re.split(r"\n|;|&&|\|\|", command):
        words = part.split()
        while words and re.match(r"[A-Za-z_]\w*=", words[0]):
            words = words[1:]
        if words and words[0] not in ("cd", "export"):
            return words[0].rsplit("/", 1)[-1]
    return ""


def tool_kind(name: str, tool_input: dict) -> str:
    """The kind of a tool call; "read" is split by size when its result is seen."""
    if name in ("Agent", "Task", "SendMessage"):
        return "briefs"
    if name in ("Write", "Edit", "MultiEdit", "NotebookEdit", "Read", "Bash", "Grep", "Glob"):
        target = str(tool_input.get("command") or tool_input.get("file_path") or tool_input.get("path") or "")
        if re.search(r"agent_channel|QUESTIONS[A-Za-z_]*\.md", target):
            return "channel"
        if name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
            return "files_written"
        program = _program(target) if name == "Bash" else ""
        if program == "git":
            return "git"
        if name == "Read" or program in ("cat", "head", "tail", "sed", "grep", "awk", "less"):
            return "report_files" if "tmpAI/reports" in target else "read"
        return "other"
    if name in ("Monitor", "CronCreate", "CronList", "CronDelete"):
        return "notices"
    return "other"


def message_kind(origin, text: str, agent_ids: set, turn_origin, summary: bool) -> tuple[str, str]:
    """(kind in the history, what starts a turn) for a message that came in."""
    origin = origin if isinstance(origin, dict) else {}
    kind = origin.get("kind")
    if summary:
        return "summary", "start"
    if kind == "peer" or re.match(r"\s*<(agent|cross-session)-message", text):
        if origin.get("senderTaskId") in agent_ids or re.match(r"\s*<agent-message", text):
            return "worker_reports", "worker"
        return "channel", "session"
    if kind == "task-notification" or re.match(r"\s*<task-notification", text):
        task = re.search(r"<task-id>\s*([A-Za-z0-9_-]+)\s*</task-id>", text)
        if task and task.group(1) in agent_ids:
            return "worker_reports", "worker"
        return "notices", "notice"
    if turn_origin == "scheduled":
        return "notices", "notice"
    if kind == "human" or turn_origin == "human":
        return "eve", "eve"
    return "other", "start"


def attachment_kind(attachment: dict) -> str:
    return "instructions" if attachment.get("type") == "instructions" else "lists"


def _rendered(value) -> int:
    """Characters of the text an attachment puts into the history."""
    if isinstance(value, str):
        return len(value)
    if isinstance(value, list):
        return sum(_rendered(v) for v in value)
    if isinstance(value, dict):
        return sum(_rendered(value.get(k)) for k in ("content", "text", "message"))
    return 0


def read_log(path: Path, agent_ids: set = frozenset(), since: str = "", seen: set | None = None) -> Log:
    """Read one session or worker file, line by line. `seen` holds message ids already counted elsewhere."""
    log = Log()
    seen = set() if seen is None else seen
    window: Counter = Counter()  # kind -> characters in the history now
    mine: dict = {}  # message id -> Call
    tools: dict = {}  # tool use id -> kind
    turn, last = 0, None

    def take(kind, size):
        window[kind] += size

    marker = f"coordinator/{path.stem}"
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                record = json.loads(line)
                kind = record.get("type")
            except (ValueError, AttributeError):
                log.bad_lines += 1
                continue
            message = record.get("message") if isinstance(record.get("message"), dict) else {}
            content = message.get("content")
            stamp = str(record.get("timestamp") or "")
            if kind == "assistant":
                usage = message.get("usage") or {}
                ident = message.get("id") or record.get("uuid")
                if message.get("model") == "<synthetic>" or not usage:
                    continue
                call = mine.get(ident)
                if call is None:
                    if ident in seen:
                        continue
                    seen.add(ident)
                    split = usage.get("cache_creation") or {}
                    write_1h = split.get("ephemeral_1h_input_tokens") or 0
                    call = Call(message.get("model") or "", stamp, usage.get("input_tokens") or 0,
                                usage.get("cache_read_input_tokens") or 0,
                                (usage.get("cache_creation_input_tokens") or 0) - write_1h, write_1h,
                                context=dict(window), turn=turn)
                    mine[ident] = call
                    last = call
                    if stamp >= since:
                        log.calls.append(call)
                call.output = max(call.output, usage.get("output_tokens") or 0)
                for block in content if isinstance(content, list) else []:
                    if block.get("type") == "tool_use":
                        if block.get("id") in tools:
                            continue
                        tool_input = block.get("input") or {}
                        if marker in str(tool_input.get("command") or ""):
                            log.marked_coordinator = True
                        sort = tools[block.get("id")] = tool_kind(block.get("name") or "", tool_input)
                        size = len(json.dumps(tool_input))
                        sort = "read_small" if sort == "read" else sort
                        call.used_tool = True
                        call.made[sort] += size
                        take(sort, size)
                    elif block.get("type") == "text":
                        size = len(block.get("text") or "")
                        call.made["text"] += size
                        take("text", size)
            elif kind == "user" and isinstance(content, list) and any(b.get("type") == "tool_result" for b in content):
                for block in content:
                    if block.get("type") != "tool_result":
                        take("other", _length([block]))
                        continue
                    sort = tools.get(block.get("tool_use_id"), "other")
                    if sort == "read":
                        sort = "read_large" if _lines(block.get("content")) > LARGE_FILE_LINES else "read_small"
                    take(sort, _length(block.get("content")))
            elif kind == "user" or (kind == "attachment"
                                    and (record.get("attachment") or {}).get("type") == "queued_command"):
                if kind == "attachment":
                    attachment = record["attachment"]
                    content, origin = attachment.get("prompt"), attachment.get("origin")
                    if attachment.get("commandMode") == "task-notification":
                        origin = {"kind": "task-notification"}
                else:
                    origin = record.get("origin")
                text = content if isinstance(content, str) else " ".join(
                    b.get("text") or "" for b in content or [] if isinstance(b, dict))
                sort, start = message_kind(origin, text, agent_ids, record.get("turnOrigin"),
                                           bool(record.get("isCompactSummary")))
                take(sort, _length(content))
                # a message delivered while a turn is running starts no new turn
                if kind == "user" or (last is not None and not last.used_tool):
                    turn += 1
                    log.turns[turn] = start
            elif kind == "attachment":
                window[attachment_kind(record.get("attachment") or {})] += _rendered(record.get("rendered"))
            elif kind == "system" and record.get("subtype") == "compact_boundary":
                data = record.get("compactMetadata") or {}
                before, after = data.get("preTokens") or 0, data.get("postTokens") or 0
                price = price_of(last.model, before) if last else None
                if price and stamp >= since:
                    log.compactions.append(((before * price[3] + after * price[4]) / 1e6, before, after))
                window.clear()
                last = None
    return log


@dataclass
class Worker:
    agent: str
    name: str
    log: Log
    changed: float

    def cost(self) -> float:
        return sum(c.cost() for c in self.log.calls) + sum(c[0] for c in self.log.compactions)


@dataclass
class Session:
    name: str
    main: Log
    workers: list


def read_session(path: Path, since: str = "", seen: set | None = None) -> Session:
    seen = set() if seen is None else seen
    files = sorted((path.parent / path.stem / "subagents").rglob("agent-*.jsonl"))
    ids = {f.stem.removeprefix("agent-") for f in files}
    main = read_log(path, ids, since, seen)
    workers = []
    for file in files:
        meta = file.with_suffix(".meta.json")
        try:
            name = str(json.loads(meta.read_text(encoding="utf-8")).get("agentType") or "agent")
        except (OSError, ValueError, AttributeError):
            name = "agent"
        workers.append(Worker(file.stem.removeprefix("agent-"), re.sub(r"[^A-Za-z0-9_:-]", "", name)[:30],
                              read_log(file, ids, since, seen), file.stat().st_mtime))
    return Session(path.stem, main, workers)


def breakdown(logs: list) -> tuple[dict, dict]:
    """Estimated cost of the coordinator's calls by kind (history read, output written)."""
    reading, writing = defaultdict(float), defaultdict(float)
    for log in logs:
        for call in log.calls:
            parts = call.costs()
            if not parts:
                continue
            tokens = {k: v / CHARS_PER_TOKEN for k, v in call.context.items()}
            total = max(sum(tokens.values()), call.history)
            for kind, amount in tokens.items():
                reading[kind] += parts[0] * amount / total if total else 0
            reading["rest"] += parts[0] * (1 - sum(tokens.values()) / total) if total else parts[0]
            made = sum(call.made.values())
            for kind, size in call.made.items():
                writing[kind] += parts[1] * size / made
            if not made:
                writing["text"] += parts[1]
        reading["compaction"] += sum(c[0] for c in log.compactions)
    return reading, writing


def turn_costs(logs: list) -> dict:
    """By what started a turn: [turns, calls, cost, turns with no action, their cost]."""
    out = defaultdict(lambda: [0, 0, 0.0, 0, 0.0])
    for log in logs:
        turns = defaultdict(list)
        for call in log.calls:
            turns[call.turn].append(call)
        for turn, calls in turns.items():
            row = out[log.turns.get(turn, "start")]
            cost = sum(c.cost() for c in calls)
            row[0] += 1
            row[1] += len(calls)
            row[2] += cost
            if not any(c.used_tool for c in calls):
                row[3] += 1
                row[4] += cost
    return out


def _sum(calls: list) -> str:
    total = [sum(getattr(c, a) for c in calls) for a in ("input", "read", "write_5m", "write_1h", "output")]
    return (f"{len(calls):>7} {total[0] / 1e6:>8.2f} {total[1] / 1e6:>9.1f} {(total[2] + total[3]) / 1e6:>8.1f} "
            f"{total[4] / 1e6:>8.2f}")


def table(sessions: list, now: float) -> list:
    mains = [s.main for s in sessions]
    workers = [w for s in sessions for w in s.workers]
    own = [c for log in mains for c in log.calls]
    theirs = [c for w in workers for c in w.log.calls]
    compact = sum(c[0] for log in mains for c in log.compactions)
    cost_own = sum(c.cost() for c in own) + compact
    cost_workers = sum(w.cost() for w in workers)
    everything = cost_own + cost_workers
    share = (lambda x: f"{100 * x / everything:5.1f}%") if everything else (lambda x: "    -")
    out = [f"Sessions read: {len(sessions)} ({', '.join(s.name[:8] for s in sessions)}); tokens in millions; "
           "cost ESTIMATED at list prices",
           f"{'who':<12} {'calls':>7} {'input':>8} {'cacheRead':>9} {'written':>8} {'output':>8} {'USD':>8} {'share':>6}",
           f"{'coordinator':<12} {_sum(own)} {cost_own:>8.0f} {share(cost_own)}",
           f"{'workers':<12} {_sum(theirs)} {cost_workers:>8.0f} {share(cost_workers)}",
           f"  of the coordinator, compactions (estimated, not recorded as calls): "
           f"{sum(len(log.compactions) for log in mains)}, {compact:.0f} USD",
           "ten largest workers (type, id, calls, estimated USD, share of all):"]
    for w in sorted(workers, key=Worker.cost, reverse=True)[:10]:
        out.append(f"  {w.name:<16} {w.agent[:7]} {len(w.log.calls):>6} {w.cost():>7.1f} {share(w.cost())}")
    if own:
        newest = max(own, key=lambda c: c.ts)
        out.append(f"history read per call of the coordinator: now {newest.history:,} tokens, "
                   f"average {sum(c.history for c in own) / len(own):,.0f}")
    unknown = Counter(c.model for c in own + theirs if c.costs() is None)
    if unknown:
        out.append("no price known (tokens counted, cost NOT): "
                   + ", ".join(f"{re.sub(r'[^A-Za-z0-9._-]', '', m)[:40]} {n} calls" for m, n in unknown.items()))
    bad = sum(log.bad_lines for log in mains) + sum(w.log.bad_lines for w in workers)
    if bad:
        out.append(f"lines that could not be read: {bad}")
    out.append(f"prices: {PRICE_SOURCE}")
    running = [w for w in workers if now - w.changed < QUIET_MINUTES * 60]
    large = bool(own) and max(own, key=lambda c: c.ts).history > HISTORY_LIMIT
    out.append(f"good moment for a new coordinator session: {'yes' if large and not running else 'no'} "
               f"(PROVISIONAL rule: history now over {HISTORY_LIMIT:,} tokens: {'yes' if large else 'no'}; worker files "
               f"changed in the last {QUIET_MINUTES} minutes: {len(running)})")
    return out


def by_token_type(calls: list) -> dict:
    """Estimated USD by what is paid for."""
    out = {"history read from the cache": 0.0, "history written to the cache": 0.0, "new input": 0.0, "output": 0.0}
    for call in calls:
        price = price_of(call.model, call.history)
        if price:
            p_in, p_5m, p_1h, p_read, p_out = price
            out["history read from the cache"] += call.read * p_read / 1e6
            out["history written to the cache"] += (call.write_5m * p_5m + call.write_1h * p_1h) / 1e6
            out["new input"] += call.input * p_in / 1e6
            out["output"] += call.output * p_out / 1e6
    return out


def start_part(logs: list) -> tuple[float, float] | None:
    """(median history at the first call of each log, estimated USD of reading that part again at every later call)."""
    firsts, cost = [], 0.0
    for log in logs:
        if not log.calls:
            continue
        first = log.calls[0].history
        firsts.append(first)
        for call in log.calls[1:]:
            price = price_of(call.model, call.history)
            if price:
                cost += min(first, call.read) * price[3] / 1e6
    return (statistics.median(firsts), cost) if firsts else None


def breakdown_table(sessions: list) -> list:
    logs = [s.main for s in sessions]
    reading, writing = breakdown(logs)
    total = sum(reading.values()) + sum(writing.values())
    out = ["", f"what the coordinator's cost goes on (ESTIMATED from lengths, {CHARS_PER_TOKEN:.0f} characters per token):",
           f"{'kind':<62} {'history':>7} {'output':>7} {'USD':>6} {'share':>6}"]
    labels = {**KINDS, "compaction": "making the summaries (compaction itself)"}
    for kind in sorted(labels, key=lambda k: -(reading.get(k, 0) + writing.get(k, 0))):
        cost = reading.get(kind, 0) + writing.get(kind, 0)
        if cost:
            out.append(f"{labels[kind]:<62} {reading.get(kind, 0):>7.1f} {writing.get(kind, 0):>7.1f} {cost:>6.1f} "
                       f"{100 * cost / total:>5.1f}%")
    own = [c for log in logs for c in log.calls]
    out.append("coordinator, by what is paid (USD): "
               + ", ".join(f"{name} {cost:.0f}" for name, cost in by_token_type(own).items()))
    theirs = [w.log for s in sessions for w in s.workers]
    for who, part in (("coordinator sessions", start_part(logs)), ("workers", start_part(theirs))):
        if part:
            out.append(f"{who}: median history at the first call {part[0]:,.0f} tokens; reading that start part again "
                       f"at every later call: {part[1]:.0f} USD")
    loaded = [c.context["instructions"] / CHARS_PER_TOKEN for c in own if c.context.get("instructions")]
    if loaded:
        out.append(f"instruction files in the history of a coordinator call: about {statistics.median(loaded):,.0f} tokens")
    out += ["", "by what started the turn (turns, calls, USD; of which turns with no tool used: turns, USD):"]
    for start, row in sorted(turn_costs(logs).items(), key=lambda p: -p[1][2]):
        out.append(f"  {TRIGGERS[start]:<56} {row[0]:>5} {row[1]:>6} {row[2]:>6.0f}   {row[3]:>5} {row[4]:>5.0f}")
    calls = sum(len(log.calls) for log in logs)
    if calls:
        history = [c.history for log in logs for c in log.calls]
        after = [x[2] for log in logs for x in log.compactions]
        out.append(f"history per call: median {statistics.median(history):,.0f}, largest {max(history):,}"
                   + (f"; median left by a compaction {statistics.median(after):,.0f}" if after else ""))
    return out


def sessions_folder(root: Path) -> Path:
    """Where Claude Code keeps the session files of the project at `root` (a worktree counts as its project)."""
    main = re.sub(r"/\.claude/worktrees/.*$", "", str(root.resolve()))
    return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", main)


def is_coordinator(path: Path, root: Path) -> bool:
    main = Path(re.sub(r"/\.claude/worktrees/.*$", "", str(root.resolve())))
    if (main / "tmpAI" / "coordinator" / path.stem).exists():
        return True
    needle = f"coordinator/{path.stem}"
    with path.open(encoding="utf-8", errors="replace") as handle:
        return any(needle in line and '"tool_use"' in line for line in handle)


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--session", action="append", default=[],
                        help="a session file or id (may be given more than once); default: the newest of this project")
    parser.add_argument("--coordinators", action="store_true",
                        help="every session that ran -coordinate and changed since --since, together")
    parser.add_argument("--since", default="", help="count only calls from this day on (YYYY-MM-DD)")
    parser.add_argument("--breakdown", action="store_true", help="also show what fills the coordinator's history")
    parser.add_argument("--sessions-dir", type=Path, default=None, help="the folder of the session files")
    parser.add_argument("--project-root", type=Path, default=Path("."), help="the project (default: here)")
    args = parser.parse_args(argv)
    if args.since and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.since):
        parser.error("--since is a day, YYYY-MM-DD")
    folder = args.sessions_dir or sessions_folder(args.project_root)
    files = sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    if args.session:
        chosen = []
        for name in args.session:
            path = Path(name) if Path(name).is_file() else folder / f"{name}.jsonl"
            if not path.is_file():
                print("No session file for one of the given sessions.", file=sys.stderr)
                return 1
            chosen.append(path)
    elif args.coordinators:
        start = time.mktime(time.strptime(args.since, "%Y-%m-%d")) if args.since else 0
        chosen = [p for p in files if p.stat().st_mtime >= start and is_coordinator(p, args.project_root)]
    else:
        chosen = files[-1:]
    if not chosen:
        print("No session file found.", file=sys.stderr)
        return 1
    seen: set = set()
    sessions = [read_session(path, args.since, seen) for path in chosen]
    print("\n".join(table(sessions, time.time()) + (breakdown_table(sessions) if args.breakdown else [])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
