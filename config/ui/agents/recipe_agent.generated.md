# Recipe agent: the generated parts (structure and index)

Made by assets/scripts/build_recipe_agent_instructions.py from recipe_spec.yaml, the registries of actions and plot components and the checker's rule of where an action may go. Do not edit it by hand: change the source and run the script. At a place the app sends the structure, the actions the check accepts at that place, the plot components only at a plot, and the full entry of the actions and components that are at the place or that the person names.

## Recipe structure (from recipe_spec.yaml)
- top: required id (text), spec_version (fixed), data_engine (choice), plot_engine (choice), info (element info), data_schemas (elements schema), analysis_groups (elements group); optional entity (element entity), additional_datasets_schemas (elements schema), metadata_schema (element schema), joins (elements join), plot_defaults (element plot_defaults)
- info: required -; optional ui_label (text), description (long_text), subtitle (text), contact (text), version (text), comment (long_text); any other key is allowed
- entity: required noun (text), plural (text), population (choice); optional -
- schema: required ui_label (text), source (element source), null_values (text_list), strip (bool), input_fields (elements field), tier1 (element tier); optional why (text), description (long_text), comment (long_text), tier2 (elements named_t2), tier3 (elements named_t3), completion (completion)
- source: required type (choice); optional -; types: local_tsv, local_parquet
- field: required type (choice); optional ui_label (text), categories (text_list), precision (whole_number), scale (whole_number), format (text), time_unit (text), time_zone (text), original_name (text), is_entity_id (bool), null_values (text_list), strip (bool)
- join: required ui_label (text), from (table_list), tier1 (element tier); optional why (text), description (long_text), comment (long_text), labels (mapping), tier2 (elements named_t2), tier3 (elements named_t3)
- named_t2: required ui_label (text), from (choice), steps (steps); optional why (text), description (long_text), data_engine (choice)
- named_t3: required ui_label (text), from (choice), steps (steps); optional why (text), description (long_text), data_engine (choice)
- group: required ui_label (text), plots (elements plot); optional description (long_text), comment (long_text)
- plot: required ui_label (text), from (choice); optional plot_engine (choice), description (long_text), why (text), comment (long_text), taxonomy (taxonomy), mapping (mapping), layers (element_list layer), theme (choice), facet_by (free), palette (free), labels (mapping), guides (free), filters (free)
- tier: required steps (steps); optional data_engine (choice)
- plot_defaults: required -; optional palette (free), theme (choice), layers (element_list layer), random_state (whole_number)
- layer: required name (choice); optional params (params), comment (long_text)
- step: action (choice), comment (long_text); then the parameters of the action (the detail of an action gives them)
- tiers: a schema has tier1, tier2, tier3; a join has tier1, tier2, tier3
- kinds of a key: text = one line of text; long_text = text over one or more lines; bool = true or false; whole_number = a whole number; choice = one value of the named source `choices_from`; text_list = a list of texts (may be empty); mapping = a mapping of a name to a value; element = a nested element of this file (`element`); elements = a mapping of ids, each an element of this file (`element`); element_list = a list, each item an element of this file (`element`); table_list = an ordered list of table ids from `choices_from`; the first is the base; steps = an ordered list of steps; each step's action is a choice of the place, its parameters come from the action's registry entry; params = the arguments of the component the layer names, from its registry entry; taxonomy = one term per axis of gallery.axes, from gallery.terms; completion = the completion block of a table (the keys of `completion.keys`); fixed = written by the app; shown, not edited; free = the form of the value is not described as data: written as YAML text and judged by the checker

