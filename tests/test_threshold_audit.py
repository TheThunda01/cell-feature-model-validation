"""Published decisions must follow the full development grid before evaluation."""
import csv
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.threshold_audit import PAGE, ROOT, compare, render


class ThresholdAuditTests(unittest.TestCase):
    def test_published_comparison_and_all_ties(self):
        source = ROOT / "results"
        self.assertEqual(PAGE.read_text(encoding="utf-8"), render(source))
        rows = compare(source)
        self.assertEqual(len(rows), 6)
        self.assertEqual([r[3] for r in rows if len(r[3]) > 1],
                         [[0.5, 0.55, 0.6], [0.25, 0.35]])
        self.assertEqual(rows[1][4:], (21, 19, 3, 4, 1, 2))
        self.assertEqual(rows[4][4:], (31, 28, 6, 5, 1, 3))

    def test_incomplete_or_inconsistent_inputs(self):
        for filename, field, value, message in [
            ("threshold_tuning_curves", None, "drop", "missing"),
            ("threshold_tuning_curves", None, "copy", "duplicate"),
            ("threshold_tuning_curves", "training_oof_tuning_loss", "nan", "inconsistent"),
            ("threshold_selection", "threshold", "0.55", "threshold"),
            ("holdout_thresholds", "training_selected_threshold", "0.25", "threshold"),
            ("holdout_thresholds", "true_positive", "42", "true_positive"),
            ("holdout_thresholds", "holdout_descriptive_cost", "0", "cost"),
            ("model_comparison", "false_positive", "-1", "outside"),
        ]:
            with self.subTest(file=filename, field=field, value=value), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for name in ["metrics.json", "threshold_tuning_curves.csv", "threshold_selection.csv",
                             "holdout_thresholds.csv", "model_comparison.csv"]:
                    shutil.copyfile(ROOT / "results" / name, folder / name)
                file = folder / (filename + ".csv")
                with file.open(newline="", encoding="utf-8") as stream:
                    rows = list(csv.DictReader(stream))
                if value == "drop":
                    rows.pop()
                elif value == "copy":
                    rows.append(rows[0])
                else:
                    rows[0][field] = value
                with file.open("w", newline="", encoding="utf-8") as stream:
                    writer = csv.DictWriter(stream, fieldnames=rows[0])
                    writer.writeheader()
                    writer.writerows(rows)
                with self.assertRaisesRegex(ValueError, message):
                    compare(folder)
