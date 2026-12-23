import base64, gzip, json, tempfile, unittest
from datetime import date
from pathlib import Path
from fatovia.muse_mail import plan,sha,Rejected

DAY=date(2026,12,22)
RAW=Path("intake/politizei/2026-12-22.md").read_bytes()
AUTH="mx.google.com; dkim=pass header.i=@muse.ai; spf=pass (google.com: verified) smtp.mailfrom=thayanne-muse@muse.ai; dmarc=pass header.from=muse.ai"
def message(raw=RAW,**extra):
    row=dict(schema_version=1,tipo="entrega",edicao=DAY.isoformat(),slug=None,origem_sha256=None,manifesto_reprovado_sha256=None,conteudo=base64.b64encode(gzip.compress(raw)).decode(),codificacao="gzip+base64",conteudo_sha256=sha(raw),idempotency_key="delivery-a")
    row.update(extra)
    return dict(gmail_id="1a29f37293579e98",**{"from":"Muse <thayanne-muse@muse.ai>","to":"fatovia29@gmail.com","delivered_to":"fatovia29@gmail.com","auth":AUTH,"subject":"[FATOVIA-MUSE] ENTREGA 2026-12-22","body":json.dumps(row)})
class MailTests(unittest.TestCase):
    def test_exact_delivery_duplicate(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); msg=message()
            writes=plan(msg,DAY,root)
            self.assertEqual(writes[Path("intake/politizei/2026-12-22.md")],RAW)
            for f,v in writes.items():
                (root/f).parent.mkdir(parents=True,exist_ok=True);(root/f).write_bytes(v)
            self.assertEqual(plan(msg,DAY,root),{})
            with self.assertRaises(Rejected):plan(message(RAW+b"\n"),DAY,root)
    def test_forgery_hash_and_wrong_date(self):
        with tempfile.TemporaryDirectory() as t:
            for msg in (dict(message(),auth=AUTH.replace("dkim=pass","dkim=fail")),dict(message(),**{"from":"other@muse.ai"}),message(conteudo_sha256="a"*64),message(edicao="2026-12-21")):
                with self.assertRaises(Rejected):plan(msg,DAY,Path(t))
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); f=root/"intake/politizei/2026-12-22.md"; f.parent.mkdir(parents=True); f.write_bytes(RAW+b"\n")
            with self.assertRaises(Rejected):plan(message(),DAY,root)
            self.assertEqual(f.read_bytes(),RAW+b"\n")
    def test_synthetic_never_applies(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(Rejected):plan(message(tipo="teste-contrato"),DAY,Path(t))

    def test_multipart_order_and_conflict(self):
        m=message(); row=json.loads(m["body"]); data=row["conteudo"]; parts=[]
        chunks=[data[i:i+4000] for i in range(0,len(data),4000)]
        for i,chunk in enumerate(chunks,1):
            parts.append(dict(m,gmail_id=f"{i:016x}",body=json.dumps(dict(row,parte=i,total_partes=len(chunks),conteudo=chunk))))
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            self.assertEqual(plan(parts[::-1]+[parts[0]],DAY,root)[Path("intake/politizei/2026-12-22.md")],RAW)
            with self.assertRaises(Rejected):plan(parts[1:],DAY,root)
            bad=dict(parts[0],body=json.dumps(dict(json.loads(parts[0]["body"]),conteudo="AAAA")))
            with self.assertRaises(Rejected):plan(parts+[bad],DAY,root)
    def test_correction_only_exact_piece(self):
        blocks=__import__("fatovia.muse_mail",fromlist=["split"]).split(RAW)
        slug="Escala"
        issue=json.loads(Path("production/politizei/issues/2026-12-22.json").read_text())
        name=next(r["name"] for r in issue["pieces"] if r["slug"]==slug)
        i=next(j for j,b in enumerate(blocks) if j and b.splitlines()[0]==name)
        changed=blocks.copy(); changed[i]=changed[i].replace("## Legenda pronta","## Legenda pronta",1)+"\n"
        new=(changed[0]+"".join("## "+x for x in changed[1:])).encode()
        expected="a"*64
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            paths={root/"intake/politizei/2026-12-22.md":RAW,
                   root/"production/politizei/issues/2026-12-22.json":json.dumps(issue).encode(),
                   root/"data/muse_reviews/2026-12-22/Escala.json":json.dumps({"decision":"rejected","manifest_sha256":expected}).encode()}
            for f,b in paths.items(): f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
            def correction(new):
                return dict(message(new,tipo="correcao",slug=slug,origem_sha256=sha(RAW),manifesto_reprovado_sha256=expected),subject="[FATOVIA-MUSE] CORRECAO 2026-12-22 Escala")
            self.assertEqual(plan(correction(new),DAY,root)[Path("intake/politizei/2026-12-22.md")],new)
            changed[1 if i!=1 else 2]+="\n"
            with self.assertRaises(Rejected):plan(correction((changed[0]+"".join("## "+x for x in changed[1:])).encode()),DAY,root)
