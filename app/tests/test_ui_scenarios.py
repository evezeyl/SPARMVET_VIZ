# app/tests/test_ui_scenarios.py
import unittest
from app.src.bootloader import Bootloader
from app.modules.orchestrator import DataOrchestrator
from pathlib import Path
import polars as pl
import yaml
import os
from utils.errors import VisualizationError
from viz_factory.viz_factory import VizFactory


class TestUIScenarios(unittest.TestCase):
    def run_app_features_check(self, app_features_name, expected_features):
        """Helper to verify feature gating for an app features."""
        print(f"Checking App features: {app_features_name}...")
        loader = Bootloader(app_features=app_features_name)
        for feature, expected in expected_features.items():
            actual = loader.is_enabled(feature)
            self.assertEqual(actual, expected,
                             f"Feature {feature} mismatch for {app_features_name}")
        print(f"  [PASS] {app_features_name} gating verified.")

    def test_app_features_sweep(self):
        """Objective 1: Full Simulation Run for app features files."""
        app_features = {
            "standalone": {"blueprint_enabled": True, "gallery_enabled": True},
            "developer": {"blueprint_enabled": True, "gallery_enabled": True},
            "qa": {"blueprint_enabled": True, "comparison_mode_enabled": True},
        }
        for name, features in app_features.items():
            self.run_app_features_check(name, features)

    def test_negative_scenarios_adr034(self):
        """Objective 2: Error-Gate Audit (ADR-034, Failure Test Mandate of rules_verification_testing.md section 7).

        A recipe whose plot maps `y` to the typo column 'growt' must make VizFactory.render raise the specific
        VisualizationError, with the closest column as its tip (VizFactory.render, step 5, viz_factory.py).
        """
        df = pl.DataFrame({"sample_id": [1, 2], "growth": [0.5, 0.8]})

        def recipe(mapping):
            return {"plots": {"p": {"target_dataset": "d", "mapping": mapping, "layers": [{"name": "plotnine_geom_point"}]}},
                    "plot_defaults": {}}

        with self.assertRaises(VisualizationError) as raised:
            VizFactory().render(df, recipe({"x": "sample_id", "y": "growt"}), "p")
        error = raised.exception
        self.assertEqual(
            str(error),
            "Plot 'p': the aesthetic 'y' is mapped to the column 'growt', which the data does not have. "
            "Fix: write 'growth' (the closest column).")
        self.assertEqual(error.tip, "write 'growth' (the closest column)")
        self.assertEqual(error.pipeline_error.evidence["near_match"], "growth")

        # a name with no close column gets the general tip, not a made-up suggestion
        with self.assertRaises(VisualizationError) as raised:
            VizFactory().render(df, recipe({"x": "sample_id", "y": "zzzz"}), "p")
        self.assertIn("use a column that exists in the target_dataset", raised.exception.tip)
        self.assertIsNone(raised.exception.pipeline_error.evidence["near_match"])

        # the same recipe with the right column name draws
        VizFactory().render(df, recipe({"x": "sample_id", "y": "growth"}), "p")

    def test_gallery_taxonomy_parsing(self):
        """Objective 3: Gallery Axis-Based Validation."""
        print("Testing Gallery Axis-Based Parsing...")
        gallery_path = Path(
            "assets/gallery_data/ridgeline_advanced/example_meta.md")
        self.assertTrue(gallery_path.exists())

        with open(gallery_path, "r") as f:
            content = f.read()
            self.assertIn("📊 Distribution", content)
            self.assertIn("🔢 1 Numeric, 1 Categorical", content)
        print("  [PASS] Gallery metadata correctly refactored and parsed.")


if __name__ == "__main__":
    unittest.main()
