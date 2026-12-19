# Gallery axes and the 18 flagged examples: scientist and data scientist view (2026-12-19)

Evidence labels: verified (file:line, run, or the picture seen), reasoned. Nothing in the repository was edited. Scratch: tmpAI/panel/scientist/tax.py and shape.py (read-only counts, no rendering). I read the pictures in assets/gallery_data/<example>/preview_plot.png.

Numbers over the 34 recipes of today (verified, tax.py, taxonomy mapping of each recipe):
- family: Distribution 10, Comparison 8, Evolution 7, Correlation 5, Ranking 2, Part-to-Whole 2.
- show: distribution 10, trend 8, frequency 4, relationship 4, comparison 2, ranking 2, change 1, uncertainty 1, proportion 1, normality 1.
- sample_size: any 15, medium+ 10, individual points 9, large 0 (the cheatsheet still lists "large"; no example uses it).
- difficulty: Intermediate 18, Simple 13, Advanced 3. pattern: 10 phrases, 12 on "1 Numeric, 1 Categorical".
- geom: 19 distinct first layers, 22 distinct words when every layer is listed; 4 examples have a facet (boxplot_faceted, point_faceted, violin_faceted, ridgeline_advanced).

## 1. The axes

### 1.1 Overlap of family and "what it shows" (verified, 34 examples)
- 23 of 34 carry the same meaning twice: Distribution/distribution 7, Evolution/trend 7, Correlation/relationship 4, Comparison/comparison 2, Ranking/ranking 2, Part-to-Whole/proportion 1.
- 11 of 34 differ: Comparison/distribution 3 (boxplot_faceted, jitter_strip, violin_faceted), Distribution/frequency 2 (histogram_simple, freqpoly), Comparison/change (dumbbell), Comparison/frequency (bar_simple), Comparison/uncertainty (error_bar), Correlation/trend (connected_scatter), Distribution/normality (qq_plot), Part-to-Whole/frequency (stacked_bar).
- The same picture type gets two families: boxplot_simple Distribution but boxplot_faceted Comparison; violin_simple Distribution but violin_faceted Comparison (recipes). Four extra "show" words (frequency 4, normality 1, uncertainty 1, change 1 = 7 examples) are statistics or chart names, not questions.
- Conclusion (reasoned): the two typed tags drift apart because both are an author's opinion; the word that does not drift is the chart type.

### 1.2 Per axis: keep, merge, change, drop, derive

| axis | recommended set | why (evidence) | what it costs |
|---|---|---|---|
| family | MERGE with show into "Question" (5 words: compare groups, spread of values, over time, relate two measurements, parts of a whole) | duplicates, 23/34; inconsistent for the same plot type (1.1); "Ranking" has 2 examples and is a sorted comparison (reasoned) | 34 retags (done once, D-1559); the question stays a judgement |
| show | MERGE (see family) | 7 of 34 use words that are not questions | one term list less in the checker |
| Chart type (new) | KEEP as decided, typed, closed list, several values (D-0398). Drives the Question (see 1.3) | the scientist searches by the name of a figure ("violin", "QQ plot"); 22 geom words are plotnine jargon (reasoned) | a closed list needs upkeep; Dumbbell, Lollipop, Ridgeline cannot be checked against layers (the draft, not re-checked by me) |
| pattern | KEEP typed and checked (D-0402 stands). CHANGE the words: remove "(Faceted)" (a layout, not a data pattern); add words for 3 numbers + category, count-only | "(Faceted)" is on 3 facet examples but not on point_faceted and ridgeline_advanced (verified, recipes); error_bar and bubble have 3 numeric columns, no word fits | spec words change; counting rules for year and for a number used as category must be written (open, GALLERY.md section 12 item 3) |
| difficulty | KEEP typed and checked only if the rule is written; otherwise DROP as a filter and show "layers: n" | literal cheatsheet rule (Intermediate = several geoms): 13 of 18 Intermediate have ONE geom layer, 4 of 13 Simple have TWO (verified, tax.py); so 17/34 would get an advice today | a rule that matches the author's intent is needed (decision) |
| sample size | KEEP typed and checked (D-0402). CHANGE to number bands per drawn group and show the real rows and the smallest group on the card | today's words are not numbers; "individual points" is set on freqpoly and violin_boxplot, which draw no points (SEEN); medium+ on line_grouped (35 summary rows) and stacked_area (27) (verified tags and files); tile_simple "any" but 100 raw rows | thresholds are a convention (reasoned); drop "large" (0 examples) or keep it empty |
| geom | CHANGE name to "Layers (geom names)", DERIVE all layers from the recipe, collapsed by default (D-0398) | 19 first-layer words today, 22 all layers (verified); helper layers (text, qq_line, smooth) become words | the filter list grows; plotnine users need it |
| Panels (new) | DERIVE yes/no from facet layers | 4 of 34 (verified); replaces "(Faceted)" in the pattern | one more filter, collapsed |
| Data shape (new) | KEEP out as a typed axis; show as a derived fact "rows per drawn group: 1 = already summarised" | the tile_simple fault was exactly "one row per cell or 100 rows"; derived min=max=1 for 17 of 34 (shape.py, verified for categorical or time keys) | the derivation fails for numeric-only plots (connected_scatter, bubble, heatmap keyed by y) (verified: my rule gave 2 cells of 8 for connected_scatter); so show it as a fact, do not filter on it |

