## Test Lab — Quick Reference

**Test Lab** is a toolbox of stateless data-preparation utilities — each tool runs to completion and returns a downloadable result. Closing a tool resets it; nothing persists between runs except files you explicitly save.

### ID Reconciliation
Match two ID sets from different files (exact + fuzzy matching, pattern-based transformation suggestions), then save the result as a named ID transformation. One key column per run — composite keys belong in Blueprint's Joint Designer.

### Data analysis recipe Scaffolding
Generate a boilerplate data analysis recipe from uploaded files: inferred field types, primary-key candidate hints, and empty wrangling/plot stubs for you to fill in. Optionally bakes in ID Reconciliation steps produced above.

### Dummy data
Generate synthetic test data matching a schema (AquaSynthesizer), including named error scenarios, for testing data analysis recipes without real data.

### Anonymise
Anonymise a column in an uploaded file, producing an anonymised output plus a mapping file for later de-anonymisation (join the mapping back in Blueprint).

### Prepare and check files
Checks data files together (their ids and values) and writes corrected copies with a record of the changes; your own files are not changed. It also turns a .csv, .xlsx or .xls file into the tab-separated UTF-8 file that HOME reads; in an Excel workbook you tick the tabs to take.

### Access
Test Lab is gated by `test_lab_enabled` — available in developer and qa app features only, not visible to scientist-facing app features files.
