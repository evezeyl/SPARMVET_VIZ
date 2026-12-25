> Replaced on 2026-12-24 in `.claude/rules/rules_css_style_spec.md` (D-1892): these sentences and examples did not agree with the code. The live file is right; nothing here is a rule.

---

| Comparison reference badge | `#fff3cd` bg / `#856404` text / `#ffbc00` border | "REFERENCE" label chip in comparison theater |
| Reference pane bg | `#f8f9fa` | Comparison reference column background |

---

These two values are used **exclusively** for dark-mode code-display blocks in the BLUEPRINT screen: the YAML escape hatch read-only `<pre>`, the YAML editable `<textarea>`, and the action help docstring block. They are intentional (code-editor aesthetic — Catppuccin Mocha base) and must **not** be reused in any other context.

---

**Do not replace these** with palette-neutral greys — a code block that looks like a panel loses its "this is code" signal.

---

| Panel / card | `8px` | `.spv-panel`, theater `.card`, view-title-banner, `.bp-agent-container` |

---

| Round spinner | `50%` | `.bp-agent-status-banner .spinner` |

---

| Control buttons (compact) | `28px` | `.control-btn` header area |

---

`#step_try` (Try), `#btn_ingest`, `#restore_session`, `#btn_apply_gallery_filters`

---

When building any panel that shows a message history (e.g. Blueprint Agent chat):

---

The white pill bar at the top of the Home Theater (holds tier toggle radio buttons).

---

Two side-by-side panels in comparison mode.

| Pane | bg | border | radius | padding |
|---|---|---|---|---|
| Reference (left, read-only) | `#f8f9fa` | `1px solid #dee2e6` | `6px` | `6px` |
| Active (right, T3 sandbox) | `#ffffff` | `1px solid #dee2e6` | `6px` | `6px` |

Reference pane has subtle inset shadow: `box-shadow: inset 0 0 10px rgba(0,0,0,0.02)`.

Classes: `.reference-pane`, `.active-pane`

---

what is built from the chosen place has a 4 px outline `#345beb` (the chosen place `#1a1a1a`, 5 px); the dot beside a list line follows (4 px `#1a1a1a` chosen, 3 px `#345beb` built)

---

the drag handles reuse the grip of section 12 (4 x 40 px `#6c757d`, `#345beb` on hover and focus)

---

("source file, read-only", "figure, read-only", "lineage not followed YET", "not a place")

---

Built status: NOT built (task LINEAGE-NAMING-SPACING-1; not verified in code in this pass).

---

`#central_theater_tabs.card.navset-card-tab` — borderless, full-height, fills viewport.

```
border: none | radius: 0 | box-shadow: none | height: calc(100vh - 4px)
```

The `card-body` inside is `overflow-y: auto` to allow scrolling within the theater.
