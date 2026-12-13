"""Licences, notices and data credits of the releases (D-1085 to D-1090).

Headless and offline. What is checked: the copyright holder is written where the Apache guidance puts it (NOTICE; LICENSE stays the verbatim text), every build
(zip, uv zip, image context) carries LICENSE, NOTICE, DATA_SOURCES.md and the licence texts of the vendored JavaScript, THIRD_PARTY_LICENSES covers every package
of uv.lock that ships (and the build STOPS when one has no licence file), the non-Python components have their texts, the example data that is not ours is
credited (DATA_SOURCES.md and the Info panel of the recipe that uses it), and the TSV of the figshare data equals the original CSV cell by cell.
The full build (Python, wheels, the Python runtime's licences, Quarto) is run by assets/scripts/build_portable_release.py and the workflow portable-release.yml.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_licence_release.py -q
"""
from __future__ import annotations

import csv
import importlib.util
import io
import re
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


build = _load("build_portable_release", ROOT / "assets" / "scripts" / "build_portable_release.py")
third_party = sys.modules["third_party"]


@pytest.fixture(scope="module")
def profile():
    return build.load_profile()


@pytest.fixture(scope="module")
def lock_text(tmp_path_factory):
    path = tmp_path_factory.mktemp("lock") / "requirements.txt"
    build.export_requirements(path)
    return path.read_text(encoding="utf-8")


# ---- our own licence and copyright (D-1085) --------------------------------------------------------------------------------------------------------------

def test_license_is_the_verbatim_apache_text_and_notice_holds_the_copyright():
    licence = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in licence and "Version 2.0, January 2004" in licence
    assert "Copyright [yyyy] [name of copyright owner]" in licence, "the appendix of the licence text is kept as the Apache Foundation publishes it"
    notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
    assert "Copyright 2026 Norwegian Veterinary Institute" in notice
    assert "Apache License, Version 2.0" in notice and "THIRD_PARTY_LICENSES" in notice and "DATA_SOURCES.md" in notice
    reuse = tomllib.loads((ROOT / "REUSE.toml").read_text(encoding="utf-8"))
    own = reuse["annotations"][0]
    assert own["SPDX-License-Identifier"] == "Apache-2.0" and own["SPDX-FileCopyrightText"] == "2026 Norwegian Veterinary Institute"
    for annotation in reuse["annotations"]:
        assert (ROOT / "LICENSES" / f"{annotation['SPDX-License-Identifier']}.txt").is_file(), annotation


def test_readme_has_a_licence_line():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("## Licence", 1)[1]
    assert "Apache License 2.0" in section and "Norwegian Veterinary Institute" in section
    assert "THIRD_PARTY_LICENSES" in section and "DATA_SOURCES.md" in section


# ---- every build carries the files (D-1086) -------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("flavour", ["full", "source", "container"])
def test_every_flavour_carries_the_licence_files(profile, tmp_path, flavour):
    stage = tmp_path / "sparmvet-demo"
    stage.mkdir()
    build.stage_files(profile, flavour, stage)
    for name in ("LICENSE", "NOTICE", "DATA_SOURCES.md"):
        assert (stage / name).is_file(), f"{name} is not in the {flavour} build"
    licences = {p.name for p in (stage / "app" / "src" / "www" / "vendor" / "licenses").iterdir()}
    assert {"cytoscape-3.29.2-LICENSE-MIT.txt", "dagre-0.8.5-LICENSE-MIT.txt", "cytoscape-dagre-2.5.0-LICENSE-MIT.txt", "bootstrap-icons-1.11.1-LICENSE-MIT.txt"} <= licences
    assert (stage / "app" / "src" / "www" / "vendor" / "VENDOR_MANIFEST.md").is_file()


def test_the_profile_names_where_the_third_party_licences_come_from(profile):  # audit:allow-old-word
    section = profile["third_party"]
    assert section["dir"] == "THIRD_PARTY_LICENSES"
    for key in ("intro", "components", "texts"):
        assert (ROOT / section[key]).exists(), key


