<!-- This file holds the long detail moved out of DEMO_CHEATSHEET.md on 2026-12-06 (the old part after the line "----": B blocks, C, D, E, F). Nothing was changed. The short checklist is in DEMO_CHEATSHEET.md. -->

# Demo 
## B. The 30 minutes of essentials 

Note: I have one colleague helping me not to forget and direct the demo - she will control I do not forget any important thing on the check list -> so we can make sub-checklist to factilate her work. 

The detail of how the demo proceeds (what to click and say, block by block; it follows the order of your timeline and your walk checklist above):



### B0 Why this app (1 min, no clicks)

Read the list "Why this app" at the top. Say: "The same figures every time, and no silent changes. The data are dummy data."

### B1 One app, different settings (4 min)

Show the three tabs, in this order, with the table "What can be switched on or off" at hand.

1. Instance 1 (8001, branding example). It opens at once, with the institute's banner and the figshare plots ("Showing 100 of 203146 rows" in the table). No recipe list, no filters, no mode, no export. Say: "Logo, colours and title are settings of the deployment, not code. A plot of more than a million rows only warns; nothing is refused."
2. Instance 2 (8002, simple exploration). Opens at once. "Table to view" and Filters. No audit. Say: "The pipeline user never uploads anything: the pipeline handed the data. You can look and filter; a result never changes."
3. Instance 3 (8003, full developer). "Home" and "Gallery", a list of recipes, filters, import, sessions, audit.

Say: "One installed app. The people who run it decide what each user can do; the user is told."

### B2 A simple recipe: cgMLST (3 min)

On instance 3:

1. Left panel "Data analysis templates": the list says "Choose a data analysis template". Pick `cgmlst_hamming`.
2. Nothing loads. This recipe has no example data, so the tables wait and the page names each table: "has no data file in this session yet". There is no "Replace it or continue" question. Say: "A template holds the method. The data are yours: you bring them." Open the left panel "Data Import", "Browse...", choose the two files in `USER_DIRECTORY/demo_data/converted/small/` (`..._Streptococcus_uberis_hamming_distance.tsv` and `..._Streptococcus_uberis_additional_information.tsv`). Assign the hamming file to `hamming` and the other to `additional_information`. Press "Validate & Apply". One result line names both files ("2 file(s) imported and kept by the app"). Wait for the plots.
3. Group "Typing QC": plot "Isolates with missing alleles" (title "Number of isolates per category of missing alleles", note "Counts only; the categories are not a standard."; small set: bars 2 and 1, categories 11-20 and 21-30), plot "Percent of alleles typed per isolate". Group "Hamming distances". The small set has 3 isolates; the points are blue (no pair at 7 or less).
4. Say: "The same recipe on another dataset: no new app, no new script" and, if time allows, do C6 (the larger dataset: other main data, a new session, red points for the close pairs).

**Message:** a recipe is the method; the data are yours; a recipe is reusable.

### B3 A more complex recipe: the app reacts (4 min)

1. In the list "Data analysis template" pick `1_test_data_ST22_dummy`. This template has example data and no session yet, so the page asks "Replace it / Continue"; press **Continue** (if the template already has a session, the list of its sessions comes instead, see B6). Wait for the plots (more tables and plots to build, so it takes longer than cgMLST).
2. The line "This session runs on its copy of the template 'ST22 Dummy Dataset' (taken <date>). An edit of the template file does not change this session's tables, plots or export." Say: "Your session keeps its own copy of the recipe."
3. The red block: say "The app checks the ids across the tables, tells you, and never repairs." Press "I have read this".
4. Title row "ST22 Dummy Dataset" with the Mode control. Group tabs: "📊 Quality Control", "AMR Profiling Insight", "Plasmid Dynamics", "❓ Curiosity plots", "💊 AMR and ☠️ Virulence", "🐱 Cat". Plot tabs inside: "QC Reads Horizontal Barplot", "Assembly Quality Dotplot".
5. Under the plot: "Data Preview (max. first 100 rows)" with "42 rows". "Table to view": "Source (as read from the file)", "T1 (after tier 1)", "T2 (after tier 2)", "T3 (the table the plot shows)". Say: "T1, T2, T3 are the steps your table went through: load and clean, reshape, summarise." (Say "tier" only if asked.)
6. Left panel, open one at a time, one sentence each: "Info", "Filters", "Data Import", "Export / Import", "Session Management".

