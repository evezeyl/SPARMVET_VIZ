# Difficulty of the 34 Gallery examples (proposal of the user viewpoint, 2026-12-19, for Eve)

Nothing is changed before you have read this.

## The definition

**Difficulty** = how much a person who is not a data scientist must understand about the statistics under the plot, to read it without a wrong scientific conclusion.

| Value | Meaning | What must the reader know? |
|---|---|---|
| Simple | The plot shows values, counts, means, percentages or raw points as they are. | Nothing more than that. |
| Intermediate | The plot summarises a distribution (bins, quartiles, smoothed curve, cumulative curve) or shows a correlation coefficient, or its data or axis are in log2. | How a distribution is summarised, what log2 or a coefficient means. |
| Advanced | The plot holds a fitted model, an uncertainty interval or a comparison with a theoretical distribution. | How to judge a fit, an interval or a reference. |

Two rules go with it:
- **Log2** axis or data: at least Intermediate.
- **Drawing traps do not count** (the area of a bubble, stacked layers without a flat base, a baseline that is not zero). They are explained on the guidance page of the example, not in the tag. Reason: nearly every plot has one, so the tag would say nothing.

Count: today 13 Simple, 18 Intermediate, 3 Advanced. Proposed 18, 13, 3. 20 examples change.

## The table

| Example | Today | Proposed | What the reader must know | Changes |
|---|---|---|---|---|
| area_simple | Simple | Simple | running total, read the top edge | |
| bar_grouped | Intermediate | Simple | given rates side by side | yes |
| bar_horizontal | Simple | Simple | given means, ranked | |
| bar_simple | Simple | Simple | counts, stacked by class | |
| beeswarm_sina | Intermediate | Intermediate | log2 axis, width is density | |
| boxplot_faceted | Intermediate | Intermediate | quartiles, whiskers, log2 axis | |
| boxplot_simple | Simple | Intermediate | quartiles, whiskers, log2 axis | yes |
| bubble | Intermediate | Simple | size is a third given value | yes |
| connected_scatter | Intermediate | Simple | a path in time | yes |
| density_2d_bin | Intermediate | Intermediate | counts per bin, log2 | |
| density_simple | Simple | Intermediate | smoothed density | yes |
| dumbbell | Intermediate | Simple | two given values per species | yes |
| ecdf | Intermediate | Intermediate | cumulative share, log2 | |
| error_bar | Intermediate | Advanced | confidence interval of the mean, not the spread | yes |
| freqpoly | Simple | Intermediate | counts per bin, log2 | yes |
| heatmap_correlation | Advanced | Intermediate | correlation coefficient, not a cause | yes |
| histogram_simple | Simple | Intermediate | the shape depends on the bins | yes |
| jitter_strip | Simple | Simple | raw points, the sideways spread is random | |
| line_grouped | Intermediate | Simple | given values over time | yes |
| line_simple | Simple | Simple | given values over time | |
| lollipop_advanced | Intermediate | Simple | given averages, ranked | yes |
| point_faceted | Intermediate | Simple | raw points in panels | yes |
| point_simple | Simple | Simple | raw points over time | |
| proportion_bar | Intermediate | Simple | share of the total, not a count | yes |
| qq_plot | Advanced | Advanced | theoretical normal quantiles | |
| ridgeline_advanced | Advanced | Intermediate | density, heights not comparable between rows | yes |
| scatter_smooth | Simple | Advanced | fitted line and 95 % confidence band | yes |
| stacked_area | Intermediate | Simple | stacked counts over time | yes |
| stacked_bar | Intermediate | Simple | stacked counts | yes |
| step_chart | Simple | Simple | a value holds until the next change | |
| tile_simple | Intermediate | Simple | the colour is a mean, the number is n | yes |
| violin_boxplot | Intermediate | Intermediate | density and quartiles, log2 | |
| violin_faceted | Intermediate | Intermediate | density shape, log2 | |
| violin_simple | Simple | Intermediate | density shape, log2 | yes |

## The examples where your eye is worth most

1. **histogram_simple**: the most familiar distribution plot, but its shape depends on the bins. Intermediate keeps one rule for all distribution plots; Simple follows habit.
2. **connected_scatter**: no statistic, but a path with year labels is hard to follow. Simple, because reading effort does not count.
3. **heatmap_correlation**: Intermediate (a coefficient is a summary). Advanced if you want to warn that a correlation is not a cause.
4. **proportion_bar**: Simple, but it is a share of the recorded resistances, not of the isolates. The page says so.

## Guidance pages with a gap (for the one Gallery correction pass, after the migration)

- bubble: does not say that the size of a bubble is its area, not its diameter.
- bar_simple: draws stacked bars, but does not say that only the lowest colour can be compared between bars.
- heatmap_correlation: does not explain what a coefficient of, for example, 0.8 says about the isolates.

How it was checked: the interpretation text of all 34 pages was read and all pictures opened, most of them in small size. Whether an axis starts at zero was not checked.
