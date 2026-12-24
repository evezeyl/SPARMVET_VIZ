## Scatter Plot

> 📊 Evolution · 🔢 1 Year, 1 Numeric, 1 Categorical · 📈 Simple · ⚙️ geom_point · 🎯 trend · 📏 individual points

### Suitability
Shows individual measurements against a date, one dot for each isolate. A scatter plot shows association or a time pattern; it does not show a cause.

### Data Schema (Tier 1)
- `example_data.tsv` contains headers: id, date, growth_index, species. The column `date` is read as a date (`type: Date`, `format: '%Y-%m-%d'`): read as text, each of the 100 dates became its own category and the labels overlapped.

### Transformation Logic (Tier 2)
- None. Each row is one dot.

### Interpretations
- Look for a pattern over time (a rise, a fall, a seasonal swing) and for dots that stand apart. Here the invented values show no pattern.
- A scatter plot between two numeric variables shows association, not cause; with a date on the x axis it shows a time pattern.

### About the data
The data are invented for this example; no number here is a measurement. Made by `assets/scripts/gallery_synthetic_data.py`, with a fixed seed (20261203): 100 invented isolates; `date` is a day from 1 January 2024 on.

### Inspiration & Resources
- [Inspired by R Graph Gallery](https://r-graph-gallery.com/scatterplot.html)