def test_vendored_files_are_listed_with_a_licence_text():
    vendor = ROOT / "app" / "src" / "www" / "vendor"
    manifest = (vendor / "VENDOR_MANIFEST.md").read_text(encoding="utf-8")
    shipped = [p.name for p in vendor.iterdir() if p.is_file() and p.name != "VENDOR_MANIFEST.md"]
    assert shipped
    for name in shipped:
        assert f"`{name}`" in manifest or (name.startswith("bootstrap-icons") and "`bootstrap-icons.css` + `fonts/`" in manifest), f"{name} is not in VENDOR_MANIFEST.md"
    for text in re.findall(r"`licenses/([^`]+)`", manifest):
        content = (vendor / "licenses" / text).read_text(encoding="utf-8")
        assert "Permission is hereby granted" in content and "MIT" in content.upper(), text
    assert len(set(re.findall(r"`licenses/([^`]+)`", manifest))) == 4


# ---- the Python packages (uv.lock) ----------------------------------------------------------------------------------------------------------------------

def _fake_site(site: Path, packages, without_licence=()):
    for name, version in packages:
        info = site / f"{name.replace('-', '_')}-{version}.dist-info"
        info.mkdir(parents=True)
        (info / "METADATA").write_text(f"Metadata-Version: 2.4\nName: {name}\nVersion: {version}\nLicense-Expression: MIT\n", encoding="utf-8")
        if name not in without_licence:
            (info / "licenses").mkdir()
            (info / "licenses" / "LICENSE").write_text(f"licence text of {name}\n", encoding="utf-8")


def _stage_for_container(tmp_path, profile, monkeypatch, packages, without_licence=()):
    site = tmp_path / "fake_site"
    _fake_site(site, packages, without_licence)
    monkeypatch.setattr(build, "installed_site_for_licences", lambda *a, **k: site)
    stage = tmp_path / "stage"
    stage.mkdir()
    return stage


def test_the_lock_has_the_packages_this_test_expects(lock_text):
    packages = third_party.locked_packages(lock_text)
    assert len(packages) >= 50, "uv export gave too few packages: the licence coverage below would be meaningless"
    names = {third_party.normalise(n) for n, _ in packages}
    assert {"numpy", "scipy", "certifi", "orjson", "pillow", "pyarrow"} <= names


def test_third_party_licences_cover_every_locked_package(profile, lock_text, tmp_path, monkeypatch):
    packages = third_party.locked_packages(lock_text, "linux")
    stage = _stage_for_container(tmp_path, profile, monkeypatch, packages)
    dest = build.write_third_party(profile, "container", "linux", stage, tmp_path / "dl", tmp_path / "work")
    readme = (dest / "README.md").read_text(encoding="utf-8")
    for name, version in packages:
        assert (dest / "python-packages" / "linux" / f"{name}-{version}" / "LICENSE").is_file(), f"no licence file for {name} {version}"
        assert f"| {name} | {version} |" in readme, f"{name} {version} is not in the index"
    assert "Debian" in readme and "python:3.14-slim" in readme                       # the image says what its base is
    assert "written offer" in readme.lower() and "https://github.com/jgm/pandoc/archive/refs/tags/3.6.3.tar.gz" in readme
    assert "GPL-2.0-or-later" in readme and "MPL-2.0" in readme and "certifi" in readme and "orjson" in readme
    for component in ("Pandoc", "Deno", "esbuild", "Typst", "Dart Sass", "Quarto"):
        assert component in readme, component
    for text in ("pandoc-3.6.3-COPYING-GPL-2.0.txt", "typst-0.13.0-NOTICE.txt", "MPL-2.0.txt", "LGPL-2.1.txt", "esbuild-0.25.3-LICENSE-MIT.txt", "deno-2.3.1-LICENSE-MIT.txt"):
        assert (dest / "texts" / text).stat().st_size > 500, text


def test_the_build_stops_when_a_locked_package_has_no_licence_file(profile, lock_text, tmp_path, monkeypatch):
    packages = third_party.locked_packages(lock_text, "linux")
    victim = packages[10][0]
    stage = _stage_for_container(tmp_path, profile, monkeypatch, packages, without_licence=(victim,))
    with pytest.raises(build.BuildError) as error:
        build.write_third_party(profile, "container", "linux", stage, tmp_path / "dl", tmp_path / "work")
    assert victim in str(error.value)


