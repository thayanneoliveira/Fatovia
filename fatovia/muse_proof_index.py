"""Exact render receipts are not independent approval or publication authority.
A private artifact may be complete while its opinion is missing or rejected.
"""
from datetime import date
from pathlib import Path
import hashlib,json,re
HASH=re.compile(r"[a-f0-9]{64}\Z")
SLUG=re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
VERSION=re.compile(r"[a-f0-9]{14}\Z")
def digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def file_hash(raw):return hashlib.sha256(raw).hexdigest()
def paths(root,row):
    if not SLUG.fullmatch(row["slug"]) or date.fromisoformat(row["day"]).isoformat()!=row["day"]:
        raise ValueError("invalid proof identity")
    return Path(root,"data/muse_proofs",row["day"],row["slug"]+".json")
def artifact_name(row):
    return {"carousel":"exact-carousels","reel":"exact-reel"}[row["format"]]
def checked_record(root,row):
    if row.get("problems") or row.get("publish_allowed") is not False:return None
    try:
        p=paths(root,row);r=json.loads(p.read_bytes())
        if (r["schema"]==1 and r["day"]==row["day"] and r["slug"]==row["slug"]
            and r["format"]==row["format"] and r["artifact"]==artifact_name(row)
            and r["row_sha256"]==digest(row) and HASH.fullmatch(r["manifest_sha256"])
            and VERSION.fullmatch(r["version"]) and isinstance(r["media_sha256"],list)
            and len(r["media_sha256"])==({"carousel":7,"reel":1}[row["format"]])
            and all(HASH.fullmatch(v) for v in r["media_sha256"])
            and type(r["run_id"]) is int and r["run_id"]>0
            and r["publish_allowed"] is False):
            return r
    except (OSError,ValueError,TypeError,KeyError):pass
    return None
def reviewed(root,row,record):
    try:
        d=json.loads(Path(root,"data/muse_reviews",row["day"],row["slug"]+".json").read_bytes())
        return (d["manifest_sha256"]==record["manifest_sha256"] and
            d.get("decision") in ("approved","rejected") and
            d.get("reviewer") in ("fatovia_supervisor","independent_media_auditor"))
    except (OSError,ValueError,TypeError,KeyError):return False

def remember(root,row,folder,run,*,rebind=False):
    """Validate exact artifact before persisting a render-only receipt.
    Return the reconstructed manifest, raw bytes and whether it may be reviewed.
    """
    from .muse_package import manifest
    if type(run) is not int or run<=0:raise ValueError("invalid run")
    folder=Path(folder)
    files=[folder/"reel.mp4"] if row["format"]=="reel" else sorted(folder.glob("*.jpg"))
    m=manifest(row,files);raw=(folder/"manifest.json").read_bytes()
    if raw!=(json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode():raise ValueError("manifest mismatch")
    p=paths(root,row)
    old=checked_record(root,row)
    if old and old["manifest_sha256"]==file_hash(raw):
        if not rebind:return m,raw,True
        # Only move a locator after the identical bytes have been reconstructed.
        old={**old,"run_id":run}
        tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(old,ensure_ascii=False,indent=2)+"\n");tmp.replace(p)
        return m,raw,True
    if rebind:raise ValueError("cannot rebind a different proof")
    # An earlier run arriving after a later exact row may not replace its proof.
    if old and old["run_id"]>=run:return m,raw,False
    record=dict(schema=1,day=row["day"],slug=row["slug"],format=row["format"],
        artifact=artifact_name(row),run_id=run,row_sha256=digest(row),
        manifest_sha256=file_hash(raw),version=m["version"],media_sha256=m["media"],
        publish_allowed=False)
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n")
    tmp.replace(p)
    return m,raw,True

def select_carousels(packet,root="."):
    """Render only eligible rows without an exact prior media receipt.
    A change in a different piece never reopens existing private proof.
    """
    return {**packet,"pieces":[r for r in packet["pieces"] if r["format"]=="carousel"
        and not r["problems"] and not checked_record(root,r)]}
def retry_plan(packet,artifact,root=".",now=None):
    groups={};missing=[];waiting=[]
    for row in packet["pieces"]:
        if row.get("problems") or artifact_name(row)!=artifact:continue
        r=checked_record(root,row)
        if not r:missing.append(row["slug"]);continue
        if reviewed(root,row,r):continue
        if now is not None:
            from .muse_audit_backoff import deferred
            if deferred(root,row,r["manifest_sha256"],now):
                waiting.append(row["slug"]);continue
        groups.setdefault(r["run_id"],[]).append(dict(slug=row["slug"],manifest_sha256=r["manifest_sha256"]))
    return {"runs":[{"run":run,"pieces":pieces} for run,pieces in sorted(groups.items(),reverse=True)],"missing":missing,"deferred":waiting}
if __name__=="__main__":
    import sys
    if sys.argv[1]!="select":raise SystemExit(2)
    print(json.dumps(select_carousels(json.loads(Path(sys.argv[2]).read_bytes())),ensure_ascii=False))
