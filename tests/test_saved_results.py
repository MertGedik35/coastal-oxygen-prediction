"""Synthetic fixtures test read-only artifact checks without real data."""
import ast
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import saved_results as saved


class SavedResultsTests(unittest.TestCase):
    def test_original_protocol_unchanged(self):
        path = Path(__file__).resolve().parents[1] / "config/final_protocol.json"
        self.assertEqual(saved.digest(path), "704ec72ef65a71275c995e1f015de92eac99e7616c1914864920ab65ea06761c")

    def test_notebook_code_parses(self):
        root = Path(__file__).resolve().parents[1]
        for path in sorted((root / "notebooks").glob("*.ipynb")):
            for index, cell in enumerate(json.loads(path.read_text())["cells"]):
                if cell["cell_type"] == "code":
                    ast.parse("".join(cell["source"]), filename=f"{path.name}:{index}")
                    self.assertEqual(cell.get("outputs", []), [])

    def test_paths(self):
        root = Path("outputs")
        self.assertEqual(saved.artifact_path(root, "test_metrics.csv"), root / "metrics/test_2025/test_metrics.csv")
        self.assertEqual(saved.artifact_path(root, "model_rmse.png"), root / "figures/test_2025/model_rmse.png")
        self.assertEqual(saved.artifact_path(root, "hist_gradient_boosting_final.joblib"), root / "models/test_2025/hist_gradient_boosting_final.joblib")
        with self.assertRaises(ValueError):
            saved.artifact_path(root, "../other.csv")

    def test_manifest_and_artifact_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifacts = {}
            for name in set(saved.ARTIFACT_FOLDERS) - {"manifest.json"}:
                path = saved.artifact_path(tmp, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("synthetic fixture: " + name)
                artifacts[name] = saved.digest(path)
            manifest = saved.artifact_path(tmp, "manifest.json")
            manifest.write_text(json.dumps({
                "status": "completed", "test_used": True,
                "protocol": {"protocol_id": "jug-bay-hgb8-v1"},
                "train_rows": 165226, "test_rows": 8050, "artifacts": artifacts,
            }))
            with patch.object(saved, "ORIGINAL_MANIFEST_SHA256", saved.digest(manifest)):
                self.assertEqual(saved.verify_saved_results(tmp)["artifacts"], artifacts)
                saved.artifact_path(tmp, "test_metrics.csv").write_text("changed")
                with self.assertRaisesRegex(ValueError, "test_metrics.csv"):
                    saved.verify_saved_results(tmp)
                manifest.write_text("{}")
                with self.assertRaisesRegex(ValueError, "manifest checksum"):
                    saved.verify_saved_results(tmp)


if __name__ == "__main__":
    unittest.main()
