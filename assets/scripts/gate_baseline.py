"""Golden record of HOME's gate (slice BP-S9).

Records, for every recipe that ships, for every Gallery example (staged as the app opens it), for the retest recipes and for a set of faulty recipes made here
(each has ONE fault, or ONE advice (ST14, a top_k step: the golden must cover the advice path): an id that differs from the file name, an unknown action, a name too long for the path budget, an empty file, a file that is not YAML, a step
that no tier reads, a missing include, no plots, a data file that is not there, an empty data file), what the gate says: the problems of the recipe checker in three
profiles, its advices, the engine load, the verdict (with and without HOME's rules), the check of the data (with and without the ids, in a session that holds its
data only in itself) and the sentences HOME tells for it, and the check of the data alone. A change that must leave the gate as it was (the move of the verdict and of
the data check to `app/shared/gate.py`) is checked against the file: nothing may move. A check that raises is recorded as it is.

The verdict is asked the way HOME asks it: with HOME's rule of the stored names (`app.modules.name_budget.name_problem`).

Usage:
  PYTHONPATH=. ./.venv/bin/python assets/scripts/gate_baseline.py --out tmpAI/gate_baseline.json
  PYTHONPATH=. ./.venv/bin/python assets/scripts/gate_baseline.py --check app/tests/golden/gate_baseline.json

Without --check the record is written to --out. With --check it is made again and compared; the exit code is 1 on any difference. It depends on the Polars
version (the text of some errors): the version is in the file; regenerate the record when Polars changes, and say why in the commit.
"""
import argparse
import contextlib
import dataclasses
import io
import json
import os
import re
import shutil
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path
from typing import Callable, Optional

from app.modules.data_analysis_recipe_validator import data_status_of, find_data_analysis_recipes
from app.modules.gallery_examples import stage_example
from app.modules.home_data_check import check_data_analysis_recipe_data, validate_data_analysis_recipe_data
from app.modules.import_switch import Uploads
from app.modules.name_budget import name_problem
from utils.example_data import rebased_text
from app.shared import gate as G


