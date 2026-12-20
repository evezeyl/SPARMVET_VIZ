# engine: python-polars (infers the input fields of a recipe from Polars tables)
# @deps
# provides: DataAnalysisRecipeScaffolder class (scaffold, dataset_id, column_slug, field_slugs) — generates a data
#           analysis recipe ZIP with data analysis recipe fragments (input_fields, a tier file per table and per join) and a master YAML.
#           joins pre-filled with ingredients: format; 'on': quoted; each tier is its own key, tier1: !include of a file with steps (D-0250).
# consumes: polars, pathlib, typing, yaml, re, io, zipfile (stdlib/third-party), libs/utils/src/utils/field_suggest.py, libs/utils/src/utils/read_note.py
#           test_lab.bootstrapper (DataAnalysisRecipeBootstrapper, IncludeRef, represent_include)
# consumed_by: libs/test_lab/tests/test_scaffolder.py, app/modules/test_lab_studio.py
# @end_deps
import io
import re
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Any

import polars as pl
import yaml
from utils.strict_yaml import dump_plain

from utils import action_names
from utils.engines import DATA_ENGINE, PLOT_ENGINE
from utils.example_data import EXAMPLE_DATA_SUFFIX, example_data_text

from utils.field_suggest import sanitize_name
from utils.read_note import require_columns
from test_lab.bootstrapper import DataAnalysisRecipeBootstrapper, IncludeRef, represent_include


yaml.add_representer(IncludeRef, represent_include, Dumper=yaml.SafeDumper)


