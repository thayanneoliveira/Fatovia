import copy,tempfile,unittest
from pathlib import Path
from datetime import datetime,timezone
from PIL import Image
from fatovia import carousel_guided as g
from fatovia import carousel_clean_render as renderer
from fatovia import carousel_author as author
from fatovia.civic import make
from fatovia.evidence import fingerprint
class GuidedCarouselTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,1,13,tzinfo=timezone.utc)
        self.item=make("ipca",{"period":"2026-10","value":"0.14"})
        heads=["Seu mercado subiu mais que a inflação?","O índice é uma média.","A cesta varia de família para família.","O que a política monetária busca?","Compare períodos iguais.","O índice não explica cada aumento.","Entenda o número antes de comparar."]
        bodies=["O índice nacional e sua cesta de compras podem variar de formas diferentes.","O IPCA mede a variação de uma cesta de bens e serviços.","Cada família compra uma combinação diferente de produtos e serviços.","O IPCA é referência do regime de metas de inflação.","A taxa mensal não é o acumulado em doze meses.","O IPCA sozinho não identifica a causa de cada aumento de preço.",""]
        roles=["hook","context","mechanism","policy","consequence","limit","closing"]
        self.draft={"revision":g.REVISION,"id":self.item["id"],"version":self.item["version"],"source_sha256":g.sha(g.source(self.item)),"publish_allowed":False,"matrix":"quebra_percepcao","matrix_reason":"Parte do cotidiano e explica diferenças entre indicador e despesa.","cards":[{"role":role,"label":"ENTENDA","headline":head,"body":body,"evidence_ids":["C"+str(i+1)],"visual":{"kind":"none","labels":[]}} for i,(role,head,body) in enumerate(zip(roles,heads,bodies))],"counterpoint":{"status":"not_applicable","reason":"Explica definição e limites de indicador sem atribuir controvérsia."},"save_cta":"Salve para comparar os indicadores.","share_cta":"Compartilhe com quem compara os preços no mercado.","caption_context":"O indicador é uma referência nacional; as despesas de cada família dependem da composição de sua cesta."}
    def test_only_reserved_workflow_can_request_provider_capture(self):
        from unittest.mock import patch
        payload={"drafts":[self.draft],"rejected":[]}
        job={"items":[self.item]}
        with patch.dict("os.environ",{"GITHUB_ACTIONS":"true"}):
            with patch.object(author,"save") as file_write:
                author.generate(job,"fake",call=lambda *a,**kw:payload)
                file_write.assert_not_called()
                path=Path("explicit-private-capture.json")
                author.generate(job,"fake",call=lambda *a,**kw:payload,capture_path=path)
                file_write.assert_called_once_with(path,payload)

    def review(self,draft):
        quote=draft["cards"][0]["headline"]
        verdict=lambda q:{"quote":q,"reason":"Exemplo de revisão em teste, não aprovação editorial real.","decision":"approved"}
        return {**g.bind(self.item,draft),"reviewer":"fatovia_supervisor","contract":g.REVIEW,"checked_at":self.now.isoformat(),"publish_allowed":False,"decision":"approved","criteria":{k:{**verdict(quote),**({"applicability":draft["counterpoint"]["status"]} if k=="contextual_counterpoint" else {})} for k in g.CRITERIA},"cards":[{"card":i,**verdict(c["headline"])} for i,c in enumerate(draft["cards"],1)]}
    def test_preview_prioritizes_unreviewed_automated_draft(self):
        from unittest.mock import patch
        from fatovia import carousel_private_previews as previews
        items=[{"id":k,"version":"same","summary":k} for k in ("old","recovery","author")]
        drafts=[{"id":p["id"],"source_sha256":g.sha(p),"author":("gemini_carousel_author" if p["id"]=="author" else "recovery")} for p in items]
        result=lambda p,*a:"semantic_approved" if p["id"]=="old" else "pending_independent_semantic_review"
        with patch.object(previews,"source",lambda p:p),patch.object(previews,"validate_candidate",return_value=False),patch.object(previews,"fresh_stage",return_value=True),patch.object(previews,"assessment",side_effect=result):
            self.assertEqual([p["id"] for p,d in previews.pending_previews({"pending":items},drafts,[],self.now)],["author","recovery","old"])

    def test_render_all_seven_and_binding(self):
        item={**self.item,"guided_carousel":self.draft}
        self.assertEqual(g.assessment(self.item,self.draft,self.now,[]),"pending_independent_semantic_review")
        with tempfile.TemporaryDirectory() as t:
            renderer.render(item,t)
            self.assertEqual(len(item["cards"]),7)
            for p in item["cards"]:
                with Image.open(p) as im:self.assertEqual(im.size,(1080,1350))
        before=fingerprint(item);item["guided_carousel"]=copy.deepcopy(self.draft);item["guided_carousel"]["cards"][1]["body"]="Alteração sem revisão."
        self.assertNotEqual(before,fingerprint(item))
    def test_review_exact_and_rejection(self):
        review=self.review(self.draft)
        self.assertEqual(g.assessment(self.item,self.draft,self.now,[review]),"semantic_approved")
        other=copy.deepcopy(self.draft);other["cards"][1]["body"]="Uma narrativa diferente com a mesma fonte."
        self.assertEqual(g.assessment(self.item,other,self.now,[review]),"pending_independent_semantic_review")
        review["criteria"]["continuity"]["decision"]="rejected";review["decision"]="rejected"
        self.assertEqual(g.assessment(self.item,self.draft,self.now,[review]),"semantic_rejected")
        self.assertIsNone(g.select(self.item,self.now,[self.draft],[review]))
    def test_budgets_and_evidence(self):
        for k,v in [("headline","X"*91),("body","texto "*33),("evidence_ids",["FAKE"])]:
            d=copy.deepcopy(self.draft);d["cards"][1][k]=v
            with self.assertRaises(ValueError):g.validate(self.item,d)
        d=copy.deepcopy(self.draft);d["cards"].pop()
        with self.assertRaises(ValueError):g.validate(self.item,d)
    def test_author_reservation_single_daily_call(self):
        state={"pending":[self.item],"published":[]}
        job=author.reserve(state,self.now,"123",[],[],[],live=lambda p:True)
        self.assertEqual(job["max_calls"],1)
        self.assertIsNone(author.reserve(state,self.now,"124",[job],[],[],live=lambda p:True))
        result,rejected=author.generate(job,"fake",call=lambda *a,**kw:{"drafts":[self.draft]})
        self.assertEqual(len(result),1);self.assertFalse(rejected)
        self.assertFalse(result[0]["publish_allowed"])
    def test_visual_no_clip(self):
        d=copy.deepcopy(self.draft);d["cards"][1]["visual"]={"kind":"comparison","labels":["Índice nacional","Cesta familiar"],"purpose":"Comparação conceitual sem inventar dados."}
        with tempfile.TemporaryDirectory() as t:renderer.render({**self.item,"guided_carousel":d},t)

    def test_visual_review_binds_all_jpeg_hashes(self):
        hashes=["a"*64]*7
        item={**self.item,"guided_carousel":self.draft}
        self.assertEqual(g.media_assessment(item,hashes,self.now,[]),"pending_independent_visual_review")
        review={**g.bind(item,self.draft),"card_sha256":hashes,"reviewer":"fatovia_supervisor","contract":g.VISUAL_CONTRACT,"checked_at":self.now.isoformat(),"publish_allowed":False,"decision":"approved","cards":[{"card":i,"sha256":h,"complete_text":True,"legible":True,"no_overlap":True,"explanatory_visual":True,"reason":"Synthetic test only, not actual editorial approval."} for i,h in enumerate(hashes,1)]}
        self.assertEqual(g.media_assessment(item,hashes,self.now,[review]),"visual_approved")
        self.assertEqual(g.media_assessment(item,["b"*64]+hashes[1:],self.now,[review]),"pending_independent_visual_review")
        review["cards"][0]["complete_text"]=False;review["decision"]="rejected"
        self.assertEqual(g.media_assessment(item,hashes,self.now,[review]),"visual_rejected")

    def test_serif_negative_bearing_and_overflow(self):
        from PIL import ImageDraw
        im=Image.new("RGB",(400,220),"black");d=ImageDraw.Draw(im)
        self.assertLessEqual(renderer.text(d,"Já está valendo?",20,20,360,170,72,42,True,True),190)
        pixels=im.getbbox()
        self.assertGreaterEqual(pixels[0],20);self.assertGreaterEqual(pixels[1],20)
        self.assertLessEqual(pixels[2],380);self.assertLessEqual(pixels[3],190)
        with self.assertRaises(ValueError):renderer.text(d,"Um título deliberadamente longo",10,10,50,20,72,42,True,True)

    def test_counterpoint_requires_actual_perspective_role(self):
        d=copy.deepcopy(self.draft);d["counterpoint"]["status"]="applicable"
        with self.assertRaisesRegex(ValueError,"counterpoint must be narrated"):g.validate(self.item,d)
        d["cards"][4]["role"]="perspective"
        self.assertEqual(g.validate(self.item,d),d)
    def test_unbound_group_attribution_is_rejected(self):
        d=copy.deepcopy(self.draft);d["cards"][1]["body"]="Especialistas defendem que o custo do crédito vai cair."
        with self.assertRaisesRegex(ValueError,"unsupported group attribution"):g.validate(self.item,d)

    def test_civic_mechanism_requires_controlled_context_reference(self):
        d=copy.deepcopy(self.draft);d["cards"][2]["evidence_ids"]=["E1"]
        with self.assertRaisesRegex(ValueError,"specific controlled context"):g.validate(self.item,d)

    def test_omitted_source_is_reported_without_blocking_valid_sibling(self):
        from fatovia.engine import from_camara
        legislative=from_camara({"id":2660963,"siglaTipo":"PDL","numero":1293,"ano":2026,"ementa":"Susta os efeitos da Portaria nº 214, de 12 de novembro de 2026, do Instituto Brasileiro do Meio Ambiente e dos Recursos Naturais Renováveis – Ibama."},{"descricaoTramitacao":"Apresentação de Proposição","dataHora":"2026-12-01"})
        from fatovia.carousel_source import digest, REVISION
        def context(p):
            packet={"revision":REVISION,"id":p["id"],"version":p["version"],"url":"https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=1234","pdf_sha256":"a"*64,"excerpts":["Art. 1º Texto de uma proposta sintética para testar o adaptador."]}
            return dict(packet,sha256=digest(packet))
        result,rejected=author.generate({"items":[self.item,legislative]},"fake",context_for=context,call=lambda *a,**kw:{"drafts":[self.draft],"rejected":[]})
        self.assertEqual(len(result),1)
        self.assertEqual(rejected,[{"id":legislative["id"],"reason":"provider omitted source without explanation"}])
        result,rejected=author.generate({"items":[self.item,legislative]},"fake",context_for=context,call=lambda *a,**kw:{"drafts":[self.draft],"rejected":[{"id":legislative["id"],"reason":"Conteúdo da portaria ausente."}]})
        self.assertEqual(len(result),1);self.assertEqual(rejected[0]["reason"],"Conteúdo da portaria ausente.")
    def test_reference_only_source_is_deferred(self):
        from fatovia.editorial_source_scope import sufficient_for_author
        self.assertFalse(sufficient_for_author({"id":"camara:2660963","summary":"Susta os efeitos da Portaria nº 214, de 12 de novembro de 2026, do Instituto Brasileiro do Meio Ambiente e dos Recursos Naturais Renováveis – Ibama."}))
        self.assertTrue(sufficient_for_author({"id":"camara:2660954","summary":"Institui a Lei Infância sem Dívida, estabelece mecanismos de proteção patrimonial e financeira de crianças e adolescentes."}))
        self.assertTrue(sufficient_for_author(self.item))

    def test_carousel_schema_and_duplicate_outcomes(self):
        from fatovia.author_schema import carousel_schema
        schema=carousel_schema()
        self.assertEqual(schema["properties"]["drafts"]["items"]["properties"]["cards"]["minItems"],7)
        self.assertEqual(schema["properties"]["drafts"]["items"]["properties"]["cards"]["maxItems"],7)
        from unittest.mock import Mock
        call=Mock(return_value={"drafts":[self.draft],"rejected":[]})
        result,rejected=author.generate({"items":[self.item]},"fake",call=call)
        self.assertEqual(len(result),1);self.assertFalse(rejected)
        sent=call.call_args.kwargs["schema"]
        props=sent["properties"]["drafts"]["items"]["properties"]
        self.assertEqual(props["id"]["enum"],[self.item["id"]])
        self.assertEqual(props["version"]["enum"],[self.item["version"]])
        self.assertEqual(props["caption_evidence"]["items"]["enum"],sorted(g.catalog(self.item)))
        self.assertEqual(props["cards"]["maxItems"],7)
        self.assertEqual(props["cards"]["minItems"],7)
        bad={**self.draft,"version":"1.0"}
        result,rejected=author.generate({"items":[self.item]},"fake",call=lambda *a,**kw:{"drafts":[bad]})
        self.assertFalse(result)
        self.assertEqual(rejected,[{"id":self.item["id"],"reason":"provider source version mismatch"}])
        call=Mock(return_value={"drafts":[self.draft],"rejected":[{"id":self.item["id"],"reason":"contradictory"}]})
        result,rejected=author.generate({"items":[self.item]},"fake",call=call)
        self.assertFalse(result);self.assertEqual(rejected[0]["reason"],"ambiguous duplicate provider outcome")

    def test_boundary_roles_derived_without_rewriting_authored_cards(self):
        d=copy.deepcopy(self.draft)
        d["cards"][0]["role"]="context";d["cards"][6]["role"]="reflection"
        r,b=author.generate({"items":[self.item]},"fake",call=lambda *a,**kw:{"drafts":[d],"rejected":[]})
        self.assertEqual(len(r),1);self.assertFalse(b)
        self.assertEqual(r[0]["cards"],self.draft["cards"])
        self.assertEqual(g.assessment(self.item,r[0],self.now,[]),"pending_independent_semantic_review")
    def test_recovery_exactly_once_after_boundary_failure(self):
        state={"pending":[self.item],"published":[]}
        prior=author.reserve(state,self.now,"first",[],[],[],live=lambda p:True)
        prior.update(status="completed",draft_count=0,rejected=[{"id":self.item["id"],"reason":"carousel opening/closing"}])
        recovery={"day":self.now.date().isoformat(),"previous_run_id":"first"}
        self.assertIsNone(author.reserve(state,self.now,"second",[prior],[],[],live=lambda p:True))
        second=author.reserve(state,self.now,"second",[prior],[],[],live=lambda p:True,recovery=recovery)
        self.assertEqual(second["recovery_of"],"first")
        self.assertIsNone(author.reserve(state,self.now,"third",[prior,second],[],[],live=lambda p:True,recovery=recovery))
