"""Strict mail intake adapter. Auth metadata must come from the dedicated Gmail API.
No media render, reviewer override, or publisher access."""
import base64, hashlib, io, gzip, json, re, sys
from datetime import date, datetime
from email.utils import getaddresses
from pathlib import Path
from .muse_edition import parse
from .muse_correction_evidence import permits_correction
from zoneinfo import ZoneInfo
TZ = ZoneInfo("America/Sao_Paulo")

SENDER = "thayanne-muse@muse.ai"
RECIPIENT = "fatovia29@gmail.com"
MAX_BODY = 180_000
HASH = re.compile(r"[0-9a-f]{64}\Z")
SLUG = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
PIECE = re.compile(r"(?m)^## (?=(?:Carrossel|Reel)\s*[—–:-]\s*)")
FIELDS = {"schema_version","tipo","edicao","slug","origem_sha256","manifesto_reprovado_sha256","conteudo","conteudo_sha256","idempotency_key"}

class Rejected(ValueError): pass

def require(ok, label):
    if not ok: raise Rejected(label)

def sha(b): return hashlib.sha256(b).hexdigest()

def no_dupes(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,"duplicate JSON property")
        out[k]=v
    return out

def authenticated(message):
    require(isinstance(message,dict) and set(message)=={"gmail_id","from","to","delivered_to","auth","subject","body"},"envelope")
    require(re.fullmatch(r"[a-f0-9]{12,32}",message["gmail_id"] or ""),"Gmail ID")
    for field,expected in (("from",SENDER),("to",RECIPIENT),("delivered_to",RECIPIENT)):
        require(getaddresses([message[field]])==[("",expected)] or
            [a for _,a in getaddresses([message[field]])]==[expected],field)
    auth=message["auth"]
    require(isinstance(auth,str) and auth.startswith("mx.google.com;")
        and re.search(r"\bdkim=pass\b[^;]*\bheader\.i=@muse\.ai(?:\s|;|$)",auth)
        and re.search(r"\bspf=pass\b[^;]*\bsmtp\.mailfrom=thayanne-muse@muse\.ai(?:\s|;|$)",auth)
        and re.search(r"\bdmarc=pass\b[^;]*\bheader\.from=muse\.ai(?:\s|;|$)",auth),"sender authentication")
    body=message["body"]
    require(isinstance(body,str) and len(body.encode())<=MAX_BODY,"body size")
    row=json.loads(body,object_pairs_hook=no_dupes)
    require(isinstance(row,dict),"schema")
    return row

def decode(message, today):
    messages=message if isinstance(message,list) else [message]
    require(1<=len(messages)<=32,"part count")
    rows=[authenticated(m) for m in messages]
    row=rows[0]
    if "parte" in row or "total_partes" in row:
        require(set(row)==FIELDS|{"codificacao","parte","total_partes"} and row["codificacao"]=="gzip+base64","part schema")
        n=row["total_partes"]
        require(type(n) is int and 1<=n<=32,"total parts")
        common={k:v for k,v in row.items() if k not in {"parte","conteudo"}}
        parts={}
        for m,r in zip(messages,rows):
            require(set(r)==set(row) and {k:v for k,v in r.items() if k not in {"parte","conteudo"}}==common,"part mismatch")
            i=r["parte"]; v=r["conteudo"]
            require(type(i) is int and 1<=i<=n and isinstance(v,str) and 0<len(v)<=4000 and re.fullmatch(r"[A-Za-z0-9+/=]+",v),"invalid part")
            require(i not in parts or parts[i]==v,"conflicting duplicate")
            require(m["subject"]==messages[0]["subject"],"different subject")
            parts[i]=v
        require(set(parts)==set(range(1,n+1)),"incomplete parts")
        row={k:v for k,v in common.items() if k!="total_partes"}
        row["conteudo"]="".join(parts[i] for i in range(1,n+1))
    else:
        require(len(messages)==1,"unexpected parts")
    message=messages[0]
    row,raw=decode_payload(row,today)
    day,kind,slug=row['edicao'],row['tipo'],row['slug']
    expected_subject=f"[FATOVIA-MUSE] ENTREGA {day}" if kind=="entrega" else f"[FATOVIA-MUSE] CORRECAO {day} {slug}"
    require(message['subject']==expected_subject,"subject")
    return row,raw

