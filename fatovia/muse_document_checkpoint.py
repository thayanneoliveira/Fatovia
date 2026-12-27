"""Same-day, exact-manifest source checkpoints from trusted audit runners.
No factual verdict, no source substitution and no public repository write.
"""
from pathlib import Path
from urllib.parse import urlparse
import hashlib,json,re
from .muse_sources import official_retrieval_url,route_evidence_valid

HASH=re.compile(r"[a-f0-9]{64}\Z")
BASE=Path(".cache/muse-documents")

def seal(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def checkpoint_path(base,day,manifest,url):
    if not HASH.fullmatch(manifest) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",day):
        raise ValueError("checkpoint identity")
    route=official_retrieval_url(url)
    return Path(base,day,manifest,seal({"url":url,"route":route})+".json")

def valid(doc,url,route):
    return (doc["url"]==url and isinstance(doc["text"],str) and 300<len(doc["text"])<=6_000_000
            and HASH.fullmatch(doc["version"])
            and urlparse(doc["retrieved_from"]).scheme=="https"
            and urlparse(doc["retrieved_from"]).netloc==urlparse(route).netloc
            and route_evidence_valid(url,doc["text"]))

def read(base,day,manifest,url):
    try:
        p=checkpoint_path(base,day,manifest,url)
        record=json.loads(p.read_bytes());doc=record["document"];route=official_retrieval_url(url)
        if (record["schema"]==1 and record["day"]==day and record["manifest_sha256"]==manifest
            and record["route"]==route and record["document_sha256"]==seal(doc)
            and valid(doc,url,route)):
            return doc
    except (OSError,KeyError,TypeError,ValueError,AttributeError):
        pass
    return None

def write(base,day,manifest,url,doc):
    route=official_retrieval_url(url)
    if not valid(doc,url,route):return False
    p=checkpoint_path(base,day,manifest,url);p.parent.mkdir(parents=True,exist_ok=True)
    record=dict(schema=1,day=day,manifest_sha256=manifest,route=route,document=doc,document_sha256=seal(doc))
    tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(record,ensure_ascii=False,separators=(",",":")));tmp.replace(p)
    return True

def get(url,day,manifest,fetch):
    saved=read(BASE,day,manifest,url)
    if saved is not None:
        print("Source checkpoint",url,flush=True);return saved
    doc=fetch(url)
    try:write(BASE,day,manifest,url,doc)
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        print('Source checkpoint unavailable; continuing independent review',flush=True)
    return doc
