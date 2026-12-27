import copy,json,tempfile,unittest,hashlib
from pathlib import Path
from test_muse_prepare import D,edition,piece,meta
from fatovia.muse_mail import plan_payload,sha,Rejected
from fatovia.muse_prepare import prepare
from fatovia.muse_proof_index import digest,checked_record
from fatovia.muse_visual_plan import validate

class CreativeCorrectionTest(unittest.TestCase):
    def test_exact_creative_rejection_and_isolated_reel_recompile(self):
        m=meta("reel")
        m["visual_plan"]={"shots":[{"anchor":"Uma história clara","visual":"a"},{"anchor":"Depois mostramos","visual":"b"}],
          "visuals":{v:{"layout":"compare","purpose":"Explicar contexto","labels":["um","dois"]} for v in ("a","b")}}
        reel=piece(1,m,reel=True).replace("Uma história clara.","Uma história clara começa aqui. Depois mostramos a regra.")
        raw=edition(reel,*[piece(i,meta("p"+str(i))) for i in range(2,6)])
        new=raw.replace(b"come\xc3\xa7a aqui.",b"come\xc3\xa7a no mercado.")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); day=str(D)
            def put(path,value):
                f=root/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(value if isinstance(value,bytes) else json.dumps(value).encode())
                return f
            src=put("intake/politizei/"+day+".md",raw)
            self.assertIn("reel",prepare(root,D)["ready"])
            out=root/"production/politizei/issues"/(day+".json")
            old=json.loads(out.read_text()); current=old["pieces"][0]
            plan=root/"production/politizei/scenes"/(day+".json")
            original_plan=json.loads(plan.read_text())
            manifest="a"*64;media="b"*64
            proof=dict(schema=1,day=day,slug="reel",format="reel",artifact="exact-reel",run_id=42,
               row_sha256=digest(current),manifest_sha256=manifest,version="c"*14,media_sha256=[media],publish_allowed=False)
            put(f"data/muse_proofs/{day}/reel.json",proof)
            review=dict(decision="approved",reviewer="independent_media_auditor",manifest_sha256=manifest,run_id=42)
            opin=put(f"data/muse_reviews/{day}/reel.json",review)
            req=dict(schema_version=1,tipo="correcao",edicao=day,slug="reel",idempotency_key="correction",
                origem_sha256=sha(raw),manifesto_reprovado_sha256=manifest,conteudo_sha256=sha(new))
            def apply():return plan_payload(req,new,D,root,{"transport":"pull"})
            with self.assertRaises(Rejected):apply()
            critique=dict(schema=1,reviewer="Muse",scope="complete_mp4",decision="revise",
               manifest_sha256=manifest,video_sha256=media,checked_at=day+"T12:00:00-03:00",
               observations="Vídeo conferido com necessidade de correção da frase factual.",material_blockers=["Trecho afirma causalidade não sustentada."])
            for change in (dict(scope="script_only"),dict(video_sha256="d"*64),dict(manifest_sha256="e"*64),dict(decision="ready"),dict(material_blockers=[]),dict(checked_at="2026-12-22T12:00:00-03:00")):
                put(f"data/muse_creative_reviews/{day}/reel.json",{**critique,**change})
                with self.assertRaises(Rejected):apply()
            put(f"data/muse_creative_reviews/{day}/reel.json",critique)
            with self.assertRaises(Rejected):plan_payload(req,new.replace(b"pauta 2",b"pauta 9"),D,root,{"transport":"pull"})
            writes=apply()
            for path,v in writes.items():put(path,v)
            result=prepare(root,D)
            self.assertEqual(result["status"],"prepared");self.assertEqual(result["ready"],["reel"])
            revised=json.loads(out.read_text())
            self.assertEqual(revised["pieces"][1:],old["pieces"][1:])
            self.assertEqual(revised["source_sha256"],sha(new))
            self.assertIsNone(checked_record(root,revised["pieces"][0]))
            self.assertEqual(json.loads(opin.read_text()),review)
            new_plan=json.loads(plan.read_text())
            self.assertNotEqual(new_plan["script_sha256"],original_plan["script_sha256"])
            validate(new_plan,revised["pieces"][0]["script"])