### 1.3 Recommended set and best alternative
RECOMMENDED (R): filters in this order: Question (derived from the Chart type through a table in the spec, shown with its meaning), Chart type (typed, several), Data pattern (typed, checked), Group size (typed band, checked), Panels (derived), Layers (derived, collapsed). Difficulty: a derived number "layers" on the card, not a filter, unless Eve writes the rule.
- Pro (reasoned): one typed tag fewer that can contradict another; a boxplot and a faceted boxplot get the same question by construction; a novice searches by the question, an expert by the chart name.
- Con (reasoned): a violin plot is both "spread" and "compare groups"; the mapping is per word, not per example, so an example cannot be "the exception". Needs the word table first (the words are not decided, D-1559).
BEST ALTERNATIVE (A): Question typed by the author (1 or 2 values, the 5 words), checked by an advice against the chart type; Difficulty and Sample size kept as typed filters with the rules written.
- Pro: the author can place an example by its teaching purpose; nothing is lost from today's habit.
- Con: two typed tags again (question and chart type) that can disagree; 34 retags that carry opinion; the 11 disagreements of 1.1 show it happens.
Both keep D-0402 (pattern, sample size, difficulty typed and checked) and D-0398.

## 2. The 18 examples of November against the files of today

Status: C = corrected, P = corrected in part, W = still wrong. "Changes the picture" says whether the remaining correction changes the stored picture.