## Actions (name and purpose; at a place the app lists only those the check accepts there)
### aggregation
- polars_group_by: Group the rows by one or more columns and compute a summary for each group.
- polars_sum: Replace the table by one row holding the sum of each column.
- polars_min: Replace the table by one row holding the smallest value of each column.
- polars_max: Replace the table by one row holding the largest value of each column.
- polars_mean: Replace the table by one row holding the average of each column.
- polars_median: Replace the table by one row holding the median of each column.
- polars_std: Replace the table by one row holding the standard deviation of each column.
- polars_var: Replace the table by one row holding the variance of each column.
- polars_quantile: Replace the table by one row holding a chosen quantile (for example 0.9) of each column.
- polars_count: Replace the table by one row holding how many values are present in each column.
- polars_null_count: Replace the table by one row holding how many values are missing in each column.
- polars_first: Keep only the first row of the table.
- polars_last: Keep only the last row of the table.
- polars_group_by_dynamic: Cut a sorted date or number column into windows of equal length and summarise each window.
- polars_rolling: For each row, summarise the rows in a window that reaches back from it.
- step_top_n_other: Keep the most frequent values of a column and label all the other values with one name.
### analytical
- polars_describe: Replace the table by its summary statistics (count, mean, spread, smallest and largest) for each column.
- polars_shift: Move the values of a column down by a number of rows.
- polars_cum_sum: Compute the running total of a column, row after row.
- polars_cum_count: Count the values that are present, row after row.
- polars_sum_horizontal: Add up the values of several columns, row by row.
- polars_mean_horizontal: Average the values of several columns, row by row.
- polars_min_horizontal: Take the smallest value among several columns, row by row.
- polars_max_horizontal: Take the largest value among several columns, row by row.
- polars_all_horizontal: True for a row when every listed true/false column is true.
- polars_any_horizontal: True for a row when at least one listed true/false column is true.
- polars_rank: Replace the values of a column by their rank (1 for the smallest; NaN, not a number, counts as the largest).
### cleaning
- polars_unique: Keep one row out of each set of rows that are equal in the columns you choose.
- polars_drop_nulls: Remove the rows that have a missing value in the columns you choose.
- polars_drop_nans: Remove the rows that have a failed calculation (NaN, not a number) in the columns you choose.
- polars_fill_null: Replace the missing values by a value you give or by the neighbouring value.
- polars_fill_nan: Replace the failed calculations (NaN, not a number) by a value you give.
- polars_interpolate: Fill the missing values between two known values with values on a straight line between them.
- polars_coalesce: For each row take the first value that is present among several columns.
### derivation
- polars_with_columns: Add a new column, or replace one, from a formula.
### filtering
- polars_sample: Keep a random sample of the rows; the seed makes it the same sample every time.
- modif_filter: Keep the rows where a column meets a condition (equal, larger, in a list, between two values ...).
### list
- polars_list_join: Glue the items of a list into one text.
- polars_list_slice: Keep part of each list: some items from a start position.
### numeric
- polars_round: Round numbers to a number of decimals; a number exactly halfway goes to the even one (2.5 to 2).
### ordering
- polars_sort: Put the rows in order of the values of one or more columns.
### relational
- polars_join: Add the columns of a second table to this one, matching rows on a key column. [only in tier1]
- polars_join_asof: Join to the nearest earlier row of a second table, for example the closest earlier date. [only in tier1]
- modif_join_where: Join each row to every row of a second table that meets conditions you write. [only in tier1]
### renaming
- polars_rename: Give columns a new name.
### reshaping
- polars_explode: Turn a column that holds lists into one row for each item of the list.
- polars_unnest: Spread a column that holds several named fields into one column per field.
- polars_unpivot: Turn a wide table into a long one: several columns become rows of name and value.
- polars_pivot: Turn a long table into a wide one: the values of one column become new columns.
- polars_str_split: Cut a text at a separator into a list of parts.
- polars_str_splitn: Cut a text at a separator into at most a given number of parts.
- step_complete: Add a line for every combination of the chosen columns that the table lacks; the other columns are empty.
### rows
- polars_head: Keep the first rows of the table, as many as you say.
- polars_tail: Keep the last rows of the table, as many as you say.
- polars_limit: Keep the first rows of the table, as many as you say (the same as head).
- polars_slice: Keep a block of consecutive rows, from a start row.
- polars_gather_every: Keep every n-th row.
- polars_top_k: Keep the rows with the largest values of a column.
- polars_bottom_k: Keep the rows with the smallest values of a column.
- polars_reverse: Turn the order of the rows around.
- polars_with_row_index: Add a column that numbers the rows.
- polars_remove: Remove the rows where every condition you give is true.
### selection
- polars_select: Keep only the columns you list, in the order you list them.
- polars_drop: Remove the columns you list.
### string
- polars_str_replace_all: Replace every piece of text that matches a pattern by another text.
- polars_str_extract: Pull out the part of a text that matches a group of a pattern.
- polars_str_strip_chars: Remove characters (spaces unless you say others) from both ends of a text.
### temporal
- polars_dt_truncate: Round dates down to the start of a period, such as the month or the year.
### typing
- polars_cast: Change the type of the values of the columns you choose (for example text to number).

