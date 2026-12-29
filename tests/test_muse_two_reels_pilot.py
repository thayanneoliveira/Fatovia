from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import json, unittest, wave, io, hashlib
from unittest.mock import patch
from fatovia.muse_mail import validate_edition, Rejected
from fatovia.muse_pilot import pilot_active, pilot_edition, reel_row
from fatovia.muse_producer_recovery import (valid_scene, pending, choose, exact_voice, recover_artifacts,
    dump, VOICE_STYLE, PRODUCTION, REEL, MAIL)
from fatovia.narration import payload, MODEL, VOICE
from fatovia.muse_proof_index import digest
from fatovia.muse_prepare import prepare
from fatovia.multiformat import quota
from fatovia.engine import TZ
from test_muse_prepare import D, edition, meta, piece
from test_muse_producer_recovery import visual

def fixture(root):
    a=meta("a"); a["visual_plan"]=visual()
    b=meta("b"); b["visual_plan"]=visual()
    first=piece(1,a,reel=True)
    second=piece(2,b,reel=True).replace("Uma história clara.","Uma história clara. Um segundo roteiro.")
    raw=edition(first,second,piece(3,meta("c")),piece(4,meta("d")))
    p=root/"intake/politizei"/(str(D)+".md");p.parent.mkdir(parents=True);p.write_bytes(raw)
    return raw

def config(root):
    dump(root/"data/muse_learning_pilot.json",dict(status="active",start=str(D),end=str(D+timedelta(days=2)),owner_authorized=True,max_spend_brl=0,daily_caps=dict(reel=2,carousel=2)))

class PilotTest(unittest.TestCase):
    def test_scope_and_legacy(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);raw=fixture(root)
            with self.assertRaises(Rejected):validate_edition(raw,D,root)
            config(root)
            self.assertTrue(pilot_active(D,root));self.assertFalse(pilot_active(D+timedelta(days=3),root))
            self.assertEqual(len(validate_edition(raw,D,root)["pieces"]),4)
            legacy=edition(piece(1,meta("r"),reel=True),*(piece(i,meta(str(i))) for i in range(2,6)))
            self.assertEqual(len(validate_edition(legacy,D,root)["pieces"]),5)

    def test_two_scene_plans_identity_and_recovery(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);fixture(root);config(root);result=prepare(root,D)
            self.assertEqual(result["ready"],["a","b","c","d"])
            self.assertTrue(pilot_edition(D,root));self.assertFalse(pilot_edition(D+timedelta(days=3),root))
            packet=json.loads((root/"production/politizei/issues"/(str(D)+".json")).read_bytes())
            a,b=[reel_row(packet,x) for x in ("a","b")]
            with self.assertRaises(ValueError):reel_row(packet)
            self.assertTrue(valid_scene(root,a));self.assertTrue(valid_scene(root,b))
            (root/"production/politizei/scenes"/str(D)/"a.json").unlink()
            self.assertEqual([x["slug"] for x in pending(packet,root)],["b","c","d"])
            runs={PRODUCTION:[],REEL:[],MAIL:[]}
            self.assertEqual(choose([a,b],{"b":(22,True)},D,a["origin"],runs,root)[1]["reel_slug"],"a")
            first=choose([a],None,D,a["origin"],runs,root)
            runs[PRODUCTION]=[{"display_title":"Recuperar "+first[1]["recovery_key"]}]*2
            flow,inputs=choose([a,b],{"b":(22,True)},D,a["origin"],runs,root)
            self.assertEqual((flow,inputs["proof"],inputs["reel_slug"]),(REEL,"22","b"))
            dump(root/"data/muse_reel_requirements"/(str(D)+".json"), {"a":"a"*64})
            self.assertEqual(choose([a,b],{"b":(22,True)},D,a["origin"],runs,root)[1]["reel_slug"],"b")

    def test_event_routes_the_two_slugs_independently(self):
        from fatovia.muse_event import notify
        from test_muse_event import REPO,HEAD,DAY,SOURCE,services,producer,proof
        events=[]
        for run,slug in (("99","a"),("100","b")):
            notify(REPO,run,HEAD,DAY,"voice",SOURCE,slug,
                   fetch=services(producer(),[proof("private-audio"),proof("private-timing")]),
                   send=lambda *a,**k:events.append((a,k)))
        self.assertEqual([e[1]["reel_slug"] for e in events],["a","b"])
        self.assertEqual([e[1]["proof"] for e in events],["99","100"])
        with self.assertRaises(ValueError):
            notify(REPO,"101",HEAD,DAY,"voice",SOURCE,"../evil",
                   fetch=services(producer(),[proof("private-audio"),proof("private-timing")]),
                   send=lambda *a,**k:events.append((a,k)))
        self.assertEqual(len(events),2)

    def test_exact_voice_does_not_cross(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);fixture(root);prepare(root,D)
            packet=json.loads((root/"production/politizei/issues"/(str(D)+".json")).read_bytes())
            a,b=[reel_row(packet,x) for x in ("a","b")]
            key=digest(payload(a["script"],VOICE_STYLE)); buf=io.BytesIO()
            with wave.open(buf,"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes(b"\x01\x10"*24000)
            raw=buf.getvalue();(root/(key+".wav")).write_bytes(raw)
            dump(root/(key+".json"),dict(request_sha256=key,sha256=hashlib.sha256(raw).hexdigest(),model=MODEL,voice=VOICE))
            self.assertTrue(exact_voice(a,root));self.assertFalse(exact_voice(b,root))

    def test_two_actual_approved_media_and_cross_binding(self):
        from fatovia.muse_release import candidate, review, reconstruct, paths, creative_review
        pairs=[("2026-12-27","casa-repouso-alvara-fiscalizacao"),
               ("2026-12-28","bets-proibicao-prazo-marco")]
        evidence=[]
        for day,slug in pairs:
            now=datetime.fromisoformat(day+"T23:00:00-03:00")
            item=candidate(slug,now) # real local MP4, real original approvals, ffprobe
            row,d=review(day,slug,now)
            m,_=reconstruct(row,d,paths(row,item["version"]))
            creative_review(row,d,m,now)
            evidence.append((item,row,d,m,now))
        a,b=evidence
        self.assertNotEqual(a[0]["script_sha256"],b[0]["script_sha256"])
        self.assertNotEqual(a[0]["video_sha256"],b[0]["video_sha256"])
        with self.assertRaises(ValueError):reconstruct(a[1],a[2],[Path(b[0]["video_path"])])
        with self.assertRaises(ValueError):creative_review(a[1],a[2],b[3],a[4])

    def test_pilot_quota_and_expiration(self):
        now=datetime.combine(D,datetime.min.time(),TZ)+timedelta(hours=12)
        state={"published":[{"format":"reel","published_at":now.isoformat()}]}
        with patch("fatovia.muse_pilot.pilot_edition",return_value=True):
            self.assertTrue(quota(state,now,"reel",{"muse_slug":"b"}))
            state["published"].append({"format":"reel","published_at":now.isoformat()})
            self.assertFalse(quota(state,now,"reel",{"muse_slug":"c"}))
            state["published"].extend([{"format":"carousel","published_at":now.isoformat()}]*2)
            self.assertFalse(quota(state,now,"carousel",{"muse_slug":"d"}))
        with patch("fatovia.muse_pilot.pilot_edition",return_value=False):
            state["published"]=state["published"][:1]
            self.assertFalse(quota(state,now,"reel",{"muse_slug":"b"}))

if __name__ == "__main__":unittest.main()