**Message:** you can follow what happened to every table, and the app adapts to the recipe you choose.

### B4 Exploration: filters that never change a plot (4 min)

Mode is "Exploration". Caption: "Exploration: look at the data. Filters change the table you view, never a plot. Nothing here is saved."

1. Table to view: T3. The preview says "42 rows".
2. Left panel "Filters". Under "Add filter row:" choose the column `total_reads`, the operator "≥ greater or equal", type `3000000`, press "+ Add", then "Apply (1)".
3. The preview says "1 preview filter(s) on, not saved; they change this table only, never a plot" and "11 rows". The plot did not change.
4. Press "Reset".

Say: "This is looking, not changing. Nothing here is saved or exported."
**Message:** exploring is safe: it never touches a result.

### B5 Audit: a step with a reason (7 min)

The story: *sample 16632098 had a failed run. We want it out of the resistance results, but we keep it in the quality results.* (Dummy data: say so.)

1. Press **Audit** in the Mode control. Caption: "Audit: your steps change the plot and the export, and are saved with the session." The group tabs go away: one plot is shown at a time ("Plot shown: QC Reads Horizontal Barplot"). The Compare switch "Compare with the original" and the right panel "Pipeline Audit" appear.
2. The panel "Path of the data" shows how the tables are built (legend: square = table, circle = figure; grey, teal, red, black, yellow; "*" = holds an audit step). Say: "This is the list of the steps your table went through. The lineage view may still have rough edges."
3. In the list click "ResFinder: Table, T1". Under "Chosen places" press **Show**. The band says "Shown: ResFinder: Table, T1. Original Recipe"; the preview says "Viewing: T1, original" and "57 rows". The plot area says "No figure: ResFinder: Table, T1 is a table, not the Result data (T3) of a plot." and "7 plots are built from it".
4. Left panel "Filters": column `sample_id`, operator "∉ none of", value `16632098` (pick it from the list), "+ Add". The bar above the table ("Create an audit step", switch "Condition on rows" / "Drop columns") says "sample_id ≠ 16632098 (rows with no sample_id records are kept)".
5. Press **Try**. The fold-out says: "TRIAL: Nothing applied, saved, nor exported." and "ResFinder: Table, T1: the step removes 5 rows of 57 here (table changed)." and "Try is a test. To apply, press Add."
6. Right panel "Pipeline Audit", "Add the step to the audit pipeline": type the reason in "Reason for this step (required, one for all places)", for example "failed run, removed from the resistance results only". Optionally your initials. Until there is a reason the button says: "Write a reason to add this step. A step is never added without one."
7. Press **Confirm and add**. Notice: "Step added to the audit pipeline at ResFinder: Table, T1. Written at 1 of 1 place." The card: "Written at ResFinder: Table, T1", "7 plots are built from there.", "User verified (<date time>)", "Reason: ...".
8. In "Path of the data" click "AMR Heatmap: Result data, T3" and **Show**. Badge "Plot: Audited"; "1 audited step(s) on this plot"; "its table changed". The preview says "Viewing: T3 (audited)" and "52 rows" (it was 57).
9. Switch **Compare with the original**: two panes "Original (before your audit steps)" and "Audited (after 1 step)". Switch it off.
10. Show "QC Reads Horizontal Barplot: Result data, T3": "42 rows", "no audited step for this plot yet: identical to the Result". Say: "The same sample is still in the quality results."

Say: "A condition keeps the rows that match it. Every step needs a reason. The app does not judge the reason. It tells you how many rows go and where."
**Message:** you can correct a result, in the open, and the correction is written down with its reason.

Checked on 2026-12-04 (5 of 57, 57 to 52, 42 unchanged).

**How to choose the place of an audit step (Eve, 2026-12-06).**
- Choose a place in "Path of the data". Everything in yellow (amber) is built again from it.
- The column of the condition must exist at that place. A metadata column exists only after the metadata join: the tables marked "[+ meta]".
- Go as far left as possible, while the yellow still covers only what the decision is about.
- Check with Try first (rows removed per place, what the place reaches). Then "Confirm and add".
- A look-up table is a poor place for an audit step.
- ST22 Anchor (a joined table) reaches only its own T2 and its plots. The T1 of an original table reaches every analysis built from it.
- Simple lineages are easier to audit. Think about the lineage when you build a recipe.

