"""The archived caption is real; requests and replay outcomes here are synthetic."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from fatovia.recovery_control import editorial_failure_events, replay
from fatovia.reel_social_caption import validate


class CaptionAttributionTests(unittest.TestCase):
    def setUp(self):
        stored = json.loads(Path("auditoria/reel-caption-regression-pl6095.json").read_text())
        caption = stored["caption"]
        self.title, self.body, *_ = caption.split("\n\n")
        self.request = {
            "revision": "reel-editorial-repair-v1",
            "bindings": {"id": stored["work_id"], "version": stored["version"]},
            "targets": {"caption_context": [{"criterion": "social_caption", "quote": self.body}]},
            "review_sha256": hashlib.sha256(("synthetic test: " + self.body).encode()).hexdigest(),
            "publish_allowed": False,
        }

    def test_archived_caption_fails_and_command_emits_only_caption_event(self):
        self.assertTrue(self.title.endswith("?"))
        with self.assertRaisesRegex(ValueError, "three distinct paragraphs"):
            validate(self.body, "")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "editorial_repair_request.json"
            path.write_text(json.dumps(self.request), encoding="utf-8")
            output = subprocess.check_output([sys.executable, "-m", "fatovia.recovery_control",
                                               "--editorial-request", str(path)], text=True)
        self.assertNotIn(self.body, output)
        events = json.loads(output)
        self.assertEqual([e["failure"]["stage"] for e in events], ["caption"])
        self.assertEqual(events[0]["failure"]["evidence_origin"], "synthetic")
        decision = replay(events)["decisions"][0]
        self.assertEqual(decision["action"], "repair_stage")
        self.assertFalse(decision["execute_allowed"])

    def test_mixed_findings_remain_distinct_and_authorize_nothing(self):
        self.request["targets"]["block_3"] = [{"criterion": "factual_accuracy"}]
        self.request["targets"]["block_4"] = [{"criterion": "balanced_questions"}]
        rows = editorial_failure_events(self.request, "synthetic")
        self.assertEqual([(e["failure"]["stage"], e["failure"]["reason"]) for e in rows],
                         [("caption", "verified_editorial_rejection"), ("script", "factual_scope")])
        self.assertTrue(all(not x["execute_allowed"] for x in replay(rows)["decisions"]))
        bad = copy.deepcopy(self.request)
        bad["targets"]["video_path"] = [{"criterion": "factual_accuracy"}]
        with self.assertRaisesRegex(ValueError, "unknown editorial repair target"):
            editorial_failure_events(bad, "synthetic")
