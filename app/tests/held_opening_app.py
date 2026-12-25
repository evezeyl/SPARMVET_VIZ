"""The app with an opening that stays open until the test releases it (test helper, not a test).

Why: a test of what the page shows DURING an opening must hold the opening for as long as it looks, not hope that a real opening is slow enough. This starts the
real app in the same way (`run_app`), with one change in this process only: `run_opening` waits, blocking the server as a long build does, until the file named
by SPARMVET_TEST_OPENING_GATE exists, then runs as it is. It gives up after `LIMIT_S` so that a broken test never leaves a blocked app. The app itself has no switch.

Usage: SPARMVET_TEST_OPENING_GATE=<file> python -m app.tests.held_opening_app --port <port>
"""
import argparse
import os
import time
from pathlib import Path

from shiny import run_app

from app.modules import opening_build

GATE_ENV = "SPARMVET_TEST_OPENING_GATE"
HELD_LINE = "[test] the opening is held"
LIMIT_S = 180


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, required=True, help="port on 127.0.0.1")
    args = parser.parse_args()
    gate = Path(os.environ[GATE_ENV])
    real_run_opening = opening_build.run_opening

    def held_run_opening(*a, **k):
        print(HELD_LINE, flush=True)
        stop_at = time.monotonic() + LIMIT_S
        while not gate.exists() and time.monotonic() < stop_at:
            time.sleep(0.1)
        return real_run_opening(*a, **k)

    opening_build.run_opening = held_run_opening      # before the app is imported: its handler takes the name at import
    run_app("app.src.main:app", host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
