# engine: python-plotnine (sets the settings matplotlib draws with back to matplotlib's own defaults)
"""A style file of matplotlib on the computer does not change a figure (ADR-090: the same data and recipe give the same picture).

matplotlib reads, when it is first imported, one `matplotlibrc`: the one in the folder the program is started from, else the one the
variable MATPLOTLIBRC names, else the one in the user's matplotlib folder. plotnine's theme overrides the fonts and most looks while it
draws, but not, for example, how the figure is saved (background, transparency, margins, size). The plot engine therefore draws from
matplotlib's own defaults, which the recipe and its theme then change. A `backend:` line of the file changes a figure too (text is
measured by another renderer), so a backend that came from the file is replaced by `agg`, which draws into memory; a backend the program
or the variable MPLBACKEND chose stays. This is done once, when the library is imported, in this process only; no file is written.
Not reached: a figure that a program made before it imported the library keeps the backend the file named. The app draws with `agg` whatever
the file or MPLBACKEND says, because it chooses that backend at its start (`app/src/main.py`).

# @deps
# provides: function:use_matplotlib_defaults
# consumes: matplotlib.rcParams, matplotlib.rcParamsDefault
# consumed_by: libs/viz_factory/src/viz_factory/__init__.py
# doc: .claude/rules/rules_viz_factory.md, .claude/knowledge/architecture_decisions.md (ADR-090)
# @end_deps
"""
import os
import warnings

import matplotlib

# Not taken from matplotlib's defaults: the program that imports the library chooses these (a backend from a style file: see below).
KEPT_SETTINGS = frozenset({"backend", "backend_fallback", "interactive"})


def _backend_is_of_the_style_file() -> bool:
    """Whether the backend in force is the one the style file matplotlib read names (the file shipped with matplotlib names none)."""
    file = matplotlib.matplotlib_fname()
    if not os.path.isfile(file):
        return False
    named = dict.get(matplotlib.rc_params_from_file(file, use_default_template=False), "backend")
    # `dict.get`: asking the settings for the backend would make matplotlib choose one now
    return named is not None and named == dict.get(matplotlib.rcParams, "backend")


def use_matplotlib_defaults() -> None:
    """Put every setting of matplotlib back to matplotlib's own default; of `KEPT_SETTINGS`, only a backend that a style file named is replaced."""
    if _backend_is_of_the_style_file():
        matplotlib.rcParams["backend"] = "agg"
    # not `matplotlib.rcdefaults()`: it leaves `date.epoch` and `timezone` as a style file set them
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", matplotlib.MatplotlibDeprecationWarning)   # the defaults hold retired names too
        matplotlib.rcParams.update({name: value for name, value in matplotlib.rcParamsDefault.items() if name not in KEPT_SETTINGS})
