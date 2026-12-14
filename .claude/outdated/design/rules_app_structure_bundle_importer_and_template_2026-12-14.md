Replaced on 2026-12-14 by ADR-108 (live file: `.claude/rules/rules_app_structure.md`): the export holds the session and writes no audited recipe file (ADR-108, D-1292, D-1311; built ES-2 to ES-6).

Old wording (as it stood before 2026-12-14):

- │   ├── bundle_importer.py      # import_bundle() — reproducibility bundle import + 4-leg hash verification (ADR-097, #48).

- │
└── assets/                # Static/utility scripts (no Shiny).
    ├── normalize_data_analysis_recipe_fields.py
    └── report_template.qmd    # Quarto template for the export bundle's report.qmd.

- | Import a reproducibility bundle + per-leg hash verification (ADR-097, #48) | `app/modules/bundle_importer.py` (pure logic) / `app/handlers/export_handlers.py` (Import control in the Export panel) |
