"""BLUEPRINT's check service: information, never a block (design round 2, section 5; slice BP-S14; D-0009, D-0079, D-1133, D-1136, D-1222).

What runs on a draft recipe (the file of the draft, its fragments resolved):
- `build_check`: after each change. The reading problems of the files and the checker in the `build` profile (the placeholders of a recipe being built are
  accepted), as "N errors, M warnings" and a list; each problem carries the form node that fixes it (`app.blueprint.problem_form`).
- `home_would_say`: on request and in the export dialog. HOME's own gate on the same files (`app.shared.gate`: the `run` profile with `home_gate=True`, the engine load,
  the data check on the draft's example data through `DraftTableReader`), said in HOME's words. A check that cannot run counts as a refusal, as in HOME.
- `gallery_check`: on request. The `gallery` profile.
The `audit` profile is never used here: an audit copy is HOME's.

One mechanism judges a recipe: the shared gate. Nothing of HOME's `app.modules` is imported; the rule of the length of the stored names is HOME's and is handed
in (`name_check`, a required argument as in the gate, D-1117, D-1120), like the settings of the deployment.

# @deps
# provides: class:CheckService, class:BuildReport, class:HomeVerdict, class:Finding, function:render_line
# consumes: app/shared/gate.py (validate_data_analysis_recipe, check_data, graph_of), app/shared/catalogues.py (checker_catalogs), app/blueprint/draft_reader.py, app/blueprint/problem_form.py, libs/utils/src/utils/recipe_loader.py (load_recipe, check_recipe_file), libs/utils/src/utils/id_completion.py (not_in_metadata_line, not_in_metadata_effect), libs/utils/src/utils/entity_words.py (entity_words), libs/utils/src/utils/recipe_check.py (check_recipe)
# consumed_by: app/tests/test_blueprint_check_service.py, app/blueprint/helper_request.py, app/blueprint/helper_tab.py, app/blueprint/screen_model.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (section 5), .claude/knowledge/decision_ledger.md (D-1136, D-1137, D-1222, D-0773)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence, Union

from app.blueprint.draft_reader import DraftTableReader
from app.blueprint.problem_form import FormNode, form_node
from app.shared.catalogues import checker_catalogs
from app.shared.gate import (DataAnalysisRecipeProblem, NameCheck, check_data, graph_of, validate_data_analysis_recipe)
from utils.entity_words import entity_words
from utils.fix_text import with_fix
from utils.id_completion import not_in_metadata_effect, not_in_metadata_line
from utils.recipe_check import check_recipe
from utils.recipe_loader import load_recipe
from utils.recipe_place import RecipeLines, with_place


@dataclass(frozen=True)
class Finding:
    """One problem or advice of the check: where, what, how to fix, and the form node it opens (None when the recipe could not be read at all)."""
    severity: str          # "error" or "warning"
    code: str
    path: str
    message: str
    fix: str = ""
    node: Optional[FormNode] = None
    place: str = ""                        # "File <name>, line <n> (<path of keys>)", or "": where the problem is written in the draft (D-0342)

    def text(self) -> str:
        said = with_fix(f"[{self.code}] {self.message}", self.fix)
        return with_place(said, self.place) if self.place else said


@dataclass(frozen=True)
class BuildReport:
    """The answer of `build_check` / `gallery_check`: errors and warnings, each with its form node."""
    findings: tuple
    profile: str = "build"

    @property
    def errors(self) -> tuple:
        return tuple(f for f in self.findings if f.severity == "error")

    @property
    def warnings(self) -> tuple:
        return tuple(f for f in self.findings if f.severity == "warning")

    @property
    def line(self) -> str:
        return render_line(len(self.errors), len(self.warnings))


def render_line(errors: int, warnings: int) -> str:
    """The one line at the top of the screen: '2 errors, 3 warnings' (the two kinds look different, D-0059; PROVISIONAL words)."""
    def n(count: int, one: str, many: str) -> str:
        return f"{count} {one if count == 1 else many}"
    return f"{n(errors, 'error', 'errors')}, {n(warnings, 'warning', 'warnings')}"


@dataclass(frozen=True)
class HomeVerdict:
    """What HOME would say about the draft. `refused`: HOME's gate refuses the recipe (a problem of its structure or its load). `problems`: the gate's problems.
    `data_problems`: what HOME's data check says about the example data (HOME opens the recipe and refuses the FILE, D-0760, D-0763). `warnings`: the plain warnings of the
    data check (a table with no rows), listed in HOME's report. The advices of the checker are not in it: HOME does not show them; BLUEPRINT does, as findings."""
    refused: bool
    problems: tuple = ()
    data_problems: tuple = ()
    warnings: tuple = ()
    check_failed: Optional[str] = None

    @property
    def text(self) -> str:
        """HOME's own words (design section 5): 'HOME would refuse this recipe: ...' or 'HOME would open this recipe (3 warnings, listed in its report)'."""
        if self.refused:
            first = self.problems[0].text() if self.problems else (self.check_failed or "the check could not run")
            more = f" ({len(self.problems) - 1} more)" if len(self.problems) > 1 else ""
            return f"HOME would refuse this recipe: {first}{more}"
        n = len(self.warnings)
        base = "HOME would open this recipe" + (f" ({n} warning{'s' if n != 1 else ''}, listed in its report)" if n else "")
        if self.data_problems:
            return f"{base}. HOME would not read the data of {len(self.data_problems)} table(s): {self.data_problems[0].text()}"
        return base


