import unittest, json, re, tempfile
from pathlib import Path
from datetime import date
from fatovia.muse_prepare import prepare,issue_for,clean_punctuation
D=date.fromisoformat("2026-12-23")
MARK='**Dossiê técnico JSON**'
def piece(i,meta=None,caption="Um texto de legenda integral com mais de cinquenta caracteres, fonte oficial e pergunta concreta.",reel=False):
    head=f"## {'Reel' if reel else 'Carrossel'} — pauta {i}\n\n"
    if reel:
        b="**Direção visual:** cenário próprio\n\n## Texto de tela (abertura)\n\nAbertura\n\n## Narração final\n\nUma história clara.\n"
    else:
        b="\n".join(f"**Card {k}**\n\n**Título {k}**\n\n"+("Salve para conferir. Compartilhe com quem precisa." if k==7 else "Texto claro.") for k in range(1,8))
    md="" if meta is None else f"\n\n{MARK}\n```json\n{json.dumps(meta,ensure_ascii=False)}\n```\n"
    return head+b+"\n\n## Legenda pronta\n\n"+caption+"\n\n## Notas de conferência e fontes\n\nFontes oficiais."+md+"\n\n"
def edition(*ps):
    return ('Data 23/12/2026\n## 1) CONTEXTO FIXO\n```text\nContexto\n```\n\n'+''.join(ps)).encode()
def meta(slug):
    return dict(slug=slug,section="Trabalho",reference="PL",source="https://www12.senado.leg.br/noticias/teste",claims=[["3","trecho sintético"]],additional=[],problems=[])
class TestPrepare(unittest.TestCase):
    def test_isolated_problem_and_reel(self):
        m=meta("b");m["source"]="https://example.com/";m["claims"]=[]
        raw=edition(piece(1,meta("a")),piece(2,m),piece(3,meta("c"),reel=True))
        with tempfile.TemporaryDirectory() as td:
            result=issue_for(raw,D,td)
            self.assertEqual(result["pieces"][0]["problems"],[])
            self.assertTrue(result["pieces"][1]["problems"])
            self.assertIn("plano_visual_pendente_produtor",result["pieces"][2]["problems"])
            self.assertTrue(all(r["publish_allowed"] is False for r in result["pieces"]))
    def test_missing_contract_does_not_create(self):
        self.assertIsNone(issue_for(edition(piece(1)),D,"."))
    def test_caption_prefix_counts(self):
        raw=edition(piece(1,meta("a"),caption="a"*2190))
        self.assertIn("legenda_excede_limite_com_identificador",issue_for(raw,D,".")["pieces"][0]["problems"])
    def test_duplicate_slug_isolated(self):
        p=issue_for(edition(piece(1,meta("a")),piece(2,meta("A"))),D,".")
        self.assertFalse(p["pieces"][0]["problems"])
        self.assertIn("slug_duplicado",p["pieces"][1]["problems"])
        self.assertNotEqual(p["pieces"][0]["slug"].casefold(),p["pieces"][1]["slug"].casefold())
    def test_preserve_existing_and_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td,"intake/politizei",str(D)+".md");path.parent.mkdir(parents=True);path.write_bytes(edition(piece(1,meta("a"))))
            self.assertEqual(prepare(td,D)["ready"],["a"])
            out=Path(td,"production/politizei/issues",str(D)+".json")
            prev=out.read_bytes()
            self.assertEqual(prepare(td,D)["status"],"preserved_existing_issue")
            self.assertEqual(out.read_bytes(),prev)
    def test_numeric_range(self):
        self.assertEqual(clean_punctuation("20–25"),"20-25")

    def test_follow_up_notes_do_not_block_and_real_problems_remain(self):
        a=meta("a");a["notes"]=["Acompanhar publicação"]
        b=meta("b");b.update(notes=["monitorar"],problems=["falta ato oficial"])
        c=meta("c");c["notes"]="invalid"
        res=issue_for(edition(piece(1,a),piece(2,b),piece(3,c)),D,".")["pieces"]
        self.assertEqual(res[0]["problems"],[])
        self.assertEqual(res[0]["follow_up_notes"],["Acompanhar publicação"])
        self.assertEqual(res[1]["problems"],["falta ato oficial"])
        self.assertIn("dossie_invalido",res[2]["problems"][0])

    def test_verified_official_additional_routes(self):
        from fatovia.muse_prepare import official_url
        for url in ("https://agenciagov.ebc.com.br/noticias/202612/pronunciamento-presidente-lula-natal-2026","https://www.ipea.gov.br/portal/publicacao-item?id=a"):
            self.assertTrue(official_url(url))
        for url in ("https://agenciagov.ebc.com.br@evil.example/noticias/202612/a","https://www.ipea.gov.br/redirect?id=a","https://agenciagov.ebc.com.br/admin","http://www.ipea.gov.br/portal/publicacao-item"):
            self.assertFalse(official_url(url))
