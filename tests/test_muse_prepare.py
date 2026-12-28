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

    def test_authenticated_correction_updates_only_target_and_keeps_prior_origin(self):
        from hashlib import sha256
        from fatovia.muse_prepare import unchanged_origin
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);src=root/"intake/politizei"/(str(D)+".md")
            src.parent.mkdir(parents=True)
            src.write_bytes(edition(piece(1,meta("a")),piece(2,meta("b"))))
            prepare(root,D)
            out=root/"production/politizei/issues"/(str(D)+".json")
            old=json.loads(out.read_bytes())
            # A producer-specific repair on unrelated row is also preserved.
            old["pieces"][1]["caption"]="Already produced, unrelated caption."
            out.write_text(json.dumps(old))
            origin=old["source_sha256"]
            raw=edition(piece(1,meta("a"),caption="Uma legenda revista com uma fonte oficial e pergunta concreta."),piece(2,meta("b")))
            target=sha256(raw).hexdigest()
            src.write_bytes(raw)
            self.assertEqual(prepare(root,D)["status"],"stale_issue_without_authenticated_correction")
            self.assertEqual(json.loads(out.read_bytes()),old)
            badhash="a"*64
            key="correcao-test"
            receipt=root/"data/muse_feedback"/str(D)/("mail-"+sha256(key.encode()).hexdigest()+".json")
            receipt.parent.mkdir(parents=True)
            record=dict(schema_version=1,tipo="correcao",edicao=str(D),slug="a",state="applied",
                         transport="pull",idempotency_key=key,origem_sha256=origin,
                         result_sha256=target,conteudo_sha256=target,manifesto_reprovado_sha256=badhash)
            receipt.write_text(json.dumps(record))
            self.assertEqual(prepare(root,D)["status"],"correction_review_mismatch")
            review=root/"data/muse_reviews"/str(D)/"a.json"
            review.parent.mkdir(parents=True)
            review.write_text(json.dumps(dict(decision="approved",manifest_sha256=badhash)))
            self.assertEqual(prepare(root,D)["status"],"correction_review_mismatch")
            review.write_text(json.dumps(dict(decision="rejected",manifest_sha256=badhash)))
            result=prepare(root,D)
            new=json.loads(out.read_bytes())
            self.assertEqual(result["ready"],["a"])
            self.assertEqual(result["only_slug"],"a")
            self.assertEqual(new["source_sha256"],target)
            self.assertEqual(new["pieces"][0]["origin"],target)
            self.assertEqual(new["pieces"][1],old["pieces"][1])
            self.assertTrue(unchanged_origin(root,D,"b",origin,target))
            self.assertFalse(unchanged_origin(root,D,"a",origin,target))
            self.assertFalse(unchanged_origin(root,D,"b","b"*64,target))
            self.assertEqual(prepare(root,D)["status"],"preserved_existing_issue")
            self.assertEqual(json.loads(out.read_bytes()),new)
            # Ambiguous transport chains must not grandfather an old origin.
            other=dict(record,idempotency_key="alternate")
            (receipt.parent/("mail-"+sha256(b"alternate").hexdigest()+".json")).write_text(json.dumps(other))
            self.assertFalse(unchanged_origin(root,D,"b",origin,target))

    def test_reference_length_and_exact_state_sources(self):
        from fatovia.muse_source_identity import STATE_ROUTES
        from fatovia.muse_prepare import official_url
        for u in STATE_ROUTES:
            self.assertTrue(official_url(u))
            self.assertFalse(official_url(u+"#bad"))
            self.assertFalse(official_url(u.replace("https://","http://")))
        a=meta("a");a["reference"]="Lei: "+("referência "*10); a["source"]="https://portal.rr.gov.br/detran-rr-orienta-condutores-sobre-prazo-para-renovacao-simplificada-da-cnh/"
        b=meta("b");b["reference"]="x"*161
        c=meta("c");c["source"]="https://portal.rr.gov.br/unverified"
        res=issue_for(edition(piece(1,a),piece(2,b),piece(3,c)),D,".")["pieces"]
        self.assertFalse(res[0]["problems"]);self.assertIn("dossie_invalido: section/reference",res[1]["problems"])
        self.assertIn("dossie_invalido: primary source not supported",res[2]["problems"])

    def test_dou_document_and_verified_procon_route(self):
        from fatovia.muse_prepare import official_url
        dou="https://www.in.gov.br/web/dou/-/portaria-mds-n-1.243-de-22-de-dezembro-de-2026-752398766"
        sc="https://noticias.sc.gov.br/presentes-de-natal-conheca-as-regras-para-trocas-e-devolucoes-no-comercio/"
        for url in (dou,sc):
            self.assertTrue(official_url(url))
            self.assertFalse(official_url(url+"#unverified"))
            self.assertFalse(official_url(url.replace("https://","http://")))
        for url in ("https://www.in.gov.br/", "https://www.in.gov.br/web/dou/-/", "https://www.in.gov.br.example.net/web/dou/-/fake", "https://noticias.sc.gov.br/unverified/"):
            self.assertFalse(official_url(url))
        a=meta("a");a["source"]=dou
        b=meta("b");b["source"]=sc
        rows=issue_for(edition(piece(1,a),piece(2,b)),D,".")["pieces"]
        self.assertTrue(all(not row["problems"] and not row["publish_allowed"] for row in rows))

    def test_recover_only_placeholder_same_origin_and_no_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);src=root/"intake/politizei"/(str(D)+".md");src.parent.mkdir(parents=True)
            a=meta("a");a["reference"]="referência "*10
            b=meta("b")
            src.write_bytes(edition(piece(1,a),piece(2,b)))
            prepare(root,D);out=root/"production/politizei/issues"/(str(D)+".json")
            p=json.loads(out.read_bytes())
            row=p["pieces"][0];row.update(slug="Peca1",source="",claims=[],additional=[],problems=["dossie_invalido: section/reference"])
            p["pieces"][1]["caption"]="A valid existing row must remain byte-for-byte equivalent."
            out.write_text(json.dumps(p))
            proof=root/"data/muse_proofs"/str(D)/"Peca1.json";proof.parent.mkdir(parents=True);proof.write_text("{}")
            self.assertEqual(prepare(root,D)["status"],"preserved_existing_issue");proof.unlink()
            r=prepare(root,D);self.assertEqual(r["ready"],["a"])
            recovered=json.loads(out.read_bytes())
            self.assertFalse(recovered["pieces"][0]["problems"]);self.assertFalse(recovered["pieces"][0]["publish_allowed"])
            self.assertEqual(recovered["pieces"][1],p["pieces"][1])
            self.assertEqual(prepare(root,D)["status"],"preserved_existing_issue")
