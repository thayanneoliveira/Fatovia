import unittest
from fatovia.reel_factory import build_plan, caption, select
from fatovia import multiformat as mf
from datetime import datetime, timezone
ITEM={"id":"camara:123","version":"a"*14,"title":"PL 123/2026","summary":"Uma proposta trata de alíquota sobre pagamento.","stage":"Apresentação de Proposição","stage_date":"2026-11-28","topics":["economia"],"public_url":"https://www.camara.leg.br/propostas-legislativas/123","source_url":"https://dadosabertos.camara.leg.br/api/v2/proposicoes/123","editorial_score":70}
REVIEW={**{k:ITEM[k] for k in ("id","version","title","summary","stage","stage_date")},"anchors":["alíquota"],"hook":"Por que o valor recebido pode mudar?","proposal":"O projeto pretende mudar a alíquota sobre uma modalidade de pagamento.","conditional":"Não comprova impacto final.","questions":["Quem paga?","Qual seria a alíquota?"],"beats":[
"Por que o valor recebido pode mudar?",
"Imagine uma pessoa olhando o valor que recebeu hoje.",
"Ela quer entender a diferença entre o pagamento e o desconto.",
"Essa situação ajuda a explicar uma proposta apresentada na Câmara.",
"O texto trata de uma alíquota sobre uma modalidade de pagamento.",
"Se uma alíquota aumentar, o desconto inicial pode ser diferente.",
"Mas o valor final depende das regras que forem aplicadas.",
"O projeto ainda está em discussão e não é lei.",
"Quem recebe quer entender quanto dinheiro fica disponível.",
"Quem calcula precisa saber quais regras serão adotadas.",
"Quem paga essa diferença e como será calculada?",
"Qual seria a alíquota? Vale acompanhar o texto final."]}
class FactoryTests(unittest.TestCase):
    def test_caption_and_distinct_plans(self):
        p=build_plan(ITEM,REVIEW);self.assertEqual(p,build_plan(ITEM,REVIEW))
        self.assertIn("Quem paga?",p["caption"]);self.assertIn("Qual seria a alíquota?",p["caption"])
        self.assertIn("comentários",p["caption"]);self.assertEqual(p["caption"].count("#"),5)
        self.assertIn(ITEM["public_url"],p["caption"])
        self.assertEqual(len({x["kind"] for x in p["shots"]}),12)
        q=build_plan({**ITEM,"id":"camara:124","topics":["saude"]},{**REVIEW,"id":"camara:124"})
        self.assertNotEqual(p["seed"],q["seed"]);self.assertIn("#SaudePublica",q["caption"])
        self.assertEqual(p["status"],"draft_requires_independent_review")
    def test_selection_does_not_bypass_live_or_review(self):
        now=datetime.now(timezone.utc);s={"pending":[ITEM]}
        yes=lambda *a:True;no=lambda *a:False
        self.assertIsNone(select(s,now,yes,no,lambda _:REVIEW))
        self.assertIsNone(select(s,now,no,yes,lambda _:REVIEW))
        self.assertIsNone(select({**s,"published":[ITEM]},now,yes,yes,lambda _:REVIEW))
        self.assertIsNotNone(select(s,now,yes,yes,lambda _:REVIEW))
    def test_no_carousel_fallback_and_next_eligible(self):
        now=datetime.now(timezone.utc);yes=lambda *a:True
        other={**ITEM,"id":"camara:124","editorial_score":10}
        result=select({"pending":[ITEM,other]},now,yes,yes,lambda i:None if i["id"]==ITEM["id"] else {**REVIEW,"id":other["id"]})
        self.assertEqual(result["source"]["id"],other["id"])
        self.assertIsNone(select({"pending":[ITEM]},now,yes,yes,lambda _:{"cards":[]}))
    def test_reel_uses_manuscript_not_card_copy(self):
        p=build_plan(ITEM,REVIEW)
        self.assertEqual(p["script"],"\n".join(REVIEW["beats"])+"\n")
        self.assertEqual(p,build_plan(ITEM,{**REVIEW,"cards":[{"body":"DO NOT NARRATE"}]}))
        self.assertEqual(p["narrative_revision"],"oral-story-v1")
        with self.assertRaises(ValueError):build_plan(ITEM,{**REVIEW,"version":"b"*14})