def test_the_build_stops_when_a_locked_package_is_missing_altogether(profile, lock_text, tmp_path, monkeypatch):
    packages = third_party.locked_packages(lock_text, "linux")
    stage = _stage_for_container(tmp_path, profile, monkeypatch, packages[:-1])
    with pytest.raises(build.BuildError) as error:
        build.write_third_party(profile, "container", "linux", stage, tmp_path / "dl", tmp_path / "work")
    assert packages[-1][0] in str(error.value)


def test_a_platform_only_package_is_only_wanted_on_its_platform():
    text = "colorama==0.4.6 ; sys_platform == 'win32' \\\n    --hash=sha256:aa\nclick==8.0 ; sys_platform == 'linux' or sys_platform == 'win32' \\\n    --hash=sha256:bb\nplain==1.0 \\\n    --hash=sha256:cc\n"
    assert third_party.locked_packages(text, "linux") == [("click", "8.0"), ("plain", "1.0")]
    assert third_party.locked_packages(text, "windows") == [("click", "8.0"), ("colorama", "0.4.6"), ("plain", "1.0")]


def test_real_installed_packages_carry_licence_files(lock_text):
    """The harvest works on real wheels: every locked package that is installed in this environment gives at least one licence or notice file."""
    site = Path(sys.prefix) / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
    if not site.is_dir():
        pytest.skip("this environment has no Linux site-packages folder")
    found = third_party.harvest(site, third_party.locked_packages(lock_text, "linux"))
    assert len(found) >= 40
    empty = [e["name"] for e in found.values() if not e["files"]]
    assert not empty, f"installed packages with no licence file: {empty}"
    assert any(e["licence"].startswith("MPL-2.0") for e in found.values() if e["name"] in ("certifi", "orjson"))


def test_components_all_have_their_texts_and_a_source_pointer_where_a_licence_asks():
    components = third_party.load_components(ROOT / "release" / "third_party" / "components.toml")
    texts = ROOT / "release" / "third_party" / "texts"
    for component in components:
        for name in component.get("texts", []):
            assert (texts / name).is_file(), (component["id"], name)
        if component.get("copyleft"):
            assert component.get("source", "").startswith(("http", "https")) or "http" in component.get("source", ""), component["id"]
    ids = {c["id"] for c in components}
    assert {"quarto", "pandoc", "deno", "esbuild", "typst", "dart-sass", "certifi", "orjson", "gcc-runtime", "debian", "vendored-js"} <= ids
    pandoc = next(c for c in components if c["id"] == "pandoc")
    assert pandoc["copyleft"] == "gpl" and pandoc["version"] == "3.6.3"
    pinned = tomllib.loads((ROOT / "release" / "quarto.toml").read_text(encoding="utf-8"))["version"]
    quarto = next(c for c in components if c["id"] == "quarto")
    assert quarto["version"] == pinned, "the Quarto pin moved: read the new Quarto licence list and update release/third_party/components.toml and its texts"
    assert (texts / f"quarto-{pinned}-COPYING.md").is_file()


def test_the_copied_texts_are_the_pinned_ones(tmp_path):
    components = third_party.load_components(ROOT / "release" / "third_party" / "components.toml")
    names = third_party.copy_texts(ROOT / "release" / "third_party" / "texts", tmp_path, components)
    assert "pandoc-3.6.3-COPYING-GPL-2.0.txt" in names
    assert "GNU GENERAL PUBLIC LICENSE" in (tmp_path / "texts" / "pandoc-3.6.3-COPYING-GPL-2.0.txt").read_text(encoding="utf-8").upper()
    broken = [{"texts": ["not-there.txt"]}]
    with pytest.raises(third_party.ThirdPartyError):
        third_party.copy_texts(ROOT / "release" / "third_party" / "texts", tmp_path, broken)


