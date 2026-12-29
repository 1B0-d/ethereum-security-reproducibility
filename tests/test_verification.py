import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_results as verifier


class VerificationTest(unittest.TestCase):
    def test_published_outputs(self):
        metrics, cases = verifier.compute(verifier.ROOT)
        self.assertEqual(metrics, verifier.EXPECTED)
        self.assertEqual(len(cases), metrics['Four-arm comparisons'])

    def test_changed_result_changes_totals(self):
        original = verifier.rows

        def changed(path):
            records = original(path)
            if path.name == 'combination_comparisons.csv':
                for record in records:
                    record['full_requested_completion_relation'] = 'tie'
            return records

        with patch.object(verifier, 'rows', changed):
            metrics, _ = verifier.compute(verifier.ROOT)
        self.assertEqual(metrics['Combination worse'], 0)
        self.assertNotEqual(metrics, verifier.EXPECTED)

    def test_missing_evidence_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(OSError):
                verifier.compute(Path(directory))


if __name__ == '__main__':
    unittest.main()
