# Recipe agent: the generated parts (structure and index)

Made by assets/scripts/build_recipe_agent_instructions.py from recipe_spec.yaml, the registries of actions and plot components and the checker's rule of where an action may go. Do not edit it by hand: change the source and run the script. At a place the app sends the structure, the actions the check accepts at that place, the plot components only at a plot, and the full entry of the actions and components that are at the place or that the person names.

## Recipe structure (from recipe_spec.yaml)
- top: required id (text), spec_version (fixed), data_engine (choice), plot_engine (choice), info (element info), data_schemas (elements schema), analysis_groups (elements group); optional entity (element entity), additional_datasets_schemas (elements schema), metadata_schema (element schema), joins (elements join), plot_defaults (element plot_defaults)
- info: required -; optional ui_label (text), description (long_text), subtitle (text), contact (text), version (text), comment (long_text); any other key is allowed
- entity: required noun (text), plural (text), population (choice); optional -
- schema: required ui_label (text), source (element source), null_values (text_list), strip (bool), input_fields (elements field), tier1 (element tier); optional description (long_text), comment (long_text), tier2 (element tier), completion (completion)
- source: required type (choice); optional -; types: local_tsv, local_parquet
- field: required type (choice); optional ui_label (text), categories (text_list), precision (whole_number), scale (whole_number), format (text), time_unit (text), time_zone (text), original_name (text), is_entity_id (bool), null_values (text_list), strip (bool)
- join: required ui_label (text), ingredients (ingredients), tier1 (element tier); optional description (long_text), comment (long_text), labels (mapping), tier2 (element tier)
- group: required ui_label (text), plots (elements plot); optional description (long_text), comment (long_text)
- plot: required ui_label (text); optional plot_engine (choice), description (long_text), comment (long_text), taxonomy (taxonomy), target_dataset (choice), mapping (mapping), layers (element_list layer), theme (choice), facet_by (free), palette (free), labels (mapping), guides (free), filters (free), tier3 (element tier)
- tier: required steps (steps); optional data_engine (choice)
- plot_defaults: required -; optional palette (free), theme (choice), layers (element_list layer), random_state (whole_number)
- layer: required name (choice); optional params (params), comment (long_text)
- step: action (choice), comment (long_text); then the parameters of the action (the detail of an action gives them)
- tiers: a schema has tier1, tier2; a join has tier1, tier2; a plot has tier3
- kinds of a key: text = one line of text; long_text = text over one or more lines; bool = true or false; whole_number = a whole number; choice = one value of the named source `choices_from`; text_list = a list of texts (may be empty); mapping = a mapping of a name to a value; element = a nested element of this file (`element`); elements = a mapping of ids, each an element of this file (`element`); element_list = a list, each item an element of this file (`element`); ingredients = an ordered list of {dataset_id: <table id>} from `choices_from`; the first is the base; steps = an ordered list of steps; each step's action is a choice of the place, its parameters come from the action's registry entry; params = the arguments of the component the layer names, from its registry entry; taxonomy = one term per axis of gallery.axes, from gallery.terms; completion = the completion block of a table (the keys of `completion.keys`); fixed = written by the app; shown, not edited; free = the form of the value is not described as data: written as YAML text and judged by the checker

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
- polars_rank: Replace the values of a column by their rank (1 for the smallest).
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
- polars_round: Round numbers to a number of decimals.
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
- annotation: annotate, geom_abline, geom_blank, geom_crossbar, geom_errorbar, geom_errorbarh, geom_hline, geom_label, geom_linerange, geom_pointrange, geom_polygon, geom_rect, geom_segment, geom_spoke, geom_text, geom_vline, ggtitle, labs, stat_function, stat_identity, stat_summary, stat_unique, xlab, ylab
- comparison: geom_bar, geom_col
- coord: coord_cartesian, coord_equal, coord_fixed, coord_flip, coord_lims, coord_trans
- correlation: geom_bin_2d, geom_count, geom_density_2d, geom_point, geom_pointdensity, geom_raster, geom_tile, stat_bin_2d, stat_density_2d, stat_ellipse, stat_hull, stat_sum
- distribution: geom_boxplot, geom_density, geom_dotplot, geom_freqpoly, geom_histogram, geom_jitter, geom_qq, geom_qq_line, geom_rug, geom_sina, geom_violin, stat_bin, stat_bindot, stat_boxplot, stat_count, stat_density, stat_ecdf, stat_qq, stat_qq_line, stat_sina, stat_summary_bin, stat_ydensity
- evolution: geom_area, geom_line, geom_path, geom_quantile, geom_ribbon, geom_smooth, geom_step, stat_quantile, stat_smooth
- facet: facet_cols, facet_grid, facet_labeller, facet_margins, facet_null, facet_rows, facet_scales, facet_space, facet_wrap
- guide: guide_colorbar, guide_colourbar, guide_direction, guide_label, guide_legend, guide_ncol, guide_none, guide_nrow, guide_reverse, guide_title, guides
- position: position_dodge, position_dodge2, position_fill, position_identity, position_jitter, position_jitterdodge, position_nudge, position_stack
- scale: scale_alpha, scale_alpha_continuous, scale_alpha_discrete, scale_alpha_identity, scale_alpha_manual, scale_color_brewer, scale_color_cmap, scale_color_cmap_d, scale_color_continuous, scale_color_discrete, scale_color_distiller, scale_color_gradient, scale_color_gradient2, scale_color_gradientn, scale_color_hue, scale_color_identity, scale_color_manual, scale_color_viridis_c, scale_color_viridis_d, scale_fill_brewer, scale_fill_cmap, scale_fill_cmap_d, scale_fill_continuous, scale_fill_discrete, scale_fill_distiller, scale_fill_gradient, scale_fill_gradient2, scale_fill_gradientn, scale_fill_hue, scale_fill_identity, scale_fill_manual, scale_fill_viridis_c, scale_fill_viridis_d, scale_linetype, scale_linetype_discrete, scale_linetype_identity, scale_linetype_manual, scale_shape, scale_shape_discrete, scale_shape_identity, scale_shape_manual, scale_size, scale_size_area, scale_size_continuous, scale_size_discrete, scale_size_identity, scale_size_manual, scale_stroke_continuous, scale_stroke_identity, scale_x_continuous, scale_x_date, scale_x_datetime, scale_x_discrete, scale_x_log10, scale_x_reverse, scale_x_sqrt, scale_x_symlog, scale_x_timedelta, scale_y_continuous, scale_y_date, scale_y_datetime, scale_y_discrete, scale_y_log10, scale_y_reverse, scale_y_sqrt, scale_y_symlog, scale_y_timedelta
- theme: element_blank, element_line, element_rect, element_text, theme_538, theme_bw, theme_classic, theme_custom, theme_dark, theme_dashboard, theme_gray, theme_legend_position, theme_light, theme_linedraw, theme_matplotlib, theme_minimal, theme_publication, theme_seaborn, theme_tufte, theme_void, theme_xkcd
