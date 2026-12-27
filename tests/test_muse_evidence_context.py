import unittest
from fatovia.muse_evidence_context import prepare_context, compact_document, MAX_TOTAL
class ContextBudgetTest(unittest.TestCase):
    def setUp(self):
        self.quote="A comissão tem competência para agir em situações urgentes"
        self.row={"name":"Comissão representativa e plantão","reference":"Constituição arts. 57 e 58",
             "caption":"A medida provisória tem prazo suspenso durante o recesso. A comissão representativa tem limite e atribuição.",
             "claims":[["competência urgente",self.quote]]}
    def test_large_sources_keep_complete_articles_and_limit_total(self):
        filler=" Conteúdo de outro assunto e disposições genéricas. "*1800
        a="Art. 1º "+filler+" Art. 57º Sessão ordinária e exceção convocação extraordinária. Art. 58º "+self.quote+". Mas não substitui a votação do plenário. Art. 59º "+filler
        b="Art. 2º "+filler+" Art. 57º Recesso e ressalva integral. Art. 58º Comissão representativa e limite. Art. 59º "+filler
        docs=[{"text":a,"version":"a"*64},{"text":b,"version":"b"*64}]
        out=prepare_context(docs,self.row)
        self.assertLessEqual(sum(len(x["text"]) for x in out),MAX_TOTAL)
        self.assertIn(self.quote,out[0]["text"])
        self.assertIn("Mas não substitui a votação do plenário",out[0]["text"])
        self.assertIn("Recesso e ressalva integral",out[1]["text"])
        self.assertEqual(out[0]["version"],docs[0]["version"])
        self.assertEqual(docs[0]["text"],a)
    def test_required_article_cannot_be_cut(self):
        large="Art. 58º "+self.quote+". "+"Regras e exceções importantes. "*800
        with self.assertRaisesRegex(ValueError,"required official context"):compact_document({"text":large},self.row,3000,True)
    def test_primary_missing_quote_is_not_silently_dropped(self):
        with self.assertRaisesRegex(ValueError,"primary claim missing"):compact_document({"text":"Outro documento longo. "*500},self.row,3000,True)
    def test_short_document_unmodified(self):
        text=self.quote+". No entanto, é limitada."
        out=prepare_context([{"text":text}],self.row)
        self.assertEqual(out[0]["text"],text)
        self.assertEqual(out[0]["context_scope"],"full")

    def test_short_sources_do_not_starve_large_relevant_article(self):
        filler="Conteúdo irrelevante fora da seção. "*2000
        long="Art. 1º "+filler+" Art. 58º "+self.quote+". "+("Condições adicionais para a comissão representativa. "*135)+" Art. 59º "+filler
        docs=[{"text":long},{"text":"Documento curto: "+self.quote},{"text":"Terceira referência curta."},{"text":"Quarta referência curta."}]
        out=prepare_context(docs,self.row)
        self.assertIn(self.quote,out[0]["text"])
        self.assertGreater(len(out[0]["text"]),5500)
        self.assertLessEqual(sum(len(x["text"]) for x in out),MAX_TOTAL)

    def test_unequal_mandatory_articles_share_total_without_cutting(self):
        filler=" Conteúdo de outra matéria. "*1500
        a="Art. 1º "+filler+" Art. 58º "+self.quote+". Condição indispensável. Art. 59º "+filler
        b="Art. 1º "+filler+" Art. 58º Comissão representativa. Art. 59º "+filler
        c="Art. 57º Sessão ordinária. "+("Disposições adicionais necessárias. "*165)+" Art. 58º Limites. Art. 59º "+filler
        d="Art. 57º Recesso. "+("Ressalvas e regras aplicáveis. "*190)+" Art. 58º Competência. Art. 59º "+filler
        out=prepare_context([{"text":t} for t in (a,b,c,d)],self.row)
        self.assertLessEqual(sum(len(x["text"]) for x in out),MAX_TOTAL)
        self.assertIn(self.quote,out[0]["text"])
        self.assertIn("Condição indispensável.",out[0]["text"])
        self.assertEqual(out[2]["text"].count("Disposições adicionais necessárias."),165)
        self.assertEqual(out[3]["text"].count("Ressalvas e regras aplicáveis."),190)

    def test_overall_mandatory_overflow_still_blocks(self):
        content="Art. 58º "+self.quote+". "+("Limites e regras relevantes. "*295)
        with self.assertRaisesRegex(ValueError,"required official context"):
            prepare_context([{"text":content} for _ in range(3)],self.row)

    def test_route_anchor_keeps_unmentioned_article_and_global_cap(self):
        anchor="O prazo da medida provisória fica suspenso no recesso parlamentar"
        filler=" Matéria de outra seção. "*1200
        text="Art. 1º "+filler+" Art. 58º "+self.quote+". Art. 62º "+anchor+". "+("Condições complementares indispensáveis. "*280)+" Art. 63º "+filler
        out=prepare_context([{"text":text,"context_anchors":[anchor]},{"text":"Fonte curta corroborante."}],self.row)
        self.assertIn(anchor,out[0]["text"])
        self.assertEqual(out[0]["text"].count("Condições complementares indispensáveis."),280)
        self.assertLessEqual(sum(len(d["text"]) for d in out),MAX_TOTAL)

    def test_short_identity_markers_do_not_force_unrelated_spans(self):
        text=self.quote+". "+("Contexto adicional genérico. "*250)
        out=prepare_context([{"text":text,"context_anchors":["INSS","vale"]}],self.row)
        self.assertIn(self.quote,out[0]["text"])
    def test_short_explicit_claim_remains_valid(self):
        row={**self.row,"claims":[["prazo","10 dias"]]}
        out=prepare_context([{"text":"O prazo é de 10 dias."}],row)
        self.assertIn("10 dias",out[0]["text"])

    def test_inline_comma_layout_is_shared_by_context_and_claim_checks(self):
        quote = 'envie um SMS para o número 40199, informando o CEP de sua residência'
        row = {**self.row, 'claims': [('cadastro', quote)]}
        doc = {'text': 'Cadastre-se: envie um SMS para o número 40199 , informando o CEP de sua residência. '+('Informação não relacionada. '*1000)}
        out=prepare_context([doc],row)
        self.assertIn(quote,out[0]['text'])
        self.assertIn('40199 ,',doc['text'])
        with self.assertRaisesRegex(ValueError,'primary claim missing'):
            prepare_context([doc],{**row,'claims':[('cadastro',quote.replace('40199','40198'))]})
