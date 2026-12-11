# --- Auto-Load Strategy ---
# We explicitly import the sub-packages here.
# Importing them executes their code, which triggers the @register_action decorators
# defined in base.py, safely populating the AVAILABLE_WRANGLING_ACTIONS dictionary
# at system boot-up.
from transformer.actions import polars_calls  # noqa: F401  (the polars_ actions, W6)
from transformer.actions import polars_aggregations  # noqa: F401  (the polars_ table aggregations)
from transformer.actions import polars_rows  # noqa: F401  (the polars_ actions of the group rows)
from transformer.actions import polars_time_joins  # noqa: F401  (rank, time and special joins)
from transformer.actions import modified  # noqa: F401  (the modif_ actions, W6)
from transformer.actions import composite  # noqa: F401  (the step_ actions, W6)
from transformer.actions import min_items  # noqa: F401  (min_items: parameters that must not be empty; after all schemas)
from transformer.actions import texts  # noqa: F401  (summaries and parameter help; after all schemas, D-1154)
