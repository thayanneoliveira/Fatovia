import hashlib
import io
import json
import os
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from fatovia.muse_producer_recovery import (
    MAIL, PRODUCTION, REEL, PLAN_PENDING, VOICE_STYLE,
    busy, choose, dump, exact_media, exact_voice, pending, prepare_current,
    recover_artifacts, valid_scene,
)
from fatovia.muse_package import manifest
from fatovia.muse_proof_index import digest
from fatovia.muse_prepare import prepare
from fatovia.narration import MODEL, VOICE, payload
from test_muse_prepare import D, edition, meta, piece


def visual():
    return {"shots": [{"anchor": "Uma história", "visual": "a"},
                      {"anchor": "história clara", "visual": "b"}],
            "visuals": {"a": {"layout": "steps", "purpose": "primeiro passo", "labels": ["a", "b"]},
                        "b": {"layout": "flow", "purpose": "segundo passo", "labels": ["c", "d"]}}}


def fixture(root):
    m = meta("reel")
    m["visual_plan"] = visual()
    raw = edition(piece(1, meta("card")), piece(2, m, reel=True))
    path = root / "intake/politizei" / (str(D) + ".md")
    path.parent.mkdir(parents=True)
    path.write_bytes(raw)
    return root / "production/politizei/issues" / (str(D) + ".json")