**Removing one sample from several tables (Eve, 2026-12-06).**
- "All original tables of this group" chooses all original tables of a group.
- The condition must fit at each place: the column must exist there. The sample need not be there: "removes no row" at that place is fine. Confirm anyway, so the export does not flag a PARTIAL decision.
- Tables without the id column (for example look-up tables) must be done one by one.
- Choosing several, but not all, places of a group is not possible yet (task LINEAGE-CHOOSE-SOME).
- Example tested by Eve: filter ST = 57 on ST22 Anchor, then check in Exploration: 2 samples with ST57.

### B6 Sessions: your work is kept (3 min)

1. Left panel "Session Management": a card "1_test_data_ST22_dummy" with the data files and dates, "metadata m1: ...", and "Audit of ST22 Dummy Dataset: ...: 1 step(s), saved 1 time(s)". Buttons "Restore", "Delete Session", "Export Active Session (.zip)". The cgMLST sessions are more cards. A session name can be edited; the app says "Name saved."
2. Press F5 (reload). The recipe is not chosen yet. Choose `1_test_data_ST22_dummy` again. Nothing loads by itself: the page shows the list "Sessions of this template" with one line for each session (its data, its metadata, "Audit steps: 1", "Last used") and the buttons "Continue this session" and "Start a new session with data I choose". Press **Continue this session**. The session loads with its own data and its own copy of the recipe. The band says "Restored session: 1 audit step is applied." and the Mode is Audit (a session with audit steps reopens in Audit mode).

Say: "A session is a folder: the recipe copy, the data copies, your steps. Nothing is lost on reload, and the app never opens a session by itself: you choose. A session made on other data is another session."
**Message:** your work is saved with the recipe and the data it was made on.

### B7 Export: someone else can redo it (3 min)

1. Left panel "Export / Import". Type a name in "Bundle label / name". Optional: tick "Also include a reproducibility/reimport bundle". Choose the "Report format" (HTML is the default). Press **💾 Export Bundle** and wait for the download: it can take 60 to 85 seconds with no progress bar. Say so aloud ("it builds every plot and the report; I will talk meanwhile").
2. Open the zip (`YYYYMMDD_HHMMSS_<name>_results.zip`). Say what is inside (seen on 2026-12-04): `plots/` (one picture each), `<table>/T1_data.tsv` and, where your step changed the table, `T1_data_audited.tsv`; `audit_steps.yaml` (your step with its reason and "user_verified"); `audit_recipe/1_test_data_ST22_dummy_audit.yaml` (the recipe with your step written in); `audit_log.md` and `audit_log.jsonl`; `id_log.yaml`; `effective_run.yaml`; `README.txt`; `report.qmd` and `report.html`.
3. Open `README.txt`: it records the software versions (app, python, polars, plotnine), the git commit and the recipe copy the figures ran on. Say: "Same data, same recipe, same versions: the same result."

4. Re-import: the Export / Import panel can import a bundle made with "Also include a reproducibility/reimport bundle". A re-imported bundle (exported with the reproducibility part ticked) becomes its own session, listed in Session Management, with the message "Imported as a session of '<recipe>': see Session Management" (and " or choose the template to continue it." when the template is in the deployment). A bundle exported without the reproducibility part is refused with a plain sentence ("This bundle has no reproducibility recipe and no data ..."); it is never turned into a template. Importing a bundle into the same app it was exported from, on the same data, makes no new session and says "This bundle is already a session here"; import it on another machine or user folder to see "Imported as a session".

**Message:** the export holds the result and what you changed and why. Exploration is never exported.

### B8 Close (1 min)

"Today you saw HOME. There is also a Gallery of examples (I can show it in the details). The app is still in development and there may be bugs; the known limits are on the last page. A separate 30-minute meeting afterwards covers how it is built, for those who want it."

---

## C. The 15 minutes of details (pick what the room asks for)

Each topic is 2 to 4 minutes. Pick from the menu; do not do all.

The Gallery is in your walk checklist above (at the end of the 30 minutes, or in the details). 30 minutes will not show every detail: C1 to C6 are a menu.

