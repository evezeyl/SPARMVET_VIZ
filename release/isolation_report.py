"""Say where this release gets its Python code from (D-1081): the import path, the file each library is loaded from, the version of every installed package.

`python -I -X utf8 launch.py --isolation-report` prints it as one line (`ISOLATION_REPORT {json}`) after launch.py has set up the folders exactly as for a start, and stops.
The smoke tests of the release read it and fail when a path or a library comes from outside the release (a user site-packages, a PYTHONPATH of the computer, a checkout of
the repository). A person can run it too, to see for themselves that nothing of the computer is used.
"""
from __future__ import annotations

import importlib
import importlib.metadata
import json
import os
import re
import shutil
import sys

# The libraries the app imports at start or to draw: where each is loaded from is the question. The release's own packages are the first five.
MODULES = ["app", "utils", "transformer", "viz_factory", "blueprint_arch", "ingestion", "connector", "viz_gallery",
           "shiny", "starlette", "uvicorn", "polars", "plotnine", "matplotlib", "pandas", "numpy", "PIL", "yaml", "mizani", "scipy", "statsmodels"]


def normalise(name: str) -> str:
    """The PEP 503 form of a distribution name (runs of - _ . become one -, lower case): the one form every comparison with uv.lock uses."""
    return re.sub(r"[-_.]+", "-", name).lower()


def collect() -> dict:
    modules = {}
    for name in MODULES:
        try:
            module = importlib.import_module(name)
        except Exception as error:                              # a library the release does not ship is not an error here; one that fails to import is told
            modules[name] = {"error": f"{type(error).__name__}: {error}"[:200]}
            continue
        modules[name] = {"file": str(getattr(module, "__file__", None) or list(getattr(module, "__path__", [""]))[0]), "version": getattr(module, "__version__", None)}
    distributions = {}
    for dist in importlib.metadata.distributions():
        name = dist.metadata["Name"]
        if name:
            distributions[normalise(name)] = dist.version
    return {
        "executable": sys.executable,
        "prefix": sys.prefix,
        "base_prefix": sys.base_prefix,
        "flags": {"isolated": sys.flags.isolated, "no_user_site": sys.flags.no_user_site, "ignore_environment": sys.flags.ignore_environment, "utf8_mode": sys.flags.utf8_mode},
        "pythonpath_env": os.environ.get("PYTHONPATH", ""),
        "sys_path": [str(p) for p in sys.path],
        "modules": modules,
        "distributions": distributions,
        "quarto": shutil.which("quarto"),
        # the LaTeX of the PDF report: the first lualatex on the PATH must be the one in the release (tinytex/), and no TeX variable of the computer may be left
        "lualatex": shutil.which("lualatex"),
        # the browser Quarto draws the diagram of the PDF and Word reports with (D-1106): QUARTO_CHROMIUM must name the one in the release, and nothing else may be asked for
        "chromium": {name: os.environ.get(name) for name in ("QUARTO_CHROMIUM", "SPARMVET_CHROMIUM", "CHROME_PATH", "PUPPETEER_EXECUTABLE_PATH")},
        "tex_environment": {name: os.environ[name] for name in sorted(os.environ) if name.startswith("TEXMF") or name in ("TEXINPUTS", "TEXFORMATS", "OSFONTDIR", "SPARMVET_TINYTEX")},
    }


def line() -> str:
    return "ISOLATION_REPORT " + json.dumps(collect(), sort_keys=True)
