import json, tempfile, unittest
from pathlib import Path
from test_muse_mail import DAY, RAW, message
from fatovia.muse_mail import plan as mail_plan, Rejected, sha
from fatovia.muse_pull import plan

def envelope(msg):
    row=json.loads(msg["body"])
    file=msg["body"].encode("utf-8")
    name=f'{row["tipo"]}_{row["edicao"]}'
    if row["slug"] is not None: name += "_"+row["slug"]
    name+="_"+row["conteudo_sha256"][:12]+".json"
    fields=("conteudo_sha256","idempotency_key","edicao","slug","origem_sha256","manifesto_reprovado_sha256")
    manifest={k:row[k] for k in fields}
    manifest.update(tipo="pronto",arquivo=name,arquivo_sha256=sha(file),
        arquivo_tamanho_bytes=len(file),conteudo_tamanho_bytes=len(RAW))
    return manifest,file

def apply(root,writes):
    for p,data in writes.items():
        f=root/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)

class PullTests(unittest.TestCase):
    def test_delivery_and_cross_transport_idempotence(self):
        msg=message()
        mf,body=envelope(msg)
        for first in ("mail","pull"):
            with tempfile.TemporaryDirectory() as t:
                root=Path(t)
                writes=mail_plan(msg,DAY,root) if first=="mail" else plan(mf,body,DAY,root)
                self.assertEqual(writes[Path("intake/politizei/2026-12-22.md")],RAW)
                apply(root,writes)
                self.assertEqual(plan(mf,body,DAY,root),{})
                self.assertEqual(mail_plan(msg,DAY,root),{})
    def test_reject_corruption_wrong_manifest_wrong_date_test_key(self):
        mf,body=envelope(message())
        for m,b in ((dict(mf,arquivo="../anything.json"),body),(mf,body+b" "),
                    (dict(mf,arquivo_sha256="a"*64),body),(dict(mf,slug="OTHER"),body),
                    (dict(mf,conteudo_tamanho_bytes=1),body),(dict(mf,tipo="pending"),body)):
            with tempfile.TemporaryDirectory() as t:
                with self.assertRaises(Rejected):plan(m,b,DAY,Path(t))
        mf,body=envelope(message(idempotency_key="teste-reserved"))
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(Rejected):plan(mf,body,DAY,Path(t))
    def test_optional_exact_content_byte_count(self):
        for compressed in (True,False):
            msg=message()
            row=json.loads(msg["body"])
            if not compressed:
                row.pop("codificacao")
                row["conteudo"]=RAW.decode("utf-8")
            for size in (len(RAW), len(RAW)+1, 0, -1, True, str(len(RAW))):
                msg["body"]=json.dumps(dict(row,conteudo_tamanho_bytes=size))
                mf,body=envelope(msg)
                with tempfile.TemporaryDirectory() as t:
                    root=Path(t)
                    if type(size) is int and size==len(RAW):
                        self.assertEqual(plan(mf,body,DAY,root)[Path("intake/politizei/2026-12-22.md")],RAW)
                    else:
                        with self.assertRaisesRegex(Rejected,"content byte count"):
                            plan(mf,body,DAY,root)
            msg["body"]=json.dumps(dict(row,unexpected_field=len(RAW)))
            mf,body=envelope(msg)
            with tempfile.TemporaryDirectory() as t:
                with self.assertRaisesRegex(Rejected,"schema"):
                    plan(mf,body,DAY,Path(t))

    def test_existing_different_edition_conflict(self):
        mf,body=envelope(message())
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);apply(root,{Path("intake/politizei/2026-12-22.md"):RAW+b"\n"})
            with self.assertRaises(Rejected):plan(mf,body,DAY,root)