def test_quarto_licence_files_are_copied_and_a_changed_one_stops_the_build(profile, lock_text, tmp_path, monkeypatch):
    packages = third_party.locked_packages(lock_text, "linux")
    stage = _stage_for_container(tmp_path, profile, monkeypatch, packages)
    quarto = stage / "quarto"
    (quarto / "share").mkdir(parents=True)
    texts = ROOT / "release" / "third_party" / "texts"
    version = tomllib.loads((ROOT / "release" / "quarto.toml").read_text(encoding="utf-8"))["version"]
    (quarto / "share" / "COPYING.md").write_bytes((texts / f"quarto-{version}-COPYING.md").read_bytes())
    (quarto / "share" / "COPYRIGHT").write_bytes((texts / f"quarto-{version}-COPYRIGHT.txt").read_bytes())
    dest = build.write_third_party(profile, "container", "linux", stage, tmp_path / "dl", tmp_path / "work")
    assert (dest / "quarto" / "share__COPYING.md").is_file()
    # the Windows archive of Quarto holds the same texts with CRLF line ends: that is not a change (found building the Windows zip, 2026-12-08)
    for name, kept in (("COPYING.md", f"quarto-{version}-COPYING.md"), ("COPYRIGHT", f"quarto-{version}-COPYRIGHT.txt")):
        (quarto / "share" / name).write_bytes((texts / kept).read_bytes().replace(b"\n", b"\r\n"))
    build.write_third_party(profile, "container", "linux", stage, tmp_path / "dl", tmp_path / "work")
    (quarto / "share" / "COPYING.md").write_text("a different licence\n", encoding="utf-8")
    with pytest.raises(build.BuildError):
        build.write_third_party(profile, "container", "linux", stage, tmp_path / "dl", tmp_path / "work")


def test_the_python_runtime_licences_come_from_a_full_archive(tmp_path):
    """A tar.zst with python/licenses and python/PYTHON.json gives the licence files; one without them stops the build."""
    import tarfile
    good = tmp_path / "good.tar.zst"
    with tarfile.open(good, "w:zst") as tar:
        for name, data in (("python/licenses/LICENSE.cpython.txt", b"PSF text"), ("python/licenses/LICENSE.openssl-3.txt", b"Apache text"), ("python/PYTHON.json", b"{}"), ("python/install/bin/python3", b"x")):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    names = third_party.extract_pbs_licences(good, tmp_path / "out")
    assert names == ["LICENSE.cpython.txt", "LICENSE.openssl-3.txt"]
    assert (tmp_path / "out" / "PYTHON.json").is_file() and not (tmp_path / "out" / "python3").exists()
    bad = tmp_path / "bad.tar.zst"
    with tarfile.open(bad, "w:zst") as tar:
        info = tarfile.TarInfo("python/install/bin/python3")
        info.size = 1
        tar.addfile(info, io.BytesIO(b"x"))
    with pytest.raises(third_party.ThirdPartyError):
        third_party.extract_pbs_licences(bad, tmp_path / "out2")


# ---- the image ---------------------------------------------------------------------------------------------------------------------------------------------

def test_the_dockerfile_labels_and_licence_notes():
    text = (ROOT / "assets" / "containers" / "Dockerfile").read_text(encoding="utf-8")
    assert 'org.opencontainers.image.licenses="Apache-2.0"' in text
    assert 'org.opencontainers.image.vendor="Norwegian Veterinary Institute"' in text
    assert "org.opencontainers.image.documentation=" in text
    assert "/usr/share/doc/<package>/copyright" in text and "THIRD_PARTY_LICENSES" in text


def test_the_docs_and_the_tester_guide_name_the_licence_files():
    for path in ("docs/deployment/_tester_guide.md", "docs/deployment/container.qmd", "docs/deployment/release_howto.qmd"):
        text = (ROOT / path).read_text(encoding="utf-8")
        assert "THIRD_PARTY_LICENSES" in text, path
    guide = (ROOT / "docs/deployment/_tester_guide.md").read_text(encoding="utf-8")
    assert "DATA_SOURCES.md" in guide and "Apache License 2.0" in guide
    howto = (ROOT / "docs/deployment/release_howto.qmd").read_text(encoding="utf-8")
    assert "Quarto and Pandoc are free software under the GPL" not in howto, "Quarto is MIT licensed; only Pandoc is GPL"


# ---- the data credits (D-1087, D-1090) -------------------------------------------------------------------------------------------------------------