class TestRecovery(unittest.TestCase):
    def test_no_intake_no_work(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(prepare_current(t, D), {"status": "missing_intake"})

    def test_auto_prepare_exact_author_plan_then_no_change(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            out = fixture(root)
            p = prepare_current(root, D)
            self.assertEqual(p["status"], "prepared")
            doc = json.loads(out.read_bytes())
            self.assertEqual(len(pending(doc, root)), 2)
            self.assertTrue(valid_scene(root, doc["pieces"][1]))
            before = out.read_bytes()
            self.assertEqual(prepare_current(root, D)["status"], "preserved_existing_issue")
            self.assertEqual(out.read_bytes(), before)

    def test_visual_plan_recovery_preserves_other_pieces_and_origin(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            out = fixture(root)
            prepare(root, D)
            doc = json.loads(out.read_bytes())
            scene = root / "production/politizei/scenes" / (str(D) + ".json")
            scene.unlink()
            old_card = doc["pieces"][0]
            doc["pieces"][1]["problems"].append(PLAN_PENDING)
            dump(out, doc)
            self.assertEqual(prepare_current(root, D)["status"], "prepared")
            fixed = json.loads(out.read_bytes())
            self.assertEqual(fixed["pieces"][0], old_card)
            self.assertEqual(fixed["source_sha256"], doc["source_sha256"])
            self.assertEqual(fixed["pieces"][1]["problems"], [])
            self.assertTrue(valid_scene(root, fixed["pieces"][1]))

    def test_cli_recovers_parser_placeholder_with_other_valid_reel(self):
        from fatovia.muse_producer_recovery import main
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); out = fixture(root); prepare(root,D)
            doc = json.loads(out.read_bytes())
            doc["pieces"][0].update(slug="Peca1", source="", claims=[], additional=[],
                problems=["dossie_invalido: primary source not supported"])
            preserved=doc["pieces"][1]
            dump(out,doc)
            cwd=os.getcwd()
            try:
                os.chdir(root)
                with patch("sys.argv",["recovery","prepare",str(D)]), \
                     patch.dict(os.environ,{"GITHUB_REPOSITORY":"owner/repo"}), \
                     patch("fatovia.muse_producer_recovery.current_day",return_value=D), \
                     patch("fatovia.muse_producer_recovery.daily_runs",return_value={MAIL:[],PRODUCTION:[],REEL:[]}), \
                     patch("sys.stdout",new_callable=io.StringIO) as stdout:
                    main()
                    self.assertEqual(json.loads(stdout.getvalue())["ready"],["card"])
                restored=json.loads(out.read_bytes())
                self.assertEqual(restored["pieces"][0]["slug"],"card")
                self.assertEqual(restored["pieces"][1],preserved)
            finally:
                os.chdir(cwd)

    def test_invalid_scene_does_not_request_voice(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); out = fixture(root); prepare(root, D)
            (root / "production/politizei/scenes" / (str(D) + ".json")).unlink()
            self.assertEqual([r["slug"] for r in pending(json.loads(out.read_bytes()), root)], ["card"])

    def test_exact_receipt_means_no_rerender_even_without_review(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); out = fixture(root); prepare(root, D)
            doc = json.loads(out.read_bytes())
            for row in doc["pieces"]:
                dump(root / "data/muse_proofs" / str(D) / (row["slug"] + ".json"),
                     {"schema": 1, "day": str(D), "slug": row["slug"],
                      "format": row["format"], "artifact": "exact-reel" if row["format"] == "reel" else "exact-carousels",
                      "row_sha256": digest(row), "manifest_sha256": "a"*64, "version":"b"*14,
                      "media_sha256":["c"*64]*(1 if row["format"] == "reel" else 7),
                      "run_id": 42, "publish_allowed": False})
            self.assertEqual(pending(doc, root), [])

    def test_artifact_matches_exact_seven_bytes_and_caption(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); out=fixture(root); prepare(root,D)
            row=json.loads(out.read_bytes())["pieces"][0]
            folder=root/row["slug"]; folder.mkdir()
            files=[]
            for i in range(7):
                p=folder/f"{i}.jpg"; p.write_bytes(bytes([i])); files.append(p)
            dump(folder/"manifest.json",manifest(row,files))
            self.assertTrue(exact_media(row,root))
            files[0].write_bytes(b"changed")
            self.assertFalse(exact_media(row,root))

    def test_sealed_voice_and_stage_specific_recovery(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); out=fixture(root); prepare(root,D)
            row=json.loads(out.read_bytes())["pieces"][1]
            key=digest(payload(row["script"],VOICE_STYLE))
            b=io.BytesIO()
            with wave.open(b,"wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
                w.writeframes(b"\x01\x10"*24000)
            raw=b.getvalue()
            (root/(key+".wav")).write_bytes(raw)
            dump(root/(key+".json"),{"request_sha256":key,"sha256":hashlib.sha256(raw).hexdigest(),
                                     "model":MODEL,"voice":VOICE})
            self.assertTrue(exact_voice(row,root))
            runs={PRODUCTION:[],REEL:[],MAIL:[]}
            flow,inputs=choose([row],(42,True),D,row["origin"],runs,root)
            self.assertEqual((flow,inputs["proof"]),(REEL,"42"))
            flow,inputs=choose([row],(42,False),D,row["origin"],runs,root)
            self.assertEqual((flow,inputs["voice_run"],inputs["voice_only"]),(PRODUCTION,"42","true"))
            (root/(key+".wav")).write_bytes(b"tampered")
            self.assertFalse(exact_voice(row,root))

    def test_bounded_recovery_and_pinned_media(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); out=fixture(root); prepare(root,D)
            doc=json.loads(out.read_bytes()); card,reel=doc["pieces"]
            runs={PRODUCTION:[],REEL:[],MAIL:[]}
            flow,inputs=choose([card],None,D,doc["source_sha256"],runs,root)
            self.assertEqual(inputs["only_slug"],"card")
            runs[flow]=[{"display_title":"Recuperar "+inputs["recovery_key"]}]*2
            self.assertIsNone(choose([card],None,D,doc["source_sha256"],runs,root))
            self.assertIsNotNone(choose([reel],None,D,doc["source_sha256"],runs,root))
            dump(root/"data/muse_reel_requirements"/(str(D)+".json"),{"reel":"a"*64})
            self.assertIsNone(choose([reel],None,D,doc["source_sha256"],runs,root))
            self.assertTrue(busy({REEL:[{"status":"in_progress"}]}))
            self.assertFalse(busy({REEL:[{"status":"completed"}]}))

    def test_unindexed_exact_artifact_is_not_reproduced(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); out=fixture(root); prepare(root,D)
            card=json.loads(out.read_bytes())["pieces"][0]
            runs={REEL:[],PRODUCTION:[{"id":7}]}
            with patch("fatovia.muse_producer_recovery.artifacts",return_value={"exact-carousels"}), \
                 patch("fatovia.muse_producer_recovery.gh"), \
                 patch("fatovia.muse_producer_recovery.exact_media",return_value=True):
                self.assertEqual(recover_artifacts("owner/repo",[card],runs,root),([],None))


if __name__ == "__main__":
    unittest.main()
