# Gallery, statistician viewpoint (2026-12-19). One round. No repository file edited.
Labels: RAN = ran a script (tmpAI/panel/statistician/chk.py, chk2.py), READ = file:line, SEEN = picture, URL = page opened, REASONED.
The 34 files are the ones of today (after the review 707a564a). The November claims are mostly gone from them.

## 1. Statistics of the 34 examples today
Common check, RAN on example_data.tsv: the group sizes the pages state are right (beeswarm 20-30, boxplot_simple 20-30, boxplot_faceted 20 per box,
violin_simple 20-28, violin_faceted 20, violin_boxplot 10, density_simple 20-29, ridgeline 45-56, jitter 18-22, ecdf 10, qq 15, freqpoly 15,
scatter_smooth 9, line_grouped 7 per line). heatmap_correlation: symmetric, diagonal 1, positive definite (eigenvalues 0.18 to 2.25), RAN.
Uncertainty named: error_bar says 95% CI of the mean, n not in the file (error_bar/example_meta.md:17-19). Other pages say "no n, no interval".
Line numbers: step_chart:17, line_simple:18, scatter_smooth:17, line_grouped:17-18, error_bar:17-19 were checked with grep -n; other "(:n)" marks in the table are approximate (read from a filtered view), the sentences themselves are correct.
Not checked: pictures other than step_chart, freqpoly, density_2d_bin (SEEN); the recipes' plot code was not run.

| example | claim | right today? | n / uncertainty named | misuse told | November finding |
|---|---|---|---|---|---|
| area_simple | running total | yes, cumulative counts 41..345 (RAN) | n not needed | yes (:6,:13-14) | corrected |
| bar_grouped | bars of a value | yes | no n, no interval, said (:15) | yes, 0.0 is invented | corrected |
| bar_horizontal | ranking of means | yes | no n, said (:16) | yes | corrected |
| bar_simple | counts rows | yes | n = bar height | yes | corrected |
| beeswarm_sina | each dot one observation | yes; 4-5 distinct values for 20-30 points (RAN), ties said | 20-30 per species | partly | corrected |
| boxplot_faceted | box = quartiles | yes, n=20 | n said | whisker wording (see B) | corrected |
| boxplot_simple | idem | yes, n=20-30 | n said | whisker wording | corrected |
| bubble | 5 points | yes | "no correlation from five points" (:19) | yes | corrected |
| connected_scatter | co-movement not cause | yes | no n | yes (:17) | corrected |
| density_2d_bin | counts per bin | yes, 60 rows, bins on integer grid, max 4 (RAN, SEEN) | n=60 said | yes | corrected. Title "2D Bin Density" is a count, not a density (term) |
| density_simple | area 1, bandwidth rule | yes | 20-30 said | yes (:16-17) | corrected (alpha 0.4) |
| dumbbell | change in points | yes | no n, said | yes | corrected |
| ecdf | share at or below | yes; ties said | 10 per curve said | yes | corrected |
| error_bar | CI of mean, overlap rule | yes, symmetric CIs (RAN); touching 95% CIs of equal SE = p 0.006 (RAN) | CI, n not shown, said (:17,:19) | partly (C) | corrected |
| freqpoly | counts, binwidth 1 on log2 | yes (SEEN: counts 0-3, coarse) | 15 per group, said | yes | corrected |
| heatmap_correlation | correlation matrix | yes, valid | n=200 only in "About the data" (:21), not on the picture; no CI | partly | corrected |
| histogram_simple | 12 bins | yes | 100 said | yes | corrected |
| jitter_strip | points | yes | 18-22 said | no | NEW: see D |
| line_grouped | trends, no cause | yes | 7 points per line, no n per point, said | yes (:17-18) | corrected |
| line_simple | trend | NO, see A | n_isolates 56-116 hidden, said (:11,:19) | partly | PARTLY corrected |
| lollipop_advanced | dot at value | yes | no n, said | yes | corrected |
| point_faceted | trend over time | yes; "no pattern" says the page for point_simple | 21-30 per panel | yes | corrected |
| point_simple | idem | yes | idem | yes | corrected |
| proportion_bar | share of records, not isolates | yes (:20) | total hidden, said | yes | corrected |
| qq_plot | visual check, not a test | yes | 15, ties said | yes | corrected |
| ridgeline_advanced | density per panel | yes | 45-56 | yes | corrected |
| scatter_smooth | lm with 95% CI band of the mean line | yes; n=9 per group; slopes 1.3-2.0 (RAN) | n=9, dependence said (:17) | yes: CI not prediction interval, no extrapolation | corrected |
| stacked_area | counts | yes | no n | yes | corrected |
| stacked_bar | counts | yes | | yes | corrected |
| step_chart | steps | NO, see A | | made up, said | partly corrected |
| tile_simple | mean per tile, n written | yes; n 2-13 per tile (RAN) | n on the tile | yes (:15) | corrected |
| violin_boxplot | smoothing guess at n=10 | yes, 6-8 distinct values (RAN) | n said | yes | corrected |
| violin_faceted | n=20 | yes | said | yes | corrected |
| violin_simple | n=20-28 | yes | said | yes | corrected |

