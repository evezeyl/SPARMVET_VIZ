# connector — Deployment Adapter Library (ADR-048)

> **Status:** Phase 23-B complete (2026-04-30). All four connector classes implemented and tested (27/27 tests pass).

## Purpose

The connector library is the **Bridge layer** (ADR-048 §5) between the Bootloader's deployment file and the rest of the app. It provides type-specific adapters that:

1. **Resolve** the five named locations to absolute filesystem paths.
2. **Fetch** remote data to a local cache when needed (IRIDA only, not built yet: the app does not start with it; filesystem/Galaxy are no-ops).

After `fetch_data()` returns, every deployment type looks identical to the rest of the app — all data is in local filesystem paths.

## Architecture

One Docker image + one deployment file = one running SPARMVET instance. The connector is selected automatically from `deployment_type` in the deployment.

```
BaseConnector (ABC)
├── FilesystemConnector     ← deployment_type: filesystem  (local PC, server)
│   ├── GalaxyConnector     ← deployment_type: galaxy      (Galaxy GxIT)
│   └── IridaConnector      ← deployment_type: irida       (IRIDA REST API)
```

## Key Components

| File | Class | Role |
|---|---|---|
| `base.py` | `BaseConnector` | Abstract interface — `resolve_paths()`, `fetch_data()` (both abstract); `get_default_app_features()`, `get_deployment_type()` (concrete, read the deployment dict directly) |
| `filesystem.py` | `FilesystemConnector` | Resolves locations under `project_root`; no-op `fetch_data()` |
| `galaxy.py` | `GalaxyConnector` | Extends Filesystem; falls back to `_GALAXY_JOB_HOME_DIR` env var when `project_root` absent |
| `irida.py` | `IridaConnector` | Resolves paths via `irida.local_cache`; validates `SPARMVET_IRIDA_TOKEN` + irida block; `fetch_data()` stub (Phase 23-D) |
| `__init__.py` | `get_connector(deployment)` | Factory — routes `deployment_type` → class; defaults to `FilesystemConnector` |

## Usage

```python
from connector import get_connector

deployment = {
    "deployment_type": "filesystem",
    "project_root": "/data/pipeline/amr/",
    "locations": {
        "data_analysis_recipes": "data_analysis_recipes/",
        "cache": "parquet/",
        "user_data": "sessions/",
        "gallery": "gallery/",
    },
}

connector = get_connector(deployment)
paths = connector.resolve_paths()
# paths["data_analysis_recipes"] == Path("/data/pipeline/amr/data_analysis_recipes")
```

The `Bootloader (app/src/bootloader.py)` calls `get_connector()` automatically — app code does not instantiate connectors directly.

## Deployment Integration

The active dev deployment is at `testing/deployments/local.yaml`. See `docs/workflows/connector.qmd` for the full ADR-048 schema reference.

Deployment resolution order (first match wins):
1. `SPARMVET_DEPLOYMENT` env var
2. `~/.sparmvet/deployment.yaml`
3. `/etc/sparmvet/deployment.yaml`
4. `testing/deployments/local.yaml` ← dev fallback

## IRIDA Token

Not built yet: the app does not start with `deployment_type: irida`. Intended: the OAuth2 bearer token must be injected via `SPARMVET_IRIDA_TOKEN` environment variable at container launch. It must never appear in the deployment file. Full IRIDA fetch implementation is Phase 23-D.

## Installation

```bash
pip install -e ./libs/connector
```

## Tests

```bash
pytest libs/connector/tests/ -v
# 27 tests, all passing. In-memory deployments only — no filesystem access required.
```
