"""app/shared: the app-layer pieces that HOME and BLUEPRINT both use (D-1137; design round 2, sections 1.1 and 1.5; slice BP-S7).

Only the app layer may combine several libraries (Clear Lines, `rules_runtime_environment.md` section 4), so what both user spaces need and
that reads more than one library lives here: the catalogues of the registries (`catalogues.py`), the choice of the engine (`engines.py`),
whose fault a failure is (`failure_kind.py`) and the notices with a result id (`notices.py`).

Rule (`app/tests/test_import_boundary.py`, rule 2): nothing in this package imports `app.modules`, `app.handlers` or `app.src`, so it
cannot carry HOME into BLUEPRINT. It imports the libraries (and Shiny for the notices) only.
"""
