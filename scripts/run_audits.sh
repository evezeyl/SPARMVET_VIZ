#!/usr/bin/env bash
# Local audit runner for SPARMVET_VIZ.
# Invoked by a timer for scheduled audits, or by hand.
# It never changes the branch or a file of the tree: on another branch, or with changes that are not
# committed, it refuses and runs nothing. Only the reports under .claude/logs/audits/ are written: not in git,
# one for each check, replaced at its next run, so that old results do not pile up and get read as today's.
# A report not yet triaged is replaced too: the next run writes again every finding that is still there.

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${PROJECT_ROOT}/.venv/bin/python"
LOGS_REL=".claude/logs/audits"
LOGS="${PROJECT_ROOT}/${LOGS_REL}"
AUDIT_BRANCH="dev"

usage() {
  cat <<USAGE
Usage: $0 <sunday|wednesday|thursday|friday|all|ondemand>
  sunday       @deps + cross-lib (timer: 23:00 Sunday)
  wednesday    recipe check over every recipe (timer: 22:00 Wednesday)
  thursday     app-feature flags, CSS, paths, palettes (timer: 21:00 Thursday)
  friday       task drift (timer: 20:00 Friday)
  all          every scheduled audit now
  ondemand     the slower audits run by hand (packages, documents, model)
  -h, --help   this text; nothing is run
A check that could not run (it crashed or said so) is named, its report says it, and the run ends with exit 4.
Findings do not change the exit status. Runs only on the branch ${AUDIT_BRANCH} with nothing uncommitted (the reports do not count).
USAGE
}

refuse() {
  echo "REFUSED: $1; nothing was run or changed." >&2
  exit "${2:-3}"
}

if [[ $# -ne 1 ]]; then
  usage >&2
  exit 1
fi
DAY="$1"
case "${DAY}" in
  -h|--help) usage; exit 0 ;;
  sunday|wednesday|thursday|friday|all|ondemand) ;;
  *) refuse "unknown word '${DAY}' (see --help)" 1 ;;
esac

cd "${PROJECT_ROOT}"
# the recipe audit imports the app package, as the tests do
export PYTHONPATH="${PROJECT_ROOT}${PYTHONPATH:+:${PYTHONPATH}}"

if [[ ! -x "${PYTHON}" ]]; then
  echo "ERROR: .venv/bin/python not found at ${PYTHON}" >&2
  exit 2
fi

# The audits reflect the state of development: a committed dev, never another branch.
CURRENT_BRANCH="$(git rev-parse --abbrev-ref HEAD)"
if [[ "${CURRENT_BRANCH}" != "${AUDIT_BRANCH}" ]]; then
  refuse "on branch '${CURRENT_BRANCH}', the audits run on '${AUDIT_BRANCH}' only"
fi
CHANGES="$(git status --porcelain -- . ":(exclude)${LOGS_REL}")"
if [[ -n "${CHANGES}" ]]; then
  refuse "the tree has changes that are not committed (see git status)"
fi

run_audit() {
  local script="$1"
  local out="$2"
  local dir="${3:-scripts}"
  local report="${LOGS}/${out}.md"
  local status=0
  mkdir -p "${LOGS}"
  echo "--- $(date '+%H:%M:%S') Running ${script} ---"
  rm -f "${report}"     # an earlier report must not be read as the result of this run
  "${PYTHON}" "${dir}/${script}" --output "${report}" || status=$?
  # 0: nothing found; 1 with a report: findings. A crash also ends with 1, but writes no report.
  if (( status == 2 )) && [[ -s "${report}" ]]; then
    # Some files could not be looked at: the report names them and keeps what the others gave.
    { printf '# Audit Report: %s COULD NOT RUN IN FULL\n\nExit status 2. What follows does not cover everything.\n\n' \
        "${script}"; cat "${report}"; } > "${report}.part"
    mv "${report}.part" "${report}"
    NOT_RUN+=("${script}")
    echo "    COULD NOT RUN IN FULL (exit ${status})" >&2
  elif (( status > 1 )) || [[ ! -s "${report}" ]]; then
    printf '# Audit Report: %s COULD NOT RUN\n\nExit status %s. Nothing was checked: run %s by hand to see why.\n' \
      "${script}" "${status}" "${dir}/${script}" > "${report}"
    NOT_RUN+=("${script}")
    echo "    COULD NOT RUN (exit ${status})" >&2
  fi
  echo "    -> ${report}"
}

NOT_RUN=()

if [[ "${DAY}" == "sunday" || "${DAY}" == "all" ]]; then
  run_audit audit_deps_verify.py     audit_deps
  run_audit audit_cross_lib.py       audit_cross_lib
fi

if [[ "${DAY}" == "wednesday" || "${DAY}" == "all" ]]; then
  run_audit audit_recipe_check.py  audit_recipe_check
fi

if [[ "${DAY}" == "thursday" || "${DAY}" == "all" ]]; then
  run_audit audit_app_features_flags.py  audit_templates_weekly
  run_audit audit_css_style.py        audit_css_style
  run_audit audit_hardcoded_config.py audit_hardcoded_config
  run_audit audit_palette_registry.py audit_palette
fi

if [[ "${DAY}" == "friday" || "${DAY}" == "all" ]]; then
  run_audit audit_task_drift.py      audit_task_drift
fi

if [[ "${DAY}" == "ondemand" ]]; then
  run_audit audit_package_deps.py    audit_package_deps
  run_audit audit_docs_sync.py       audit_docs_sync
  run_audit audit_uml_model.py       audit_uml_model      assets/scripts
fi

echo "=== Audit run complete. Unprocessed reports ==="
grep -rL "^Status: PROCESSED" "${LOGS}"/*.md 2>/dev/null | xargs -I{} basename {} || echo "(none)"
if (( ${#NOT_RUN[@]} )); then
  echo "NOT CHECKED, the script could not run: ${NOT_RUN[*]}" >&2
  exit 4
fi