class Recorder:
    """Records the gate on recipes of a project root; paths in the text are written as <ROOT> and <TMP> so that the record does not depend on where it is made."""

    def __init__(self, root: Path, work: Path):
        self.root = root.resolve()
        self.work = work

    def norm(self, text) -> str:
        text = str(text).replace(str(self.work), "<TMP>").replace(str(self.root), "<ROOT>")
        return re.sub(r"gate_baseline_[a-z0-9_]+", "<TMP>", text)

    def prob(self, p) -> dict:
        return {"recipe": self.norm(p.data_analysis_recipe), "location": p.location, "problem": self.norm(p.problem), "tip": self.norm(p.tip) if p.tip else None,
                "kind": p.kind, "table": p.table, "file": self.norm(p.file) if p.file else None, "in_session": p.in_session}

    def probs(self, items) -> list:
        return [self.prob(p) for p in items]

    def guarded(self, fn: Callable):
        try:
            return fn()
        except BaseException as exc:  # noqa: BLE001 - a verdict that raises is part of the record
            return {"RAISED": type(exc).__name__, "text": self.norm(exc)}

    def data_record(self, check) -> dict:
        ids = json.loads(json.dumps(dataclasses.asdict(check.ids), default=str)) if check.ids is not None else None
        status = data_status_of(check)
        return {"problems": self.probs(check.problems), "warnings": [self.norm(w) for w in check.warnings],
                "ids": self.norm(json.dumps(ids, sort_keys=True, default=str)), "ids_error": self.norm(check.ids_error) if check.ids_error else None,
                "status": {"missing": [self.norm(x) for x in status.missing], "wrong": [self.norm(x) for x in status.wrong],
                           "other": [self.norm(x) for x in status.other], "warnings": list(status.warnings)}}

    def record(self, path: Path) -> dict:
        path = Path(path)
        g = self.guarded
        return {
            "checker_problems_run": g(lambda: self.probs(G.checker_problems(path, "run"))),
            "checker_problems_run_home": g(lambda: self.probs(G.checker_problems(path, "run", True))),
            "checker_problems_build": g(lambda: self.probs(G.checker_problems(path, "build"))),
            "checker_advices": g(lambda: self.probs(G.checker_advices(path))),
            "engine_load": g(lambda: self.probs(G.engine_load_problems(path, name_check=name_problem))),
            "validate": g(lambda: self.probs(G.validate_data_analysis_recipe(path, home_gate=False, name_check=name_problem))),
            "validate_home": g(lambda: self.probs(G.validate_data_analysis_recipe(path, home_gate=True, name_check=name_problem))),
            "data_with_ids": g(lambda: self.data_record(check_data_analysis_recipe_data(path, with_ids=True, uploads=Uploads(data=True, metadata=True)))),
            "data_no_ids": g(lambda: self.data_record(check_data_analysis_recipe_data(path, with_ids=False, uploads=Uploads(data=True, metadata=True)))),
            "data_session_only": g(lambda: self.data_record(check_data_analysis_recipe_data(path, with_ids=False, session_only=True, uploads=Uploads(data=True, metadata=True)))),
            "validate_data": g(lambda: self.probs(validate_data_analysis_recipe_data(path))),
        }

    def variants(self) -> dict[str, Path]:
        """Faulty recipes made from a copy of the shipped ones: each has ONE fault."""
        base = self.work / "variants" / "base"
        shutil.copytree(self.root / "testing/recipes", base)
        for listing in base.rglob("*.data.yaml"):      # the paths of an example-data file start at the recipe's folder (D-1148): write them again from the copy's folder
            original = self.root / "testing/recipes" / listing.relative_to(base)
            listing.write_text(rebased_text(listing.read_text(encoding="utf-8"), original.parent, listing.parent), encoding="utf-8")
        made: dict[str, Path] = {}

        def put(name: str, edit: Callable[[str], str], src: str = "3_test_no_joins") -> None:
            target = base / f"{name}.yaml"
            text = re.sub(r"^id: .*$", f"id: {name}", (base / f"{src}.yaml").read_text(encoding="utf-8"), count=1, flags=re.M)      # the id is the file name (T05), so one fault is one fault
            target.write_text(edit(text), encoding="utf-8")
            if (base / f"{src}.data.yaml").exists():
                (base / f"{name}.data.yaml").write_text((base / f"{src}.data.yaml").read_text(encoding="utf-8"), encoding="utf-8")      # the same folder: the paths stay valid
            made[name] = target

        put("v_id_differs", lambda t: re.sub(r"^id: .*$", "id: another_name", t, count=1, flags=re.M))
        put("v_unknown_action", lambda t: t.replace("tier1: !include '1_test_data_ST22_dummy/wrangling/MLST_wrangling.yaml'", "tier1:\n      steps:\n        - action: polars_nope"))
        put("v_long_name_" + "x" * 150, lambda t: t)
        put("v_advice_st14", lambda t: t.replace("tier1: !include '1_test_data_ST22_dummy/wrangling/MLST_wrangling.yaml'",
                                                 "tier1:\n      steps:\n        - action: polars_top_k\n          k: 5\n          by: [sample_id]"))      # an ADVICE (ST14), never a problem
        put("v_empty", lambda t: "")
        put("v_not_yaml", lambda t: "a: [unclosed\n  - b")
        put("v_unread_step", lambda t: t + "\nstray_key:\n  - action: polars_head\n    n: 3\n")
        put("v_no_groups", lambda t: re.sub(r"^analysis_groups:", "xanalysis_groups:", t, count=1, flags=re.M))
        put("v_missing_include", lambda t: t.replace("!include 1_test_data_ST22_dummy", "!include no_such_folder", 1), src="1_test_data_ST22_dummy")
        listing = (base / "3_test_no_joins.data.yaml").read_text(encoding="utf-8")
        empty = self.work / "empty.tsv"
        empty.write_text("", encoding="utf-8")
        for name, path_text in (("v_data_missing_file", "does_not_exist.tsv"), ("v_data_empty_file", Path(os.path.relpath(empty, base)).as_posix())):
            (base / f"{name}.data.yaml").write_text(re.sub(r"path: .*", f"path: {path_text}", listing), encoding="utf-8")
            (base / f"{name}.yaml").write_text((base / "3_test_no_joins.yaml").read_text(encoding="utf-8").replace("id: 3_test_no_joins", f"id: {name}"), encoding="utf-8")
            made[name] = base / f"{name}.yaml"
        return made

    def cases(self) -> dict[str, Path]:
        """Every recipe of the record, by a name that does not depend on where the project is."""
        found: dict[str, Path] = {}
        for folder in ("testing/recipes", "testing/recipes/retest", "testing/recipes/figshare_integration"):
            for p in find_data_analysis_recipes(self.root / folder):
                found[f"{folder}/{p.name}"] = p
        gallery = self.root / "assets/gallery_data"
        for bundle in sorted(gallery.iterdir()):
            if (bundle / "data_analysis_recipe.yaml").is_file():
                staged = self.work / "gallery" / bundle.name
                staged.mkdir(parents=True)
                found[f"gallery/{bundle.name}"] = stage_example(bundle, staged)
        for name, p in self.variants().items():
            found[f"variant/{name[:40]}"] = p
        return found