| # | example | status | today's evidence | what is left | changes the picture |
|---|---|---|---|---|---|
| 1 | tile_simple | C | recipe tier1 `polars_group_by` mean and n (recipe lines 21-27); picture shows means and counts (SEEN) | the numbers on the tiles are isolates (n) but the picture does not say so (only the text and the description do); black text on the darkest tiles (the "5" and "7" tiles, SEEN); cells hold 2 to 13 isolates (verified); tag sample_size "any" against 100 raw rows (D-0402 advice) | yes (a legend or caption), small |
| 2 | heatmap_correlation | C | example_data.tsv: diagonal 1.00, A,B = B,A = 0.81 (verified); `limits: [-1, 1]` in the recipe | tag "3 Numeric (Matrix)" while var1 and var2 are String (recipe input_fields): advice; n of the 200 invented isolates is not on the figure | no |
| 3 | boxplot_faceted | C | 320 rows, 16 cells, 20 each (RUN); log2 axis | no points and no n shown; family Comparison against boxplot_simple Distribution | no (tag), optional yes (points) |
| 4 | boxplot_simple | C | 4 groups of 20 to 30 (RUN) | the data file still carries an unused species column (header, verified); no n shown | no |
| 5 | violin_faceted | C | 16 cells of 20 (RUN); `trim: true`; log2 axis | 20 values per violin is still small (reasoned); no points or n; family Comparison against violin_simple Distribution | no (tag), optional yes |
| 6 | violin_boxplot | P | `trim: true`, log2 axis (recipe, SEEN: the long needle is gone) | n = 10 per species (verified); tag "individual points" but no points are drawn (SEEN, recipe layers); S. aureus value written 0.062 not 0.0625 (file), so the violin ends below the lowest labelled tick 0.125 (SEEN) | yes if points are added |
| 7 | freqpoly | C | tier1 `log2_mic`, `binwidth: 1` (recipe); picture has no spikes (SEEN) | n = 15 per species, shape is noise (reasoned); 0.12 typed for 0.125 in 2 rows (file), so those fall at -3.06 not -3; tag "individual points" but a polygon is drawn | no for the data typo (negligible), yes for more rows |
| 8 | beeswarm_sina | P | log2 axis, legend removed (recipe, SEEN); the page now says dots form rows (meta line 16) | 4 to 5 distinct values per species for 20 to 30 values (RUN): dots overlap at the dilution steps (SEEN) so "individual points" is not what the eye gets; 0.12 typed for 0.125 in 5 rows (file) | yes if the data or the layer change |
| 9 | point_simple | C | `date: {type: Date}` (recipe); dates run 2024-01 to 2025-02 with a real date axis (SEEN) | show "trend" on random data (reasoned: the generator is random, GALLERY.md section 6) | no |
| 10 | point_faceted | C | Date type, 4 panels (SEEN) | x labels of the two left and right panels collide in the middle ("2025-01-01" over "2024-01-01", SEEN); pattern lacks "(Faceted)" | yes (label thinning) |
| 11 | connected_scatter | C | tier1 `polars_sort` by class and year; year labels on the points (recipe, SEEN) | pattern "2 Numeric" while colour and group are drug_class (recipe); family Correlation with show "trend"; the "2020" label overlaps its point (SEEN) | no (tags), small yes (labels) |
| 12 | density_simple | C | `alpha: 0.4` (recipe) | pattern "1 Numeric" while fill is species; 20 to 29 per curve | no |
| 13 | bubble | W | file row E. coli: mean_resistance 46.7 and pct_resistant 0.39; the y axis says "Resistant isolates (%)", the size legend "Fraction resistant" 0.3 to 0.6 (SEEN) | two different resistance numbers for the same species are drawn as if different things; the meta calls both "percentage" and "fraction of resistant isolates" without telling which is which; 5 points; pattern "2 Numeric, 1 Categorical" with 3 numeric columns | yes |
| 14 | area_simple | C | data are cumulative counts 41, 85, 125 ... (file); y label "Cumulative resistant isolates (n)" | the cumulative sum is given, not computed (D-0901 would put the step in the recipe) | no |
| 15 | lollipop_advanced | C | `y: avg_growth, ymin: y_zero, ymax: avg_growth`; sorted by value (recipe tier1; SEEN: dots at 56 to 86, sticks to 0, ordered) | the helper column y_zero stays in the data (file) | no |
| 16 | density_2d_bin | C | explicit centred `breaks` (recipe); legend "Isolates (n)"; dark = 1, yellow = 4 (SEEN) | nothing to correct in the picture | no |
| 17 | bar_horizontal | C | tier1 sort and cast to Categorical; the longest bar is on top (SEEN) | "Resistant isolates (%)" is a mean of what, with which n: the file has two columns only (verified); x tick labels rotated 45 degrees | no |
| 18 | step_chart | P | title "Illustrative breakpoint history"; the page says the lines hide each other (meta, line 14) | the picture still hides Carbapenems at 2016-2019 and 2021-2023 under Cephalosporins and Fluoroquinolones (SEEN, rows of the file); linear y axis puts 0.125 at the bottom with no label (SEEN) | yes |