### A. Still wrong (RAN)
1. step_chart/example_meta.md:17 "Fluoroquinolones and Carbapenems have the same value in 2016 and 2019". Data: they are equal in 2016 (0.5) and 2021 (0.25).
   In 2019 Carbapenems = Cephalosporins (0.5). Carbapenems and Cephalosporins are equal in 2014, 2019, 2023, so 3 of 5 steps hide a line.
   Sentence: "Lines can hide each other: Fluoroquinolones and Carbapenems have the same value in 2016 and 2021, and Carbapenems and Cephalosporins in 2014, 2019 and 2023, so only one line is visible there."
2. line_simple/example_meta.md:18 "A rising line shows that the share of resistant isolates rose from year to year". False for the data: 44.8 (2021) falls to 42.4 (2022).
   With the 95% Wilson intervals per year (RAN; about 28 to 48 for 2018, 31 to 56 for 2022) all seven intervals overlap and the Cochran-Armitage trend test gives z 1.22, p 0.22 (RAN).
   Sentence: "The line rises from 37.7 to 45.5 percent, but each yearly value rests on 56 to 116 isolates, so one value could move by about 10 points by chance; in this invented table the trend is not statistically distinguishable from no trend (Cochran-Armitage p = 0.22)."
   (Cochran-Armitage is my choice of test; the source is not opened. Give it as "reasoned" or drop the p value.)