class DataAnalysisRecipeScaffolder:
    """
    Generates a scaffolded data analysis recipe ZIP from TSVs and optional IdTransformation objects.

    Builds on DataAnalysisRecipeBootstrapper schema inference and adds:
    - joins pre-filled with ingredients: format
    - assembly stub YAML (the tier file of the join) with quoted 'on:' key
    - ZIP packaging of all fragments and master YAML
    """

    def __init__(self, join_key: str = "sample_id"):
        self._bs = DataAnalysisRecipeBootstrapper()
        self.join_key = join_key

    def scaffold(
        self,
        tsv_paths: List[Path],
        data_analysis_recipe_id: str,
        steps: Optional[Dict[str, Any]] = None,
        metadata_path: Optional[Path] = None,
    ) -> bytes:
        """
        Scaffold a data analysis recipe ZIP from TSV paths.

        Args:
            tsv_paths: Data source TSVs to infer schemas from.
            data_analysis_recipe_id: Data analysis recipe ID and top-level folder name in the ZIP.
            steps: Optional mapping of dataset id (``dataset_id(path)``) → list of recipe
                     steps (format 1: registered actions with their parameters, for example
                     from ``id_reconciliation.recipe_steps``). The steps are written as they
                     are into that dataset's ``tier1:`` list. They are not checked here:
                     this library does not know the action registry.
            metadata_path: Optional dedicated metadata TSV. When provided, a
                           metadata_schema entry is added and included as an ingredient.

        Returns:
            ZIP bytes. Extract to a directory; the master YAML is at
            ``<data_analysis_recipe_id>/<data_analysis_recipe_id>.yaml``.

        Raises:
            ValueError: steps are given for a dataset id that no data file has. Nothing is
                        written then: steps are never dropped without a word.
        """
        steps = steps or {}
        known = [self.dataset_id(p) for p in tsv_paths]
        unknown = sorted(set(steps) - set(known))
        if unknown:
            raise ValueError(
                f"Steps were given for {', '.join(unknown)}, which is not a data file of this scaffold. "
                f"The data files that can take steps are: {', '.join(known)}."
            )
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
            self._write_zip(zf, tsv_paths, data_analysis_recipe_id, steps, metadata_path)
        buf.seek(0)
        return buf.read()

    def dataset_id(self, tsv_path) -> str:
        """The id this scaffold gives the dataset of a data file: the key of its steps and of its schema."""
        return sanitize_name(Path(tsv_path).stem)

    def column_slug(self, column: str) -> str:
        """The name this scaffold gives a column of a file: the key of its input field, the name a step uses."""
        return sanitize_name(column)

    def field_slugs(self, tsv_path) -> List[str]:
        """The columns of a data file under the names the scaffolded recipe gives them, in the order of the file."""
        columns = pl.read_csv(tsv_path, separator='\t', n_rows=0).columns
        require_columns(tsv_path, len(columns))         # a comma file read as one column is refused (TL-READ-DELIM-1; retires with TL10)
        return [self.column_slug(col) for col in columns]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _write_zip(self, zf, tsv_paths, data_analysis_recipe_id, steps, metadata_path):
        fragments_prefix = f"{data_analysis_recipe_id}/{data_analysis_recipe_id}"
        dataset_ids = []

        for tsv_p in tsv_paths:
            dataset_id = self.dataset_id(tsv_p)
            dataset_ids.append(dataset_id)

            fields, pk_candidates = self._bs.fields_of(tsv_p)

            self._write_fragment(zf, f"{fragments_prefix}/{dataset_id}_input_fields.yaml", fields)
            self._write_wrangling(zf, f"{fragments_prefix}/{dataset_id}_wrangling.yaml",
                                  pk_candidates, steps.get(dataset_id, []))

        if metadata_path is not None:
            meta_id = sanitize_name(Path(metadata_path).stem)
            meta_fields, meta_pk = self._bs.fields_of(metadata_path)
            self._write_fragment(zf, f"{fragments_prefix}/{meta_id}_input_fields.yaml", meta_fields)
            self._write_wrangling(zf, f"{fragments_prefix}/{meta_id}_wrangling.yaml", meta_pk, [])

        # Assembly stub — one joint per primary dataset (each joined to metadata or the next)
        joins_config = {}
        all_ingredient_ids = list(dataset_ids)
        if metadata_path is not None:
            # the metadata table is the schema `metadata_schema` of the recipe (a reserved id), whatever its file is called
            all_ingredient_ids.append("metadata_schema")

        if len(all_ingredient_ids) >= 2:
            join_id = f"{data_analysis_recipe_id}_joint"
            ingredients = [{"dataset_id": ds} for ds in all_ingredient_ids]
            assembly_path = f"{fragments_prefix}/assembly/{join_id}.yaml"
            self._write_assembly_stub(zf, assembly_path, all_ingredient_ids[1:])
            joins_config[join_id] = {
                "ui_label": join_id.replace('_', ' ').capitalize(),
                "ingredients": ingredients,
                "tier1": IncludeRef(f"{data_analysis_recipe_id}/assembly/{join_id}.yaml"),
            }
        else:
            joins_config = {}

        master = self._build_master(
            data_analysis_recipe_id, tsv_paths, dataset_ids, metadata_path, joins_config
        )
        master_yaml = dump_plain(master, sort_keys=False, allow_unicode=True)
        zf.writestr(f"{data_analysis_recipe_id}/{data_analysis_recipe_id}.yaml", master_yaml)
        # W5 (D-0967, D-1022): the files the recipe was scaffolded from are its example data, named in `<id>.data.yaml` next to it (the recipe names none)
        # the zip does not say where it will be unpacked: the paths are written for the recipe folder `<id>` inside the folder the scaffolder runs from (the project root)
        recipe_folder = Path.cwd() / data_analysis_recipe_id
        listed = {ds: self._bs.source_path(p, recipe_folder) for p, ds in zip(tsv_paths, dataset_ids)}
        if metadata_path is not None:
            listed["metadata_schema"] = self._bs.source_path(metadata_path, recipe_folder)
        zf.writestr(f"{data_analysis_recipe_id}/{data_analysis_recipe_id}{EXAMPLE_DATA_SUFFIX}", example_data_text(data_analysis_recipe_id, listed))

    def _write_fragment(self, zf, arcname: str, content: dict):
        zf.writestr(arcname, dump_plain(content, sort_keys=False, allow_unicode=True))

    def _write_wrangling(self, zf, arcname: str, pk_candidates, tier1_steps):
        """The tier 1 file of a table: `steps` (D-0250), with the candidate-key hint as a first comment line."""
        pk_hint = (
            f"# Candidate PK: {', '.join(pk_candidates)} (100% unique)\n"
            if pk_candidates
            else ""
        )
        body = dump_plain({"steps": tier1_steps}, sort_keys=False)
        zf.writestr(arcname, pk_hint + body)

    def _write_assembly_stub(self, zf, arcname: str, right_ingredients: List[str]):
        """Write the tier 1 file of the join: `steps` with a join step for each right ingredient."""
        join_steps = [
            {
                "action": action_names.JOIN,
                "right_ingredient": ds_id,
                "on": [self.join_key],  # yaml.dump will quote 'on' automatically
                # the metadata is joined left onto the data table (D-0586, D-0633, check J16); other tables are joined inner
                "how": "left" if ds_id == "metadata_schema" else "inner",
                "maintain_order": "left_right",
            }
            for ds_id in right_ingredients
        ]
        zf.writestr(arcname, dump_plain({"steps": join_steps}, sort_keys=False, allow_unicode=True))

    def _build_master(self, data_analysis_recipe_id, tsv_paths, dataset_ids, metadata_path, joins_config):
        data_schemas = {}
        for tsv_p, dataset_id in zip(tsv_paths, dataset_ids):
            data_schemas[dataset_id] = self._bs.table_block(
                data_analysis_recipe_id, dataset_id, dataset_id.replace('_', ' ').capitalize(), entity_id=self._bs.declares_entity_id(tsv_p))

        master: Dict[str, Any] = {
            "id": data_analysis_recipe_id,
            "spec_version": 1,
            "data_engine": DATA_ENGINE,
            "plot_engine": PLOT_ENGINE,
            "info": {
                "ui_label": data_analysis_recipe_id.replace('_', ' ').title(),
                "version": "1.0",
                "description": f"Auto-scaffolded pipeline for {data_analysis_recipe_id}",
            },
            "data_schemas": data_schemas,
        }

        if metadata_path is not None:
            meta_id = sanitize_name(Path(metadata_path).stem)
            master["metadata_schema"] = self._bs.table_block(
                data_analysis_recipe_id, meta_id, "Metadata", entity_id=self._bs.declares_entity_id(metadata_path), metadata=True)

        master["joins"] = joins_config
        master["analysis_groups"] = {}
        return master
