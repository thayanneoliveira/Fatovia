import copy
import json
import unittest
from unittest.mock import Mock, patch
from datetime import timedelta
from pathlib import Path

from fatovia import carousel_source as cs, carousel_guided as g, carousel_author as a
from fatovia.engine import from_camara
import test_carousel_guided as fixtures


def caption_refs(raw, ids):
    raw["caption_evidence"]=list(ids)


class SourceTests(unittest.TestCase):
    def setUp(self):
        f=fixtures.GuidedCarouselTests()
        f.setUp()
        self.now=f.now
        self.base=f
        self.item=from_camara(
            {"id":2661832,"numero":6087,"siglaTipo":"PL","ano":2026,"ementa":"Exige plano específico para municípios com alagamentos recorrentes e condiciona a esse plano transferências voluntárias."},
            {"dataHora":"2026-12-01","descricaoTramitacao":"Apresentação de Proposição"})
        self.item["topics"]=["cidadania"]
        self.url="https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=3209599"
        self.text=("PLANO DE DRENAGEM\nArt. 1º O plano será aprovado e publicado.\nArt. 2º Prazo de 24 (vinte e quatro) meses.\n"
                   "Art. 3º A exceção se aplica a calamidade pública.\nJUSTIFICAÇÃO\nExemplo, não norma.")
        self.live={"dados":{"id":2661832,"ementa":self.item["summary"],"urlInteiroTeor":self.url}}

    def context(self):
        with patch.object(cs,"get_bytes",side_effect=[json.dumps(self.live).encode(),b"%PDF-fixture"]) as f:
            out=cs.official_context(self.item,reader=lambda _:self.text)
            self.assertEqual(f.call_args.args[1],self.url)
            return out

    def draft(self, context=None):
        d=copy.deepcopy(self.base.draft)
        d.update(id=self.item["id"],version=self.item["version"],source_sha256=g.sha(g.source(self.item)))
        if context is not None:
            d["source_context"]=context
        for row in d["cards"]:
            row["evidence_ids"]=["D1" if context else "E1"]
        return d

    def test_literal_articles_keep_conditions_not_justification(self):
        packet=self.context()
        catalog=cs.evidence(self.item,packet)
        self.assertIn("24 (vinte e quatro) meses",catalog["D1"]["excerpt"])
        self.assertIn("aprovado e publicado",catalog["D1"]["excerpt"])
        self.assertNotIn("Exemplo",catalog["D1"]["excerpt"])
        with self.assertRaisesRegex(cs.SourceUnavailable,"identity"):
            with patch.object(cs,"get_bytes",return_value=json.dumps({"dados":{**self.live["dados"],"id":99}}).encode()):
                cs.official_context(self.item)

    def test_artigo_quoted_only_in_justification_is_not_operative(self):
        with self.assertRaisesRegex(cs.SourceUnavailable,"not_extractable"):
            cs.excerpts("PROPOSTA\nJUSTIFICAÇÃO\nArt. 19. Citação de lei em vigor.")

    def test_invalid_hosts_and_changed_excerpt_fail_closed(self):
        for url in (self.url.replace("www.camara.leg.br","api.example.com"),self.url.replace("https://","http://"),self.url+"&next=x"):
            with self.assertRaises(cs.SourceUnavailable):
                cs.verified_pdf_url(url)
        packet=self.context()
        d=self.draft(packet)
        self.assertEqual(g.assessment(self.item,d,self.now,[]),"pending_independent_semantic_review")
        self.assertIn(self.url,g.matrix(self.item,d)["caption"])
        d["cards"][2]["evidence_ids"]=["E1"]
        with self.assertRaisesRegex(ValueError,"operative text"):
            g.validate(self.item,d)
        d["cards"][2]["evidence_ids"]=["D1"]
        packet["excerpts"][0]+=" Modificação não vinculada."
        with self.assertRaisesRegex(cs.SourceUnavailable,"binding"):
            g.validate(self.item,d)

    def test_reserved_retry_receives_exact_independent_feedback_and_rechecks(self):
        d=self.draft(); prior=[{"day":"2026-11-30","documents":[g.source(self.item)]}]
        with patch.object(self.base,"item",self.item):
            review=self.base.review(d)
        review["decision"]="rejected"
        review["criteria"]["factual_accuracy"].update(reason="Limitar o alcance e informar o prazo com o artigo oficial.",decision="rejected")
        job=a.reserve({"pending":[self.item]},self.now,"run",prior,[d],[review],live=lambda _:True)
        self.assertIsNotNone(job)
        notes=job["previous_rejections"][self.item["id"]]
        self.assertEqual(notes["draft_sha256"],g.sha(d))
        packet=self.context()
        response=self.draft(packet); response.pop("source_context"); caption_refs(response,["D1"])
        provider=Mock(return_value={"drafts":[response],"rejected":[]})
        rows,rejected=a.generate(job,"fake",call=provider,context_for=lambda _:packet)
        self.assertEqual(len(rows),1, rejected)
        self.assertEqual(rows[0]["source_context"],packet)
        payload=provider.call_args.kwargs["payload"]["documents"][0]
        self.assertEqual(payload["previous_rejection"],notes["findings"])
        self.assertIn("24 (vinte e quatro) meses",payload["evidence"]["D1"]["excerpt"])
        self.assertEqual(g.assessment(self.item,rows[0],self.now,[review]),"pending_independent_semantic_review")
        self.assertIsNone(a.reserve({"pending":[self.item]},self.now,"other",[job,*prior],[],[review],live=lambda _:True))
        self.assertIsNone(a.reserve({"pending":[self.item]},self.now+timedelta(days=1),"third",[job,*prior],[],[review],live=lambda _:True))

    def test_missing_document_defers_without_call_and_does_not_block_civic(self):
        def absent(_):
            raise cs.SourceUnavailable("official_document_unavailable")
        provider=Mock(return_value={"drafts":[self.base.draft],"rejected":[]})
        result,rejected=a.generate({"items":[self.item]},"fake",call=provider,context_for=absent)
        self.assertEqual(result,[])
        provider.assert_not_called()
        result,rejected=a.generate({"items":[self.item,self.base.item]},"fake",call=provider,context_for=absent)
        self.assertEqual(len(result),1)
        self.assertEqual(rejected,[{"id":self.item["id"],"reason":"official_document_unavailable"}])
        self.assertEqual([doc["document"]["id"] for doc in provider.call_args.kwargs["payload"]["documents"]],[self.base.item["id"]])

    def test_nominal_term_title_can_be_replaced_but_not_body_or_bad_alternate(self):
        fixture=json.loads((Path(__file__).parent/"fixtures/carousel_pl6149.json").read_text())
        item=fixture["source"];raw=copy.deepcopy(fixture["draft"]);context=raw["source_context"]
        card=raw["cards"][2]
        card["body"]="Se aprovado, para uma necessidade que dure todo o ano letivo, o contrato abrangerá férias e recesso da educação básica pública."
        card["headline"]="Contratos para todo o ano letivo incluem o recesso"
        card["alternate_headline"]="Quando o contrato também abrange o recesso?"
        caption_refs(raw,["D1","D3"])
        provider=Mock(return_value={"drafts":[raw],"rejected":[]})
        def run():
            return a.generate({"items":[item]},"fake",call=provider,context_for=lambda _:context)
        rows,errors=run()
        self.assertEqual(errors,[])
        provider.assert_called_once()
        self.assertEqual(rows[0]["cards"][2]["headline"],card["alternate_headline"])
        self.assertNotIn("alternate_headline",rows[0]["cards"][2])
        self.assertFalse(rows[0]["publish_allowed"])
        self.assertEqual(g.assessment(item,rows[0],self.now,[]),"pending_independent_semantic_review")
        card["alternate_headline"]=card["headline"]
        self.assertFalse(run()[0])
        card["alternate_headline"]="Quando o contrato também abrange o recesso?"
        card["body"]="Contratos para todo o ano letivo incluem o recesso."
        self.assertFalse(run()[0])

    def test_pl6149_annual_need_guard_and_old_review_bindings(self):
        fixture=json.loads((Path(__file__).parent/"fixtures/carousel_pl6149.json").read_text())
        item=fixture["source"]; old=fixture["draft"]; context=old["source_context"]
        old_sha=g.sha(old)
        self.assertEqual(g.bind(item,old)["draft_sha256"],old_sha)
        self.assertNotIn("caption_evidence",g.matrix(item,old))  # never reinterpret old ledger rows
        raw=copy.deepcopy(old)
        caption_refs(raw,["D1","D3"])
        provider=Mock(return_value={"drafts":[raw],"rejected":[]})
        def generate():
            return a.generate({"items":[item]},"fake",call=provider,context_for=lambda _:context)
        vals,reasons=generate()
        self.assertEqual(vals,[])
        self.assertEqual(reasons,[{"id":item["id"],"reason":"annual_need_is_not_nominal_contract_term"}])
        self.assertEqual(provider.call_count,1)
        self.assertIn("necessidade que se estenda por todo o ano letivo",
                      provider.call_args.kwargs["payload"]["documents"][0]["evidence"]["D3"]["excerpt"])

        raw["cards"][2]["body"]="Se aprovado, para uma necessidade que dure todo o ano letivo, o contrato abrangerá férias e recesso da educação básica pública."
        raw["caption_context"]="O PL 6149/2026 prevê vigência 90 dias após a publicação da lei, se aprovada. Como a rede documentaria a necessidade anual?"
        caption_refs(raw,["D1","D3"])
        vals,reasons=generate()
        self.assertEqual(reasons,[])
        self.assertEqual(vals[0]["operative_caption_contract"],g.OPERATIVE_CAPTION_CONTRACT)
        self.assertEqual(g.matrix(item,vals[0])["caption_evidence"],[g.catalog(item,context)[k] for k in ("D1","D3")])
        self.assertEqual(g.assessment(item,vals[0],self.now,[]),"pending_independent_semantic_review")
        self.assertFalse(vals[0]["publish_allowed"])
        raw["caption_context"]+=" O calendário não conta a história toda."
        self.assertFalse(generate()[1])
        caption_refs(raw,[])
        self.assertIn("verified operative evidence",generate()[1][0]["reason"])

        caption_refs(raw,["S1"])
        vals,reasons=generate()
        self.assertEqual(vals,[])
        self.assertEqual(reasons[0]["reason"],"caption context needs verified operative evidence IDs")
        caption_refs(raw,["D1","D3"])
        raw["caption_context"]="A proposta prevê 37% de adesão das redes de ensino. Como o município implementaria?"
        caption_refs(raw,["D1","D3"])
        vals,reasons=generate()
        self.assertEqual(vals,[])
        self.assertEqual(reasons[0]["reason"],"caption numeric claim missing from cited evidence")
        self.assertEqual(g.sha(old),old_sha)
