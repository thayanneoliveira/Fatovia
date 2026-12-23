"""Intake from Muse's authenticated Library download.

The collector must actually authenticate through Muse's official UI. A hash
establishes integrity, not identity; this adapter is for a trusted collector.
The entrypoint accepts only production-ready manifests, never fixtures.
"""
import json, re, sys
from datetime import datetime
from pathlib import Path
from .muse_mail import (MAX_BODY, TZ, decode_payload, no_dupes,
                        plan_payload, require, sha)

MANIFEST = {"tipo","arquivo","arquivo_sha256","arquivo_tamanho_bytes",
            "conteudo_sha256","conteudo_tamanho_bytes","idempotency_key",
            "edicao","slug","origem_sha256","manifesto_reprovado_sha256"}

def plan(manifest, file_bytes, today, root, *, fixture=False):
    require(isinstance(manifest,dict) and set(manifest)==MANIFEST, "ready manifest schema")
    require(manifest["tipo"]=="pronto","not ready")
    require(isinstance(file_bytes,bytes) and 0<len(file_bytes)<=MAX_BODY,"file size")
    require(type(manifest["arquivo_tamanho_bytes"]) is int and
            manifest["arquivo_tamanho_bytes"]==len(file_bytes),"file byte count")
    require(manifest["arquivo_sha256"]==sha(file_bytes),"file SHA-256")
    row,raw=decode_payload(json.loads(file_bytes,object_pairs_hook=no_dupes),today)
    for key in ("conteudo_sha256","idempotency_key","edicao","slug",
                "origem_sha256","manifesto_reprovado_sha256"):
        require(manifest[key]==row[key],"manifest binding:"+key)
    require(type(manifest["conteudo_tamanho_bytes"]) is int and
            manifest["conteudo_tamanho_bytes"]==len(raw),"content byte count")
    prefix="teste_" if fixture else ""
    stem=f'{prefix}{row["tipo"]}_{row["edicao"]}'
    if row["tipo"]=="correcao":
        stem+="_"+row["slug"]
        require(row["origem_sha256"]!=row["conteudo_sha256"],"correction source equals output")
    expected=f'{stem}_{row["conteudo_sha256"][:12]}.json'
    require(manifest["arquivo"]==expected,"filename/identity mismatch")
    require(fixture==row["idempotency_key"].startswith("teste-"),"test key in production or vice versa")
    return plan_payload(row,raw,today,root,{"transport":"pull","arquivo":expected,
        "arquivo_sha256":sha(file_bytes)})

def main():
    try:
        envelope=json.load(sys.stdin,object_pairs_hook=no_dupes)
        require(isinstance(envelope,dict) and set(envelope)=={"manifest","payload_text"},"collector envelope")
        require(isinstance(envelope["payload_text"],str),"payload text")
        changes=plan(envelope["manifest"],envelope["payload_text"].encode("utf-8"),
                     datetime.now(TZ).date(),Path("."))
        for path,data in changes.items():
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        print("applied" if changes else "duplicate")
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as exc:
        print("pull rejected:",type(exc).__name__,file=sys.stderr)
        raise SystemExit(2)

if __name__=="__main__":
    main()