def build(root: Path, only: Optional[list[str]] = None) -> dict:
    """The record of every case (or of the cases whose name starts with one of `only`)."""
    work = Path(tempfile.mkdtemp(prefix="gate_baseline_"))
    try:
        recorder = Recorder(root, work)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            cases = {k: p for k, p in recorder.cases().items() if only is None or any(k.startswith(prefix) for prefix in only)}
            return {"polars": version("polars"), "recipes": {key: recorder.record(p) for key, p in sorted(cases.items())}}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def differences(expected: dict, found: dict) -> list[str]:
    """One plain line per recipe (and per check of it) that is not as recorded."""
    lines = []
    for key in sorted(set(expected) | set(found)):
        if key not in found:
            lines.append(f"{key}: in the record, not made now")
        elif key not in expected:
            lines.append(f"{key}: made now, not in the record")
        elif expected[key] != found[key]:
            for check in sorted(set(expected[key]) | set(found[key])):
                if expected[key].get(check) != found[key].get(check):
                    lines.append(f"{key}: {check} differs: recorded {json.dumps(expected[key].get(check), sort_keys=True)[:300]} / now {json.dumps(found[key].get(check), sort_keys=True)[:300]}")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog="Without --check the record is written to --out. With --check it is made again and compared; the exit code is 1 on any difference.")
    parser.add_argument("--root", default=".", help="the project root (default: the folder the command is run from)")
    parser.add_argument("--out", help="write the record to this JSON file")
    parser.add_argument("--check", help="compare the record made now with this JSON file")
    args = parser.parse_args()
    if not args.out and not args.check:
        parser.error("give --out to record or --check to compare")
    made = build(Path(args.root))
    if args.out:
        Path(args.out).write_text(json.dumps(made, indent=1, sort_keys=True, default=str), encoding="utf-8")
        print(f"{len(made['recipes'])} recipes recorded in {args.out}")
    if args.check:
        golden = json.loads(Path(args.check).read_text(encoding="utf-8"))
        if golden.get("polars") != made["polars"]:
            print(f"note: the record was made with Polars {golden.get('polars')}, this is {made['polars']}", file=sys.stderr)
        problems = differences(golden["recipes"], made["recipes"])
        print("\n".join(problems) if problems else f"gate record equal on {len(made['recipes'])} recipes")
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
