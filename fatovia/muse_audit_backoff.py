"""Sanitized provider retry receipts. No response body, credentials or user data."""
from datetime import datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import re,json,math
from .muse_proof_index import paths

def classify(response):
    status=int(response.status_code)
    result={"http_status":status,"limit":"unknown","retry_after_seconds":0,"quota_ids":[]}
    try:
        delay=response.headers.get("Retry-After","")
        if re.fullmatch(r"\d{1,6}",delay):result["retry_after_seconds"]=min(86400,int(delay))
        body=response.json()
        for d in body.get("error",{}).get("details",[]):
            if not isinstance(d,dict):continue
            t=d.get("@type","")
            if t.endswith("RetryInfo"):
                delay=d.get("retryDelay","")
                if isinstance(delay,str) and re.fullmatch(r"\d{1,6}(?:\.\d{1,9})?s",delay):
                    result["retry_after_seconds"]=max(result["retry_after_seconds"],min(86400,math.ceil(float(delay[:-1]))))
            if t.endswith("QuotaFailure"):
                for x in d.get("violations",[]):
                    id=x.get("quotaId","") if isinstance(x,dict) else ""
                    if isinstance(id,str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,160}",id):
                        result["quota_ids"].append(id)
        ids=" ".join(result["quota_ids"]).lower().replace("_","")
        if "perday" in ids or "daily" in ids:result["limit"]="daily"
        elif "perminute" in ids or "rpm" in ids or "tpm" in ids:result["limit"]="rate"
    except (ValueError,TypeError,KeyError,AttributeError):pass
    return result
def retry_path(root,row):
    p=paths(root,row)
    return Path(root,"data/muse_audit_retries",p.parent.name,p.name)
def load(root,row,manifest):
    try:
        r=json.loads(retry_path(root,row).read_bytes())
        if r["manifest_sha256"]!=manifest:return None
        return r
    except (OSError,ValueError,TypeError,KeyError):return None
def deferred(root,row,manifest,now):
    r=load(root,row,manifest)
    try:
        if r and r.get("failure_kind")=="source" and r.get("source_url") and r.get("retrieval_url_at_failure"):
            from .muse_sources import official_retrieval_url
            # A newly verified official route is a different recovery operation,
            # not another immediate attempt at the same unavailable endpoint.
            if official_retrieval_url(r["source_url"])!=r["retrieval_url_at_failure"]:return False
        return bool(r and datetime.fromisoformat(r["next_retry_at"])>now)
    except (ValueError,TypeError,KeyError):return False
def remember(root,row,manifest,response,now):
    if response.status_code not in (429,502,503,504):return
    r=classify(response)
    prev=load(root,row,manifest)
    attempt=(prev.get("attempt",0) if prev and prev.get("failure_kind")!="source" else 0)+1
    # Unknown 429 may be rate or capacity, never assume daily. No busy retry.
    delay=max(r["retry_after_seconds"],min(1800*2**min(attempt-1,2),7200))
    when=now+timedelta(seconds=delay)
    if r["limit"]=="daily":
        p=now.astimezone(ZoneInfo("America/Los_Angeles"))
        reset=(p+timedelta(days=1)).replace(hour=0,minute=3,second=0,microsecond=0)
        when=max(when,reset)
    record={**r,"schema":1,"day":row["day"],"slug":row["slug"],"manifest_sha256":manifest,
        "attempt":attempt,"recorded_at":now.isoformat(),"next_retry_at":when.isoformat(),"publish_allowed":False}
    path=retry_path(root,row);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n")
    print(row["slug"],"provider retry",r["http_status"],r["limit"],"next",record["next_retry_at"],flush=True)


def remember_source(root,row,manifest,error,now,url=None):
    """Record only explicit temporary retrieval failures, not factual rejection."""
    from requests import ConnectionError, Timeout, HTTPError
    from requests.exceptions import RetryError
    status=getattr(getattr(error,"response",None),"status_code",None)
    if not isinstance(error,(ConnectionError,Timeout,RetryError)) and not (isinstance(error,HTTPError) and status in (408,429,500,502,503,504)):
        return False
    prev=load(root,row,manifest)
    attempt=(prev.get("attempt",0) if prev and prev.get("failure_kind")=="source" else 0)+1
    delay=min(1800*2**min(attempt-1,2),7200)
    record=dict(schema=1,day=row["day"],slug=row["slug"],manifest_sha256=manifest,
        failure_kind="source",limit="source_unavailable",http_status=status,
        retry_after_seconds=0,quota_ids=[],attempt=attempt,recorded_at=now.isoformat(),
        next_retry_at=(now+timedelta(seconds=delay)).isoformat(),publish_allowed=False)
    if url in [row.get('source')]+row.get('additional',[]):
        from .muse_sources import official_retrieval_url
        record['source_url']=url
        record['retrieval_url_at_failure']=official_retrieval_url(url)
    path=retry_path(root,row);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp");tmp.write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n");tmp.replace(path)
    return True

def remember_document_failure(root,row,manifest,reason,url,now,audit_run):
    """Record a concrete documentary pre-review failure, not a verdict.
    The caller has already checked the exact artifact. A correction still needs
    an authenticated author package and a new independent opinion.
    """
    if (reason not in ("source unavailable","source check","official alternative identity")
        or url not in [row['source']]+row.get('additional',[])
        or type(audit_run) is not int or audit_run<=0):
        return False
    prev=load(root,row,manifest)
    attempt=(prev.get("attempt",0) if prev and prev.get("failure_kind")=="document" else 0)+1
    delay=min(1800*2**min(attempt-1,2),7200)
    record=dict(schema=1,day=row['day'],slug=row['slug'],manifest_sha256=manifest,
        failure_kind="document",limit="source_unverified",reason=reason,source_url=url,audit_run=audit_run,
        attempt=attempt,recorded_at=now.isoformat(),next_retry_at=(now+timedelta(seconds=delay)).isoformat(),
        publish_allowed=False)
    path=retry_path(root,row);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp");tmp.write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n");tmp.replace(path)
    return True
