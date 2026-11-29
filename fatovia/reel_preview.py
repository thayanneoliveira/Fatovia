"""Explicit private preview for a non-Câmara topic; not an authorized publication."""
import hashlib,json,re
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import requests
from .reel_strategy import choose
from .preview_evidence import cached_source,TRANSIENT_HTTP
ROOT=Path(__file__).resolve().parent.parent
class Text(HTMLParser):
    def __init__(self):
        super().__init__();self.parts=[]
    def handle_data(self,data):self.parts.append(data)
def source_text(html):
    p=Text();p.feed(html);return " ".join(" ".join(p.parts).split()).casefold()
def verify_source(s,session=requests,episode='rare-earths-20261128'):
    def fallback(reason):
        evidence=cached_source(s,episode)
        if evidence:print('source check',s['name'],'editorial cache',reason,evidence['sha256'],flush=True)
        return {**evidence,'live_failure':reason} if evidence else False
    host=urlsplit(s["url"])
    if host.scheme!="https" or host.netloc not in {"www.gov.br","www.iea.org","www.planalto.gov.br"} or host.username:
        return False
    try:
        with session.get(s["url"],timeout=(8,25),stream=True,allow_redirects=False) as r:
            if r.status_code!=200:
                print("source check",s["name"],"HTTP",r.status_code,flush=True)
                return fallback("HTTP "+str(r.status_code)) if r.status_code in TRANSIENT_HTTP else False
            raw=bytearray()
            for part in r.iter_content(65536):
                raw.extend(part)
                if len(raw)>5_000_000:return False
            # Some Planalto legacy pages are Latin-1; match against both decodings.
            texts=[source_text(raw.decode(enc,errors="replace")) for enc in ("utf-8","latin-1")]
            missing=[a for a in s["anchors"] if not any(a.casefold() in t for t in texts)]
            if missing:print("source check",s["name"],"missing anchors",missing,flush=True)
            if missing:return False
            return {"mode":"live","name":s["name"],"url":s["url"],"sha256":hashlib.sha256(raw).hexdigest(),"publish_allowed":False}
    except requests.exceptions.SSLError as exc:
        print("source check",s["name"],type(exc).__name__,flush=True)
        return False
    except (requests.Timeout,requests.ConnectionError) as exc:
        print("source check",s["name"],type(exc).__name__,flush=True)
        return fallback(type(exc).__name__)
    except (requests.RequestException,OSError,ValueError) as exc:
        print("source check",s["name"],type(exc).__name__,flush=True)
        return False
def preview_plan(check=verify_source):
    row=json.loads((ROOT/"data/reel_rare_earth_preview.json").read_text(encoding="utf-8"))
    if row["scope"]!="private_preview_only":
        raise ValueError("invalid preview scope")
    results=[check(s) for s in row["sources"]]
    failed=[s["name"] for s,result in zip(row["sources"],results) if not result]
    if failed:
        raise ValueError("preview source not verified: "+", ".join(failed))
    row=choose(row);beats=row["beats"]
    if len(beats)!=12 or not 90<=sum(len(b.split()) for b in beats)<=250 or len(row["shot_kinds"])!=len(beats) or any("\n" in b for b in beats):
        raise ValueError("preview beats")
    script="\n".join(beats)+"\n"
    h=lambda s:hashlib.sha256(s.encode()).hexdigest()
    seed=h(row["id"]);version=h(script+row["approach"]+"V6-preview")[:14]
    caption="\n\n".join([row["title"],row["questions"][0],"Fontes: "+" | ".join(s["url"] for s in row["sources"]),"Prévia editorial, não autorizada para publicação."])
    return {"schema":1,"id":"preview:"+row["id"],"version":version,"scope":"private_preview_only","publish_allowed":False,
        "narrative_revision":"oral-story-v1","approach":row["approach"],"approach_reason":row["approach_reason"],
        "topic":"economia","seed":seed,"hook":row["hook"],"source":{"title":row["title"]},"sources":row["sources"],"evidence_checks":results,
        "script":script,"script_sha256":h(script),"caption":caption,"shots":[{"kind":k,"line":i,"art_seed":h(seed+k)[:16]} for i,k in enumerate(row["shot_kinds"])],
        "voice":"Algenib","visual_revision":"V6","status":"draft_requires_independent_review"}
