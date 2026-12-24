> Replaced on 2026-12-24 (D-1892) by the live text of `docs/UML/cross_cutting_concepts.md`. Below is the old wording of the sections that changed; it is not a rule.

## Flag-driven gating, never a name comparison (ADR-053)

Every UI or logic decision reads `bootloader.is_enabled(flag)`. Comparing the app features name
against a string (`if app_features in ("developer", "qa")`) is a protocol violation: it makes a
custom combination of flags invisible to the app. Checked by grep in the audit routine registry; the
`flag` tag in the UML model is checked against the real flag names by `audit_uml_model.py`.