| # | Topic | Instance | Minutes |
|---|---|---|---|
| C1 | Gallery | 3 | 2 |
| C2 | Your own data, and a refusal in plain words | 3 | 3 |
| C3 | Metadata update: steps re-measured | 3 | 3 |
| C4 | A pipeline hands its data to the app | 2 | 2 |
| C5 | The recipe changed: "Keep my copy" | 3 | 3 |
| C6 | cgMLST: the larger dataset (**only if tested on Saturday**) | 3 | 4 |

### C1 Gallery

Top left "Gallery". Left panel "Example" with "Select an Example" (for example "2D Bin Density"); "🔍 Gallery Taxonomy" with "Family (Purpose)", "Data Pattern", "Difficulty", "Primary Geom", "What it Shows", "Sample Size", and the buttons "Clear all ticks" and "Apply". Tabs in the centre: "Plot Preview", "Data Sample", "YAML Example"; below "Visual Cookbook: Guidance".
Say: "Inspiration: what the app can already draw. The data are invented. To use an example you copy its recipe text by hand."
**Message:** you can see what is possible before you ask for it.

### C2 Your own data, and a refusal

Choose the `1_test_data_ST22_dummy` session. Left panel "Data Import": "Data file(s) — assign each file to a dataset below", "Browse...". Choose `/tmp/bad.tsv`. It says "Upload complete" and "Assign each file to a dataset:". Pick the dataset `ResFinder`, press "✅ Validate & Apply".
The panel names the file and the reason: "Column(s) ['gene', 'identity', 'overlap', 'predicted_phenotype'] declared in input_fields for 'ResFinder' not found in the source file (expected file headers: ['%Identity', '%Overlap', 'Gene', 'Predicted Phenotype'])." and "Correct the column headers of the file so that they are spelled exactly as the expected file headers above (upper and lower case count), then upload it again." Notice: "⚠️ Nothing was imported: 1 of 1 file(s) cannot be used — see the reasons above."
The page also says: "CSV and Excel files are refused: convert them to a tab-separated file first."
Say: "All files pass or none is imported. Your file is never changed; the app keeps a copy in the session."
**Message:** a wrong file is refused in words you can act on.

### C3 Metadata update: steps re-measured

First add the step of B5 (so there is one). Then "Data Import", "Browse...", choose `/tmp/test_metadata_new.tsv` (same ids, one country changed), assign `metadata_schema`, press "✅ Validate & Apply". Notice: "Metadata of this session: m1 -> m2: a new metadata file, test_metadata_new.tsv (<date>), uploaded in Data Import. The tables that read it (metadata_schema, QA_aggregated_no_key, QA_year_types) are built again from it, and so is every table and plot built from them; the audit steps of the session are applied again and re-measured." The result block starts "Last metadata update: '<file>'".
Say: "New metadata, same ids: your steps are applied again on the new metadata and measured again. If a step cannot run any more it is set aside and told, never silently dropped." (The card wording "Applied again on metadata m2 ..." and "SET ASIDE" comes from the design page: **not checked on screen**. The upload now also raises the recipe-run counter, changed 2026-12-05: **not checked for this case**.)
If you upload the same file twice the app says it is already in use (seen in red under the file).
**Message:** a change of the data never silently changes your steps.

### C4 A pipeline hands its data to the app

Show instance 2 (simple exploration). It did not ask a question: the deployment file (`testing/deployments/pipeline_test.yaml`) names a data file the pipeline wrote (`pipeline_data:`, here `testing/data/by_dataset_id/pipeline_data.yaml`). HOME copies every file in it into a session, with no question. If one file is missing, nothing is imported and the page says so.
Say: "The pipeline user never uploads anything."
**Message:** the same app can sit at the end of a pipeline.

### C5 The recipe changed

Safe way to show it live (checked on a scratch copy of the recipes folder, same flow):
1. In `testing/recipes/1_test_data_ST22_dummy.yaml` change `version: '1.8'` to `version: '1.9'`.
2. F5, choose the template: the list marks the older session; press "Continue this session"; the notice comes first, after that.
3. An amber notice: "The template 'ST22 Dummy Dataset' has changed since this session took its copy (the template file was last changed on <date>). Parts that differ: the recipe's info (info). This session goes on with its own copy until you choose. 'Keep my copy' hides this notice until the template changes again. 'Start a new session on the new template' leaves this session as it is (it stays in the session list and can be restored) and starts a new session without audit steps and without data: you choose its data." Buttons "Keep my copy" and "Start a new session on the new template".
4. "Keep my copy" continues the old session. "Start a new session" keeps the old session in the list; it asks first and names what the old session holds.
5. Afterwards: `git checkout testing/recipes/1_test_data_ST22_dummy.yaml`.

