"""The GitHub workflow files: every building block named by its commit, no right a job does not need, publication only at the institute.

D-2005 (building blocks by commit number, rights removed), D-2006 (releases and documentation at the institute's repository).
Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_workflow_files.py -q
"""
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
FILES = sorted(p for p in WORKFLOWS.rglob("*") if p.suffix in (".yml", ".yaml"))
INSTITUTE = "NorwegianVeterinaryInstitute/SPARMVET_VIZ"
SITE = "https://norwegianveterinaryinstitute.github.io/SPARMVET_VIZ/"
PINNED = re.compile(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}")
VERSION_BEHIND = re.compile(r"[\"']?[ \t]*\}?[ \t]*# v\d+\.\d+\.\d+[ \t]*$", re.MULTILINE)


def _uses(node) -> list:
    """Every value of a `uses` key, wherever the parsed file holds one (whatever way the YAML wrote it)."""
    if isinstance(node, dict):
        return [v for k, v in node.items() if k == "uses"] + [u for v in node.values() for u in _uses(v)]
    return [u for v in node for u in _uses(v)] if isinstance(node, list) else []


def _not_pinned(text: str) -> list:
    """The `uses` values that are not a full commit number, or that the file writes without the version behind it."""
    def version_behind(value: str) -> bool:
        ends = [m.end() for m in re.finditer(re.escape(value), text)]
        return bool(ends) and all(VERSION_BEHIND.match(text, end) for end in ends)
    return [v for v in _uses(yaml.safe_load(text)) if not (PINNED.fullmatch(str(v)) and version_behind(str(v)))]


def _load(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def test_the_workflow_files_are_found():
    assert {"docs-pages.yml", "portable-release.yml"} <= {p.name for p in FILES}


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_every_building_block_is_named_by_its_commit_with_the_version_behind(path):
    assert _not_pinned(path.read_text(encoding="utf-8")) == []


SHA = "a" * 40
GOOD = f"actions/checkout@{SHA}"


@pytest.mark.parametrize("text", [
    "- uses: actions/checkout@v7", f"- uses: {GOOD}", "- uses: actions/checkout@abc1234 # v7.0.1", "- uses: actions/checkout@main # v7.0.1",
    "- {uses: actions/checkout@v7}", "- { name: x, uses: actions/checkout@v7 }", "- &a uses: actions/checkout@v7", '- "uses": actions/checkout@v7',
    f"- uses: {GOOD} # v7.0.1\n- uses: {GOOD}", "- uses: >-\n    actions/checkout@v7", "jobs: {call: {uses: o/r/.github/workflows/w.yml@main}}",
])
def test_the_rule_refuses_a_label_a_short_number_and_a_missing_version(text):
    assert _not_pinned(text)


@pytest.mark.parametrize("text", [f"- uses: {GOOD} # v7.0.1", f'- uses: "{GOOD}" # v7.0.1', f"- {{uses: {GOOD}}} # v7.0.1", f"- &a uses: {GOOD} # v7.0.1"])
def test_the_rule_accepts_a_full_number_with_its_version(text):
    assert _not_pinned(text) == []


@pytest.mark.parametrize("path", [p for p in FILES if p.read_text(encoding="utf-8").strip()], ids=lambda p: p.name)
def test_a_workflow_as_a_whole_only_reads(path):
    assert yaml.safe_load(path.read_text(encoding="utf-8"))["permissions"] == {"contents": "read"}


def test_each_right_is_given_to_the_one_job_that_needs_it():
    jobs = _load("docs-pages.yml")["jobs"]
    assert jobs["build"]["permissions"] == {"contents": "read", "pages": "read"}
    assert jobs["deploy"]["permissions"] == {"pages": "write", "id-token": "write"}
    jobs = _load("portable-release.yml")["jobs"]
    assert {n: j["permissions"] for n, j in jobs.items() if "permissions" in j} == {
        "publish-image": {"contents": "read", "packages": "write"}}


def test_the_documentation_is_published_by_the_institutes_repository_only():
    jobs = _load("docs-pages.yml")["jobs"]
    assert jobs["build"]["if"] == f"github.repository == '{INSTITUTE}'"
    assert jobs["deploy"]["needs"] == "build" and "if" not in jobs["deploy"]      # skipped together with build


def test_the_image_is_published_by_the_institutes_repository_only():
    condition = _load("portable-release.yml")["jobs"]["publish-image"]["if"]
    assert condition == f"startsWith(github.ref, 'refs/tags/release-') && github.repository == '{INSTITUTE}'"


def test_the_readme_sends_to_the_institute_for_documentation_and_releases():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    links = re.findall(r"\]\((https://[^)]+)\)|<(https://[^>]+)>", readme)
    links = [a or b for a, b in links]
    assert SITE in links and SITE + "deployment/portable_release.html" in links
    assert f"https://github.com/{INSTITUTE}/releases" in links
    assert "https://github.com/evezeyl/SPARMVET_VIZ/releases" not in links
    assert "evezeyl.github.io" not in " ".join(links)