Counts: corrected 14, in part 3 (violin_boxplot, beeswarm_sina, step_chart), still wrong 1 (bubble). No example of the 18 is "no longer relevant". Every tag mismatch left in the table is an advice under D-0403, not a picture error.

## 3. Misleading in the examples and missed by the November pass (only what I can show)

| # | where | what a reader would believe | evidence |
|---|---|---|---|
| 1 | Doubling values typed as 0.12 and 0.062 (beeswarm_sina 5 rows, freqpoly 2, ecdf 1, violin_boxplot 1) | a separate, lower dilution, a dot slightly off its tick on a log2 axis | verified: grep of the four data files; November noted it in section 1 item 3 but not in the 18 |
| 2 | proportion_bar and stacked_bar | the same data twice: E. coli 287 against 254 records; K. pneumoniae 237 against 214 | verified: sums of the count column of both files |
| 3 | bar_grouped | E. faecalis with cephalosporins 0.0 drawn as an empty place: absent or truly zero? | verified: file row "E. faecalis Cephalosporins 0.0" |
| 4 | tile_simple | the numbers on the tiles are values, not counts | SEEN (see row 1 above): introduced by the correction |
| 5 | pages headed "Transformation Logic (Tier 2)" while the recipe now holds the steps in tier1 (tile_simple, freqpoly, lollipop_advanced, bar_horizontal, connected_scatter, ecdf have tier1 steps) | a step is done outside the recipe | verified: 18 pages carry the heading "Tier 2" (grep); tile_simple page says Tier 1, so the vocabulary is mixed; I did not check each against its recipe |
| 6 | ridgeline_advanced | a ridgeline plot (name, folder, family Distribution, difficulty Advanced); it is four panels with a free y scale (K. pneumoniae ticks 0.005, others 0.01, SEEN) | verified: ui_label "Density in Stacked Panels", the page says so (meta line 6), but the folder, the id and the "Advanced" tag keep the old word |
| 7 | Tags "individual points" on freqpoly, violin_boxplot, ecdf, qq_plot with 10 to 15 values per group | that dots are visible | verified: tags; SEEN for freqpoly and violin_boxplot (no dots) |
| 8 | error_bar | mean log2 MIC with a 95% interval; no n and no method in the data (columns: species, mean_mic, ci_low, ci_high); legend repeats the x axis (SEEN) | verified: file header |
| 9 | The helper "y_zero" column and similar helper columns in the data of lollipop_advanced | harmless | verified: header; only mentioned |

## 4. What I could not check
- The two derivation rules (shape, difficulty) are my crude scripts; a better rule changes the numbers.
- I did not redraw anything and did not read the pictures of the 16 examples outside the 18 except ecdf, error_bar, dumbbell, ridgeline_advanced.
- The chart-type words: not seen by me beyond the November draft; whether a novice understands them is reasoned only.
- Item 5 of section 3: 18 pages by grep; not every page was read.

## 5. Decisions for Eve (max 5)
1. Question: derived from the Chart type (R), typed by the author (A), or keep family and show (status quo). Recommend R; A if she wants the author's purpose kept.
2. Difficulty: write a rule (what counts as a layer, a facet, a step) and keep the check; or drop the filter and show "layers: n". Recommend: show the number; keep a filter only if the rule is written first.
3. Sample size: change to number bands per smallest drawn group (with the numbers shown on the card); or keep the words. Recommend the bands and drop "large". D-0402 keeps it typed and checked.
4. Pattern: remove "(Faceted)" and add words for 3 numeric + category and count-only; the rule for a year and for a number used as a category. Recommend yes; the counting rules go to her as a proposal anyway (GALLERY.md section 12 item 3).
5. The 4 pictures that still change: bubble (two resistance numbers), step_chart (hidden line), beeswarm_sina (ties), violin_boxplot (points) plus the small tile_simple caption. She sees each before it is written. Decide: edit them in the one pass after the migration (D-1559), with bubble first.
