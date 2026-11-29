import hashlib,json,tempfile,unittest
from pathlib import Path
from fatovia.reel_preview_guard import verify,EXPECTED_ID
class PreviewRoutingTests(unittest.TestCase):
    def test_workflows_are_separated(self):
        root=Path(".github/workflows")
        preview=(root/"reel-private-preview.yml").read_text()
        regular=(root/"reel-factory.yml").read_text()
        self.assertIn("python -m fatovia.reel_factory --out reel-draft --preview",preview)
        self.assertNotIn("head_commit",preview)
        self.assertNotIn("--preview",regular)
        self.assertIn("name: rare-earths-v6-preview",preview)
        self.assertIn("github.event_name != 'push'",regular)
        self.assertIn("reel_preview_guard reel-draft/plan.json --final",preview)
    def test_guard_rejects_regular_and_tampered_media(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);script=b"test";(p/"script.txt").write_bytes(script)
            h=hashlib.sha256(script).hexdigest()
            row={"id":EXPECTED_ID,"scope":"private_preview_only","publish_allowed":False,"voice":"Algenib","visual_revision":"V6","script_sha256":h}
            path=p/"plan.json"
            path.write_text(json.dumps({**row,"id":"reel:camara-2658959"}))
            with self.assertRaises(ValueError):verify(path)
            path.write_text(json.dumps(row));self.assertEqual(verify(path),EXPECTED_ID)
            (p/"reel.mp4").write_bytes(b"test video")
            report={"publish_allowed":False,"script_sha256":h,"video_sha256":hashlib.sha256(b"test video").hexdigest(),"asr_match":.97,"voice":"Algenib","visual_revision":"V6"}
            (p/"report.json").write_text(json.dumps(report));self.assertEqual(verify(path,True),EXPECTED_ID)
            (p/"reel.mp4").write_bytes(b"wrong video")
            with self.assertRaises(ValueError):verify(path,True)
