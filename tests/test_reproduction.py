import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.check_reproduction import check


class ReproductionTests(unittest.TestCase):
    def write_run(self, folder, number):
        folder.mkdir()
        source = folder / "holdout_thresholds.csv"
        source.write_text(f"score\n{number}\n")
        payload = {"source_table_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                   "projected_ppv": 0.5}
        (folder / "prevalence_sensitivity.json").write_text(json.dumps(payload))

    def test_numeric_equivalence_still_verifies_distinct_byte_fingerprints(self):
        with tempfile.TemporaryDirectory() as tmp:
            expected, actual = Path(tmp) / "expected", Path(tmp) / "actual"
            self.write_run(expected, "0.1")
            self.write_run(actual, "0.10000000000000001")
            self.assertNotEqual((expected / "holdout_thresholds.csv").read_bytes(),
                                (actual / "holdout_thresholds.csv").read_bytes())
            check(expected, actual)

    def test_stale_source_hash_fails_even_for_equivalent_numeric_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            expected, actual = Path(tmp) / "expected", Path(tmp) / "actual"
            self.write_run(expected, "0.1")
            self.write_run(actual, "0.1")
            (actual / "holdout_thresholds.csv").write_text("score\n0.10000000000000001\n")
            with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
                check(expected, actual)

    def test_material_numeric_difference_fails_with_valid_fingerprints(self):
        with tempfile.TemporaryDirectory() as tmp:
            expected, actual = Path(tmp) / "expected", Path(tmp) / "actual"
            self.write_run(expected, "0.1")
            self.write_run(actual, "0.2")
            with self.assertRaises(ValueError):
                check(expected, actual)

    def test_cli_rejects_changed_value_in_both_interpreter_modes(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "check_reproduction.py"
        with tempfile.TemporaryDirectory() as tmp:
            expected, actual = Path(tmp) / "expected", Path(tmp) / "actual"
            self.write_run(expected, "0.1")
            self.write_run(actual, "0.9")
            for flags in ([], ["-O"]):
                with self.subTest(flags=flags):
                    run = subprocess.run([sys.executable, *flags, str(script), str(actual),
                                          "--expected-dir", str(expected)], capture_output=True, text=True)
                    self.assertNotEqual(run.returncode, 0)
                    self.assertIn("holdout_thresholds.csv[0].score", run.stderr)

    def test_duplicate_headers_and_wrong_row_widths_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            expected, actual = Path(tmp) / "expected", Path(tmp) / "actual"
            self.write_run(expected, "0.1")
            self.write_run(actual, "0.1")
            (expected / "other.csv").write_text("score\n0.1\n")
            for table in ("score,score\n9,0.1\n", "score\n0.1,9\n", "score\n\n", "\n"):
                with self.subTest(table=table):
                    (actual / "other.csv").write_text(table)
                    with self.assertRaisesRegex(ValueError, "other.csv"):
                        check(expected, actual)

    def test_one_failure_does_not_hide_other_differing_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            expected, actual = Path(tmp) / "expected", Path(tmp) / "actual"
            self.write_run(expected, "0.1")
            self.write_run(actual, "0.2")
            (expected / "other.csv").write_text("a,b\n1,2\n")
            (actual / "other.csv").write_text("a,b\n7,8\n")
            with self.assertRaises(ValueError) as caught:
                check(expected, actual)
            for field in ("holdout_thresholds.csv[0].score", "other.csv[0].a", "other.csv[0].b"):
                self.assertIn(field, str(caught.exception))

    def test_matching_infinities_and_ambiguous_json_are_rejected(self):
        for name, content in (("scores.csv", "loss\ninf\n"),
                              ("summary.json", '{"loss": 1e400}'),
                              ("summary.json", '{"run":{"loss":0,"loss":1}}')):
            with self.subTest(content=content), tempfile.TemporaryDirectory() as tmp:
                (Path(tmp) / name).write_text(content)
                with self.assertRaisesRegex(ValueError, name):
                    check(tmp, tmp)

    def test_empty_reference_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "No reference"):
                check(tmp, tmp)


if __name__ == "__main__":
    unittest.main()
