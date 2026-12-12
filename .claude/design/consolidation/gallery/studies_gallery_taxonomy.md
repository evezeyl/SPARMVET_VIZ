# Checklist: `.claude/design/studies/scratch_records_2026-11/panel/gallery_taxonomy/` (five files, 511 lines)

**Complete: yes, element by element.** Method: every line read of BRIEF.md (37), TABLE_FOR_THE_OWNER.md (186), data_scientist.md (106), statistician.md (90), user_new_to_data_science.md (92). `data_scientist_scratch/derive.py` and `statistician_scratch/cmp.py` are crude one-time derivation scripts (RUN numbers 17 / 12 of 34 differ); not read line by line, history only. The ledger was grepped for each number.

**Overall state of the study:** a study of 2026-11-21 ordered by D-0404 ("the taxonomy fields should be reviewed by our agents"). It PROPOSES; nothing in it is decided except what the ledger says. D-0830 (Eve: "A after the demo": read the study and decide the axes after the demo) and D-0831 (Chart type words after the axes decision) were decided. D-0892 (2026-12-01) then says the data science and statistician panels choose the axes and chart types (the coordinator's reading: each changed picture is still shown to her; timing relative to D-0830 "to be confirmed by Eve"). D-0903 (2026-12-01) added three tag values (pattern "2 Categorical", show "comparison" x2 examples). **As built today** (`libs/utils/src/utils/recipe_spec.yaml:341-342`): `gallery.axes: [family, pattern, difficulty, show, sample_size]` typed, plus `geom` derived; NO Chart type axis in the spec yet (grep finds none). Tasks: GALLERY-TAXONOMY-REVIEW (this study, wave 2 waits for her reading), GALLERY-CHART-TYPE-AXIS, GALLERY-AXES-STUDY-1 and GALLERY-CHART-TYPE-1 (built on branch `task/gallery-review`, pictures not applied), GALLERY-TAXONOMY-ONE-SOURCE, GALLERY-TAG-CHECKS, GALLERY-FILTER-TERM-MEANINGS (`.claude/tasks/tasks.md` about lines 782 and 1060-1073).

## A. DECIDED / PROPOSED / HISTORY: the decisive table

| Item | State | Evidence |
|---|---|---|
| Six axes today: family, pattern, difficulty, show, sample_size typed; geom derived | DECIDED earlier (D-0034 `taxonomy` on the plot entry, required in the gallery profile; D-0039 DEC47/48); built | spec yaml 341-342; `rules_gallery_standards.md` section 2 |
| geom filter lists ALL geom and stat layers, derived, nothing typed; name of filter says what it is | DECIDED D-0398 (1). Built state not verified here (study says "20 words today, 23 when all layers listed") | D-0398 |
| New typed axis "Chart type": plain words, several values per example, closed list in the spec with a one-line meaning, format version unchanged | DECIDED D-0398 (2). NOT built (no field in the spec); words and values OPEN (D-0831: after the axes decision) | D-0398, D-0831; task GALLERY-CHART-TYPE-AXIS, GALLERY-CHART-TYPE-1 |
| Words and meanings live in the recipe spec; cheatsheet and docs and later in-app help generated; a test fails if a generated file differs | DECIDED D-0399; build status: cheatsheet still hand-written (the study says read by no code); task GALLERY-TAXONOMY-ONE-SOURCE | D-0399 |
| Three typed tags checked against recipe and data: pattern (mapped columns and declared types), sample size (real rows, per group when grouped), difficulty (number of geom layers); tags stay typed | DECIDED D-0402; counting rules PROPOSED to her first, then built | D-0402 |
| A mismatch is an ADVICE not an error; after the agentic review all advices go in one table for her | DECIDED D-0403 | D-0403 |
| Meaning of each filter term on hover or click of a small mark, not a visible line; from the spec; also in the documentation; must work on touch (click) | DECIDED D-0404 (option C) | D-0404; task GALLERY-FILTER-TERM-MEANINGS |
| Decide the axes after the demo | DECIDED D-0830 | D-0830 |
| Panels choose the axes and chart types; labels human readable (spaces, no underscores) | DECIDED D-0892 (timing vs D-0830 to confirm) | D-0892 |
| Added tag values: pattern "2 Categorical", show "comparison" | DECIDED D-0903 | D-0903. NOTE: the study (TABLE 4, data_scientist) says the word "comparison" does not exist in `show`; D-0903 added it: history in that respect |
| Examples kept as done, no revert; compute steps go in the recipe | DECIDED D-0900, D-0901 | ledger |
| 3 examples corrected first (heatmap_correlation, tile_simple, dumbbell); all 34 verified; a picture changes only after she saw it | DECIDED D-0401 (pass 2 after Chart type words) | D-0401, D-0732 |
| Names/headings: ui_label take words of the guidance heading; headings rewritten as descriptions | DECIDED D-0397 | brief line 25 |
| ui_label and info.label may differ, no check enforces equality | DECIDED D-0405 | ledger 439 |
| Everything else in the study (merge family+show into one "Question", derive pattern, drop difficulty, band sample size 10/30/100, "what my table looks like", "what is drawn", Panels axis, rows/smallest group, Ranking dropped, geom collapsed under "Advanced") | PROPOSED by three viewpoints, NOT decided; not built. Decision window: D-0830/D-0892 (open) | TABLE 8 |

## B. Line-by-line

### BRIEF.md (37 lines)
| Line(s) | Element | Disposition |
|---|---|---|
| 1-7 | Order of the study; her words on chart names (geom_ names must stay; a statistician must find "line chart, QQ plot, dumbbell, violin"); build nothing | GALLERY section 3 (rationale); history: the order itself |
| 9-12 | Her standing rules: judge on merit; label RUN/READ/REASONED; tool informs, user chooses | evidence or history only (generic rules, in agent_principles and decision_compliance) |
| 14-15 | Purpose of the taxonomy; 34 examples; three user kinds (scientist new to data science, statistician, plotnine/ggplot2 user) | GALLERY section 3 (what the taxonomy is for); section 5 |
| 17-22 | Where the axes are: `recipe_spec.yaml` gallery section; cheatsheet `assets/gallery_data/TAXONOMY_CHEATSHEET.md` read by no code; filter `gallery_listing.py`, `gallery_viewer.py`; verification tag tables | GALLERY section 3 and 10 (code modules) |
| 24-25 | Decisions so far D-0397, D-0398, D-0399, D-0402, D-0403, D-0404 | DECIDED as in table A |
| 27-34 | The question (cover axes, overlaps, missing axes, typed vs derived, multi-value filter, concrete proposal) | history: the questions, answered by the study; the list of "Not decided" items goes to GALLERY section 13 |
| 36-37 | Output form (6-line summary, table, proposal, "To decide first", "Not verified") | history (process) |

### TABLE_FOR_THE_OWNER.md (186 lines)
| Line(s) | Element | Disposition |
|---|---|---|
| 1-12 | Status: study, nothing decided; statistician text written by the data scientist agent (no statistician agent existed); RUN scripts re-run; named classifications (Data-to-Viz, FT Visual Vocabulary, Wilkinson) not looked up | history only: evidence-quality statement; keep one line in section 13 "the study's statistician was not independent" |
| 14-25 | The taxonomy today with counts per value of the 34 examples: family Distribution 10, Correlation 7, Comparison 6, Evolution 5, Ranking 4, Part-to-Whole 2; pattern 10 phrases (14, 6, 3, 2, 2, 2, 2, 1, 1, 1); difficulty Intermediate 17, Simple 14, Advanced 3; geom 20 words (23 with all layers); show distribution 10, relationship 7, trend 5, ranking 4, proportion 3, frequency 2, change 1, uncertainty 1, normality 1; sample_size medium+ 15, any 13, individual points 5, large 1 | history: counts of 2026-11-21, changed by D-0900/D-0903 and the text review; GALLERY section 3 gets the allowed words from the spec, not these counts |
| 27 | Filter rule: inside an axis ticked values mean "either", across axes "both", an axis with nothing ticked does not filter (`gallery_listing.py:81-96`) | GALLERY section 5; DECIDED-as-built (D-0368, code comment `gallery_handlers.py:200-204` per gallery_check F7); the statement for the user "no tick = no filter" is not an explicit decision (see F7) |
| 29-45 | THE TABLE: per axis problem and proposal (family mixes question/time/shape; show duplicates family; pattern disagrees with recipe in 17 or 12 of 34; difficulty measures nothing fixed (tier1 steps empty in all 34); sample_size mixes requirement and data property and counts whole table; geom "Primary Geom" name no longer true; new chart type; panels; data shape; question; rows and smallest group) | PROPOSED, not decided: GALLERY section 13 (open for Eve) and 12 (waiting on D-0830/D-0892). The facts (examples with same picture under two families, `boxplot_simple` Distribution vs `boxplot_faceted` Comparison; point_simple "2 Numeric" with String `date`) are evidence: history for section 14 only if still true |
| 47-59 | Where the three viewpoints agree (merge family+show; Ranking not a question; pattern should be derived; difficulty measures nothing; sample size mixes two things; keep geom derived all layers and typed chart type; panels derived; data shape missing; multi-value counts add up to more than 34) | PROPOSED; the last item (the user must be told) is a screen-text requirement for GALLERY section 5 as a PROPOSED text (no decision) |
| 61-76 | Where they differ (question list: DS 6 words incl. "Show a grid of values", ST 5 words, US 5 words; "Distribution" vs "spread"; drop Ranking; difficulty; sample size bands 10/30/100 are the statistician's own convention, REASONED, not looked up; "what my table looks like" 2 values vs "what is drawn" 3 values; filter order; derived n; the 6 example disagreements, e.g. point_simple "Relate" vs "Change over time", tile_simple) | OPEN: GALLERY section 13; the panels of D-0892 are to choose |
| 78-93 | One combined proposal in 8 filters (My question; What my table looks like; Chart type; Panels; Layers drawn; Group size; What it takes to build; Columns used); one sentence each filter must say (examples appear under every word that fits, counts add past 34, ticks within a filter "either", across filters "both", no word is "the main one", an example with no value on an axis disappears when every box is ticked) | PROPOSED, not decided. The filter-explanation sentence is a candidate screen text for section 5 once decided |
| 95-96 (the "one sentence" paragraph) | see above | as above |
| 97-143 (section 6: the 34 examples under the proposal; the key; "VERIF" flag marks 18 verified-wrong; D-0401 first-pass three) | Per-example proposed values (question, shape, chart type, panels, layers, rows, smallest group, band) | scratch: a one-time proposal table, kept as a pointer; the layer lists and row counts are RUN facts of 2026-11-21 and may be stale after the text review and D-0900-D-0921 changes |
| 138 | Check: under the statistician's bands violin_boxplot (10 per species), violin_faceted (2 to 12), boxplot_* (2 to 14) fall below their band; hidden today by "medium+" | evidence: a finding about the examples; GALLERY section 6 (content review) should note it; depends on the corrections D-0919/D-0921 (violins trimmed, lollipop and box changed) |
| 140-152 (section 7: what it would change) | The places to change: 34 recipes' `taxonomy`, spec `gallery.axes/terms/display`, cheatsheet generated, checker `recipe_check.py:1250-1283` (one string per axis, a list needs a type check), `FILTER_AXES` second hand-written list at `gallery_listing.py:73` (must be read from the spec: silently does nothing for a missing axis), tag strip `libs/viz_gallery/src/viz_gallery/taxonomy.py:84` prints one value per axis, `gallery_index.json` pivot `by_<axis>` (writer not found by the study), screen `gallery_viewer.py` | GALLERY section 10 (code modules) and 14 ("built differs"): FILTER_AXES second list is a duplication to check; ONE-SOURCE rule D-0399 |
| 154-157 | Order of work "if she agrees": taxonomy decisions, spec text (words, meanings, counting rules D-0402), checker and filter code, generated docs, then the 34 recipes in the same pass as content corrections (D-0401 "each example written once") | GALLERY section 12 (planned): order rests on D-0399, D-0401, D-0404 (decided); the numbered order is the agent's reading |
| 159-172 (section 8: To decide, ranked) 9 questions | 1 merge family+show; 2 pattern typed or derived; 3 "what my table looks like" and values; 4 sample size; 5 difficulty; 6 one main chart-type word or no order (D-0398 does not say; the draft says no order); 7 chart types flat or under question headings; 8 question words (5 or 6, "grid", "Distribution" vs "spread"); 9 geom filter collapsed or shown | OPEN: GALLERY section 13, to be answered (by Eve) or chosen by the panels (D-0892) |
| 174-186 (section 9: Not verified) | pictures not looked at; data shape of bubble/connected_scatter/scatter_smooth/tile_simple reasoned only; derivation numbers crude; thresholds 10/30/100 not looked up; classification names not looked up; plotnine stacking default not run; index writer and other readers not read; the screen not looked at | history: limits of the study; section 13 keeps "bands not looked up" |

### data_scientist.md (106 lines)
| Line(s) | Element | Disposition |
|---|---|---|
| 1-11 | Summary: derive what the recipe states; replace pattern; merge family+show into "Question"; difficulty measures nothing; sample size split; keep geom derived, add Panels, typed Chart type | PROPOSED (viewpoint 1) |
| 13-24 | Table of axes (family mixed; show overlaps 4 times, frequency/normality are statistics, change has one example (dumbbell), connected_scatter trend vs Correlation; pattern RUN 17 of 34; difficulty RUN layers 1 or 2, steps 0 in all 34; sample_size "any" rows 4 to 25 (summarised data); geom 11 examples have 2 layers; chart type 24 words 13 unknown; panels 4 of 34) | PROPOSED; evidence facts as of 2026-11-21 |
| 26-36 | Proposal in full: axes Question (typed, 6 words incl. grid), Chart type (typed 1 to 3), Geom/stat layers (derived, all), Data shape (typed 2 values), Panels (derived), Layers count (derived), Columns used (derived), Rows (derived); dropped family, show, pattern, difficulty, sample_size | PROPOSED, not decided |
| 38-76 | Per-example values for Question, Data shape, Panels, Layers; notes (tile_simple overdraw, bubble/connected_scatter/scatter_smooth shapes REASONED) | scratch: one-time table |
| 78-79 | Cost list | history (same as TABLE 7) |
| 81-87 | Typed vs derived and how typed ones are checked (Question: membership + advice; Chart type: layer presence except Dumbbell, Lollipop, Ridgeline; Data shape: contradiction rule with computing layers histogram/boxplot/violin/ecdf/density/bar vs "already summarised", and col/pointrange with ymin/ymax vs "raw"); naming: plotnine/ggplot2 call these layers, `geom_` is the function, `stat_` the computation; position and coord_flip are not layers | PROPOSED; the check rules would fall under D-0402/D-0403 (advice). GALLERY section 3 once chosen |
| 89-90 | What the user must be told for a multi-value filter | as TABLE 95 |
| 92-98 | To decide first (6 items) | OPEN section 13 |
| 100-106 | Not verified | history |

### statistician.md (90 lines)
| Line(s) | Element | Disposition |
|---|---|---|
| 1-3 | Note: no separate statistician agent; evidence labels; named classifications not looked up | history; (the panel-statistician agent exists now in the agent list: a later statistician viewpoint would be independent) |
| 5-11 | Summary: classify by question, variables, observation vs summary drawn; family follows question; pattern derivable (RUN 22 agree, 12 differ); sample size most error-prone; difficulty measures three things; missing "what is drawn" | PROPOSED (viewpoint 2) |
| 13-22 | Table (Ranking is an ordering not a question; tile_simple, point_simple, point_faceted tagged Correlation with no relation drawn; show 6 of 9 repeat family; sample_size thresholds in cheatsheet n >= ~50, >= 500; chart type checker; "what is drawn" 3 values) | PROPOSED; evidence |
| 24-33 | Proposal: six axes: Question (typed 1-2 values: Compare groups, Distribution, Relationship, Composition, Change over time), Chart type, What is drawn (derived), Variables (derived), Observations needed per group (typed band any/10+/30+/100+ checked against smallest group; thresholds REASONED: box 5 to 10, violin or Q-Q about 30, histogram 100+, 2D bins hundreds), Preparation (none / summarise first / compute a column) | PROPOSED; the band numbers are the statistician's own convention, "the owner would set them"; OPEN |
| 35-73 | Per-example table (Question, Drawn, Min per group, Panels); tile_simple MISMATCH; violin_boxplot, violin_faceted, boxplot_* would show an advice (below band) | scratch: one-time table; the advice-below-band statement is a finding (section 6 content note) |
| 75-76 | Filter text: union within, intersection across, an example with two values appears under both, the first value is not a rank, "Select all" ticked means no filter on that axis | PROPOSED screen text; "Select all = no filter" is as built (gallery_check F7, `gallery_handlers.py:200-204`) |
| 78-83 | To decide first (5 items) | OPEN section 13 |
| 85-90 | Not verified | history |

### user_new_to_data_science.md (92 lines)
| Line(s) | Element | Disposition |
|---|---|---|
| 1-10 | Summary: this user uses none of the six axes without help; cannot tell "Family (Purpose)" from "What it Shows" (`recipe_spec.yaml:209-213`); proposes three filters My question / What my table looks like / Chart type plus hidden Layers (geom) and Panels; drops Sample Size and Difficulty as filters (content moves to the example text); "Primary Geom" is jargon | PROPOSED (viewpoint 3); a good statement of the PURPOSE of the screen for GALLERY section 5 (user view) |
| 12-20 | Table by axis: what the user would tick wrongly (Evolution is a biology word; boxplot_simple Distribution vs jitter_strip Comparison; ten patterns cannot be mapped to the MIC table; difficulty cheatsheet mixes layers/preparation/specialised geoms (`TAXONOMY_CHEATSHEET.md:49-51`); "Frequency" vs "distribution" trap; "medium+" never explained) | PROPOSED; evidence |
| 22-40 | The proposed filters with one-line meanings (hover text, D-0404 "Option C" form): Compare groups, See how values are spread, Follow over time, Relate two measurements, Show parts of a whole; Ranking and uncertainty folded; "What my table looks like": One row per measurement / Already summarised; tag "Needs a summary step first"; Chart type with "also called" on hover; order on screen; two cautions (examples appear under every question they answer; "Already summarised": the chart will not compute anything, "wrong numbers in, wrong picture out") | PROPOSED words (not decided; D-0892 gives the choice to the panels). The mechanism (hover or click mark, spec-held meaning) is DECIDED (D-0404, D-0399) |
| 42-80 | 34 examples under the proposal (Q, T); not checked against data | scratch |
| 82-83 | Cost and gain | history |
| 85-92 | To decide first (4) and Not verified | OPEN section 13 / history |

### The *_scratch folders
| Item | Disposition |
|---|---|
| `data_scientist_scratch/derive.py`, `statistician_scratch/cmp.py` | scratch: derivation scripts that produced "17 of 34" and "12 of 34 / 22 agree"; not needed once the rule for pattern is decided or dropped |

## C. Conflicts and open points
1. CONFLICT (timing): D-0830 "decide the axes after the demo (A: read the study and decide)" vs D-0892 "the data science and statistician panels choose the axes and chart types" (its own field: "Timing relative to D-0830 is to be confirmed by Eve"). Not resolved in the ledger. The demo is past (2026-12-12); no ledger line says who decides now.
2. CONFLICT (fact): the study (TABLE line 36; data_scientist verification) says the word "comparison" does not exist in `show`; D-0903 (2026-12-01) decided to add "comparison" (bar_grouped, tile_simple) and "2 Categorical". The study's per-axis counts are out of date.
3. Internal contradiction of the data scientist text (TABLE line 65): Question "one value" but its own table gives two values to bar_simple, connected_scatter, jitter_strip, stacked_area: not settled.
4. D-0404 hover/click mark: build status not verified here (task GALLERY-FILTER-TERM-MEANINGS still listed unchecked).
