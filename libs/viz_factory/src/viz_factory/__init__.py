from viz_factory.own_style import use_matplotlib_defaults

use_matplotlib_defaults()   # before anything draws: a `matplotlibrc` of the computer must not change a figure (own_style.py)

from viz_factory.geoms import __init__
from viz_factory.themes import __init__
from viz_factory.scales import __init__
from viz_factory.facets import __init__
from viz_factory.coords import __init__
from viz_factory.positions import __init__
from viz_factory.guides import __init__
from viz_factory import plotnine_parity  # noqa: F401  (the exact components: twins, parity, spellings)
from viz_factory import old_names  # noqa: F401  (the table old name -> new name, generated from the registry)
from viz_factory.viz_factory import VizFactory
from viz_factory import summaries  # noqa: F401  (the one-line summary of every component; after all components, D-1154)
