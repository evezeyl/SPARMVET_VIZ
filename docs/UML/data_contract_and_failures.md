# How the app checks your data, and what happens when it does not match

Written for the person running an analysis, not for a developer. It answers the question a
scientist actually asks: "how do I know the plot in front of me is built from the data I think it
is, in the shape the recipe expects?" Backed by `REQ-VIZ-DATA-02` in `REQ-CORE`
(`.claude/design/uml_model_plan.md` section 3); see `quality_goals.md` section 3 for the sibling
goal about stale results.

## The two different things "my data is wrong" can mean

1. **The recipe itself doesn't make sense.** A step list with a typo in an action name, a join
   that references a dataset that doesn't exist, a YAML file that doesn't parse. This has nothing
   to do with your actual data file — it would be wrong for any data.
2. **Your data doesn't match what the recipe expects.** The recipe says there should be a column
   called `sample_id`; your file has `Sample_ID`. The recipe expects a numeric `Year`; your file
   has text in that column. This is specific to the file you loaded today.

Both are checked by the same two functions everywhere in the app — but **HOME and BLUEPRINT use
them differently, on purpose**, because the two spaces have opposite jobs.

## HOME: the recipe is checked at start, your data when you choose the recipe

HOME is where you run an already-built recipe. You likely did not write it, and in some
deployments there is no BLUEPRINT at all to fix it in. So HOME's checks are not a button — they
run by themselves, at two moments:

- **When the app starts, the recipe itself** (its structure) is checked, for every recipe the app
  can find. A recipe with a bug (a step or key the app does not know, an included file that is
  missing, a YAML error) **never appears in HOME's recipe selector** and never opens by itself.
  The "Data analysis templates" panel in the left sidebar shows, beneath the selector, which
  recipes were left out and why — the problem, and who to contact about it.
- **When you choose a recipe, your data** is checked against what the recipe expects. A problem
  of the data never removes the recipe from the list: it is the **file** that is refused, not the
  recipe.
  - A file the recipe needs and that is not there yet is normal: HOME names the file and its
    table and shows nothing. Provide the file (upload it in Data Import, or put it where the
    recipe expects it), then choose the recipe again.
  - A file that is there but does not fit (a column missing, a value that does not fit the
    column's type) is refused, and HOME says which file, what is wrong, and where to look: a file
    made by hand often has a misspelt header or a stray value. If the file is right, the recipe
    may need a change: ask the contact.
  - A table with no rows is accepted, with a warning: either it is empty on purpose, or its format
    is wrong in a way the checks did not catch, so look at the file.
- **The empty choice is always there.** The first entry of the selector is "Choose a data
  analysis template"; you can go back to it from any recipe and choose another one.
- **Nothing opens by itself and nothing is checked in the background.** If you add or fix a data
  file while a recipe is chosen, choose the recipe again (or reload the page) to have it read.
- **The app never crashes because of a bad recipe or a bad file.** Everything that passes works
  normally.

This is deliberately stricter than BLUEPRINT. You cannot "run anyway and see what happens" in
HOME — a recipe with a bug is not offered, and a recipe whose data does not fit draws nothing
until the file is right.

## BLUEPRINT: checks while you build, information only

BLUEPRINT is the IDE for building and editing recipes. While you are building one, it being
broken is expected, not exceptional — the whole point is to see what is wrong and fix it. So
BLUEPRINT does not block you:

- **After each change** it checks the recipe you are building and shows "N errors, M warnings"
  with a list. Each problem points to the form field that fixes it. A recipe being built may
  hold placeholders; these are accepted.
- **On request** it shows what HOME would say about the recipe: the same check HOME runs, including
  the check of the data against the example data of the draft, in HOME's words.
- **On request** it also checks the recipe against the rules of a Gallery example.

A data-vs-contract problem shows you exactly where it is and, when the app can guess, what you
probably meant:

```
1_test_data_ST22_dummy.yaml: data_schemas.MLST: dataset cannot be loaded: Column(s) ['sequence_type'] declared in
input_fields for 'MLST' not found in the source file (expected file headers: ['Sequence Typ']).
Tip: The file header must match original_name exactly (spelling and case); the slug is used when no
original_name is given. Correct original_name, or remove the declaration.
```

(This is the message the check gives on the demo recipe when one `original_name` is misspelled; checked
2026-11-18. The unchanged demo recipe gives no problem.)

## If a recipe fails and there is nobody to fix it

Some deployments have no BLUEPRINT at all (`blueprint_enabled: false` — a static or
exploration-only deployment). If a recipe such a deployment offers has a bug, or its data file is
refused, a HOME user may not be able to fix it themselves. For that case the message names a
contact, resolved in two steps:

1. The recipe's own `info.contact` field, if the recipe author set one.
2. Otherwise the deployment's own `branding.contact` field.
3. If neither is set, nothing is shown — the app never invents a contact.

Contact resolution works even when the recipe is too badly broken to load normally — it reads
just the `id:`/`info:` part of the file directly, separately from the part that failed.

**This does not replace testing a deployment before release.** Catching a bad recipe during
deployment testing, before any user sees it, is still the first and better line of defense. This
gate is the second line, for drift after release — a data file that changes shape on disk, a
recipe hand-edited on the server after the fact.

**If the deployment names the recipe that opens** and that recipe has a bug: when the selector is
shown, HOME opens on the empty choice and shows the error of that recipe (no other recipe is
opened for you); when the selector is hidden (a static page), the app does not start and the
message says what failed and whom to contact.

## What happens if a recipe gets past both checks and still goes wrong while running

Passing the checks does not mean nothing can go wrong — a file can disappear between the check
and the moment a plot actually renders, for instance. When a recipe opens, every plot is drawn
once; a plot that cannot be drawn does **not** remove the recipe (it may be a problem of the data
file, not of the recipe): a notice names the plot and the reason, the other plots open, and the
plot shows its own error in its place. When that happens during an active HOME
session, the failure is now captured into the session's own "Processing Issues" log (visible in the
right sidebar) with what broke and which component it was, instead of only a plain red error on
the plot itself. This is a first, partial step — not every kind of runtime failure is covered yet
(see "What is still open" below).

