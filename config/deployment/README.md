# config/deployment/ — Deployments (ADR-048)

Deployments describe **how SPARMVET is deployed into a specific environment**: where data lives, which data analysis recipe loads at startup, which app features is active by default, and what type of system it is.

One Docker image + one deployment = one running SPARMVET instance.

## Directory Layout

```
config/deployment/
├── connect/
│   └── connect_template.yaml    ← Posit Connect template (DEPLOY-CONNECT-1)
└── templates/
    └── deployment_template.yaml          ← Full schema reference with inline comments

testing/deployments/             ← the deployments of the demo and of the tests (not shipped in a production image)
├── local.yaml                   ← Dev fallback (resolution level 4)
├── retest.yaml                  ← the retest recipes (testing/recipes/retest/)
├── pipeline_test.yaml           ← a pipeline hands its data: pipeline_data names testing/data/by_dataset_id/pipeline_data.yaml (W6; SPARMVET_PIPELINE_DATA overrides it)
├── 202612_demo_deployment.yaml  ← the owner's demo of December 2026 (no default recipe, no default data)
└── demo-vetinst.yaml, demo-vetinst-figshare.yaml, web-demo.yaml
```

The recipes, data and branding that these deployments use are in `testing/recipes/`, `testing/data/` and `testing/branding/` (D-0801).
Which recipes HOME offers is decided by the folder a deployment names in `locations.data_analysis_recipes` (for example `testing/recipes/retest/` offers only the retest recipes). The optional key `listed_data_analysis_recipes` (PROVISIONAL, D-0872) narrows it to the named recipes (file names without `.yaml`); a name that is not in the folder stops the app with a plain message. `202612_demo_deployment.yaml` uses it to leave out the recipes made only for tests.

## Deployment Resolution Order

The Bootloader finds the active deployment at startup (first match wins):

| Level | Source | Who uses it |
|---|---|---|
| 1 | `SPARMVET_DEPLOYMENT` env var | Galaxy XML wrapper, IRIDA container, Docker Compose, systemd |
| 2 | `~/.sparmvet/deployment.yaml` | Local PC scientist / admin |
| 3 | `/etc/sparmvet/deployment.yaml` | Institutional server (sysadmin) |
| 4 | `testing/deployments/local.yaml` | Developer running from the repo |

The active level is logged at startup: `[Bootloader] Deployment resolved at level N (label): path`

## Creating a New Deployment

Copy `templates/deployment_template.yaml`, fill in your paths and deployment type, and place it at the appropriate level. The three required location keys are:

```yaml
locations:
  data_analysis_recipes:     "..."   # YAML data analysis recipes and step lists
  user_data: "..."   # user-writable: the app builds its own folder SPARMVET-VIZ_APP here (sessions, stored tables, logs)
  gallery:       "..."   # gallery assets (read-only)
```

The keys `cache` (D-0731) and `raw_data` (D-1102: nothing reads it since a recipe names no data file) are removed: a deployment file that lists one is refused at start with one plain line. All location paths are relative to `project_root` (if set), otherwise relative to the folder the app is started from (`docs/reference/environment_variables.qmd`, "Where a relative path starts").

## The demo deployment of December 2026

`testing/deployments/202612_demo_deployment.yaml` is for the owner's demo: app features `developer`, no default recipe (HOME opens with no recipe chosen; the selector is visible), the shipped recipes folder, and `user_data: USER_DIRECTORY/` (the simulated user directory at the repository root, git-ignored, created on demand). PROVISIONAL. Start it with:

```bash
PYTHONPATH=. SPARMVET_DEPLOYMENT=testing/deployments/202612_demo_deployment.yaml ./.venv/bin/shiny run app/src/main.py --port 8000
```

Not built yet: the key for the place that receives the browser upload and the upload off unless declared (D-0439, D-0440), the write test at start. There is no `locations.logs` key: the logs always live in the app folder (D-0894). The store of uploads is built (session slice S5, D-0720, D-0746): an upload is copied into the app's store, and neither the user's file nor the recipe's file at its `source.path` is written. A recipe of the owner should still declare its data path under `USER_DIRECTORY/`, not under `testing/data/`. A recipe whose data is missing is rejected at start. Its test: `app/tests/test_demo_deployment_file.py`.

## Branding and the name of a deployment

A deployment has no name key (`deployment_name` was removed, D-0479, and is refused at start); describe the file in a comment at its top. What the user sees is in the `branding` block:

```yaml
branding:
  theme_css: "testing/branding/web_demo.css"       # layered over the default stylesheet
  banner:                                      # optional: shown at the top of the app and in the Deployment panel
    logo_url: "testing/branding/logo-no.svg"
    ui_label: "AMR Surveillance"               # the name (was `title`)
    description: "Norwegian Veterinary Institute"   # one line of text (was `subtitle`)
  contact: "team@example.org"                  # shown when a recipe is refused
  show_recipe_name: true                       # false hides the banner of the open recipe in HOME; true when absent
```

The old banner keys `title` and `subtitle` are refused at start with the new names.

The short paths above are those of the test deployments, which are started from the project folder. In your own file write full paths for `theme_css`, `logo_url`, `tab_icon` and `pipeline_data`: a short path there starts at the folder the app is started from, not at `project_root`.

## Deployment Types

| `deployment_type` | Adapter class | Notes |
|---|---|---|
| `filesystem` (default) | `FilesystemConnector` | Local PC, server, Galaxy-mounted dirs |
| `galaxy` | `GalaxyConnector` | Falls back to `_GALAXY_JOB_HOME_DIR` env var if `project_root` absent |
| `irida` | `IridaConnector` | **Not built yet:** the app does not start with it. Intended token: `SPARMVET_IRIDA_TOKEN` env var |

## Posit Connect Deployment (DEPLOY-CONNECT-1)

Posit Connect cannot install editable source packages (`-e ./libs/...`). The
`connect/` directory contains the deployment template and a bundle prep script.

**Quick start:**

```bash
# 1. Make the folder that will be sent, and list it (nothing is sent)
bash assets/scripts/bundle_connect.sh

# 2. Review / fill in config/deployment/connect/connect_template.yaml

# 3. Deploy (requires CONNECT_SERVER + CONNECT_API_KEY env vars)
bash assets/scripts/bundle_connect.sh --deploy
```

**Entry point:** `app/src/main:app` (the ASGI Shiny application object).

**Required environment variables on the Connect server:**

| Variable | Value | Purpose |
|---|---|---|
| `SPARMVET_DEPLOYMENT` | path to your filled-in deployment | Deployment resolution level 1 |
| `SPARMVET_APP_FEATURES` | e.g. `pipeline-static` | Override default app features |

**What `bundle_connect.sh` does:**
1. Checks the app entry point imports cleanly
2. Makes the folder `dist/release/connect/sparmvet/`: the files of `release/profile.toml` taken from the files git tracks, the wheels of the libraries in `pkgs/` (`uv build`) and `VERSION.txt`; lists every file
3. With `--deploy`, calls `rsconnect deploy shiny` on that folder, never on the checkout

What is sent, and how to add your own deployment file or recipes: `docs/deployment/deployment_guide.qmd` section 7.2.

**`requirements-connect.txt`** is the PyPI-only pin file used on Connect.
The `--find-links pkgs/` line at the top tells pip to use the pre-built wheels
for local packages before looking at PyPI.

## Full Schema Reference

See `templates/deployment_template.yaml` (inline comments) or `docs/workflows/connector.qmd` (narrative).