class CheckService:
    """The checks of one draft recipe. `name_check` is HOME's rule of the length of the stored names (`app.modules.name_budget.name_problem`), handed in by the
    caller; `None` means no judgement of the names, written at the call."""

    def __init__(self, *, name_check: Optional[NameCheck], data_folders: Sequence[Path] = ()) -> None:
        self.name_check = name_check
        self.data_folders = tuple(data_folders)      # D-1596: what the deployment allows for data files, handed in (see `DraftTableReader`)

    # -- after each change --------------------------------------------------------------------------------------------------------------------------------
    def build_check(self, recipe_file: Union[str, Path]) -> BuildReport:
        return self._profile_check(Path(recipe_file), "build")

    def gallery_check(self, recipe_file: Union[str, Path]) -> BuildReport:
        """'Check as a Gallery example': the `gallery` profile on request (the info keys of `gallery.required_info`, one group and one plot, the taxonomy)."""
        return self._profile_check(Path(recipe_file), "gallery")

    def _profile_check(self, path: Path, profile: str) -> BuildReport:
        raw, read_problems = load_recipe(path)
        lines = RecipeLines(path)
        findings = [self._finding(p, raw) for p in read_problems]
        if raw is not None:
            kwargs = {"bundle_dir": path.parent} if profile == "gallery" else {}
            result = check_recipe(raw, profile, file_stem=path.stem, catalogs=checker_catalogs(), graph=graph_of(raw), home_gate=False, **kwargs)
            findings += [self._finding(p, raw, lines) for p in result.problems]
        return BuildReport(tuple(findings), profile)

    @staticmethod
    def _finding(problem, raw, lines: Optional[RecipeLines] = None) -> Finding:
        node = form_node(raw, problem.path) if raw is not None else None
        return Finding("error" if problem.severity == "E" else "warning", problem.code, problem.path, problem.message, problem.fix, node,
                       (lines.suffix(raw, problem.path) or "") if lines is not None and raw is not None else "")

    # -- on request: what HOME would say ------------------------------------------------------------------------------------------------------------------------
    def home_would_say(self, recipe_file: Union[str, Path]) -> HomeVerdict:
        """HOME's gate on the files of the draft: the same functions HOME uses (`app.shared.gate`), with the draft's example data as the data. A check that cannot
        run counts as a refusal (the one guard of the gate, `validate_data_analysis_recipe`)."""
        path = Path(recipe_file)
        problems = validate_data_analysis_recipe(path, "run", True, name_check=self.name_check, correctable=path)
        if problems:
            return HomeVerdict(True, tuple(problems))
        try:
            data = self.data_check(path)
        except (Exception, SystemExit) as exc:
            # a data check that cannot run is a refusal here, as a gate that cannot run is in HOME
            failed = f"the data check could not run ({type(exc).__name__}: {exc})"
            return HomeVerdict(True, (DataAnalysisRecipeProblem(path.name, "data", f"[CHECK] {failed}; the recipe is not accepted",
                                                                 "This is a fault of the app, not of the recipe: report it."),), check_failed=failed)
        return HomeVerdict(False, (), tuple(data.problems), tuple(data.warnings))

    def data_check(self, recipe_file: Union[str, Path], with_ids: bool = False):
        """HOME's data check (`app.shared.gate.check_data`) on the draft's example data; the checks of the ids only when asked (`metadata_id_lines`: the check line is made at
        every change and does not need them). Raises what the check raises: the caller says that the check could not run."""
        path = Path(recipe_file)
        reader = DraftTableReader(path, self.data_folders)
        with reader.look():
            return check_data(path, reader, with_ids=with_ids, correctable=path)

    # -- on request: the ids of the example data that are not in the metadata ----------------------------------------------------------------------------------
    def metadata_id_lines(self, recipe_file: Union[str, Path]) -> tuple:
        """HOME's sentences about the ids of the example data that are not in the metadata (D-0568, D-0569): one line per table that names them, then what that does.
        Empty when the recipe has no metadata, there are none, or no table takes part. They inform only. When the ids cannot be compared this is said, never left out. HOME's ways to fix it (Data
        Import, audit steps) are not said: BLUEPRINT has neither."""
        path = Path(recipe_file)
        raw, _ = load_recipe(path)
        if not isinstance(raw, dict) or not isinstance(raw.get("metadata_schema"), dict):
            return ()      # no metadata, nothing to say about it (a recipe that does not read is refused by the verdict)
        words = entity_words(raw)
        unknown = f"It is not known whether every {words.noun} of the example data is in the metadata"
        try:
            data = self.data_check(path, with_ids=True)
        except (Exception, SystemExit) as exc:
            return (f"{unknown}: the check could not run ({type(exc).__name__}: {exc}).",)
        if data.ids_error:
            return (f"{unknown}: {data.ids_error}",)
        tables = [t for t in data.ids.tables if t.not_in_metadata] if data.ids is not None else []
        if not tables:
            return ()
        one = len({i for t in tables for i in t.not_in_metadata}) == 1
        return (*(not_in_metadata_line(t.table, t.not_in_metadata, words, has_log=False) for t in tables), not_in_metadata_effect(one, words))

