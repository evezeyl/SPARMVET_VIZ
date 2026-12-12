# Deploying the web demo to Posit Connect Cloud (free plan)

Draft recipe for publishing SPARMVET_VIZ (`dev` branch) as a public demo on
[Posit Connect Cloud](https://connect.posit.cloud). Posit Cloud (posit.cloud) is
not an option: its free accounts can no longer publish.

## Why Connect Cloud works for this repo

- The free plan publishes from **public** GitHub repositories. `evezeyl/SPARMVET_VIZ` is public.
- Connect Cloud installs dependencies from a `requirements.txt` in the repository
  root (or in the folder of the primary file). It does not use `uv.lock` or
  `pyproject.toml` for GitHub deploys.
- Python 3.9 to 3.14 can be chosen at deploy time. The pinned stack
  (`pandas==3.0.2`, `numpy==2.4.4`) needs **3.11 or newer**.
- Environment variables are set at deploy time under *Advanced settings → Secret variables*.
- Pushing to the connected branch redeploys automatically (can be turned off).

## Two files to add to the repository root

The existing `requirements-connect.txt` + `bundle_connect.sh` flow builds wheels
into `pkgs/` for a self-hosted Connect server. Connect Cloud clones the repo
instead, so the local libraries are installed from their source folders.

### 1. `requirements.txt`

Local libraries first (as paths), then the runtime pins copied from the
`Runtime dependencies` section of `requirements-connect.txt`:

```text
./libs/utils
./libs/connector
./libs/ingestion
./libs/transformer
./libs/viz_factory
./libs/viz_gallery
./libs/blueprint_arch
anyio==4.13.0
asgiref==3.11.1
...                      # rest of the "Runtime dependencies" block, unchanged
websockets>=12.0
```

The path entries matter: several local libraries share names with unrelated
PyPI packages (`utils`, `connector`, `ingestion`, `transformer`). Listing the
paths makes the installer use the local copies when another library depends
on them by name.

`app/` is not installed as a package. It is imported from the repository root.

To keep the two files in sync, regenerate the pinned block from
`requirements-connect.txt`:

```bash
{ printf '%s\n' ./libs/utils ./libs/connector ./libs/ingestion ./libs/transformer \
    ./libs/viz_factory ./libs/viz_gallery ./libs/blueprint_arch
  sed -n '/^# ── Runtime/,$p' requirements-connect.txt | grep -v '^#'
} > requirements.txt
```

### 2. `connect_app.py` (entrypoint shim)

```python
from app.src.main import app  # noqa: F401
```

`app/src/main.py` imports `app.src.*`, so it needs the repository root on the
import path, and the deployment config paths (`config/...`, `assets/...`) are
relative to the root. A root-level entrypoint gives both. Do not name the shim
`app.py`: it would shadow the `app` package.

## Publish steps

1. Commit `requirements.txt` and `connect_app.py` to the branch to deploy (e.g. `dev`) and push.
2. Delete or fill the empty `manifest.json` at the repo root (0 bytes now) so no
   tool tries to parse it.
3. Log in at <https://connect.posit.cloud>, click **Publish**, choose **Shiny** (Python).
   Install the Posit GitHub App when asked.
4. Repository: `evezeyl/SPARMVET_VIZ`. Branch: `dev`. Primary file: `connect_app.py`.
5. **Advanced settings**
   - Python version: **3.12** (or 3.11; not lower).
   - Secret variable: `SPARMVET_DEPLOYMENT` = `testing/deployments/web-demo.yaml`
6. Leave "automatically publish on push" on or off as preferred, then **Publish**.

### Why `SPARMVET_DEPLOYMENT` must be set

Without it the bootloader falls back to `testing/deployments/local.yaml`,
which loads the `developer` app features. `web-demo.yaml` loads the `web-demo`
features: no ingestion, no export, and `blueprint_agent_enabled: false`, so the
startup `claude -p ok` probe in `bootloader.get_agent_adapter()` never runs.

## Local rehearsal (verified 2026-12-01)

Run from a fresh clone of `dev` with the two files above added:

```bash
uv venv -p 3.11 .venv
uv pip install -p .venv/bin/python -r requirements.txt
SPARMVET_DEPLOYMENT=testing/deployments/web-demo.yaml \
  .venv/bin/python -m shiny run connect_app.py --port 8765
```

Result: install succeeded on Python 3.11; bootloader resolved the web-demo
deployment and app features; `GET /` returned 200. Idle memory was about
250 MB. This was checked **with `.claude/` deleted from the clone**, so the app
does not depend on anything in it.

Not verified: a full browser session (plot rendering under load), and the free
plan's memory and active-hour limits (see <https://connect.posit.cloud/plans>).

## Notes and open points

- `.claude/` is part of the repository and will be cloned by Connect Cloud.
  Nothing in the app reads it, so it is inert there, but it is publicly visible
  on GitHub anyway.
- `web-demo.yaml` writes session folders under `USER_DIRECTORY/SPARMVET-VIZ_APP/`. On Connect
  Cloud that storage is ephemeral: it is lost on restart or redeploy. Fine for
  a demo with ingestion and export off.
- `docs/_site/` is not committed, so the in-app documentation link stays hidden
  (`docs_available` is false). Committing a rendered site would enable it.
- Free-plan content shows a "Powered by Connect Cloud" badge and is public.

## How the app differs from a typical Shiny for Python app

The UI/server core is standard (`App(app_ui, server, static_assets=...)` in
`app/src/main.py`). What makes deployment need a recipe is the packaging and
startup around it:

1. **Monorepo of seven local packages.** `libs/utils`, `ingestion`,
   `transformer`, `connector`, `viz_factory`, `viz_gallery` and `blueprint_arch`
   are separate setuptools packages, normally installed editable. Most Shiny apps
   are one folder plus a PyPI-only `requirements.txt`. This is why self-hosted
   Connect needs `pkgs/` wheels and Connect Cloud needs path entries. Several
   names (`utils`, `connector`, `ingestion`, `transformer`, `app`) also exist on
   PyPI, so a wrong install can pull in unrelated packages.
2. **Side effects at import.** Importing `app.src.main` creates the global
   `Bootloader()`: it resolves the deployment through a four-level chain
   (env var, `~/.sparmvet`, `/etc/sparmvet`, repo fallback), creates folders on
   disk, and may run the `claude -p ok` probe. This usually belongs in explicit
   startup code.
3. **Environment-driven configuration.** The same code becomes a different app
   depending on `SPARMVET_DEPLOYMENT` / `SPARMVET_APP_FEATURES`. Forgetting the
   variable silently gives the `developer` features.
4. **Validation that can exit inside `server()`.** `app/src/server.py` runs the
   app-features and sidebar validators per session and calls `exit_if_errors`,
   which per its comment exits the process. On a hosted server a config error
   would kill the worker for all users on the first connection, not fail at
   deploy time. (Read from the code, not triggered.) **Recommended fix before a
   public demo:** run this validation once at startup in `main.py`.
5. **Heavy server-rendered UI.** About 114 `@render.ui` blocks in `app/`. Each
   rebuilds HTML server-side and ships it over the websocket, which costs more
   than updating inputs in place and matters on small free-tier instances.
6. **Size.** About 63k lines of Python outside tests, plus about 1,000 test
   files. Very large for a Shiny app.

None of these blocks deployment (the local rehearsal ran). Points 1–3 are why
the extra files and the env variable are needed; point 4 is the main risk for
a public demo.

## Sources

- Posit Cloud publishing sunset: <https://docs.posit.co/cloud/whats_new/>
- Connect Cloud GitHub publishing: <https://docs.posit.co/connect-cloud/user/publish/github.html>
- Connect Cloud plans: <https://docs.posit.co/connect-cloud/user/account/plans.html>
- Connect Cloud Python: <https://docs.posit.co/connect-cloud/user/platform/python.html>
- Connect Cloud Python dependencies: <https://docs.posit.co/connect-cloud/how-to/python/dependencies.html>
