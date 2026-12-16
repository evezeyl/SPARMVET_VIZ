"""What the BLUEPRINT screen needs from the deployment, handed in as a value (design BLUEPRINT.md section 1.6, rule 1 of the import boundary).

`server.py` (the composition root) builds it from the bootloader; nothing in `app/blueprint` imports the bootloader or HOME's modules. A test builds it by hand.

# @deps
# provides: class:BlueprintSettings
# consumes: app/shared/gate.py (NameCheck), app/shared/engines.py (PlotEngines)
# consumed_by: app/blueprint/screen_model.py, app/blueprint/screen.py, app/tests/test_blueprint_screen_model.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 1.6, 6.1, 13)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.shared.engines import PlotEngines
from app.shared.gate import NameCheck


@dataclass(frozen=True)
class BlueprintSettings:
    """`folder`: BLUEPRINT's own folder (the sessions are `<folder>/sessions/<id>/`, the exports `<folder>/exports/`; never HOME's folders).
    `edit_text_enabled`: the flag `data_analysis_recipe_edit_enabled`; only with it is the recipe text tab editable (design 8.1, 13).
    `name_check`: HOME's rule of the length of the stored names (`app.modules.name_budget.name_problem`), or None for no judgement of the names.
    `plot_engines`: the plot engines of the deployment (its palettes); None means no deployment palette."""
    folder: Path
    edit_text_enabled: bool = False
    name_check: Optional[NameCheck] = None
    plot_engines: Optional[PlotEngines] = None