FIGSHARE = ROOT / "testing" / "data" / "figshare.21737288" / "csv"
TSV = ROOT / "libs" / "transformer" / "tests" / "data"


def test_data_sources_credits_the_figshare_data_with_its_licence_and_changes():
    text = (ROOT / "DATA_SOURCES.md").read_text(encoding="utf-8")
    for needle in ("Henri Chung", "https://doi.org/10.6084/m9.figshare.21737288.v1", "CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/",
                   "Sample information for AMR analysis.", "10.1371/journal.pone.0290473", "were converted to tab separated", "carriage return",
                   "2026-12-07"):
        assert needle in text, needle


def test_every_example_data_folder_of_the_release_has_a_source_entry(profile):
    text = (ROOT / "DATA_SOURCES.md").read_text(encoding="utf-8")
    for item in profile["copy"]:
        if item["dest"].startswith("example_data/"):
            folder = item["dest"].split("/")[1]
            assert folder in text or "figshare" in item["dest"] and "figshare" in text, f"{item['dest']} has no entry in DATA_SOURCES.md"
    assert "assets/gallery_data" in text and "cgmlst_hamming" in text


def _cells(raw: str, delimiter: str):
    return [[c.replace("\r", "") for c in row] for row in csv.reader(io.StringIO(raw, newline=""), delimiter=delimiter)]


@pytest.mark.parametrize("name", ["fg_genotypes", "fg_phenotypes", "fg_metadata"])
def test_the_figshare_tsv_has_the_cells_of_the_original_csv(name):
    """DATA_SOURCES.md says that only the separator and the quoting changed; this reads both forms with a CSV parser and compares every cell."""
    original = _cells((FIGSHARE / f"{name}.csv").read_text(encoding="utf-8"), ",")
    converted = _cells((TSV / f"{name}.tsv").read_text(encoding="utf-8"), "\t")
    assert len(original) == len(converted)
    different = [i for i, (a, b) in enumerate(zip(original, converted)) if a != b]
    assert not different, f"{name}: {len(different)} rows differ, first at row {different[0]}"


def test_the_two_untouched_csv_files_are_the_figshare_files():
    import hashlib
    expected = {"fg_genotypes.csv": "3ab5f6e729b82ff1eaaf6e597707d3e1", "fg_phenotypes.csv": "6547139a10e2fb66cf604a53c34bd561"}
    for name, md5 in expected.items():
        assert hashlib.md5((FIGSHARE / name).read_bytes()).hexdigest() == md5, f"{name} no longer equals the file of the figshare record: say what changed in DATA_SOURCES.md"


def test_the_figshare_recipe_shows_the_data_credit_in_the_info_panel():
    from app.modules.data_analysis_recipe_info import info_lines
    from app.modules.info_view import info_view_ui
    from utils.config_loader import ConfigManager
    info = ConfigManager(str(ROOT / "testing" / "recipes" / "figshare_integration.yaml")).raw_config["info"]
    assert info["contact"] == "Eve (see the issue tracker of the project)", "the recipe keeps its own contact, with no personal address (D-1125)"
    credit = info["data_credit"]
    for key in ("authors", "source", "licence", "changes", "related_article"):
        assert credit[key], key
    assert "Henri Chung" in credit["authors"] and "10.6084/m9.figshare.21737288.v1" in credit["source"] and "CC BY 4.0" in credit["licence"]
    shown = " ".join(f"{label} {value or ''}" for _, label, value in info_lines(info))
    assert "Henri Chung" in shown and "10.6084/m9.figshare.21737288.v1" in shown and "CC BY 4.0" in shown
    rendered = str(info_view_ui(info, empty_text="none"))
    assert "Henri Chung" in rendered and "CC BY 4.0" in rendered and "DATA_SOURCES.md" in rendered


def test_the_gallery_examples_all_say_that_their_data_is_invented():
    folders = [d for d in (ROOT / "assets" / "gallery_data").iterdir() if (d / "example_meta.md").is_file()]
    assert len(folders) >= 34
    without = [d.name for d in folders if "invented" not in (d / "example_meta.md").read_text(encoding="utf-8").lower()]
    assert not without, f"Gallery examples that do not say their data is invented (is it third-party data? credit it in DATA_SOURCES.md): {without}"
