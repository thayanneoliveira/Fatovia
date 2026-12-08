from copy import deepcopy
import importlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


class HistoricalPagesProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", ["tools", *sys.path]):
            cls.module = importlib.import_module("verify_reel_asset")
        cls.policy = json.loads(Path("data/multiformat_experiment.json").read_text())["reel_editorial_override"]

    def test_match_reuses_only_the_known_receipt_and_expected_bytes(self):
        m = self.module
        mp4 = Mock()
        mp4.is_file.return_value = True
        mp4.is_symlink.return_value = False
        mp4.stat.return_value = SimpleNamespace(st_size=m.ARCHIVED_MP4_SIZE)
        source = Mock()
        source.is_file.return_value = True
        source.is_symlink.return_value = False
        fingerprint = lambda path: m.ARCHIVED_MP4_SHA if path is mp4 else m.ORIGIN_SHA
        self.assertTrue(m.can_reuse_historical_proof(self.policy, mp4, source, fingerprint))
        self.assertFalse(m.can_reuse_historical_proof(self.policy, mp4, source, lambda _: "wrong digest"))
        bad = deepcopy(self.policy)
        bad["hosted_media"]["public_verification"]["run_id"] += 1
        self.assertFalse(m.can_reuse_historical_proof(bad, mp4, source, fingerprint))
        source.is_symlink.return_value = True
        self.assertFalse(m.can_reuse_historical_proof(self.policy, mp4, source, fingerprint))

    def test_reuse_only_on_automatic_radar_deploy(self):
        workflow = Path(".github/workflows/pages.yml").read_text()
        self.assertIn('[ "$GITHUB_EVENT_NAME" = workflow_run ] && python tools/verify_reel_asset.py --reuse-historical-proof', workflow)
        self.assertIn("steps.reel_verification.outputs.historical_proof_reused != 'true'", workflow)
        self.assertIn("run: python tools/verify_reel_public.py", workflow)
