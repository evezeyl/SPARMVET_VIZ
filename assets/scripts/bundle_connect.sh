#!/usr/bin/env bash
# assets/scripts/bundle_connect.sh
#
# Posit Connect bundle preparation (DEPLOY-CONNECT-1, ADR-048).
#
# Why this exists:
#   Posit Connect cannot install editable local packages (-e ./libs/...), and rsconnect uploads every file of the folder it is
#   given (it does not read .gitignore). So the upload is a folder of its own, dist/release/connect/sparmvet/: the files of
#   release/profile.toml taken from the files git tracks, the libraries as wheels in pkgs/ (requirements-connect.txt installs
#   them with --find-links pkgs/) and VERSION.txt. The script prints every file of it and stops when it holds any other file.
#
# Usage:
#   bash assets/scripts/bundle_connect.sh            # build the folder and list it, nothing is sent
#   bash assets/scripts/bundle_connect.sh --deploy   # build + rsconnect deploy
#   SPARMVET_DEPLOYMENT_PATH: the deployment file the server reads (default: config/deployment/connect/connect_template.yaml).
#     A relative path must be in the bundle (add the file to release/profile.toml); an absolute path is a file on the server.
#
# Requirements:
#   - a git checkout of the app, ./.venv/bin/python (project venv), uv on the PATH
#   - rsconnect-python installed: pip install rsconnect-python
#   - CONNECT_SERVER and CONNECT_API_KEY env vars set (for --deploy)

set -euo pipefail

PYTHON="./.venv/bin/python"
OUT="dist/release"
BUNDLE="$OUT/connect/sparmvet"      # the folder name is release.folder of release/profile.toml
DEPLOY=0

for arg in "$@"; do
    case "$arg" in
        --deploy) DEPLOY=1 ;;
        *) echo "Unknown argument: $arg"; exit 1 ;;
    esac
done

echo "=== SPARMVET Connect Bundle Preparation ==="
echo ""

# ── Step 1: Sanity-check the app entry point ──────────────────────────────────
echo "Step 1: Checking app entry point (app/src/main.py)..."
if $PYTHON -c "from app.src.main import app; print('  Entry point OK')" 2>&1; then
    :
else
    echo "  FAIL: app/src/main import failed. Fix before deploying."
    exit 1
fi
echo ""

# ── Step 2: Make the folder that is sent ──────────────────────────────────────
echo "Step 2: Making the bundle folder $BUNDLE..."
SPARMVET_DEPLOYMENT_PATH="${SPARMVET_DEPLOYMENT_PATH:-config/deployment/connect/connect_template.yaml}"
$PYTHON assets/scripts/build_portable_release.py --flavour connect --out "$OUT" --connect-deployment "$SPARMVET_DEPLOYMENT_PATH"
echo ""

# ── Step 3 (optional): Deploy to Connect ─────────────────────────────────────
if [ "$DEPLOY" -eq 1 ]; then
    echo "Step 3: Deploying to Posit Connect..."

    if [ -z "${CONNECT_SERVER:-}" ] || [ -z "${CONNECT_API_KEY:-}" ]; then
        echo "  ERROR: CONNECT_SERVER and CONNECT_API_KEY must be set."
        echo "  export CONNECT_SERVER=https://your-connect-server.example.com"
        echo "  export CONNECT_API_KEY=<your-api-key>"
        exit 1
    fi

    # Only $BUNDLE is given to rsconnect, never "." (the checkout holds files that must not leave this computer).
    $PYTHON -m rsconnect deploy shiny "$BUNDLE" \
        --server "$CONNECT_SERVER" \
        --api-key "$CONNECT_API_KEY" \
        --entrypoint "app/src/main:app" \
        --requirements-file requirements-connect.txt \
        --environment "SPARMVET_DEPLOYMENT=$SPARMVET_DEPLOYMENT_PATH" \
        --environment "SPARMVET_APP_FEATURES=pipeline-static" \
        --title "SPARMVET_VIZ"

    echo "  Deployment complete."
else
    echo "Step 3 (deploy) skipped — run with --deploy to upload $BUNDLE to Connect."
fi

echo ""
echo "=== Done ==="