## What the underlying engine does with a mismatched column, with no check at all

Worth knowing regardless of which check you rely on: what does the engine itself do with a
mismatched column name, with nothing checking at all?

- An `input_fields` entry that matches no real column in your file **stops the dataset from loading**,
  with a message that names the column and the file headers it expected. The engine does this by
  itself, while the dataset is built; the data-vs-contract check only runs it ahead of time (checked
  2026-11-18 on the demo recipe with one misspelled `original_name`).
- There is no `output_fields` any more (removed 2026-11-13). To keep or drop columns, end the step
  list of the table or join with a `polars_select` step; a step that names a column that is not there is reported by the
  same check, which runs the steps of each table on one row (code: `validate_data_analysis_recipe_data`).

A wrong `input_fields` name is reported, so a plot cannot quietly be built without the field you thought it used. HOME's checks run by themselves (the recipe at start, your data when you choose the recipe), so nobody has to remember to press a button.

## How this relates to reproducibility

Reproducibility (`quality_goals.md` section 2) guarantees that the *same* data and the *same*
recipe always give the *same* result — a cache-key match, a seeded random component. It says nothing about whether that repeatable result is the one you meant to build.
The data-contract check is the other half: it is what tells you, before you trust the number,
whether the recipe actually read the column you think it read. Reproducible-but-wrong is still
wrong — the two checks exist for different failure modes and neither one covers the other.

## What is still open

- The app cannot yet tell a bug of the recipe from a problem of the data file in every case: a
  step that cannot run on your data (for example one that keeps a column that does not exist) is
  told as a problem of the file. If the file is right, ask the contact.
- Runtime capture ("What happens if a recipe gets past both checks" above) is wired for the most
  common path (a plot's underlying data failing to materialize) but not yet for every kind of
  mid-session failure (a plot component itself failing to render, a T3 audit-apply failing, an
  upload being rejected).
