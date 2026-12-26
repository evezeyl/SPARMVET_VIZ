"""The app with figures whose drawing waits while a file exists (test helper, not a test).

Why: a test of what the page shows DURING a drawing must hold the drawing for as long as it looks, not hope that a figure is slow enough. This starts the real
app (`run_app`), with one change in this process only: the checked draw of a plot (`CheckedPlot.draw`) waits, as long as a large figure takes, while
the file named by SPARMVET_TEST_DRAW_HOLD exists. It gives up after `LIMIT_S` so that a broken test never leaves a blocked app. The app itself has no switch.

Usage: SPARMVET_TEST_DRAW_HOLD=<file> python -m app.tests.slow_figure_app --port <port>
"""
import argparse
import os
import time
from pathlib import Path

from shiny import run_app

from viz_factory import checked_plot

HOLD_ENV = "SPARMVET_TEST_DRAW_HOLD"
LIMIT_S = 180


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, required=True, help="port on 127.0.0.1")
    args = parser.parse_args()
    hold = Path(os.environ[HOLD_ENV])
    real_draw = checked_plot.CheckedPlot.draw

    def held_draw(self, *a, **k):
        stop_at = time.monotonic() + LIMIT_S
        while hold.exists() and time.monotonic() < stop_at:
            time.sleep(0.1)
        return real_draw(self, *a, **k)

    checked_plot.CheckedPlot.draw = held_draw
    run_app("app.src.main:app", host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
