"""The documentation links of HOME work behind a reverse proxy and also point to the online documentation (D-1097; CONTAINER-PATHS-1).

The link to the copy of the documentation inside the app has no leading slash, so that a page served under a path (a proxy) still finds it; the online documentation
(GitHub Pages) is linked as well, also when the app has no copy of its own. The browser check is in the smoke scripts (smoke_release_image.py reads the two links of the real page).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_docs_links.py -q
Break check: write href="/docs/index.html" again in home_theater.py, or remove docs_online_link: a test below fails.
"""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
HOME = (ROOT / "app" / "handlers" / "home_theater.py").read_text(encoding="utf-8")


def _constant(name: str) -> str:
    """The value of a module constant read from the source (importing home_theater starts the app's bootloader, which depends on the environment of the test run)."""
    import re
    found = re.search(rf'^{name} = "([^"]*)"', HOME, flags=re.MULTILINE)
    assert found, name
    return found.group(1)


def test_the_bundled_documentation_is_linked_relatively():
    assert _constant("_DOCS_BUNDLED_HREF") == "docs/index.html" and not _constant("_DOCS_BUNDLED_HREF").startswith(("/", "http"))
    assert 'href="/docs' not in HOME and "href=_DOCS_BUNDLED_HREF" in HOME


def test_the_online_documentation_is_linked_and_is_a_site_the_readme_names():
    # The app still links the development repository's site, which the README names as no longer updated; the README itself sends readers to the
    # institute's site (D-2006). Where the app's link goes is not decided.
    assert _constant("_DOCS_ONLINE_URL") == "https://evezeyl.github.io/SPARMVET_VIZ/"
    assert _constant("_DOCS_ONLINE_URL") in (ROOT / "README.md").read_text(encoding="utf-8")
    assert "href=_DOCS_ONLINE_URL" in HOME and "ui.div(help_btn, docs_link, docs_online_link, github_link" in HOME
    book = yaml.safe_load((ROOT / "docs" / "_quarto.yml").read_text(encoding="utf-8"))["book"]
    assert book["repo-url"] == "https://github.com/evezeyl/SPARMVET_VIZ", "the online site is the one of the repository the book names"


def test_the_static_mount_of_the_documentation_is_where_the_relative_link_goes():
    main = (ROOT / "app" / "src" / "main.py").read_text(encoding="utf-8")
    assert '"/docs"' in main or "'/docs'" in main
