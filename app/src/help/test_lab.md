## Test Lab — Quick Reference

**Test Lab** is a toolbox of stateless data-preparation utilities — each tool runs to completion and returns a downloadable result. Closing a tool resets it; nothing persists between runs except files you explicitly save.

### Dummy data
**Dummy data from your files** makes test files in which one real id, in the id column you choose, gets the same fake id in every file. The other values are picked from your own files, so they are real values (except the columns you choose to invent): this is not anonymisation.

### Anonymise
Anonymise a column in an uploaded file, producing an anonymised output plus a mapping file for later de-anonymisation (join the mapping back in Blueprint).

### Prepare and check files
Checks data files together (their ids and values) and writes corrected copies with a record of the changes; your own files are not changed. It also turns a .csv, .xlsx or .xls file into the tab-separated UTF-8 file that HOME reads; in an Excel workbook you tick the tabs to take.

To combine several batch runs: first convert the files to tab-separated text, then stack the batches. The tool that stacks batches is not on the Test Lab screen yet.

### Access
Test Lab is gated by `test_lab_enabled` — available in developer and qa app features only, not visible to scientist-facing app features files.