def decode_payload(row,today):
    require(isinstance(row,dict),"schema")
    optional={"codificacao","conteudo_tamanho_bytes"}
    require(FIELDS <= set(row) <= FIELDS|optional and type(row["schema_version"]) is int and row["schema_version"]==1,"schema")
    day=row["edicao"]; kind=row["tipo"]; slug=row["slug"]
    require(isinstance(day,str) and day==today.isoformat(),"edition date")
    require(kind in ("entrega","correcao"),"message type")
    key=row["idempotency_key"]; expected=row["conteudo_sha256"]
    require(isinstance(key,str) and re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",key),"idempotency key")
    require(isinstance(expected,str) and HASH.fullmatch(expected),"content hash")
    if kind=="entrega":
        require(slug is None and row["origem_sha256"] is None and row["manifesto_reprovado_sha256"] is None,"delivery identity")
    else:
        require(isinstance(slug,str) and SLUG.fullmatch(slug),"slug")
        for field in ("origem_sha256","manifesto_reprovado_sha256"):
            require(isinstance(row[field],str) and HASH.fullmatch(row[field]),field)
    content=row["conteudo"]; require(isinstance(content,str),"content")
    if row.get("codificacao")=="gzip+base64":
        data=base64.b64decode(content,validate=True)
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as f: raw=f.read(MAX_BODY+1)
    elif "codificacao" not in row: raw=content.encode("utf-8")
    else: raise Rejected("encoding")
    require(len(raw)<=MAX_BODY and raw and sha(raw)==expected,"payload integrity")
    if "conteudo_tamanho_bytes" in row:
        size=row["conteudo_tamanho_bytes"]
        require(type(size) is int and 0 < size == len(raw),"content byte count")
    require(b"\r" not in raw and b"\x00" not in raw,"UTF-8 LF")
    raw.decode("utf-8")
    return row,raw

def split(raw):
    return PIECE.split(raw.decode("utf-8"))

def piece_name(block): return block.splitlines()[0]

def same_piece(old, new, row):
    """A heading can be corrected only when both dossiers bind the same slug.

    A legacy unstructured block has only its exact heading as identity.
    Never infer a new slug from a title or accept a format switch.
    """
    from .muse_prepare import BLOCK
    kind=lambda block: "reel" if piece_name(block).startswith("Reel") else "carousel"
    if kind(old)!=kind(new) or row.get("format",kind(old))!=kind(new):
        return False
    before=BLOCK.findall(old);after=BLOCK.findall(new)
    if not before and not after:
        return piece_name(old)==piece_name(new)
    if len(before)!=1 or len(after)!=1:return False
    try:
        a,b=(json.loads(x,object_pairs_hook=no_dupes) for x in (before[0],after[0]))
        return (isinstance(a,dict) and isinstance(b,dict)
                and SLUG.fullmatch(row["slug"]) and a.get("slug")==b.get("slug")==row["slug"])
    except (ValueError,TypeError,KeyError):
        return False

def validate_edition(raw, today, root="."):
    doc=parse(raw,today)
    pieces=doc["pieces"]
    from .muse_pilot import pilot_active
    counts = (sum(p["format"]=="reel" for p in pieces), sum(p["format"]=="carousel" for p in pieces))
    require((counts==(1,4) or (counts==(2,2) and pilot_active(today,root)))
         and len(pieces)==sum(counts) and len({p["name"] for p in pieces})==len(pieces),"edition structure")
    if counts==(2,2):
        scripts=[p.get("script","").strip() for p in pieces if p["format"]=="reel"]
        require(all(scripts) and len(set(scripts))==2,"duplicate Reel script")
    # The independent review, not the inbound email, rules on editorial issues.
    return doc

def plan(message, today, root):
    row,raw=decode(message,today)
    return plan_payload(row,raw,today,root,{"transport":"mail","gmail_ids":[m["gmail_id"] for m in message] if isinstance(message,list) else [message["gmail_id"]]})

def plan_payload(row,raw,today,root,transport_meta):
    day=row["edicao"]; slug=row["slug"]
    root=Path(root); path=Path("intake/politizei",day+".md")
    receipt=Path("data/muse_feedback",day,"mail-"+sha(row["idempotency_key"].encode())+".json")
    prev=root/path; rec=root/receipt
    record={k:row[k] for k in ("schema_version","tipo","edicao","slug","idempotency_key","origem_sha256","manifesto_reprovado_sha256","conteudo_sha256")}
    if rec.is_file():
        old=json.loads(rec.read_text())
        require(all(old.get(k)==v for k,v in record.items()),"idempotency conflict")
        return {}
    if row["tipo"]=="entrega":
        validate_edition(raw,today,root)
        if prev.is_file(): require(prev.read_bytes()==raw,"existing edition conflict; use correction")
        result=raw
    else:
        require(prev.is_file(),"missing current edition")
        current=prev.read_bytes()
        from .muse_prepare import correction_lineage
        current_hash=sha(current)
        chain=correction_lineage(root,day,slug,row['origem_sha256'],current_hash)
        require(chain is not None,'stale correction origin or prior correction to target')
        issued=json.loads((root/"production/politizei/issues"/(day+".json")).read_text())
        require(issued["source_sha256"]==sha(current),"stale issue")
        target=[r for r in issued["pieces"] if r["slug"]==slug]
        require(len(target)==1,"unknown correction slug")
        require(permits_correction(root,target[0],row["manifesto_reprovado_sha256"]),"no exact rejected manifest")
        blocks=split(current); indices=[i for i,x in enumerate(blocks) if i and piece_name(x)==target[0]["name"]]
        require(len(indices)==1,"piece identity")
        i=indices[0]
        incoming=split(raw)
        if len(incoming)==2 and not incoming[0]:
            require(same_piece(blocks[i],incoming[1],target[0]),"different piece")
            replacement=incoming[1]
            # Keep the original boundary separator if the sender omitted it.
            require(replacement.endswith("\n\n") or i==len(blocks)-1,"piece must retain boundary")
            blocks[i]=replacement
            result=(blocks[0]+"".join("## "+x for x in blocks[1:])).encode()
        else:
            require(len(incoming)==len(blocks) and incoming[0]==blocks[0],"correction changed edition context")
            require(same_piece(blocks[i],incoming[i],target[0]),"different piece")
            # A stale full package may contain older versions of other pieces
            # already corrected through the authenticated lineage. Never copy
            # those blocks; reject all other unexplained differences or moves.
            allowed={r["name"]:r for r in issued["pieces"] if r["slug"] in {x["slug"] for x in chain}}
            require(all(x==y or (piece_name(x) in allowed and same_piece(x,y,allowed[piece_name(x)]))
                        for j,(x,y) in enumerate(zip(blocks,incoming)) if j and j!=i),"correction changed another piece")
            if chain:
                blocks[i]=incoming[i]
                result=(blocks[0]+"".join("## "+x for x in blocks[1:])).encode()
            else:
                result=raw
        if chain:record["applied_to_sha256"]=current_hash
        require(result!=current,"no correction")
        validate_edition(result,today,root)
    record.update(transport_meta,result_sha256=sha(result),state="applied")
    writes={receipt:(json.dumps(record,indent=2,ensure_ascii=False)+"\n").encode()}
    if not prev.is_file() or prev.read_bytes()!=result: writes[path]=result
    return writes

def main():
    try:
        message=json.load(sys.stdin,object_pairs_hook=no_dupes)
        changes=plan(message,datetime.now(TZ).date(),Path("."))
        for path,data in changes.items():
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
        print("applied" if changes else "duplicate")
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as exc:
        # No untrusted payload or raw headers in logs.
        print("mail rejected:", type(exc).__name__, file=sys.stderr)
        raise SystemExit(2)

if __name__=="__main__":main()

