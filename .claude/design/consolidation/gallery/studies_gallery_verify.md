# Checklist: `.claude/design/studies/scratch_records_2026-11/panel/gallery_verify/` (helper C)

**Complete: yes, element by element.** Every line of every file read in chunks (BRIEF.md 22, SOURCES_CHECK.md 57, TABLE_FOR_THE_OWNER.md 465, data_scientist_1.md 259, data_scientist_2.md 246, statistician.md 239, user_new_to_data_science.md 60, `statistician_scratch/a.py` 27, two `example_meta.md` 23 and 19 lines). Nothing was run. The folder is the one-time critical verification of the 34 Gallery examples of 2026-11-21 (D-0401). The source is NOT edited here.

Ledger lines checked (grep of `.claude/knowledge/decision_ledger.md`, none in "Superseded lines"): D-0397 to D-0404, D-0401, D-0693, D-0732, D-0830, D-0831, D-0892, D-0895, D-0900, D-0901, D-0919, D-0921.

**Disposition key.** G6 = GALLERY section 6 (Examples: content, verification, data, text review, picture rule). G3 = taxonomy. G7 = previews and picture key. G12 = planned/waiting. G13 = open for Eve. G14 = built differs. "Evidence" = per-example finding, kept as a table row, not a design rule.

## Method and rules the page needs (from all files; stated once here)

| Element | Where in source | Disposition and state |
|---|---|---|
| Owner's order: every one of the 34 examples verified critically (mapping, layers, column types, data, what the plot teaches, text); data scientist, user new to data science and a statistician take part; one or two passes left to the coordinator | BRIEF 3-6; D-0401 | G6, DECIDED D-0401. One pass was chosen later in practice (see D-0732, D-0892, D-0900) |
| The verification pass changes NOTHING (no recipe, data, text, picture); a picture changes only after she has seen it | BRIEF 6; TABLE 3, 12, 430 | G6 rule, DECIDED D-0401 (and restated D-0732: before/after pictures, her yes per example) |
| Evidence labels: RUN (executed), READ (file:line), SEEN (picture looked at), REASONED; every verification ends with "Not verified" | BRIEF 9, 22; all reports | G6 (what a verification must say it read or ran), DECIDED D-0401 evidence rule |
| Standing rules for the viewpoints: judge an option on merit ("it reopens a decision" is information only), science transparent, tool informs and the user chooses, no half fixes, plain short sentences, name the example in every finding, "Suggestion:" before a remedy | BRIEF 9-12 | G6 method; agent rules (principles), not new decisions |
| Scratch and running rules: read-only checks with `./.venv/bin/python`, scratch only under `tmpAI/panel/gallery_verify/<name>_scratch/`, draw an example with `app.modules.gallery_examples.render_example` via `assets/scripts/gallery_previews.py --out` (never into `assets/gallery_data/`), load below 10, no test suites | BRIEF 18-19 | scratch: method detail of a one-time review, kept as a one-line pointer; the redraw-compare mode itself is G7 (D-0400) |
| Report form: full text saved by a redirect, plus a summary table; ends with "Not verified" | BRIEF 21-22 | scratch: method detail |
| Earlier flags F1 to F9 (draft `tmpAI/panel/gallery_study/Q1_...`, `Q2_...`) are to be CHECKED, not trusted; names, headings, chart types and picture key already decided in D-0397 to D-0400, not the subject, except where content makes a name wrong | BRIEF 16 | G6 history; the drafts themselves are not in this folder (not read) |
| Claims about biology, EUCAST and statistics are VERIFIED by sources read and by runs, not inferred (rule) | SOURCES_CHECK 3-4; TABLE 435-438 | G6 rule, DECIDED D-0693 (M714-2). SOURCES_CHECK is the first application |
| A statistician agent does not exist: the "statistician" answers came from a data scientist agent briefed with the statistician's question; a second look of the same kind, not an independent person | TABLE 8; statistician.md 1 | G6 method limit; consequence: the statistics claims are still to be sourced (D-0693) |
| All 34 pictures redrawn by the app's own function are pixel-identical (0.000 percent) to the stored `preview_plot.png` (RUN by both data scientists); statistician and user looked at stored pictures only | TABLE 10; DS1 8; DS2 7 | G7 evidence; supports "picture equals current render" at 2026-11-21 |
| Order of a correction pass: (1) wait for her tag-rule answers, (2) text-only fixes (no picture), (3) recipe changes with new picture on current data, (4) corrections needing new data, (5) tag edits last, (6) every changed picture shown to her first; compare redraws against the approved picture | TABLE 413-430 | G6 order of corrections. State: PROPOSAL of the coordinator. Superseded in practice by D-0732 (corrections of the 18 first, then a second verification of what is not corrected), D-0892 (panels choose axes and chart types, labels human readable), D-0900 (examples kept as done, no revert), D-0901 (steps that compute go in the recipe, data fixes in the data file, titles short), D-0895 (built before the demo) |
| D-0830 (axes decided "after the demo") and D-0831 (Chart type words after the axes) | ledger 979-980 | superseded in timing by D-0895 (before the demo); read as timing only |
| Gallery needs, for the second verification: re-run the check on problems not corrected (all 34) | D-0732 | G12 / G6. State: DECIDED D-0732; whether done is not shown in this folder |
| Sources check is done ONLY for EUCAST and microbiology claims. NOT sourced: ISO 20776-1 two-fold dilution series, log-transform of MIC, cross-resistance reading, clonal spread claims, 95 percent CI of a linear fit, and the step_chart historical values | SOURCES_CHECK 51-57 | G13 (open claims). State: OPEN (verification rule D-0693 not fully met for these) |

