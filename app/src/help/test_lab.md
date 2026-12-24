## Test Lab — Quick Reference

**Test Lab** is a toolbox of stateless data-preparation utilities — each tool runs to completion and returns a downloadable result. Closing a tool resets it; nothing persists between runs except files you explicitly save.

### ID Reconciliation
Match two ID sets from different files (exact + fuzzy matching, pattern-based transformation suggestions), then save the result as a named ID transformation. One key column per run — composite keys belong in Blueprint's Joint Designer.

### Dummy data
**Dummy data from your files** makes test files in which one real id, in the id column you choose, gets the same fake id in every file. The other values are picked from your own files, so they are real values (except the columns you choose to invent): this is not anonymisation. An older tool below it makes demo or stress-test data from one file or from a list of column names. When you give it a file, it copies category values and number ranges from that file: these are real values too.

### Anonymise
Anonymise a column in an uploaded file, producing an anonymised output plus a mapping file for later de-anonymisation (join the mapping back in Blueprint).

### Prepare and check files
Checks data files together (their ids and values) and writes corrected copies with a record of the changes; your own files are not changed. It also turns a .csv, .xlsx or .xls file into the tab-separated UTF-8 file that HOME reads; in an Excel workbook you tick the tabs to take.

### Access
Test Lab is gated by `test_lab_enabled` — available in developer and qa app features only, not visible to scientist-facing app features files.
