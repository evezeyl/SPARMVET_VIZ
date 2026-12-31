# Pre-Deployment Checklist

**Purpose:** Ensure all assets are built and the app is ready for deployment to Galaxy, IRIDA, Posit Connect, or standalone server.

**Execution:** Run these steps in order before packaging or pushing to a deployment target.

---

## Build Steps

### 1. Documentation (HELP-DOCS-1)

Render Quarto docs to generate `docs/_site/` for in-app bundling:

```bash
# From repo root:
quarto render docs/
```

**Why:** The app will serve docs at `/docs/` if `docs/_site/` exists. This provides an air-gapped help system with no internet dependency.

**Output:** `docs/_site/` directory with fully rendered HTML (check size ~50-200 MB depending on content).

**Optional:** If docs are not needed in this deployment, skip this step. The app will log `ℹ️ Documentation not bundled` at startup.

---

## Verification Steps

### 2. Dependency Check

Verify all local libraries are installed in editable mode:

```bash
# Install all libs at once:
scripts/install_libs.sh

# Or verify individual libs:
.venv/bin/python -c "from ingestion import *; from transformer import *; from viz_factory import *; print('✅ All libs import cleanly')"
```

**Why:** Editable installs are required for development and Galaxy/Connect deployments (they bundle source trees and reinstall).

---

### 3. App features Validation

Validate all app features files:

```bash
.venv/bin/python scripts/validate_app_features_config.py --all
```

**Expected output:** `Total: 8 template(s) errors=0 RESULT: PASS`

---

### 4. App Import Check

Verify the full app starts without errors:

```bash
.venv/bin/python -c "from app.src.main import app; print('✅ App imports cleanly')"
```

**Expected output:**
```
[Bootloader] Deployment resolved...
[Bootloader] App features: ...
--- LOADING UI VERSION V5.1 ...
✅ App imports cleanly
✅ Documentation available at /docs/    [if docs were rendered]
```

---

### 5. Unit Tests (Optional)

Run the baseline unit test suite to catch regressions:

```bash
.venv/bin/python -m pytest \
  app/tests/test_filter_operators.py \
  libs/connector/tests/ \
  libs/viz_factory/tests/test_deco2_components.py \
  -q
```

**Expected output:** `... passed in ...s`

---

## Deployment Targets

### Galaxy / IRIDA

1. Run all steps above.
2. Ensure `SPARMVET_DEPLOYMENT` env var points to the correct deployment file for your deployment (e.g., `testing/deployments/local.yaml`; the template is `config/deployment/templates/deployment_template.yaml`).
3. Bundle and push via appropriate platform tool.

### Posit Connect

1. Run all steps above.
2. Run `bash assets/scripts/bundle_connect.sh --deploy`. It uploads a folder of its own with the listed files only (`docs/deployment/deployment_guide.qmd` section 7.2).
   Never run `rsconnect deploy shiny .` in the checkout: it uploads every file of the folder.

### Local Server

1. Run all steps above.
2. Set `SPARMVET_DEPLOYMENT` to your local deployment path.
3. Start the server:
   ```bash
   .venv/bin/python -m shiny run app/src/main.py --host 0.0.0.0 --port 8000
   ```

---

## Troubleshooting

| Issue | Solution |
|---|---|
| `docs/_site` not found | Run `quarto render docs/` from repo root |
| App features validation fails | Check `scripts/validate_app_features_config.py --all` output for specific errors |
| App import fails | Run `.venv/bin/python scripts/install_libs.sh` to refresh editable installs |
| Tests fail | Run `pytest` with `--tb=short` to see full traceback |

---

## Post-Deployment

After deployment, verify in the deployed app:

1. **Home workspace loads** — click through analysis groups and plots
2. **Sidebar panels render** — data analysis recipe choice, filters, export, etc.
3. **Help system works** (if docs were bundled) — click `?` button in workspace headers
4. **Filter + Apply works** (if T3 enabled) — add a filter, click Apply, confirm plot updates

---

**Last updated:** 2026-05-09  
**Related tasks:** HELP-DOCS-1, DEPLOY-CONNECT-1, DEPLOY-LIBS-1