## Tag rules left open by the verification (the page needs this list)

| Element | Source | Disposition and state |
|---|---|---|
| Three typed tags are checked against recipe and data: data pattern with mapped columns and declared types; sample size by real rows, per group when grouped; difficulty by number of geom layers. Family, show and guidance text are the author's judgement, checked as reasoning only; tags stay typed | D-0402 | G3, DECIDED D-0402 |
| A tag mismatch is an ADVICE (shown, example stays), not an error. After the review every advice goes in one table for her (this is TABLE section 5). Whether an advice later becomes an error is NOT decided | TABLE 266; D-0403 | G3, DECIDED D-0403; the "becomes an error" point OPEN |
| Exact counting rules and new pattern values must be PROPOSED to her first, written in the spec, then built | D-0402; TABLE 417 | G13, OPEN: not found decided in the ledger (grep of the ledger for sample size, difficulty, pattern word gave no later decision). Task GALLERY-TAG-CHECKS (tasks.md:1068) carries it |
| OPEN rule: sample size counts what (whole table, per group, per drawn element)? thresholds are "about 50 / 200 / 500", not exact; does `any` (aggregated) cover a raw table with few rows per cell (tile_simple)? | TABLE 365-367; DS1 10; DS2 190 | G13 real open question |
| OPEN rule: how a facet, a `stat_` layer, a default position, a flipped axis, a scale, the number of aesthetics, a computed column already in the file, "specialised geom" and a missing step count for difficulty; DS1 counted a facet as Intermediate (boxplot_faceted), DS2 did not (point_faceted, violin_faceted) | TABLE 369-375, 462; DS2 246 | G13 real open question |
| OPEN: pattern words that do not exist: count-only plot (bar_simple, 0 numeric), a date with number and category, a number used as a category (dumbbell year), three numbers and a category (bubble, error_bar), the matrix pattern defined as numeric while recipe types var1/var2 as text, year as number vs `1 Year` (scatter_smooth vs line_grouped) | TABLE 357-363 | G13 real open question |
| The word "small" (statistician) is not an allowed sample size word; `show` has `ranking` but no `comparison` (family has `Comparison`) | TABLE 368, 376; DS1 28 | G13 OPEN (vocabulary decision, D-0399 says words live in the spec) |
| The cheatsheet rules used: Simple = single geom, direct mapping, no wrangling; Intermediate = multiple geoms or position adjustments, may need pre-aggregation; Advanced = non-trivial wrangling, derived columns or specialised geoms; `any` = aggregated; `individual points` n < ~200; `medium+` n >= ~50; `large` n >= ~500 (`TAXONOMY_CHEATSHEET.md` 46-52, 74-80) | DS1 202-203; DS2 190; TABLE 266 | G3 (as built definitions; the cheatsheet is generated from the spec, D-0399). The rule "Simple = no wrangling" contradicts the finding "tile_simple needs a step and has none" |
| CONFLICT: the cheatsheet defines `3 Numeric (Matrix)` as "(e.g. var1, var2, value)", the recipe of heatmap_correlation types var1 and var2 as String | TABLE 279 | G13 conflict between a rule text and a recipe, OPEN |
| Family proposals (author's judgement, D-0402): bar_grouped, bar_simple Comparison or Part-to-Whole; tile_simple Comparison; bubble, point_simple, point_faceted, heatmap_correlation Correlation wrong; stacked_area show trend/change; step_chart show change; violin_faceted could be Distribution | TABLE 333-351 | G6 evidence, proposals only, not decided |
| The examples whose tags mismatch (counts by the coordinator): 14 pattern rows, 18 sample size rows, 14 difficulty rows; DS2 own count 5, 8, 6 | TABLE 329; DS2 246 | evidence |

## BRIEF.md (22 lines)

| Line(s) | Element | Disposition |
|---|---|---|
| 1-6 | Owner's words (M432), read as: all 34 verified critically with three viewpoints; changes nothing | G6, DECIDED D-0401 |
| 8-12 | Standing rules for the viewpoints | G6 method, agent rule |
| 14-15 | What an example holds (recipe, data, `example_meta.md`, `preview_plot.png`); Gallery shows picture, data sample, recipe text, guidance page; allowed tag words in `recipe_spec.yaml` about 187-215 | G2, G3 (as built). Check against current bundle rules (`rules_gallery_standards.md`) |
| 16 | Earlier flags and decided names | see method table above |
| 18-19 | Scratch and running rules | scratch pointer |
| 21-22 | What to return | scratch pointer |

## SOURCES_CHECK.md (57 lines)

| Line(s) | Element | Disposition and state |
|---|---|---|
| 1-4 | Date 2026-11-21 (file text); method: primary documents downloaded and read as text (pdftotext); nothing from memory | G6, rule D-0693. NOTE: the file says it applies D-0401; the sources-rule D-0693 is dated 2026-11-27, six days later. Not a conflict: the check anticipates the rule |
| 8-10 | Sources S1 (EUCAST Expected Resistant Phenotypes v1.2 2023), S2 (Intrinsic Resistance v3.3 2021, third-party copy), S3 (EUCAST Breakpoint Tables v16.1 valid 2026-06-24) with URLs | G6 (source list for the text review). Evidence, citable |
| 12 | How the E. faecalis row was read (rotated headings, x position, pdftotext -bbox) | scratch: method detail |
| 16-17 | Where example data are random or invented: common table `mic_value` uniform 0 to 127 (also freqpoly, ecdf, beeswarm_sina, qq_plot, violin_boxplot, error_bar, density_2d_bin: note the source lists these as using the common table, while DS1/DS2 say ecdf, freqpoly, beeswarm_sina, violin_boxplot, qq_plot hold real-looking doubling values; see CONFLICT below); `bar_grouped`, `step_chart` fixed numbers, origin not stated | G6 data. CONFLICT: SOURCES_CHECK 16 says the common table is random for freqpoly, ecdf, beeswarm_sina, qq_plot, violin_boxplot; TABLE 35 and DS1 11, DS2 126 say those five hold MIC values on doubling steps (RUN). The TABLE (later, with RUN) wins; SOURCES_CHECK line 16 is wrong for those five |
| 23 | Row 1, bar_grouped: E. faecalis x cephalosporins 0.0 is "unexpected": EUCAST S1 Table 4 row 4.7 lists R for cephalosporins (and ceftazidime); supported for E. faecalis; genus "enterococci" not checked (E. gallinarum, E. casseliflavus, E. faecium rows 4.8, 4.9 read the same) | evidence; state: verified by source (D-0693 met); example corrected? see TABLE row bar_grouped |
| 24 | Row 2: EUCAST abandoned the word "intrinsic resistance" in 2023; new term "Expected Resistant phenotype" (>90 percent of isolates) | G6 text rule: a page says "expected resistant phenotype". State: DECIDED as method by D-0693; applying it to texts is PROVISIONAL |
| 25 | Row 3: S3 Enterococcus sheet gives "-" (no breakpoint) for every cephalosporin; so the 0.0 is unexpected because of the expected resistant phenotype, not because of a breakpoint | evidence |
| 26 | Row 4, step_chart: title "EUCAST Breakpoint Changes Over Time" and one value per drug class do not match EUCAST v16.1 (per agent and organism group, two values S and R). Classes are only group headings | evidence; CONTRADICTED as presentation. State: corrected? see TABLE step_chart row |
| 27 | Row 5: the 0.125 to 1.0 mg/L values 2014 to 2023 not verified (old versions not read); some class values equal each other | OPEN, evidence (G13: are the step_chart values real or illustrative? answer needed in the text) |
| 28 | Row 6, ecdf: "reading off %S, %I, %R from breakpoints" needs per agent and species breakpoints; in v16.1 category I = "Susceptible, increased exposure" (S3 Notes 6) | G6 text rule (do not say intermediate), evidence |
| 29 | Row 7: pages call `mic_value` a MIC without saying invented; MIC to 127 mg/L unsupported | G6 rule candidate: a page says when data are invented; OPEN (not decided) |
| 30-35 | Rows 8-13: not verified: two-fold dilution (ISO 20776-1 named in S3, text not read), log transform of MIC (qq_plot), cross-resistance (density_2d_bin), clonal spread and antibiotic pressure (line_grouped), proportion statement, 95 percent CI of linear fit (scatter_smooth) | G13 OPEN claims (see method table) |
| 36-37 | Rows 14-15: "EUCAST publishes breakpoints per drug and species" and "S and R values, not one per class" supported by S3 | evidence, verified |
| 38 | Row 16: ECOFF defined in S3 note 11; no Gallery text uses it | evidence |
| 40 | Search of the 34 pages and recipes: no text names CLSI, ECOFF, an antibiotic or a species outside the data (E. coli, E. faecalis, K. pneumoniae, S. aureus, P. aeruginosa); "breakpoint" and "%S %I %R" only in ecdf and step_chart | evidence |
| 42-49 | Corrections this means for the table (six facts, not edits) | evidence; they update TABLE section 8 (E. faecalis claim now looked up; EUCAST per agent confirmed) |
| 51-57 | Not verified list (step_chart values, ISO 20776-1, real resistance rates, Enterobacterales rows attributed by position, S2 third-party copy) | G13 OPEN claims |

## TABLE_FOR_THE_OWNER.md (465 lines)

| Line(s) | Element | Disposition and state |
|---|---|---|
| 1-12 | Header: for her to read, nothing changed; 4 viewpoints; statistician = data scientist agent; RUN/READ/SEEN/REASONED | G6 method |
| 14-25 | Plain glossary (geom, facet, cell, bin, kernel, dodge, IQR, CI, ties, T3, tag) | evidence; candidate for in-app help words (D-0404 source in the spec). State: PROPOSAL |
| 29 | Fact 1: no example has a step, all 34 `steps: []`; pages talk about "Tier 2", "T3", `summarize` that do not exist | G6 evidence; the text review must remove them (D-0901 puts computing steps in the recipe). State: fact at 2026-11-21 (may have changed after D-0901) |
| 31-34 | Fact 2: ten examples use random numbers (`REC_nnn` ids, 0 to 127): bar_simple, boxplot_faceted, boxplot_simple, density_simple, histogram_simple, point_faceted, point_simple, tile_simple, violin_faceted, violin_simple; KS test p 0.20 to 0.82 on four; ridgeline_advanced differs (8.6 to 91.9). Consequence: comparisons between groups compare noise; pages must not invite a biological reading | G6 data rule: a text on invented data must not invite biology. State: finding; the data rule is the statistician's REASONED, not decided. Linked to D-0901 (if data is good we keep) |
| 35 | Fact 3: five examples hold MIC on doubling steps (beeswarm_sina, ecdf, freqpoly, violin_boxplot, qq_plot); 0.12/0.125 and 0.062 are rounded 0.125/0.0625 (ratio 2.016) | G6 data finding (write 0.125 and 0.0625). Evidence |
| 36 | Fact 4: no example shows n; only line_simple holds `n_isolates` (undrawn) | G6 finding; rule candidate "show n for summaries and small cells": not decided |
| 37 | Fact 5: cells with 2 to 14 values in boxplot_faceted (2-11), boxplot_simple (2-14), violin_faceted (2-12), point_faceted (2-11), tile_simple (2-13) | evidence |
| 38-43 | Fact 6: pasted sentences on many pages ("basic demonstration of geom_X mapping", "Visualize categorical patterns..." on 10 pages; "Look for peaks (Ridgeline)..." and "advanced layer stacking and coordinate manipulation" on 3; header lists on 13; slang headings Staple, Quality Control, Flavor Profile, Inventory, Gourmet, Trace, Multi-Course, Interaction Matrix, Comparative) | G6 text rule: no pasted boilerplate; headings are real descriptions (D-0397 point 2). State: DECIDED D-0397 for headings; boilerplate removal is the text review (task GALLERY-TEXT-REVIEW, tasks.md:782-783) |
| 44 | Fact 7: linear axes for doubling values in ecdf, freqpoly, beeswarm_sina, violin_boxplot, step_chart | evidence; resolved by D-0919 (log2 axis in violins, tails trimmed) for violins |
| 45 | Fact 8: colour legend repeating the x axis (8 examples), legend titles raw lower-case column names | evidence; D-0892 (labels human readable) |
| 46-48 | Facts 9 to 11: "what does one count count" (proportion_bar, stacked_bar); paired examples that do not share data (E. coli 287 vs 254, 48 vs 36; line_simple 37.7 vs 46.2); causal sentences a chart cannot support | evidence; G6 text rule: say what a count is, no causal readings |
| 52-91 | Verdict table, 34 examples (verdict by DS, statistician, user; problem; evidence; new picture; demo fit) | evidence, table below |
| 93-101 | Counts per viewpoint (DS WRONG 12 MINOR 19 SOUND 3; statistician WRONG 14 MINOR 20; user MISLEADING 11 UNCLEAR 15 CLEAR 8; the user report says 10, 15, 9 and the table 11, 15, 8, coordinator uses own count) | evidence |
| 103-122 | The 12 examples where viewpoints disagree and why (user ran nothing; statistician did not look at 8 pictures; statistician judges teaching) | evidence; method lesson: a viewpoint that did not look at a picture misses picture faults (lollipop dots at 0) |
| 124-239 | Section 3: the 18 examples judged WRONG or MISLEADING, each: what the user sees, what is wrong, suggestion with options, tried/not tried | evidence, table below |
| 241-262 | Section 4: 16 examples judged MINOR/UNCLEAR only: what to correct | evidence, table below |
| 264-331 | Section 5: table of advices on tags (pattern 14 rows, sample size 18, difficulty 14) | G3 evidence of D-0403 advices; table below |
| 333-351 | Section 5.4 family and show proposals (author's judgement) | evidence, proposals |
| 353-376 | Section 5.5 what the rules do not say today | G13, listed in the tag-rules table above |
| 378-411 | Section 6 demo fit (fit as is: jitter_strip, scatter_smooth, stacked_bar, proportion_bar; fit with caveat: 14 listed; not fit: area_simple, beeswarm_sina, bubble, density_2d_bin, density_simple, freqpoly, heatmap_correlation, lollipop_advanced, point_faceted, point_simple, tile_simple, violin_boxplot, violin_faceted, boxplot_faceted, boxplot_simple, connected_scatter) | history (demo of 2026-12-08 passed); evidence only |
| 413-430 | Section 7 order of a correction pass | method table above |
| 432-450 | Section 8 not verified list (merged) | G13 open claims; the E. faecalis and EUCAST per-agent items are now sourced (SOURCES_CHECK) |
| 452-465 | Contradictions between reports and which is right (user's counts, heatmap diagonal -0.8, point_faceted cells 2-11, proportion_bar totals 190-287, line_simple n 56-116, step_chart hidden line partly both, facet counting unsettled, violin_simple, lollipop verdict, bar_grouped "missing bar is not zero" would be false because file holds 0.0) | evidence |

### Per-example findings, in TABLE order (state at 2026-11-21; the later correction state is NOT in this folder)

State key: "kept/corrected" cannot be read from this folder. D-0900 says the examples are kept as done (reviewed corrections applied, not reverted); D-0921 and D-0919 record two specific outcomes. Everything else is "see GALLERY section 6 for the correction state: not shown here".

| Example | Finding (all viewpoints merged) | State |
|---|---|---|
| tile_simple | Colour of each tile = LAST row of the cell in file order (RUN: 16 of 16 cells; mean matched 0); cells 2-13 rows; family/show Correlation wrong; no aggregation step | Statistician rank 1. Fix proposed: mean-per-cell step in the recipe (D-0901 supports a step in the recipe). Correction state: not shown here |
| heatmap_correlation | Not a correlation matrix: diagonal -0.5, -0.8, -0.1, -0.9, asymmetric (A,B -0.3, B,A 0.85; symmetrised matrix has negative eigenvalue), labels unreadable (white about 5 px), scale -0.9 to 0.85, name `Matrix Heatmap` is the owner's choice (Q1), false "advanced" text | Fix options: a real correlation computed by a step (D-0901), or rename "value matrix". Correction state: not shown here |
| boxplot_faceted, boxplot_simple | Boxes from 2 to 11 (14) values; sample_size is the total; boxplot_simple has 16 dodged boxes unannounced, tag 1 Categorical wrong; values not MIC | Fix: points over boxes, n per box, or at least 10 per cell. Not shown here |
| violin_faceted, violin_boxplot | Violins from 2 to 12 values; violin_boxplot linear MIC, needle to 64 from trim false, n = 10, MIC called continuous | D-0919: violins on log2 axis trimmed to the lowest and highest real value; text says tails trimmed. DECIDED |
| freqpoly | Bin width 0.5 on raw MIC gives spikes; page says 0.5 is for log2 | Fix: log2(MIC), bin width 1, or ecdf. Not shown here |
| beeswarm_sina | Ties overprint: E. faecalis 4 dots for 20 points; "each dot is one observation" false; linear axis | Fix: log2 axis plus count mark, or continuous data. Not shown here |
| point_simple, point_faceted | `date` typed String: unreadable axis, equal spacing, data are two Januaries; "2 Numeric" tag false; correlation none | Fix: `date: {type: Date}` (RUN on scratch copy of point_simple only; no Gallery recipe used Date; not tried in every recipe path) |
| connected_scatter | geom_path follows row order not year (RUN shuffle); no year or arrow; page sentence wrong; causal words | Fix: explicit sort step, year labels, remove "feedback loops". Not shown here |
| density_simple | Opaque fills hide E. coli (density below the others at 100 percent of x) | Fix: alpha 0.4 or facets. Not shown here |
| bubble | Fraction 0.26-0.68 labelled "% Resistant"; two resistance numbers; x is sample size; 5 points; "correlation" text | Fix: percent or "Fraction resistant", real predictor, size = n. Not shown here |
| area_simple | Area under a yearly percentage means nothing; text says cumulative; sample_size medium+ with 7 rows | Fix: line chart, or cumulative count; text; tag. Not shown here |
| lollipop_advanced | Dots at y_zero (0), sticks carry value; axis named `y_zero`; tag ranking but unsorted; page omits `y_zero` | RUN fix on a copy: swap y and yend gives dots at 63.0, 64.7, 86.2, 56.0. D-0921: drawn as a point and a range, kept. DECIDED |
| density_2d_bin | Page says dark = many, dark is 1 and yellow 4; bins 15 not on integer lattice; stripes; tag `large` with 60 rows; it is a 2D histogram | Fix: bin width 1 or geom_count; text; tag. Not shown here |
| bar_horizontal | File sorted but bars alphabetical; "pre-sort data" advice does not work; longest bar not at an end | Fix: ordered categories (user choice, explained) or drop ranking claim; `reorder` call not verified to exist |
| step_chart | Carbapenems hidden under the others; column `breakpoint_change` holds the value; 6 of 15 rows repeat; title EUCAST with one value per class is not EUCAST; linear scale for 2-fold values | Fix: say illustrative or real referenced table, offset/facet, rename `breakpoint`, log2 axis. Not shown here |
| bar_grouped | E. faecalis x cephalosporin 0.0 drawn as no bar, expected resistant phenotype (sourced, S1 row 4.7); tag Ranking but alphabetical; legend `drug_class` | Fix: plausible value or remove the row; family Comparison; the user's sentence "missing bar is not zero" would be false. Not shown here |
| bar_simple | Bars count rows, `value` unused, tag "1 Numeric, 1 Categorical" wrong; no word for 0 numeric + 2 categorical | Fix tag and page. Not shown here (needs a new pattern word, G13) |
| dumbbell | `year_label` Int64 gives a continuous colour bar 2015-2023; page says Categorical (reasoned, not run: String type would fix) | Fix: type as String/Enum, legend "Year". Not shown here |
| ecdf | Linear axis; no breakpoints drawn; "one step = one observation" false with ties; n = 10 per curve; I category text | Fix: log2 axis, breakpoint line, text. Not shown here |
| error_bar | "95% CI" not in the data; overlap-of-intervals sentence wrong; "T3 summarize" unexplained; y says log2, title Mean MIC | Fix: state level and n, replace the overlap sentence ("do not read significance from overlap"). Not shown here |
| histogram_simple | Stacking not said; 30 bins for 100 values (FD 6, Sturges 9); values not MIC | Text and bins. Not shown here |
| jitter_strip | Sound (DS2); "a percentage per isolate" undefined; colour repeats x; boxplot_simple draws no points | Text only |
| line_grouped | Causal sentences, no n, jumps up to 7.4 points; tag medium+ with 7 points | Text, tag |
| line_simple | y starts at 38; n_isolates hidden; rise p = 0.22 (binomial GLM, assumes k = round(p n) and independent isolates); causal intervention sentence | Text; optional map n |
| proportion_bar, stacked_bar | Unit of a count (records vs isolates); pair data differ (287 vs 254; 48 vs 36); "or 0-100%" | Text; data of the pair |
| qq_plot | S-curve sentence wrong (skew shows as one-sided curve, heavy tails as S); "tests normality" wrong; log vs log2; "computed in T3" but column stored; n = 15; medium+ wrong | Text; step in the recipe (D-0901) |
| ridgeline_advanced | Faceted density, not a ridgeline (name decided D-0397 to D-0400, content makes it wrong); free_y; curves cut at data range | Rename or real ridges: her choice (G13) |
| scatter_smooth | Sound; text names LOESS but lm only; band 95 percent CI of mean line; 9 points; autocorrelation | Text only |
| stacked_area | Tag pattern should be `1 Year, 1 Numeric, 1 Categorical`; show proportion vs counts | Tags, text |
| violin_simple | Random data look bimodal; no n or median | Text; maybe layer |

## data_scientist_1.md (259 lines)

| Line(s) | Element | Disposition and state |
|---|---|---|
| 1-12 | 17 examples (area_simple to histogram_simple); all 17 redrawn by `render_example` identical to stored; no missing values, whitespace or duplicate keys; declared types match; all recipes `steps: []`; cheatsheet rule for sample_size; `mic_value` not a MIC in 4 examples; rounding 0.12/0.125/0.062; pasted boilerplate on 5 pages | G6 evidence, G7 (picture current) |
| 15-155 | Items 1-17, each with Data, Recipe, Plot, Tags, Text, Suggestion; verdict MINOR or WRONG (WRONG: beeswarm_sina, bubble, density_2d_bin, density_simple, freqpoly, heatmap_correlation) | evidence, merged into the table above |
| 158-166 | Check of earlier flags F1 (bar_simple), F2 (boxplot_simple), F3 (bubble), F4 (density_2d_bin), F5 (dumbbell), F6 (heatmap_correlation): all confirmed, more precise | evidence: the Q1 draft flags F1-F6 were right |
| 168-187 | Summary table with "needs a new picture" (yes: bar_horizontal, beeswarm_sina, bubble, connected_scatter, density_2d_bin, density_simple, dumbbell, freqpoly, heatmap_correlation; yes if data changes: bar_grouped; optional: ecdf; no: others) | evidence |
| 189-192 | Demo fit: as they are area_simple (after text fix), bar_simple, error_bar, histogram_simple, dumbbell, ecdf; caution: bar_grouped, boxplot_*, connected_scatter, bar_horizontal; not fit: beeswarm_sina, bubble, density_2d_bin, density_simple, freqpoly, heatmap_correlation | history (demo passed) |
| 194-199 | Not verified: running Gallery panel; `reorder` in a mapping, `summarize` T3, effect of String year_label, external links, ADR-002; E. faecalis biology (now sourced) and CI overlap rule are own knowledge; box width differences unexplained | G13 open claims |
| 202-259 | TAG TABLE (D-0402): pattern, sample_size, difficulty for 17 examples with value as written, found, evidence; note: no example maps a date; Year Int64 used as number in area_simple and as colour in dumbbell | G3 evidence of the advice table (D-0403); merged in TABLE section 5 |

Notable tag findings (DS1): area_simple sample_size medium+ should be any, difficulty Simple but 2 layers; bar_simple pattern is 2 Categorical count only; bubble 3 Numeric + 1 Categorical; density_2d_bin `large` wrong (60 rows); density_simple and histogram_simple pattern lacks the categorical; ecdf and freqpoly medium+ wrong (n 10, 15 per curve); heatmap_correlation pattern is 2 Categorical + 1 Numeric, difficulty Advanced vs Intermediate; difficulty rule contradicts itself for beeswarm_sina.

## data_scientist_2.md (246 lines)

| Line(s) | Element | Disposition and state |
|---|---|---|
| 1-10 | 17 examples (jitter_strip to violin_simple); all identical to stored (0.000 percent, 960x600); no missing values or duplicate keys; no recipe has steps, yet "Transformation Logic (Tier 2)" texts talk about steps; pasted boilerplate; lower-case legend titles | G6 evidence |
| 12-147 | Items 1-17: jitter_strip SOUND; line_grouped, line_simple, proportion_bar, qq_plot, ridgeline_advanced, stacked_area, step_chart, violin_simple MINOR; scatter_smooth, stacked_bar SOUND; lollipop_advanced, point_faceted, point_simple, tile_simple, violin_boxplot, violin_faceted WRONG | evidence, merged above |
| 40 | RUN fix of lollipop_advanced on a copy (`ex/lollipop_advanced`, picture `lollipop_advanced_try.png`) | evidence; D-0921 later decided the lollipop |
| 56 | RUN of point_simple copy with `date: {type: Date}`: two clouds with a gap | evidence; not tried in every recipe path |
| 120 | tile_simple pixel test: inverted viridis, compared first/last/mean/median/min/max of each cell: last row matched 16 of 16 | evidence (method) |
| 150-169 | Summary table (new picture: lollipop_advanced, point_faceted, point_simple, step_chart, tile_simple, violin_boxplot, violin_faceted; optional ridgeline_advanced; only if axis label changes qq_plot) | evidence |
| 171-172 | Demo fit | history |
| 174-177 | Check of earlier flags F1 (lollipop dots at 0), F2 (ridgeline as separate panels, more precise: free y, cut at data range), F3 (tile squares): all confirmed | evidence |
| 179-186 | Not verified: Date type only on one copy; EUCAST values; count units; black line cause reasoned; statistician opinions are the DS's; thumbnails and page layout not looked at; taxonomy words of other examples not compared | G13 open claims |
| 188-246 | TAG TABLE: counts of mismatches (pattern 5, sample_size 8, difficulty 6); cheatsheet rule for difficulty does not say how a facet, stat, computed column counts; "she may want to say it before the tags are changed" | G13 open tag rules |

## statistician.md (239 lines)

| Line(s) | Element | Disposition and state |
|---|---|---|
| 1-4 | Statistician question: right plot, right computation, for what the page and name claim; RUN scripts `a.py`, `b.py`, `c.py` (only `a.py` is in the folder: it profiles data with polars, scipy linregress, group counts; `b.py`, `c.py` missing); common fact: REC_nnn "MIC"/"growth" columns are random uniform 0-127, KS p 0.20-0.82 on four examples | scratch pointer; finding in G6 evidence |
| 6-171 | Per-example verdicts for 34: WRONG area_simple, beeswarm_sina, boxplot_faceted, boxplot_simple, bubble, connected_scatter, density_simple, freqpoly, heatmap_correlation, point_faceted, point_simple, tile_simple, violin_boxplot, violin_faceted (14); MINOR the others (20); SOUND 0 | evidence, merged above. Statistician-only findings: line_simple binomial slope p = 0.22 with 95 percent half-width 9-13 points; density_2d_bin stripe artefact (counts per column 2,5,0,7,0,10,0); scatter_smooth R2 0.98-0.996, autocorrelation; histogram FD/Sturges bin counts; qq_plot Shapiro p 0.64 and 0.54 low power; ridgeline E. coli Shapiro 0.048; heatmap negative eigenvalue -1.36; tile_simple last row vs mean correlation 0.47 gap 50.9 |
| 173-212 | Summary table 1-34; totals WRONG 14 MINOR 20 SOUND 0 | evidence |
| 214-220 | Taxonomy tags as a statistician would set them: sample_size by group not total ("small" or "per cell"); density_2d_bin large false; family Correlation wrong for tile_simple, bubble, point_*, heatmap_correlation; stacked_area show proportion vs counts; bar_simple pattern | G13 open tag rules ("small" not an allowed word) |
| 222-223 | Demo fit | history |
| 225-231 | Five corrections ranked by harm to a real analysis: (1) tile_simple last row not a statistic (silent, plausible), (2) heatmap_correlation not a correlation matrix, (3) boxplot/violin from 2-10 points hides n (commonest misreading in AMR papers), (4) freqpoly and beeswarm_sina bin/axis vs 2-fold data, (5) date as text and geom_path ordering | G6 rule candidate: order of corrections by harm to a real analysis. State: PROPOSAL (not decided; D-0732 order is "18 wrong or misleading first") |
| 233-239 | Not verified: render path not run; EUCAST and E. faecalis external (now sourced); error_bar interval origin; overlap-of-CI rule; bandwidth defaults; line_simple model assumptions; 8 pictures not looked at | G13 open claims |

## user_new_to_data_science.md (60 lines)

| Line(s) | Element | Disposition and state |
|---|---|---|
| 1-5 | Viewpoint: SEEN all 34 pictures, READ all pages, RUN nothing; verdicts CLEAR/UNCLEAR/MISLEADING (9/15/10 by its count; coordinator recount 8/15/11) | G6 method (the user viewpoint cannot see that a colour is one row or a box has 2 values) |
| 9-44 | Per example: what the page says (line), what picture and data show, suggestion (plain text additions; "Check" = ask DS or statistician). Examples: area_simple "use only when the area is a quantity you can add up", bar_grouped legend "Drug class", density_2d_bin "bright yellow = most isolates", scatter_smooth "9 years, will always look like a trend", violin "wider = more values; do not use with fewer than about 10 values per group" | evidence, plain-wording proposals for the text review (G6). State: PROPOSAL |
| 46-54 | Sentences pasted on many pages (8 lists: boilerplate, header lists, slang, sample-size tag never explained, jargon T3, Tier 2, ADR-002, `position_fill`, `group=species`, `binwidth`, IQR, CI, DDD, quantile) | G6 text rule: explain every technical term at first use on the page (D-0397 point 2: user viewpoint explains terms). The "sample-size tag is never explained" point touches D-0404 (help term marks) |
| 56-57 | Ten pages to rewrite first: density_2d_bin, heatmap_correlation, lollipop_advanced, bar_horizontal, freqpoly, density_simple, area_simple, bubble, point_simple and point_faceted, step_chart; then qq_plot, dumbbell, connected_scatter, line_simple, violin_boxplot | evidence (priority by the user viewpoint) |
| 59-60 | Not verified: row counts, sorting steps, tile single-value, invented numbers, Gallery screen around the page | G13 open claims |

## Scratch files

| File | What it is | Disposition |
|---|---|---|
| `statistician_scratch/a.py` (27 lines) | Polars/scipy profile of 14 example data files: counts, correlations, linregress per species, asymmetry of CI, tile cell counts. Reads `assets/gallery_data/<n>/example_data.tsv` only | scratch: method detail, one-line pointer; `b.py`, `c.py` cited in statistician.md 3 are NOT in the folder |
| `data_scientist_2_scratch/ex/lollipop_advanced/example_meta.md` (23 lines) | Copy of the lollipop page at the time: name "Lollipop Chart", header list omits `y_zero`, pasted "Look for peaks (Ridgeline)..." and "advanced layer stacking" sentences, "Tier 2 summarized" assumption | evidence of the defect, scratch copy of a page that is superseded by the corrected page |
| `data_scientist_2_scratch/ex/point_simple/example_meta.md` (19 lines) | Copy of the point_simple page: "The 'Trace' plot", "Ideal for identifying correlations between two numeric variables or time series", header list, "basic demonstration of geom_point mapping", pasted Interpretations | evidence of the defect, scratch |

## CONFLICTS found

1. SOURCES_CHECK 16 (random `mic_value` also in freqpoly, ecdf, beeswarm_sina, qq_plot, violin_boxplot) vs TABLE 35 and DS1 11, DS2 126 (those five hold doubling MIC values, RUN). TABLE wins.
2. Cheatsheet `3 Numeric (Matrix)` "(var1, var2, value)" vs heatmap_correlation recipe: var1, var2 String (TABLE 279).
3. The cheatsheet difficulty rule ("Simple = no wrangling") vs tile_simple that needs an aggregation step it lacks (TABLE 327); and "Intermediate = multiple geoms" vs line_simple Simple with 2 layers (TABLE 320).
4. D-0892 (fixes in the data files, stated in its rejected reading) vs D-0901 (computing steps go in the recipe; data fixes stay in the data): D-0901 is later and says it changes the recommendation of H-12 b; not a conflict for the page, D-0901 wins.
5. D-0830/D-0831 ("after the demo") vs D-0895 ("before the demo"): D-0895 replaces the timing.
6. D-0401 point (2) leaves "one or two passes" to the coordinator; D-0732 then orders corrections first, then a second verification of what is not corrected: the page should state D-0732 as the sequence.

## Real open questions (for Eve)

1. Tag rules (D-0402 requires them proposed to her and written in the spec): sample size per group, per drawn element or total, and the word "small"; difficulty counting of facet, stat, computed column, specialised geom, missing step; new pattern words (count-only, date, number as category, three numbers + category, matrix). No later ledger line decides them (grep). Evidence: TABLE 357-376, DS2 246.
2. Whether a tag advice may later become an error (D-0403: "Not decided").
3. The remaining unsourced claims (ISO 20776-1 dilution series, log transform of MIC, cross-resistance, clonal spread and antibiotic use, 95 percent CI of lm with 9 points, CI overlap) against D-0693 (claims verified by sources): SOURCES_CHECK 51-57. step_chart values: real or illustrative.
4. ridgeline_advanced: rename ("faceted density") or build real ridges: her choice; name decided in D-0397 to D-0400 but content makes it wrong (statistician.md 133, TABLE 258).
5. Whether pages must say that the data are invented (SOURCES_CHECK 29; no rule found in the ledger).
6. The tag words of other examples were never compared across examples; family and show are reasoning only (TABLE 450).
