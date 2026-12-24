> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/workflows/audit_exclusions.yaml`. Below is the old wording of the sections that changed; it is not a rule.

```yaml
# Updated: 2026-05-12

# Review this file at every major library update (Polars, Plotnine) and after

# any significant refactor.  Stale exclusions hide real problems.

# ── audit_parity_coverage.py ──────────────────────────────────────────────────

parity_coverage:

  # VizFactory components that are intentionally custom (not from plotnine).
  # These are registered via @register_plot_component but are SPARMVET-specific
  # and should NOT be treated as stale just because plotnine doesn't export them.
  custom_viz_components:
    - name: theme_dashboard
      reason: "SPARMVET-specific theme. Not a plotnine export — intentionally custom."
      review_trigger: "If theme_dashboard is ever upstreamed to plotnine."

    - name: theme_custom
      reason: "Generic user-overridable theme slot. Not a plotnine export."
      review_trigger: "If removed from viz_factory or if plotnine adds a same-named symbol."

    - name: name
      reason: >
        Meta-registration artefact in registry.py — @register_plot_component("name")
        is used internally by the registry dispatcher, not as a plotnine component.
      review_trigger: "If registry.py internals change the decorator pattern."

    - name: theme_publication
      reason: "Custom academic publication style theme — SPARMVET-specific, not a plotnine export."
      review_trigger: "If plotnine ever adds a same-named theme, or if this component is removed."

    - name: theme_legend_position
      reason: >
        Custom helper component that adjusts legend position via the theming layer.
        Not a plotnine theme but a SPARMVET convenience wrapper.
      review_trigger: "If plotnine adds a theme_legend_position export, or if component is removed."

  # Plotnine symbols that are registered but genuinely missing from the installed
  # version (renamed or removed upstream).  These are tracked here rather than
  # silently deleting the registrations so we can make an informed decision.
  known_stale_components:
    - name: annotate
      reason: "Was removed/renamed in plotnine. Registration kept for backwards compat until confirmed safe to remove."
      review_trigger: "Check plotnine changelog — confirm it is gone or find the new name."

    - name: facet_cols
      reason: "facet_cols/rows/labeller/margins/scales/space are plotnine internal helpers, not public API in 0.15.3."
      review_trigger: "Upgrade plotnine and re-check what's exported."

    - name: facet_rows
      reason: "See facet_cols above."
      review_trigger: "Same as facet_cols."

    - name: facet_labeller
      reason: "See facet_cols above."
      review_trigger: "Same as facet_cols."

    - name: facet_margins
      reason: "See facet_cols above."
      review_trigger: "Same as facet_cols."

    - name: facet_scales
      reason: "See facet_cols above."
      review_trigger: "Same as facet_cols."

    - name: facet_space
      reason: "See facet_cols above."
      review_trigger: "Same as facet_cols."

    - name: guide_direction
      reason: "guide_direction is a parameter value, not a top-level plotnine symbol in 0.15.3."
      review_trigger: "Upgrade plotnine and check guide API."

    - name: guide_label
      reason: "guide_label is internal in plotnine 0.15.3, not a public constructor."
      review_trigger: "Upgrade plotnine and check guide API."

    - name: guide_ncol
      reason: "guide_ncol is a parameter, not a top-level symbol in 0.15.3."
      review_trigger: "Upgrade plotnine and check guide API."

    - name: guide_none
      reason: "guide_none is not exported as a top-level symbol in plotnine 0.15.3."
      review_trigger: "Upgrade plotnine and re-check."

    - name: guide_nrow
      reason: "guide_nrow is a parameter, not a top-level symbol in 0.15.3."
      review_trigger: "Upgrade plotnine and check guide API."

    - name: guide_reverse
      reason: "guide_reverse is a parameter value, not a public symbol."
      review_trigger: "Upgrade plotnine and check guide API."

    - name: guide_title
      reason: "guide_title is internal in plotnine 0.15.3."
      review_trigger: "Upgrade plotnine and check guide API."

    - name: guides
      reason: "guides() is a plotnine function BUT not exported in dir(plotnine) in 0.15.3 — it is accessible via plotnine.guides. May be a detection gap."
      review_trigger: "Re-run with a newer plotnine; update PLOTNINE_SINGLES in the script if needed."

    - name: scale_color_viridis_c
      reason: "Renamed to scale_color_continuous_viridis in newer plotnine. Kept for backwards compat."
      review_trigger: "Remove after confirming no data analysis recipes use the old name."

    - name: scale_color_viridis_d
      reason: "Renamed to scale_color_discrete_viridis in newer plotnine."
      review_trigger: "Remove after confirming no data analysis recipes use the old name."

    - name: scale_fill_viridis_c
      reason: "Renamed to scale_fill_continuous_viridis in newer plotnine."
      review_trigger: "Remove after confirming no data analysis recipes use the old name."

    - name: scale_fill_viridis_d
      reason: "Renamed to scale_fill_discrete_viridis in newer plotnine."
      review_trigger: "Remove after confirming no data analysis recipes use the old name."

# ── audit_cross_lib.py ────────────────────────────────────────────────────────

# (KNOWN_VIOLATIONS is maintained inside the script itself for this audit,

# since it's a small set and changing it requires deliberate code review.

# Document the rationale here for cross-reference.)

cross_lib:
  known_violations:
    # transformer→ingestion: resolved 2026-05-11. The only import is inside
    # `if TYPE_CHECKING:` (consumes_typeonly: pattern). audit_cross_lib.py now
    # skips TYPE_CHECKING blocks — this entry is retained for documentation only.
    # blueprint_arch→utils: utils is TIER1_BASE, filtered in scan() before
    # reaching KNOWN_VIOLATIONS — always a dead entry, removed 2026-05-12.
```
