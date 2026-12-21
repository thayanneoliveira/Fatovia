import unittest
from pathlib import Path


class ReelFactoryWorkflowRoutingTests(unittest.TestCase):
    def test_regular_path_keeps_review_continuation_without_push_authorship(self):
        workflow = Path(".github/workflows/reel-factory.yml").read_text()
        self.assertIn("    branches: [main]", workflow)
        self.assertNotIn("  schedule:", workflow)
        self.assertIn("  workflow_dispatch:", workflow)
        self.assertIn("  operational-preflight:", workflow)
        self.assertIn("needs.test.outputs.review_changed == 'true'", workflow)
        self.assertIn("steps.editorial.outputs.render_allowed == 'true'", workflow)
        author = workflow.split("Author original contextual manuscripts", 1)[1].split("        env:", 1)[0]
        self.assertIn("github.event_name == 'workflow_dispatch'", author)
        self.assertNotIn("github.event_name == 'schedule'", author)
        self.assertIn("steps.waiting.outputs.waiting != 'true'", author)
        self.assertIn("steps.cost.outputs.verified == 'true'", author)
        for retired in ("[adaptive-live-proof]", "[reel-render-proof]", "owner_recovery_20261204"):
            self.assertNotIn(retired, workflow)

    def test_legacy_author_and_repair_are_manual(self):
        for name in ("carousel-author.yml", "reel-editorial-repair.yml"):
            workflow = (Path(".github/workflows") / name).read_text()
            triggers = workflow.split("on:\n", 1)[1].split("permissions:", 1)[0]
            self.assertEqual(triggers.strip(), "workflow_dispatch:")
