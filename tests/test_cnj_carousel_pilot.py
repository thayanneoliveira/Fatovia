"""Tests use local fixtures; no real review, files, approvals or remote posts."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fatovia import cnj_carousel_pilot as cnj, carousel_guided as guided, evidence
from fatovia.editorial_audit import paths_for
from fatovia.engine import validate_candidate


class TestCNJCarouselSource(unittest.TestCase):
    def setUp(self):
        import os
        cwd=Path.cwd()
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir,cwd)
        os.chdir(tmp.name)
        p=Path("data/carousel-pilot")
        p.mkdir(parents=True)
        self.dossier=p/"dossier.json"
        self.claims=p/"claims.json"
        rows={k:{"text":"Referência ilustrativa do teste","state":"verified","url":cnj.NORM,"citation":"Art. 1º"}
              for k in cnj.CLAIM_IDS if k!="C7"}
        rows["C7"]={"text":"Inferência didática ilustrativa do teste","state":"inference_bounded","based_on":["C1","C2","C3"]}
        self.claims.write_text(json.dumps(rows),encoding="utf-8")
        self.dossier.write_text(json.dumps({"claims":rows,"topic_id":cnj.TOPIC}),encoding="utf-8")
        for key,path in (("DOSSIER",self.dossier),("CLAIMS",self.claims)):
            p=patch.object(cnj,key,hashlib.sha256(path.read_bytes()).hexdigest())
            p.start()
            self.addCleanup(p.stop)
        self.item={"id":cnj.ID,"version":"10000000000001","title":cnj.TITLE,
                  "topic_id":cnj.TOPIC,"summary":cnj.SUMMARY,"stage":cnj.STAGE,"stage_date":cnj.DATE,
                  "source_name":"Conselho Nacional de Justiça","source_url":cnj.NORM,"public_url":cnj.NORM,
                  "format":"carousel","publication_mode":"carousel_pilot","template_revision":guided.REVISION,
                  "pilot_evidence":{"claims_path":str(self.claims),"dossier_path":str(self.dossier)}}
        self.html={
            cnj.NORM:cnj.SUMMARY+" Vigente. Os valores registrados no contracheque único constituirão a fonte exclusiva. Verbas remuneratórias e indenizatórias.",
            cnj.CONSOLIDATED:"Vedada a divulgação de informações parciais ou fragmentadas que não correspondam ao total efetivamente pago.",
            cnj.PANEL:"Página de remuneração dos magistrados no site do respectivo tribunal.",
        }

    def test_official_identity_valid_and_uses_only_scoped_claims(self):
        self.assertEqual(validate_candidate(self.item),[])
        self.assertEqual(tuple(guided.catalog(self.item)),cnj.CLAIM_IDS)
        self.assertNotIn("url",guided.catalog(self.item)["C7"])
        self.assertEqual(len(paths_for(self.item)),7)

    def test_binding_rejects_spoofing_and_other_cnj_identity(self):
        for k,v in (("id","cnj:res-682-2026"),("source_url","https://example.org/1349"),("publication_mode","regular")):
            with self.subTest(k=k):
                self.assertFalse(evidence.source_ok({**self.item,k:v}))

    def test_new_claim_bytes_or_path_rejected(self):
        self.claims.write_text("{}")
        self.assertTrue(validate_candidate(self.item))

    def test_live_text_changed_missing_or_hidden_is_rejected(self):
        self.assertTrue(evidence.verify_live(self.item, self.html.__getitem__))
        self.assertFalse(evidence.verify_live(self.item, lambda url: self.html[url].replace("Vigente","Revogada")))
        self.assertFalse(evidence.verify_live(self.item, lambda url: "" if url==cnj.PANEL else self.html[url]))
        self.assertFalse(evidence.verify_live(self.item, lambda url: "<script>"+self.html[url]+"</script>"))

    def test_caption_can_use_cnj_context_without_inventing_legislative_reference(self):
        caption="Referência ilustrativa do teste, sem dados inventados ou regra diferente."
        d={"caption_context":caption,"caption_evidence":["C1","C7"],"operative_caption_contract":cnj.CAPTION_CONTRACT}
        self.assertEqual(guided._caption_refs(self.item,d,None,guided.catalog(self.item),False),["C1","C7"])
        for change in ({"caption_evidence":["C4"]},{"caption_context":caption+" O total foi de 300."}):
            with self.assertRaises(ValueError):
                guided._caption_refs(self.item,{**d,**change},None,guided.catalog(self.item),False)
        self.assertNotIn("Proposta não equivale",guided.caption(self.item,{**d,"save_cta":"","share_cta":"","cards":[{"headline":"Legenda"}]}))