## Plot components (names, by category; the detail of those at this place is below)
- annotation: modif_annotate, modif_ggtitle, modif_stat_function, modif_stat_identity, modif_xlab, modif_ylab, plotnine_annotate, plotnine_annotation_logticks, plotnine_annotation_stripes, plotnine_expand_limits, plotnine_geom_abline, plotnine_geom_blank, plotnine_geom_crossbar, plotnine_geom_errorbar, plotnine_geom_errorbarh, plotnine_geom_hline, plotnine_geom_label, plotnine_geom_linerange, plotnine_geom_pointrange, plotnine_geom_polygon, plotnine_geom_rect, plotnine_geom_segment, plotnine_geom_spoke, plotnine_geom_text, plotnine_geom_vline, plotnine_ggtitle, plotnine_labs, plotnine_lims, plotnine_stat_identity, plotnine_stat_summary, plotnine_stat_unique, plotnine_watermark, plotnine_xlab, plotnine_ylab
- comparison: plotnine_geom_bar, plotnine_geom_col
- coord: plotnine_coord_cartesian, plotnine_coord_equal, plotnine_coord_fixed, plotnine_coord_flip, plotnine_coord_trans
- correlation: plotnine_geom_bin2d, plotnine_geom_bin_2d, plotnine_geom_count, plotnine_geom_density_2d, plotnine_geom_point, plotnine_geom_pointdensity, plotnine_geom_raster, plotnine_geom_tile, plotnine_stat_bin2d, plotnine_stat_bin_2d, plotnine_stat_density_2d, plotnine_stat_ellipse, plotnine_stat_hull, plotnine_stat_pointdensity, plotnine_stat_sum
- distribution: modif_geom_jitter, modif_geom_sina, modif_stat_sina, plotnine_geom_boxplot, plotnine_geom_density, plotnine_geom_dotplot, plotnine_geom_freqpoly, plotnine_geom_histogram, plotnine_geom_jitter, plotnine_geom_qq, plotnine_geom_qq_line, plotnine_geom_rug, plotnine_geom_sina, plotnine_geom_violin, plotnine_stat_bin, plotnine_stat_bindot, plotnine_stat_boxplot, plotnine_stat_count, plotnine_stat_density, plotnine_stat_ecdf, plotnine_stat_qq, plotnine_stat_qq_line, plotnine_stat_sina, plotnine_stat_summary_bin, plotnine_stat_ydensity
- evolution: plotnine_geom_area, plotnine_geom_line, plotnine_geom_path, plotnine_geom_quantile, plotnine_geom_ribbon, plotnine_geom_smooth, plotnine_geom_step, plotnine_stat_quantile, plotnine_stat_smooth
- facet: modif_facet_grid, plotnine_facet_grid, plotnine_facet_null, plotnine_facet_wrap, step_facet_cols, step_facet_labeller, step_facet_margins, step_facet_rows, step_facet_scales, step_facet_space
- guide: modif_guide_colorbar, modif_guide_colourbar, modif_guide_legend, modif_guides, plotnine_guides, step_guide_direction, step_guide_label, step_guide_ncol, step_guide_none, step_guide_nrow, step_guide_reverse, step_guide_title
- position: modif_position_dodge, modif_position_dodge2, modif_position_fill, modif_position_identity, modif_position_jitter, modif_position_jitterdodge, modif_position_nudge, modif_position_stack
- scale: modif_scale_alpha, modif_scale_color_hue, modif_scale_fill_hue, modif_scale_size, modif_scale_size_area, modif_scale_x_continuous, modif_scale_y_continuous, plotnine_scale_alpha, plotnine_scale_alpha_continuous, plotnine_scale_alpha_datetime, plotnine_scale_alpha_discrete, plotnine_scale_alpha_identity, plotnine_scale_alpha_manual, plotnine_scale_alpha_ordinal, plotnine_scale_color_brewer, plotnine_scale_color_cmap, plotnine_scale_color_cmap_d, plotnine_scale_color_continuous, plotnine_scale_color_datetime, plotnine_scale_color_desaturate, plotnine_scale_color_discrete, plotnine_scale_color_distiller, plotnine_scale_color_gradient, plotnine_scale_color_gradient2, plotnine_scale_color_gradientn, plotnine_scale_color_gray, plotnine_scale_color_grey, plotnine_scale_color_hue, plotnine_scale_color_identity, plotnine_scale_color_manual, plotnine_scale_color_ordinal, plotnine_scale_colour_brewer, plotnine_scale_colour_cmap, plotnine_scale_colour_cmap_d, plotnine_scale_colour_continuous, plotnine_scale_colour_datetime, plotnine_scale_colour_desaturate, plotnine_scale_colour_discrete, plotnine_scale_colour_distiller, plotnine_scale_colour_gradient, plotnine_scale_colour_gradient2, plotnine_scale_colour_gradientn, plotnine_scale_colour_gray, plotnine_scale_colour_grey, plotnine_scale_colour_hue, plotnine_scale_colour_identity, plotnine_scale_colour_manual, plotnine_scale_colour_ordinal, plotnine_scale_fill_brewer, plotnine_scale_fill_cmap, plotnine_scale_fill_cmap_d, plotnine_scale_fill_continuous, plotnine_scale_fill_datetime, plotnine_scale_fill_desaturate, plotnine_scale_fill_discrete, plotnine_scale_fill_distiller, plotnine_scale_fill_gradient, plotnine_scale_fill_gradient2, plotnine_scale_fill_gradientn, plotnine_scale_fill_gray, plotnine_scale_fill_grey, plotnine_scale_fill_hue, plotnine_scale_fill_identity, plotnine_scale_fill_manual, plotnine_scale_fill_ordinal, plotnine_scale_linetype, plotnine_scale_linetype_discrete, plotnine_scale_linetype_identity, plotnine_scale_linetype_manual, plotnine_scale_shape, plotnine_scale_shape_discrete, plotnine_scale_shape_identity, plotnine_scale_shape_manual, plotnine_scale_size, plotnine_scale_size_area, plotnine_scale_size_continuous, plotnine_scale_size_datetime, plotnine_scale_size_discrete, plotnine_scale_size_identity, plotnine_scale_size_manual, plotnine_scale_size_ordinal, plotnine_scale_size_radius, plotnine_scale_stroke, plotnine_scale_stroke_continuous, plotnine_scale_stroke_identity, plotnine_scale_x_continuous, plotnine_scale_x_date, plotnine_scale_x_datetime, plotnine_scale_x_discrete, plotnine_scale_x_log10, plotnine_scale_x_reverse, plotnine_scale_x_sqrt, plotnine_scale_x_symlog, plotnine_scale_x_timedelta, plotnine_scale_y_continuous, plotnine_scale_y_date, plotnine_scale_y_datetime, plotnine_scale_y_discrete, plotnine_scale_y_log10, plotnine_scale_y_reverse, plotnine_scale_y_sqrt, plotnine_scale_y_symlog, plotnine_scale_y_timedelta, step_scale_color_viridis_c, step_scale_color_viridis_d, step_scale_fill_viridis_c, step_scale_fill_viridis_d
- theme: modif_element_blank, modif_element_line, modif_element_rect, modif_element_text, modif_theme_538, modif_theme_bw, modif_theme_classic, modif_theme_dark, modif_theme_gray, modif_theme_light, modif_theme_linedraw, modif_theme_matplotlib, modif_theme_minimal, modif_theme_seaborn, modif_theme_tufte, modif_theme_void, modif_theme_xkcd, plotnine_theme, plotnine_theme_538, plotnine_theme_bw, plotnine_theme_classic, plotnine_theme_dark, plotnine_theme_gray, plotnine_theme_grey, plotnine_theme_light, plotnine_theme_linedraw, plotnine_theme_matplotlib, plotnine_theme_minimal, plotnine_theme_seaborn, plotnine_theme_tufte, plotnine_theme_void, plotnine_theme_xkcd, step_theme_custom, step_theme_dashboard, step_theme_legend_position, step_theme_publication
