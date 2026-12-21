import contextlib
import io
import json
import unittest
from unittest.mock import patch
from fatovia import muse_trial as trial


class TrialOutcomeTest(unittest.TestCase):
    def test_missing_review_is_not_a_successful_manual_test(self):
        with patch.object(trial, "ready", return_value=[]), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(trial.main(["--require-proof"]), 1)
        self.assertEqual(json.loads(out.getvalue()), {
            "status": "not_tested", "reason": "missing_independent_reel_receipt"})

    def test_different_candidate_is_not_evidence_for_requested_version(self):
        with patch.object(trial, "ready", return_value=[{"format": "reel", "version": "a"}]), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(trial.main(["--expect-version","b"]), 1)
        self.assertEqual(json.loads(out.getvalue())["reason"], "unexpected_version")

    def test_automatic_wait_reports_not_tested_without_alerting_failure(self):
        with patch.object(trial, "ready", return_value=[]), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(trial.main([]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "not_tested")


if __name__ == "__main__":
    unittest.main()
