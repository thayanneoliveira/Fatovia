"""Versioned, dated editorial evidence. Fallback for private drafts only.
A digest detects changed records; it is not a signature or proof of origin.
No renewal without a new verified collection. Never substitute for release gates.
"""
import hashlib,json
from datetime import date,datetime
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parent.parent
MAX_AGE_DAYS=2
TRANSIENT_HTTP={403,408,429,500,502,503,504}
def seal(record):
    return hashlib.sha256(json.dumps({k:v for k,v in record.items() if k!="sha256"},sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def cached_source(source,episode,now=None,cache=None):
    if episode!="rare-earths-20261128":
        return None
    now=now or datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    try:
        bundle=json.loads((ROOT/"data/evidence_cache"/(episode+".json")).read_text(encoding="utf-8")) if cache is None else cache
        if bundle["schema"]!=1:return None
        rows=[r for r in bundle["records"] if r["url"]==source["url"] and r["name"]==source["name"]]
        if len(rows)!=1:return None
        r=rows[0]
        if (r["scope"]!="private_preview_only" or r["episode"]!=episode or r["method"]!="editorial_web_excerpts" or r["sha256"]!=seal(r)):
            return None
        age=(now-date.fromisoformat(r["collected_on"])).days
        if not 0<=age<=MAX_AGE_DAYS:return None
        if not r["excerpts"] or not all(isinstance(s,str) and s.strip() for s in r["excerpts"]) or not r["notes"].strip():return None
        text=" ".join(r["excerpts"]).casefold()
        if not source["anchors"] or not all(a.casefold() in text for a in source["anchors"]):return None
        return {"mode":"editorial_cache","name":r["name"],"url":r["url"],"collected_on":r["collected_on"],"sha256":r["sha256"],"method":r["method"],"publish_allowed":False}
    except (OSError,ValueError,TypeError,KeyError,AttributeError):return None
