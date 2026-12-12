# Checklist: `.claude/design/plot_authoring_model.md` (293 lines, 11 sections)

Task CONSOL-PLOT-ENGINE (2026-12-12). Target document: `.claude/design/plot_config_cascade.md` ("PE"). This file was not named in the brief; it is the canonical plot model (ADR-083), so it was read and carried here. Source left unchanged (D-1258).

**Complete: yes.** The code and BLUEPRINT sides stay in this file until the BLUEPRINT document (planned) takes them.

| Element of the source (lines) | Where it went |
|---|---|
| 9-26 TL;DR; 27-57 why it exists (BLUEPRINT and HOME read plots differently) | The shared seam: PE 3.3 |
| 58-98 the canonical plot model: keys, the `_meta` carrier | PE 3.3 (keys from `utils.recipe_check.plot_keys`, `_meta` passes through) |
| 99-131 the shared seam, `normalise_plot_spec` and `serialise_plot_spec` | PE 3.3 (`plot_config_resolver.py:331`, `:383`) |
| 132-151 how BLUEPRINT works (the authoring side); 172-191 lossless round trip rules | Belongs to the BLUEPRINT document (planned); stays here |
| 152-171 how HOME works (and why the boundary holds) | `spaces/HOME.md` / PE 3.1 (HOME reads the resolved config only) |
| 192-237 `factory_id` and flat aesthetics, clean removal; 207 transition discipline; 224 what `normalise_plot_spec` still does after removal | PE 3.3. STALE in the source: it describes a legacy reader that remains; the code now raises `VisualizationError` (`plot_config_resolver.py:348`) |
| 238-254 the tier3 commit bug | Belongs to the BLUEPRINT document (planned); a bug record, fixed by this model |
| 255-275 task sequence (BP-PLOT-*) | Done or in `tasks.md`; not copied. Not verified item by item |
| 276-285 out of scope; 286-293 references | The ADR-036 citation is wrong (Built differs 11): corrected in PE |