Say: "The session does not change by itself. You choose, and nothing is deleted."
**Message:** nothing changes your work behind your back.

### C6 cgMLST: the larger dataset

On instance 3, in the `cgmlst_hamming` session on the small data (B2). "Data Import", choose both files of `USER_DIRECTORY/demo_data/converted/large/` (`..._Streptococcus_dysgalactiae_hamming_distance.tsv` and `..._additional_information.tsv`), assign them to `hamming` and `additional_information`, "Validate & Apply". The page asks "This starts a new session": "These files are other main data than the session you are on ... This starts a new session on the original recipe. Your audit stays in the session '...'". Press "Apply: start a new session" (or "Cancel: change nothing"). One new result line names the two large files. The plots are drawn from the large data and the close pairs (Hamming distance 7 or less) are red.

**The cgMLST result to show (checked by a scientist agent on the large data; report `tmpAI/panel/cgmlst_scatter/report.md`).**
- In "Hamming distances": x = loci missing in either isolate of the pair; y = Hamming distance over loci called in both isolates; red = distance 7 or less.
- 20 of 2,211 pairs are 7 or less. 11 are normal (17 to 21 loci missing). 9 all involve the isolate 19098487_3_Stre_fasta, which misses 210 of 372 loci (56 %). It is compared on about 160 loci, so it looks close. A low distance on few loci is not close relatedness.
- Demo story: find the cluster on the right of the scatter. Remove that isolate with an audit step and the reason "56 % of loci missing". The pair table has two id columns, so the condition needs two rows: isolate1 none of X and isolate2 none of X. The 9 red points it caused disappear.
Choosing the template again shows both sessions in the list (small and large data); each "Continue this session" loads its own data.
Say: "The same recipe on another dataset. No new app, no new script."
**Message:** a recipe is reusable.

---

## D. The last 15 minutes: questions

Short answers. Say "I do not know yet" when it is so.

| Question | Answer |
|---|---|
| Can I trust the result? | The app cannot make a result true. It shows every step, needs a reason for every change, and the same data and recipe give the same result. The README of an export holds the versions and the git commit. Trust is yours, after checking. |
| Is it safe to run a recipe? | A recipe is code. The app runs only a list of registered actions and checks formulas against an allowed list. Not proven secure: use recipes from people you trust. |
| Can I use my own data? | Yes, in Data Import, where the deployment allows it. Tab-separated files only, with the headers the recipe reads. CSV and Excel are refused: convert first. The app keeps a copy; your file is not changed. |
| Can I write my own recipe? | Recipes are YAML files, written by a recipe maker. A visual helper (BLUEPRINT) exists but is being redesigned and is not shown. |
| Can I change colours or add a plot in HOME? | No. A plot is what the recipe says. Only the seed of a random layer can be changed (Reshuffle). |
| I made a mistake in a step. | The bin on its card removes the step at that place. Other places of the same decision keep it until you remove it there (**not checked on screen**). |
| What does "keep" mean in a condition? | A condition keeps the rows that match it. The app writes it in words, for example "(rows with no identity records are removed)", and counts the rows. |
| Does it do statistics? | No. It shows tables and plots. The limits of a category, such as "31+", are the recipe maker's choice. |
| Is it multi-user? | No login. One user folder for one deployment. A deployment shared by many people needs care (not solved). |
| How big can the data be? | A plot of more than 1,000,000 rows only warns. With invented data a histogram of 2,000,000 pairs opened in about 10 seconds. The figshare table (203,146 rows) opened in the check. |
| Does it run in Galaxy? | Designed for it, not proven on a platform. The Galaxy and IRIDA connectors are not working integrations yet. |
| Where are the maps, R and trees? | Planned, not built. This is for the architecture meeting. |
| Can the export be run without the app? | The export holds the audit steps, the original recipe and the original data. An import into the app, on the same or another computer, applies everything again. There is no independent rerun of an audit (D-1311). |
| Who do I contact? | The recipe's `info.contact` (the Info panel), else the deployment's contact. Open source and contribution: **your answer** (the repository is not settled, see `FOR_EVE/demo/README.md`). |