### B. Wording and gaps (READ, REASONED)
- Whiskers: boxplot_simple:15 "whiskers reach 1.5 x IQR"; boxplot_faceted:15; violin_boxplot:15. The whisker ends at the largest value not further than 1.5 x IQR from the box
  (URL https://ggplot2.tidyverse.org/reference/geom_boxplot.html, opened; it also says the quartile method differs slightly for small samples).
- jitter_strip/example_meta.md:11 "resistance_pct: one value for each isolate". An isolate is resistant or not; a percentage per isolate is undefined. Name what is measured.
- Censored MIC values: no page says that real MIC values at the ends of the tested range are censored (">64", "<=0.06") and that mean, Q-Q and violin treat the written value as exact.
  Affects beeswarm_sina, ecdf, qq_plot, violin_boxplot, error_bar, freqpoly, density_2d_bin. REASONED; the invented ranges (-3 to 6 on log2) hide the issue. One shared sentence would do.
- Independence and repeated measures: only scatter_smooth:17 mentions dependence. No page says that several isolates of one patient, farm or outbreak are not independent
  (boxplot, violin, density, ecdf, error_bar, qq). REASONED. Not an error of the examples; a missing sentence.
- error_bar rule (:18): true for independent groups and 95% CI, not for SE bars or paired data (Cumming and Finch 2005; CI touching = p about .01, overlap of half an arm = p about .05;
  the rule is read from a secondary page, https://imaging.mrc-cbu.cam.ac.uk/statswiki/FAQ/cis, opened; the paper itself was not readable. My calculation for equal SE: touching 0.0056, half arm 0.038, RAN).
- heatmap_correlation: the picture shows a coefficient without n or interval; the page says "write the number of isolates next to the figure" (:14) but the example does not.
- proportion_bar and stacked_bar still do not share data (RAN: tables differ, E. coli total 287 in one). The first says "same data structure as stacked_bar" (:14).
- Tag "any" in TAXONOMY_CHEATSHEET.md:79 says "n doesn't matter". False: n matters, it is only not in the file. See section 3.

## 2. Claims without a source (GALLERY.md about line 132)
| claim | status today in the files | source opened |
|---|---|---|
| MIC from a two-fold dilution series (ISO 20776-1) | stated in beeswarm_sina, qq_plot, freqpoly, ecdf pages | Kahlmeter and Turnidge 2023, Clin Microbiol Rev 36(4):e00100-22, https://pmc.ncbi.nlm.nih.gov/articles/PMC10732016 ("The MIC values should be based on the traditional twofold dilution series"). Also Turnidge and Paterson 2007, https://pmc.ncbi.nlm.nih.gov/articles/PMC1932754. The ISO text itself: no free copy opened (EUCAST page https://www.eucast.org/ast_of_bacteria/mic_determination only names ISO 20776-1) |
| log2 of MIC before statistics | qq_plot:16 "usually log-transformed" | Turnidge and Paterson 2007 (same URL): "wild-type MICs appear to be normally distributed on a logarithmic scale", "the logarithm to base 2 is the simplest of these scales". Kahlmeter and Turnidge 2023: log-normal, ECOFF on a log2 scale. "Usually" is fair; "normal" is hedged ("appear") |
| cross-resistance | no longer in any page (density_2d_bin:15 says association only) | not needed. If it comes back: Coombs et al. 2023, https://pmc.ncbi.nlm.nih.gov/articles/PMC10459251 was opened but gives no definition in the part read: no source found |
| clonal spread, antibiotic use drive resistance | line_grouped:17-18 now "may suggest", "do not show it" | no source found (BMC Infect Dis 2014 Bell et al. not opened, page loops on redirects). The hedge is enough without a source |
| 95% CI of a linear fit with few points; CI vs prediction interval | scatter_smooth:16-17 | no source found that I opened (NIST handbook pages pmd44, pmd444 opened: they do not cover it). Textbook claim; ggplot2 geom_smooth page not opened |
| CI overlap reading | error_bar:18 | Cumming and Finch 2005, doi 10.1037/0003-066X.60.2.170: abstract confirmed (7 rules of eye) by search, full text not readable; numbers from a secondary page and my calculation |
| step_chart values | now "made up, not EUCAST" (step_chart/example_meta.md:20) | claim removed; no source needed |
| small n: show the points | violin_boxplot:16, boxplot_faceted:16 "about 30", "about 5" | Weissgerber et al. 2015, PLoS Biol, https://journals.plos.org/plosbiology/article?id=10.1371/journal.pbio.1002128: scatterplots best for small samples, boxplots hard to read; NO numeric threshold. So "30" and "5" are conventions: say "rule of thumb" |

## 3. Axes "sample size" and "what it shows"
Today (recipe_spec.yaml:358; cheatsheet :79-82): any / individual points (n < ~200) / medium+ (n >= ~50) / large (n >= ~500). No example uses large.
Problems (RAN counts above):
1. The bands overlap (50-200 is both). 2. "individual points" is a way to draw, not a size. 3. "any" says "n doesn't matter": false.
4. The tag mixes what the method needs with the rows of the example: density_simple, violin_simple, boxplot_simple are medium+ (100 rows) but have 20-30 values per curve,
   and their own pages say 20-30 values do not support bumps (density_simple:16). line_grouped is medium+ with 7 points per line; stacked_area medium+ with 9 per band.
   Under D-0402 ("per group when grouped") these would be a lower band. The rule "count per group" and the tags disagree today.
5. No threshold has an authority (Weissgerber 2015 gives none). They are conventions and must be said to be.
Proposal (keep D-0402: typed, checked). Split the one fact in two, same axis count if Eve wants one:
 (a) "Rows read" band, of the smallest drawn group, counted from the data: under 10 / 10 to 29 / 30 to 99 / 100 or more. Reasons: under 10 a box, violin or density is not readable and the points must be shown
     (Weissgerber 2015, qualitative); 10 is the point from which a box has a few outliers to speak of (convention); 30 is the old convention for a smooth shape (convention); 100 for a 2D bin or histogram with 12 bins (about 8 per bin).
     Bands disjoint, closed lower end. A plot of summaries has no band but its own value "summary table (n not in the file)".
 (b) "Needs at least" per chart type, in the chart type word list (not per example): box 10, violin and density 30, histogram and 2D bin 100, points any. The check compares (a) of the example with (b).
 A mismatch stays an advice (D-0403).
"What it shows" (family, show): 10 values today (comparison, distribution, frequency, normality, proportion, ranking, relationship, trend, uncertainty, change).
 - "frequency" (a count) and "distribution" (a shape) are right words, but histogram and freqpoly are both; keep, say "count" and "shape" in the help.
 - "normality" has one example (qq_plot): a Q-Q plot is a check of an assumption, not a result; "normality" makes readers think of a test. Better: "assumption check".
 - "uncertainty" has one example (error_bar), but scatter_smooth also draws an interval. The interval is a property of a layer, not a value: derive it (ymin and ymax, or se true).
 - Better axis, in addition: "what the mark is": every observation / a summary computed by the plot (box, violin, density, histogram, ECDF, bin, fit) / a summary already in the file (bar, line, pointrange, tile).
   It says what the user's file must look like (rows or summary) and what n means. The 34 recipes can be tagged by layers (REASONED, same as the November study).
 - Chart type words: name the statistic. "2D Bin Density" should read "2D histogram (bin count)"; "Density in Stacked Panels" is fine.

## 4. Decisions that need Eve (at most five)
1. Sample-size axis: (a) keep four words, rewrite the definitions; (b) split into "rows in the smallest group" (derived band) and "chart needs" (per chart type). Recommend b; thresholds named as conventions.
2. The "any" value: rename to "summary table" and write that n is not in the file. Recommend yes (the old sentence is false).
3. Add "what the mark is" as an axis, drop or derive "what it shows" values normality and uncertainty. Options: add and derive / only rename. Recommend add and derive.
4. Two statements to fix before the single edit pass: step_chart:17 and line_simple:18. Options: fix text now / wait for the pass. Recommend wait (D-0401 one pass), but record them in the list of the pass.
5. One shared "good practice" block for MIC examples (censoring, independence, tied values) instead of 7 edits. Options: block in the Gallery help / in each page / none. Recommend one block in the Gallery help, a sentence in each page only where the plot is affected.
