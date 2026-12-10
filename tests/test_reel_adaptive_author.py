import copy
import hashlib
import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch
from fatovia.engine import from_camara
from fatovia import reel_adaptive_author as aa
from fatovia import reel_editorial as ed
from fatovia import carousel_source as cs
from fatovia import reel_guided as guided
from fatovia.narration import MODEL as TTS, VOICE

class AdaptiveAuthorTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime.fromisoformat("2026-12-01T08:00:00-03:00")
        self.doc=from_camara({"id":2660560,"siglaTipo":"PL","numero":4668,"ano":2020,
            "ementa":"Altera o Código de Trânsito Brasileiro para dispor sobre a direção de veículos sob a influência de álcool ou de substância psicoativa ou medicamento que comprometa a capacidade de condução e para elevar as penas do homicídio e da lesão corporal praticados na direção de veículo automotor, quando o condutor estiver com capacidade psicomotora alterada."},
            {"dataHora":"2026-11-27T00:00:00","descricaoTramitacao":"Apresentação de Proposição"})
        self.docs={self.doc["id"]:self.doc}
        a="direção de veículos sob a influência de álcool ou de substância psicoativa ou medicamento que comprometa a capacidade de condução"
        b="elevar as penas do homicídio e da lesão corporal praticados na direção de veículo automotor"
        c="quando o condutor estiver com capacidade psicomotora alterada"
        beats=["Imagine sair de uma festa e decidir quem vai dirigir na volta.",
               "O problema não se limita à quantidade de álcool que alguém consumiu.",
               "Uma proposta na Câmara trata de substâncias que comprometem a capacidade de conduzir.",
               "O texto menciona álcool, substâncias psicoativas e também medicamentos que comprometam essa capacidade.",
               "E propõe elevar as penas em situações de homicídio ou lesão corporal no trânsito.",
               "A condição descrita envolve a capacidade psicomotora alterada do condutor.",
               "Isso não significa que todo medicamento prejudique a direção.",
               "Imagine dois motoristas diante da mesma decisão de voltar para casa.",
               "Um deles percebe que não está em condições de assumir o volante.",
               "A decisão de não dirigir pode ser tomada antes de qualquer acidente.",
               "O projeto é uma proposta; a ementa não permite afirmar que virou lei.",
               "Vale acompanhar os critérios do texto antes de tirar conclusões sobre a mudança."]
        self.raw={"source_id":self.doc["id"],"title":"Trânsito e capacidade de condução","topic":"seguranca",
                  "reason":"O tema liga decisões cotidianas a consequências jurídicas.",
                  "matrix":"investigation","matrix_reason":"A alteração legal organiza a explicação.",
                  "caption_context":("Receitas e bulas são pontos de partida para uma conversa sobre segurança na direção.\n\n"
                                     "O projeto discute capacidade de condução, e não estabelece que todo remédio produza o mesmo efeito.\n\n"
                                     "Que informação sobre dirigir deveria ser mais clara para quem recebe um medicamento?"),
                  "blocks":[
                    {"text":" ".join(beats[:2]),"role":"context","kind":"transition","anchors":[],"visual":"Pessoa decidindo como voltar de uma festa."},
                    {"text":" ".join(beats[2:4]),"role":"mechanism","kind":"documentary","anchors":[a],"visual":"Documento e volante, substâncias sem marcas comerciais."},
                    {"text":" ".join(beats[4:6]),"role":"mechanism","kind":"documentary","anchors":[b,c],"visual":"Texto da proposta e símbolos de proteção no trânsito."},
                    {"text":"Para as vítimas de acidentes, penas maiores poderiam representar uma resposta jurídica mais rigorosa diante da condução com capacidade comprometida.","role":"perspective","actor":"Vítimas de acidentes","kind":"hypothetical","anchors":[b,c],"visual":"Pessoa e família em contexto de proteção no trânsito."},
                    {"text":"Para quem precisa usar medicamentos, critérios claros seriam importantes para distinguir o uso de um remédio da alteração efetiva da capacidade de conduzir.","role":"perspective","actor":"Pessoas que utilizam medicamentos","kind":"hypothetical","anchors":[a,c],"visual":"Motorista avaliando condições para dirigir, sem indicar diagnóstico."},
                    {"text":"Um remédio citado na proposta basta para agravar a pena? O texto vincula o aumento à capacidade psicomotora alterada do motorista. Ainda é uma proposta na Câmara.","role":"reflection","kind":"documentary","anchors":[c],"visual":"Documento aberto ao lado de volante; realce da condição descrita."}],
                  "counterpoint":{"status":"applicable","reason":"A proposta permite contrastar proteção no trânsito e clareza dos critérios, como hipóteses."}}
        # Provider outputs only numbered references, never copied citations.
        for i,block in enumerate(self.raw["blocks"]):
            block.pop("anchors")
            block["evidence_ids"]=["E1"] if i in (0,1) else ["E2","E3"] if i in (2,3,5) else ["E1","E3"]
        self.key="AIza"+("x"*25)+"1234"
        self.attestation={"schema":1,"status":"verified_free_tier","project":"FatoVia-TTS","billing":"not_configured_as_shown",
                          "max_spend_brl":0,"model":TTS,"voice":VOICE,"key_suffix_sha256":hashlib.sha256(b"1234").hexdigest()}
        self.env={"FATOVIA_GEMINI_API_KEY":self.key,"FATOVIA_GEMINI_FREE_TIER_VERIFIED":"true"}
    def test_context_and_narrated_reflection(self):
        row=aa.dossier(self.raw,self.docs,self.now)
        plan=ed.build(row,self.now)
        self.assertEqual(plan["topic"],"seguranca")
        self.assertEqual(plan["source"]["id"],self.doc["id"])
        self.assertEqual(plan["source"]["summary"],self.doc["summary"])
        self.assertEqual(plan["questions"],[])
        self.assertEqual(plan["approach"],"investigation")
        self.assertEqual(plan["guided"]["counterpoint"]["status"],"applicable")
        self.assertEqual(" ".join(plan["script"].split())," ".join(" ".join(b["text"].split()) for b in self.raw["blocks"]))
        self.assertEqual(plan["manuscript_origin"],aa.REVISION)
        self.assertFalse(plan["publish_allowed"])
        self.assertEqual(len(plan["scene_intents"]),12)
    def test_unanswered_contextual_dilemma_stays_in_narration(self):
        raw=copy.deepcopy(self.raw)
        open_question="Que critério deveria pesar mais para avaliar se alguém podia dirigir com segurança?"
        raw["blocks"][-1].update(text=open_question,kind="interpretation")
        row=aa.dossier(raw,self.docs,self.now)
        plan=ed.build(row,self.now)
        self.assertTrue(" ".join(plan["script"].split()).endswith(open_question))
        self.assertFalse(plan["publish_allowed"])

    def test_opening_question_does_not_replace_critical_reflection(self):
        raw=copy.deepcopy(self.raw)
        raw["blocks"][0]["text"]="Na volta da festa, quem pode assumir o volante com segurança?"
        raw["blocks"][-1]["text"]="A proposta está em discussão na Câmara dos Deputados."
        with self.assertRaisesRegex(ValueError,"critical reflection"):
            aa.dossier(raw,self.docs,self.now)

    def test_summary_only_caption_does_not_enter_the_factory(self):
        raw=copy.deepcopy(self.raw)
        raw["caption_context"]="Entenda como o projeto propõe aumentar penas em crimes específicos."
        with self.assertRaisesRegex(ValueError, "three distinct paragraphs"):
            aa.dossier(raw,self.docs,self.now)

    def test_copied_spoken_conclusion_does_not_pass_as_social_caption(self):
        raw=copy.deepcopy(self.raw)
        repeated="Será que a capacidade do condutor deveria ser analisada antes de assumir o volante?"
        raw["blocks"][-1]["text"]=repeated
        raw["caption_context"]=raw["caption_context"].rsplit("\n\n",1)[0]+"\n\n"+repeated
        with self.assertRaisesRegex(ValueError, "repeats the narration"):
            aa.dossier(raw,self.docs,self.now)

    def test_exact_source_anchor_not_fabricated(self):
        raw=copy.deepcopy(self.raw);raw["blocks"][1]["evidence_ids"]=["E999"]
        with self.assertRaisesRegex(ValueError,"anchor"):aa.dossier(raw,self.docs,self.now)
    def test_retired_template_is_rejected(self):
        raw=copy.deepcopy(self.raw);raw["blocks"][0]["text"]+=" Para entender o debate, vale começar pelo documento, não pela promessa."
        with self.assertRaisesRegex(ValueError,"retired template"):aa.dossier(raw,self.docs,self.now)
    def test_only_five_matrices(self):
        raw=copy.deepcopy(self.raw);raw["matrix"]="observacao_cotidiana"
        with self.assertRaisesRegex(ValueError,"matrix"):aa.dossier(raw,self.docs,self.now)
        from fatovia.reel_guided import MATRICES
        for matrix in MATRICES:
            raw["matrix"]=matrix
            row=aa.dossier(raw,self.docs,self.now)
            plan=ed.build(row,self.now)
            self.assertEqual(plan["approach"],matrix)
            self.assertEqual(plan["questions"],[])
    def test_guard_never_sends_unattested_request(self):
        call=Mock(side_effect=AssertionError("must not call"))
        for env in ({}, {**self.env,"FREE_OVERRIDE":"false"},{**self.env,"FATOVIA_GEMINI_API_KEY":"other"}):
            result=aa.author([self.doc],self.now,self.attestation,env,call)
            self.assertEqual(result["api_calls"],0)
            self.assertFalse(result["publish_allowed"])
        call.assert_not_called()
    def test_one_call_produces_private_dossier_not_approval(self):
        call=Mock(return_value={"manuscripts":[self.raw],"rejected":[]})
        result=aa.author([self.doc],self.now,self.attestation,self.env,call)
        self.assertEqual(result["status"],"contextual_manuscripts_available",result)
        self.assertEqual(result["api_calls"],1)
        self.assertFalse(result["publish_allowed"])
        self.assertEqual(len(result["candidates"]),1)
        call.assert_called_once()
    def test_unavailable_no_template_no_retry(self):
        call=Mock(side_effect=ValueError("HTTP 429"))
        result=aa.author([self.doc],self.now,self.attestation,self.env,call)
        self.assertEqual(result["status"],"author_unavailable")
        self.assertEqual(result["candidates"],[])
        call.assert_called_once()
    def test_persisted_dossier_source_is_rechecked(self):
        row=aa.dossier(self.raw,self.docs,self.now)
        from unittest.mock import patch
        source=row["sources"][0]
        with patch("fatovia.evidence.verify_live",return_value=True):
            self.assertTrue(ed.live_valid(ed.verify_source(source),source))
        with patch("fatovia.evidence.verify_live",return_value=False):
            self.assertFalse(ed.live_valid(ed.verify_source(source),source))
    def operative_packet(self, doc=None, excerpts=None, suffix="a"):
        doc = self.doc if doc is None else doc
        packet = {
            "revision": cs.REVISION, "id": doc["id"], "version": doc["version"],
            "url": "https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=3210763",
            "pdf_sha256": suffix*64,
            "excerpts": excerpts or [
                "Art. 1º A conduta deverá ser verificada no contexto da condução.",
                "Art. 2º A norma se aplica quando houver alteração da capacidade.",
            ],
        }
        return {**packet, "sha256": cs.digest(packet)}

    def operative_manuscript(self):
        doc = {**self.doc, "source_context": self.operative_packet()}
        raw = copy.deepcopy(self.raw)
        raw["blocks"][1]["evidence_ids"] = ["D1"]
        raw["blocks"][2]["evidence_ids"] = ["D2", "E3"]
        return doc, raw

    def test_complete_packet_not_truncated(self):
        report={"candidates":[{"document":self.doc}]}
        docs=aa.packet(report,self.now,live=lambda d:True,context_loader=self.operative_packet)
        self.assertEqual(docs[0]["summary"],self.doc["summary"])
        self.assertEqual(guided.source_spans(docs[0])["D1"],self.operative_packet()["excerpts"][0])
        self.assertEqual(aa.packet(report,self.now,live=lambda d:True,excluded={self.doc["id"]},context_loader=self.operative_packet),[])

    def caption_bindings(self, raw, refs=(("D1",),("D2","S1"),("D2",))):
        from fatovia.reel_social_caption import sentence_units
        return [{"quote":unit,"evidence_ids":list(ids)}
                for unit,ids in zip(sentence_units(raw["caption_context"]),refs,strict=True)]

    def test_new_operative_author_requires_whole_caption_context(self):
        doc, raw=self.operative_manuscript()
        transport={"manuscripts":[raw],"rejected":[]}
        mock=Mock(return_value=transport)
        before=aa.author([doc],self.now,self.attestation,self.env,mock)
        self.assertEqual(before["status"],"no_eligible_contextual_manuscript")
        self.assertEqual(before["api_calls"],1)
        old=aa.dossier(raw,{doc["id"]:doc},self.now)
        self.assertNotIn("caption_evidence",ed.build(old,self.now))
        raw["caption_evidence"]=self.caption_bindings(raw)
        archived=aa.dossier(raw,{doc["id"]:doc},self.now)
        self.assertEqual(ed.build(archived,self.now)["caption_evidence"],raw["caption_evidence"])
        with self.assertRaisesRegex(ValueError,"whole caption"):
            aa.dossier(raw,{doc["id"]:doc},self.now,new_author=True)
        raw["caption_context"]=raw["caption_context"].replace("\n\n"," Um passo de cada vez.\n\n",1)
        raw["caption_evidence"]=["D1","D2","S1"]
        after=aa.author([doc],self.now,self.attestation,self.env,mock)
        self.assertEqual(after["status"],"contextual_manuscripts_available",after)
        plan=ed.build(after["candidates"][0],self.now)
        self.assertEqual(plan["caption_evidence"],raw["caption_evidence"])
        self.assertTrue(guided.validate_plan(plan))
        with self.assertRaisesRegex(ValueError,"unrequested source"):
            aa.dossier(raw,{doc["id"]:{**doc,"id":"camara:2660561"}},self.now)
        raw["caption_evidence"]=["D99","D2"]
        with self.assertRaisesRegex(ValueError,"verified operative evidence"):
            aa.dossier(raw,{doc["id"]:doc},self.now,new_author=True)
        raw["caption_evidence"]=["E1","S1"]
        with self.assertRaisesRegex(ValueError,"verified operative evidence"):
            aa.dossier(raw,{doc["id"]:doc},self.now,new_author=True)

    def test_unsupported_caption_number_repairs_only_caption_without_second_call(self):
        doc,raw=self.operative_manuscript()
        good=raw["caption_context"]
        raw["caption_evidence"]=["D1","D2","S1"]
        raw["caption_context"]=good.replace("\n\n"," A adesão seria de 987654%.\n\n",1)
        raw["caption_alternate_context"]=good
        call=Mock(return_value={"manuscripts":[raw],"rejected":[]})
        result=aa.author([doc],self.now,self.attestation,self.env,call)
        call.assert_called_once()
        self.assertEqual(result["status"],"contextual_manuscripts_available",result)
        self.assertEqual(result["local_recovery"]["reason"],"unsupported_numeric_claim")
        plan=ed.build(result["candidates"][0],self.now)
        self.assertIn(good,plan["caption"])
        self.assertNotIn("987654",plan["caption"])
        self.assertFalse(plan["publish_allowed"])
        raw["caption_alternate_context"]=raw["caption_context"]
        self.assertEqual(aa.author([doc],self.now,self.attestation,self.env,call)["candidates"],[])
        raw["caption_alternate_context"]=good
        raw["caption_evidence"]=["D99"]
        self.assertEqual(aa.author([doc],self.now,self.attestation,self.env,call)["candidates"],[])

    def test_caption_cannot_smuggle_uncited_numeric_claim(self):
        from fatovia.reel_social_caption import sentence_units, validate_evidence
        context=("A adesão chegaria a 37% em escolas municipais.\n\n"
                 "O texto está em apresentação na Câmara.\n\n"
                 "Como a rede poderia acompanhar a aplicação?")
        rows=["D1"]
        with self.assertRaisesRegex(ValueError,"numeric claim"):
            validate_evidence(context,"Narração diferente.",rows,{"D1":"O prazo será de 37 dias."})

    def test_operative_transport_exposes_literal_cues_not_inferred_facts(self):
        from fatovia.author_schema import reel_schema
        doc,_=self.operative_manuscript()
        packet=aa.author_document(doc)
        self.assertIn("conditions",packet["operative_reading_guide"][1]["textual_markers"])
        self.assertEqual(packet["source_spans"]["D2"],doc["source_context"]["excerpts"][1])
        self.assertIn("Apresentação",packet["source_spans"]["S1"])
        self.assertIn("caption_evidence",reel_schema(operative=True)["properties"]["manuscripts"]["items"]["required"])
        self.assertNotIn("caption_evidence",reel_schema()["properties"]["manuscripts"]["items"]["required"])

    def test_context_failure_defers_only_one_pauta_and_does_not_call_provider_when_empty(self):
        another = copy.deepcopy(self.doc)
        another.update(id="camara:2660561", version="9876543210abcd",
                       source_url="https://dadosabertos.camara.leg.br/api/v2/proposicoes/2660561",
                       public_url="https://www.camara.leg.br/propostas-legislativas/2660561")
        def loader(doc):
            if doc["id"] == self.doc["id"]:
                raise cs.SourceUnavailable("official_document_requires_ocr")
            return self.operative_packet(doc)
        report = {"candidates":[{"document": self.doc}, {"document": another}]}
        deferred = []
        docs=aa.packet(report,self.now,live=lambda d:True,context_loader=loader,deferred=deferred)
        self.assertEqual([d["id"] for d in docs],[another["id"]])
        self.assertEqual(deferred,[{"id":self.doc["id"],"version":self.doc["version"],"reason":"official_document_requires_ocr"}])
        docs=aa.packet({"candidates":report["candidates"][:1]},self.now,live=lambda d:True,context_loader=loader)
        call=Mock()
        out=aa.author(docs,self.now,self.attestation,self.env,call)
        self.assertEqual(out["api_calls"],0)
        call.assert_not_called()

    def test_article_anchors_are_literal_in_dossier_review_and_revalidation(self):
        doc, raw = self.operative_manuscript()
        row = aa.dossier(raw,{doc["id"]:doc},self.now)
        plan = ed.build(row,self.now)
        self.assertTrue(guided.validate_plan(plan))
        self.assertIn(doc["source_context"]["url"],plan["caption"])
        self.assertIn(doc["source_context"]["excerpts"][0],row["sources"][0]["anchors"])
        with patch("fatovia.evidence.verify_live",return_value=True):
            with patch("fatovia.carousel_source.official_context",return_value=doc["source_context"]):
                self.assertTrue(ed.live_valid(ed.verify_source(row["sources"][0]),row["sources"][0]))
            with patch("fatovia.carousel_source.official_context",return_value=self.operative_packet(suffix="b")):
                self.assertEqual(ed.verify_source(row["sources"][0])["reason"],"official_operative_document_changed")
        raw["blocks"][1]["evidence_ids"]=["E1"]
        with self.assertRaisesRegex(ValueError,"operative article evidence"):
            aa.dossier(raw,{doc["id"]:doc},self.now)

    def test_stale_or_tampered_context_cannot_create_article_catalog(self):
        doc, raw = self.operative_manuscript()
        doc["source_context"]["excerpts"][0] += " Fato fabricado."
        with self.assertRaisesRegex(ValueError,"invalid_official_document_binding"):
            aa.dossier(raw,{doc["id"]:doc},self.now)
        doc["source_context"] = self.operative_packet(dict(doc,version="9876543210abce"))
        with self.assertRaisesRegex(ValueError,"invalid_official_document_binding"):
            aa.dossier(raw,{doc["id"]:doc},self.now)

    def test_real_legacy_docket_support_list(self):
        candidates=ed.load_docket()["candidates"]
        legacy=[r for r in candidates if r["id"]=="rare-earths-value-chain"]
        self.assertEqual(len(legacy),1)
        self.assertIsInstance(legacy[0]["research_support"],list)
        self.assertEqual(aa.persisted_source_ids(legacy),set())
        row=aa.dossier(self.raw,self.docs,self.now)
        self.assertEqual(aa.persisted_source_ids(legacy+[row]),{self.doc["id"]})
    def test_malformed_adaptive_dossier_is_not_ignored(self):
        for support in ([],None,{},{"document":{"id":self.doc["id"]}}):
            with self.assertRaises(ValueError):
                aa.persisted_source_ids([{"manuscript_origin":aa.REVISION,"research_support":support}])
    def test_packet_only_cli_with_real_legacy_docket(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"research.json").write_text(json.dumps({"candidates":[{"document":self.doc}]}),encoding="utf-8")
            original=aa.packet
            with patch.object(aa,"now_local",return_value=self.now), patch.object(aa,"packet",wraps=lambda report,now,**kwargs: original(report,now,live=lambda d:True,context_loader=self.operative_packet,**kwargs)), patch.object(aa,"author",side_effect=AssertionError("packet-only must not invoke model")), patch("sys.argv",["reel_adaptive_author","--out",tmp,"--packet-only"]):
                aa.main()
            report=json.loads((root/"adaptive_author_packet.json").read_text())
            self.assertEqual(report["documents"][0]["id"],self.doc["id"])
            result=json.loads((root/"adaptive_docket.json").read_text())
            self.assertEqual(result["api_calls"],0)
            self.assertEqual(result["guided_revision"],aa.GUIDED_REVISION)
            self.assertEqual(result["evidence_scheme"],aa.EVIDENCE_SCHEME)
            from fatovia import reel_factory
            with patch("sys.argv",["reel_factory","--out",tmp]),patch.object(reel_factory,"now_local",return_value=self.now):
                reel_factory.main()
            self.assertFalse(json.loads((root/"factory_status.json").read_text())["publish_allowed"])

    def test_transversal_handoff_from_author_to_publisher(self):
        from fatovia.adaptive_contract import plan_hash,review_seal,queue_matches,policy_check
        from fatovia.reel_editorial_readiness import bindings, criteria_for, REVISION, REVIEWER
        from fatovia.engine import load
        from fatovia.reel_art import scene_index
        from fatovia.multiformat import reel_fingerprint
        self.assertTrue(policy_check(load("data/multiformat_experiment.json")))
        row=aa.dossier(self.raw,self.docs,self.now)
        plan=ed.build(row,self.now)
        with self.assertRaisesRegex(ValueError,"independent"):
            review_seal(plan,[],self.now)
        review={**bindings(plan),"revision":REVISION,"reviewer":REVIEWER,
                "scope":"independent_pre_render","checked_at":self.now.isoformat(),
                "decision":"approved","publish_allowed":False,
                "criteria":{k:{"decision":"approved","quote": (plan["caption"].split("\n\n")[1] if k == "social_caption" else plan["hook"]),
                               "reason":"Synthetic fixture only; validates contract, not narrative quality."} for k in criteria_for(plan)}}
        review["criteria"]["contextual_counterpoint"].update(applicability="applicable",perspectives_checked=[v["actor"] for v in plan["guided"]["counterpoint"]["views"]])
        omitted=copy.deepcopy(review)
        del omitted["criteria"]["social_caption"]
        narration_only=copy.deepcopy(review)
        narration_only["criteria"]["social_caption"]["quote"]=plan["hook"]
        for not_caption_review in (omitted, narration_only):
            with self.assertRaisesRegex(ValueError,"independent"):
                review_seal(plan,[not_caption_review],self.now)
        seal=review_seal(plan,[review],self.now)
        self.assertEqual(seal["plan_sha256"],plan_hash(plan))
        self.assertEqual(scene_index(plan,0),__import__("fatovia.reel_art",fromlist=["SCENE_INDEX"]).SCENE_INDEX[plan["shots"][0]["kind"]])
        item={k:plan[k] for k in ("id","version","script_sha256","caption","manuscript_origin","voice","visual_revision")}
        item.update(adaptive_handoff=seal,source_urls=[self.doc["source_url"]],video_path="docs/media/reels/test.mp4")
        approval={"adaptive_handoff":seal}
        self.assertTrue(queue_matches(item,approval,[review]))
        self.assertFalse(queue_matches(item,approval,[]))
        self.assertFalse(queue_matches({**item,"caption":"changed"},approval,[review]))
        self.assertFalse(queue_matches(item,approval,[{**review,"decision":"rejected"}]))
        tampered={**item,"adaptive_handoff":{**seal,"plan_sha256":"f"*64}}
        self.assertFalse(queue_matches(tampered,approval,[review]))
        self.assertNotEqual(reel_fingerprint(item),reel_fingerprint(tampered))
        self.assertTrue(queue_matches({"id":"camara:123"},{},[]))
        with self.assertRaises(ValueError):plan_hash({**plan,"scene_intents":["changed"]*12})

    def test_provider_failure_classes_are_redacted_and_bounded(self):
        import json
        from unittest.mock import Mock
        cases=[
            (429,b'{"error":{"message":"secret-provider-body"}}',"author_http_error",429,None),
            (200,b'not-json-secret-provider-body',"provider_envelope_json_invalid",None,None),
            (200,b'{"candidates":[]}',"provider_candidate_missing_or_ambiguous",None,None),
            (200,b'{"candidates":[{"finishReason":"MAX_TOKENS"}]}',"incomplete_author_response",None,"MAX_TOKENS"),
            (200,b'{"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":"secret-invalid-json"}]}}]}',"manuscript_json_invalid",None,None),
        ]
        for status,body,code,http,finish in cases:
            with self.subTest(code=code):
                response=Mock(status_code=status)
                response.iter_content.return_value=[body]
                post=Mock(return_value=response)
                result=aa.author([self.doc],self.now,self.attestation,self.env,
                    lambda docs,key:aa.request_model(docs,key,post))
                self.assertEqual(result["status"],"author_unavailable")
                self.assertEqual(result["error_code"],code)
                self.assertEqual(result.get("http_status"),http)
                self.assertEqual(result.get("finish_reason"),finish)
                self.assertEqual(result["api_calls"],1)
                self.assertFalse(result["publish_allowed"])
                self.assertNotIn("secret",json.dumps(result))
                response.close.assert_called_once()
                post.assert_called_once()
    def test_provider_valid_json_and_hidden_thought(self):
        import json
        from unittest.mock import Mock
        expected={"manuscripts":[self.raw],"rejected":[]}
        response=Mock(status_code=200)
        response.iter_content.return_value=[json.dumps({"candidates":[{"finishReason":"STOP","content":{"parts":[{"thought":True,"text":"not JSON"},{"text":json.dumps(expected)}]}}]}).encode()]
        post=Mock(return_value=response)
        result=aa.author([self.doc],self.now,self.attestation,self.env,
            lambda docs,key:aa.request_model(docs,key,post))
        self.assertEqual(result["status"],"contextual_manuscripts_available",result)
        self.assertEqual(result["api_calls"],1)
        self.assertFalse(result["publish_allowed"])

    def test_only_explicit_503_enables_one_free_alternative(self):
        from unittest.mock import Mock
        call=Mock(side_effect=[aa.AuthorResponseError("author_http_error",503),{"manuscripts":[self.raw],"rejected":[]}])
        result=aa.author([self.doc],self.now,self.attestation,self.env,call)
        self.assertEqual(result["status"],"contextual_manuscripts_available",result)
        self.assertEqual(result["api_calls"],2)
        self.assertEqual(result["attempted_models"],[aa.MODEL,aa.FALLBACK_MODEL])
        self.assertEqual(result["model"],aa.FALLBACK_MODEL)
        call.assert_called_with([self.doc],self.key,model=aa.FALLBACK_MODEL)
        plan=ed.build(result["candidates"][0],self.now)
        self.assertEqual(plan["author_model"],aa.FALLBACK_MODEL)
        self.assertFalse(plan["publish_allowed"])
    def test_two_503s_defer_without_retry_loop(self):
        from unittest.mock import Mock
        call=Mock(side_effect=aa.AuthorResponseError("author_http_error",503))
        result=aa.author([self.doc],self.now,self.attestation,self.env,call)
        self.assertEqual(result["api_calls"],2)
        self.assertEqual(call.call_count,2)
        self.assertEqual(result["http_status"],503)
        self.assertEqual(result["candidates"],[])
        self.assertFalse(result["publish_allowed"])
    def test_fallback_does_not_trigger_on_auth_quota_or_bad_response(self):
        from unittest.mock import Mock
        for code in (400,401,403,429,500,504):
            call=Mock(side_effect=aa.AuthorResponseError("author_http_error",code))
            result=aa.author([self.doc],self.now,self.attestation,self.env,call)
            self.assertEqual(result["api_calls"],1)
            self.assertEqual(call.call_count,1)
            self.assertEqual(result["http_status"],code)
    def test_fallback_uses_exact_allowed_endpoint(self):
        import json
        from unittest.mock import Mock
        response=Mock(status_code=200)
        response.iter_content.return_value=[json.dumps({"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":'{"manuscripts":[],"rejected":[]}'}]}}]}).encode()]
        post=Mock(return_value=response)
        aa.request_model([self.doc],self.key,post,model=aa.FALLBACK_MODEL)
        self.assertTrue(post.call_args.args[0].endswith("/"+aa.FALLBACK_MODEL+":generateContent"))
        self.assertNotIn("tools",post.call_args.kwargs["json"])
        with self.assertRaises(ValueError):aa.request_model([self.doc],self.key,post,model="unauthorized-model")
        self.assertEqual(post.call_count,1)

    def test_contextual_counterpoint_required_and_no_false_equivalence(self):
        raw=copy.deepcopy(self.raw)
        raw["blocks"][4]["role"]="consequence";raw["blocks"][4].pop("actor")
        with self.assertRaisesRegex(ValueError,"distinct views"):aa.dossier(raw,self.docs,self.now)
        raw=copy.deepcopy(self.raw)
        raw["counterpoint"]={"status":"insufficient_evidence","reason":"Não temos documentação suficiente para a segunda perspectiva.","views":[]}
        with self.assertRaisesRegex(ValueError,"needs more evidence"):aa.dossier(raw,self.docs,self.now)
        raw=copy.deepcopy(self.raw)
        raw["counterpoint"]={"status":"not_applicable","reason":"A pauta explica um procedimento e não uma controvérsia substantiva.","views":[]}
        for i in (3,4):
            raw["blocks"][i]["role"]="consequence";raw["blocks"][i].pop("actor")
        plan=ed.build(aa.dossier(raw,self.docs,self.now),self.now)
        self.assertEqual(plan["guided"]["counterpoint"]["status"],"not_applicable")
    def test_no_perspective_hidden_only_in_metadata(self):
        raw=copy.deepcopy(self.raw)
        raw["blocks"][3]["role"]="context"
        with self.assertRaisesRegex(ValueError,"actor must belong"):aa.dossier(raw,self.docs,self.now)
        raw=copy.deepcopy(self.raw);raw["blocks"][3]["evidence_ids"]=[]
        with self.assertRaisesRegex(ValueError,"source anchor"):aa.dossier(raw,self.docs,self.now)
    def test_old_adaptive_schema_not_new_production_manuscript(self):
        with self.assertRaisesRegex(ValueError,"matrix"):
            aa.dossier({"source_id":self.doc["id"],"beats":["legacy"]*12},self.docs,self.now)
    def test_independent_counterpoint_gate(self):
        from fatovia.reel_editorial_readiness import bindings,criteria_for,assess,REVISION,REVIEWER
        plan=ed.build(aa.dossier(self.raw,self.docs,self.now),self.now)
        review={**bindings(plan),"revision":REVISION,"reviewer":REVIEWER,"scope":"independent_pre_render",
                "checked_at":self.now.isoformat(),"decision":"approved","publish_allowed":False,
                "criteria":{k:{"decision":"approved","quote": (plan["caption"].split("\n\n")[1] if k == "social_caption" else plan["hook"]),"reason":"Synthetic fixture tests the review contract, not editorial quality."} for k in criteria_for(plan)}}
        self.assertFalse(assess(plan,[review],self.now)["render_allowed"])
        review["criteria"]["contextual_counterpoint"].update(applicability="applicable",perspectives_checked=[v["actor"] for v in plan["guided"]["counterpoint"]["views"]])
        self.assertTrue(assess(plan,[review],self.now)["render_allowed"])
        review["criteria"]["contextual_counterpoint"]["decision"]="rejected";review["decision"]="rejected"
        self.assertFalse(assess(plan,[review],self.now)["render_allowed"])

    def test_numbered_spans_exact_and_no_fabricated_anchors(self):
        from fatovia.reel_guided import source_spans
        spans=source_spans(self.doc)
        self.assertGreaterEqual(len(spans),3)
        self.assertTrue(all(s in self.doc["summary"] for s in spans.values()))
        plan=ed.build(aa.dossier(self.raw,self.docs,self.now),self.now)
        for block in plan["guided"]["blocks"]:
            self.assertEqual(block["anchors"],[spans[k] for k in block["evidence_ids"]])
        raw=copy.deepcopy(self.raw);raw["blocks"][1]["anchors"]=["invented"]
        with self.assertRaisesRegex(ValueError,"source anchor"):aa.dossier(raw,self.docs,self.now)
        raw=copy.deepcopy(self.raw);raw["blocks"][1]["evidence_ids"]=[]
        with self.assertRaisesRegex(ValueError,"source anchor"):aa.dossier(raw,self.docs,self.now)
    def test_numbered_spans_sent_with_complete_document(self):
        import json
        response=Mock(status_code=200)
        response.iter_content.return_value=[json.dumps({"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":json.dumps({"manuscripts":[self.raw],"rejected":[]})}]}}]}).encode()]
        post=Mock(return_value=response)
        result=aa.author([self.doc],self.now,self.attestation,self.env,lambda docs,key:aa.request_model(docs,key,post))
        self.assertEqual(result["status"],"contextual_manuscripts_available",result)
        packet=json.loads(post.call_args.kwargs["json"]["contents"][0]["parts"][0]["text"])
        self.assertEqual(packet["document"]["summary"],self.doc["summary"])
        self.assertTrue(all(s in self.doc["summary"] for s in packet["source_spans"].values()))

    def test_counterpoint_index_is_compiled_not_authored(self):
        from fatovia.adaptive_contract import plan_hash
        plan=ed.build(aa.dossier(self.raw,self.docs,self.now),self.now)
        expected=[{"actor":"Vítimas de acidentes","block":3},{"actor":"Pessoas que utilizam medicamentos","block":4}]
        self.assertEqual(plan["guided"]["counterpoint"]["views"],expected)
        # A stray one-based/invalid provider index never substitutes for the authored actor.
        raw=copy.deepcopy(self.raw);raw["counterpoint"]["views"]=[{"actor":"invented","block":999}]
        other=ed.build(aa.dossier(raw,self.docs,self.now),self.now)
        self.assertEqual(other["guided"]["counterpoint"]["views"],expected)
        tampered=copy.deepcopy(plan);tampered["guided"]["counterpoint"]["views"][0]["block"]=4
        with self.assertRaises(ValueError):plan_hash(tampered)
        raw=copy.deepcopy(self.raw);raw["blocks"][4]["actor"]=raw["blocks"][3]["actor"]
        with self.assertRaisesRegex(ValueError,"duplicate counterpoint actor"):aa.dossier(raw,self.docs,self.now)
        raw=copy.deepcopy(self.raw);raw["blocks"][4].pop("actor")
        with self.assertRaisesRegex(ValueError,"actor required"):aa.dossier(raw,self.docs,self.now)
        raw=copy.deepcopy(self.raw);raw["blocks"][0]["actor"]="not a perspective"
        with self.assertRaisesRegex(ValueError,"actor must belong"):aa.dossier(raw,self.docs,self.now)

    def test_reject_actual_unbound_group_attribution(self):
        from fatovia.reel_guided import reject_unbound_attribution
        for text in ("Governistas argumentam que a pausa alivia o caixa dos estados.", "Gestores fiscais apontam que adiar pagamentos pode transferir o peso financeiro."):
            with self.assertRaisesRegex(ValueError,"unsupported group attribution"):
                reject_unbound_attribution(text,["suspender pelo prazo de 12 meses"])
        reject_unbound_attribution("A pausa poderia aliviar o caixa dos estados, a depender das condições.",["suspender pelo prazo de 12 meses"])

    def test_adaptive_short_narration_compiles_without_padding(self):
        from fatovia.reel_guided import segment
        raw=copy.deepcopy(self.raw)
        texts=["Na volta da festa, quem pode assumir o volante com segurança?", "A proposta trata de álcool e substâncias que afetam a condução.", "Também propõe penas maiores para homicídio ou lesão corporal nessa condição.", "Para vítimas, isso poderia representar uma resposta jurídica mais rigorosa.", "Para quem usa medicamentos, critérios claros seriam importantes para distinguir riscos.", "O remédio basta para agravar a pena? A proposta exige capacidade psicomotora alterada."]
        for block,txt in zip(raw["blocks"],texts):block["text"]=txt
        words=" ".join(texts)
        self.assertLess(len(words.split()),90)
        row=aa.dossier(raw,self.docs,self.now)
        plan=ed.build(row,self.now)
        self.assertEqual(len(plan["shots"]),12)
        self.assertEqual(" ".join(plan["script"].split()),words)
        from fatovia.adaptive_contract import plan_hash
        self.assertEqual(len(plan_hash(plan)),64)
        with self.assertRaisesRegex(ValueError,"cannot fit twelve V6 alignment units"):
            segment([{"text":"uma frase curta"} for _ in range(4)])

    def test_missing_perspectives_diagnostic(self):
        raw=copy.deepcopy(self.raw)
        for block in raw["blocks"]:
            if block["role"]=="perspective":
                block["role"]="consequence";block.pop("actor",None)
        with self.assertRaisesRegex(ValueError,"found 0 perspective blocks"):
            aa.dossier(raw,self.docs,self.now)

    def test_compact_paired_transport_preserves_all_words_and_order(self):
        raw=copy.deepcopy(self.raw);blocks=raw.pop("blocks");cp=raw.pop("counterpoint")
        raw.update(before=blocks[:3],perspectives=[{k:v for k,v in x.items() if k!="role"} for x in blocks[3:5]],after=blocks[5:],counterpoint_reason=cp["reason"])
        plan=ed.build(aa.dossier(raw,self.docs,self.now),self.now)
        original=ed.build(aa.dossier(self.raw,self.docs,self.now),self.now)
        self.assertEqual(plan,original)
        raw["perspectives"].pop()
        with self.assertRaisesRegex(ValueError,"paired perspectives required"):aa.dossier(raw,self.docs,self.now)
    def test_structured_closing_preserves_question_and_optional_answer(self):
        from fatovia.author_schema import reel_schema
        raw=copy.deepcopy(self.raw);blocks=raw.pop("blocks");cp=raw.pop("counterpoint")
        closing=blocks[-1];question,answer=closing["text"].split("? ",1)
        closing={k:closing[k] for k in ("kind","evidence_ids","visual")} | {"question":question+"?","answer":answer}
        raw.update(before=blocks[:3],perspectives=[{k:v for k,v in x.items() if k!="role"} for x in blocks[3:5]],
                   after=[],closing_reflection=closing,counterpoint_reason=cp["reason"])
        self.assertIn("closing_reflection",reel_schema()["properties"]["manuscripts"]["items"]["required"])
        plan=ed.build(aa.dossier(raw,self.docs,self.now),self.now)
        self.assertEqual(plan,ed.build(aa.dossier(self.raw,self.docs,self.now),self.now))
        closing["answer"]=""
        plan=ed.build(aa.dossier(raw,self.docs,self.now),self.now)
        self.assertTrue(" ".join(plan["script"].split()).endswith(closing["question"]))
        self.assertFalse(plan["publish_allowed"])
        closing["question"]=question
        with self.assertRaisesRegex(ValueError,"closing reflection requires one direct question"):
            aa.dossier(raw,self.docs,self.now)

    def test_schema_is_sent_without_extra_provider_calls(self):
        import json
        from fatovia.author_schema import reel_schema
        response=Mock(status_code=200)
        response.iter_content.return_value=[json.dumps({"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":json.dumps({"manuscripts":[self.raw],"rejected":[]})}]}}]}).encode()]
        post=Mock(return_value=response)
        result=aa.author([self.doc],self.now,self.attestation,self.env,lambda docs,key:aa.request_model(docs,key,post))
        self.assertEqual(result["status"],"contextual_manuscripts_available")
        self.assertEqual(post.call_count,1)
        self.assertEqual(post.call_args.kwargs["json"]["generationConfig"]["responseJsonSchema"],reel_schema())

    def test_one_call_can_choose_another_verified_document(self):
        other={**self.doc,"id":"camara:2660999","version":"0"*14}
        call=Mock(return_value={"manuscripts":[self.raw],"rejected":[{"source_id":other["id"],"reason":"Falta informação para explicar a primeira pauta."}]})
        result=aa.author([other,self.doc],self.now,self.attestation,self.env,call)
        self.assertEqual(result["status"],"contextual_manuscripts_available")
        self.assertEqual(result["offered_source_ids"],[other["id"],self.doc["id"]])
        self.assertEqual(result["selected_source_id"],self.doc["id"])
        call.assert_called_once_with([other,self.doc],self.key)
        raw={**self.raw,"source_id":"camara:999999"}
        result=aa.author([other,self.doc],self.now,self.attestation,self.env,Mock(return_value={"manuscripts":[raw],"rejected":[]}))
        self.assertFalse(result["candidates"])
        self.assertIsNone(result["selected_source_id"])
        self.assertTrue({other["id"],self.doc["id"]} <= {x["source_id"] for x in result["rejected"]})
    def test_one_document_cannot_be_both_accepted_and_rejected(self):
        call=Mock(return_value={"manuscripts":[self.raw],"rejected":[{"source_id":self.doc["id"],"reason":"A mesma pauta foi rejeitada."}]})
        result=aa.author([self.doc],self.now,self.attestation,self.env,call)
        self.assertFalse(result["candidates"]);self.assertIsNone(result["selected_source_id"])