**Last line of the session.** "A separate 30-minute meeting for bioinformaticians covers how it is built. Tell me if you want it."

---

## E. If something goes wrong

| Problem | What to do |
|---|---|
| An instance does not answer | Look at its terminal for a line starting `ERROR` or `Traceback`. Ctrl+C, run the same command again (the commands are in Table 2, "Launch shortcut"). A busy port: `ss -ltnp \| grep :8003` shows the process; `kill <PID>` (**not run**). Or pick another port. |
| The first opening is slow | Wait for it. Talk about "Why this app" meanwhile. Another instance already open (Table 2) is the fall-back. |
| The audit walk fails | Say what happened. Show instance 2 (simple exploration), the exploration filter (B4), and the **export you made on Sunday** (zip and README, kept on the desktop). |
| The red id block gets in the way | Press "I have read this". |
| A wrong state (a leftover session) | Stop the instance, remove `USER_DIRECTORY/SPARMVET-VIZ_APP` (clean state, see "Demo launch"), start again. Sessions can also be deleted in "Session Management" ("Delete Session"). |
| The question "Replace it / Continue" does not appear | Normal in three cases: `cgmlst_hamming` has no example data (the tables wait, you upload); the template already has a session (you get the list of its sessions instead); instance 2 (the pipeline handed the data). |
| After an upload the page stays on "Opening the data analysis recipe ..." | Fixed (commit 233e8063, on `dev`, "a recipe waiting for its files opens after the upload"). If it happens anyway: F5, choose the recipe again. |
| You lose the thread | Go back to the message of the block (they are listed in B). |

Restart commands: Table 2 ("Launch shortcut"). Clean state: "Demo launch" (remove `USER_DIRECTORY/SPARMVET-VIZ_APP`).

---

## F. Known limits (to be worked on after this demo)
We made the little report (the pie report, path above) for this too. You will not go into this detail now: the first problem is to make the app efficient and low overhead so it can one day be deployed; the report is a good starter for discussion. The list below stays as more detail.
Note those limits must be revised because we have fixed small things now ! 

Data
- The id checks read one id column per table: pair tables (two isolates per row, as in cgMLST) are not checked on the second column
- A plot of more than 1,000,000 rows only warns; heatmaps of pair tables are slow
- Only tab-separated files can be imported (csv and Excel: convert first)
- Sorting a column in the data preview sorts only the rows shown (100), unless "All rows" is on. Switch "All rows" on before sorting, to look at the extremes (Eve's observation, 2026-12-06)
Audit
- A step is a row filter, a column drop or a removal by key; nothing else
- A step is written at one place (a table or a plot's Result data) and removed at that place: no "all plots" shortcut
- No colour, shape or size changes in the app
- No user identity: initials are typed, not checked
- The lineage view does not follow some joins (anti, right, full, cross); it says so
- The export does not hold the original recipe beside the audit recipe
- Choosing several, but not all, places of a group is not possible yet (task LINEAGE-CHOOSE-SOME)
- Lineage map (after the demo, tasks recorded, Eve's test of 2026-12-06):
  - The columns are levels (steps from the files), not tiers. "Original tables" = the T1 of the original tables.
  - The words "shown" and "*" can sit above or below a dot.
  - The switch "Around my selection" keeps only the lineage of the chosen place.

Sessions
- After a reload your steps are not on screen: choose the template and press "Continue this session" (or "Restore" in "Session Management")
- New main data starts a new session; the audit steps stay with the old data
- A session saved with another app or library version cannot be reopened; sessions made before this week are refused
- A bundle exported without the reproducibility part cannot be imported (refused in words); with it, the import makes its own session

Recipes and platform
- Recipes are written by hand in YAML; Blueprint and Test Lab are being revised and are not shown
- Recipe expressions are run as code: use only recipes you trust
- The app cannot always tell a recipe bug from a data-file problem
- A "static page" is the same app with interactivity off, not a static HTML file
- No login: one user folder for one deployment



-  