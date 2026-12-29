"""Authenticated event transport: a locator conveys no review or release authority."""
import json, os, re, subprocess, sys, time
from datetime import datetime
from zoneinfo import ZoneInfo

FLOWS={"exact-carousels":"muse-production.yml","exact-reel":"muse-reel.yml",
       "private-audio":"muse-production.yml","private-timing":"muse-production.yml"}
HASH=re.compile(r"[0-9a-f]{64}\Z")
HEAD=re.compile(r"[0-9a-f]{40}\Z")
EVENTS={"push","workflow_dispatch","workflow_run"}
def need(condition,message):
    if not condition:raise ValueError(message)
def api(repo,path):
    return json.loads(subprocess.check_output(["gh","api",f"repos/{repo}/{path}"],timeout=40))
def identity(run,repo,flow,day,head=""):
    need((run.get("head_repository") or {}).get("full_name","").casefold()==repo.casefold(),"wrong producer repository")
    need(run.get("head_branch")=="main" and run.get("path")==f".github/workflows/{flow}","wrong producer branch/workflow")
    need(run.get("event") in EVENTS,"wrong producer event")
    need(HEAD.fullmatch(run.get("head_sha","")) and (not head or run["head_sha"]==head),"wrong producer commit")
    date=datetime.fromisoformat(run["created_at"].replace("Z","+00:00")).astimezone(ZoneInfo("America/Sao_Paulo")).date().isoformat()
    need(date==day,"producer belongs to a different edition")
def artifact(items,name,digest=""):
    need(name in FLOWS,"unsupported artifact")
    found=[a for a in items if a.get("name")==name and a.get("expired") is False]
    need(len(found)==1,"not one exact unexpired artifact")
    real=found[0].get("digest","")
    need(real.startswith("sha256:") and HASH.fullmatch(real[7:]),"missing artifact digest")
    need(not digest or (HASH.fullmatch(digest) and real=="sha256:"+digest),"incorrect artifact digest")
    return real[7:]
def verify(repo,run_id,name,day,head="",digest="",fetch=api,sleep=time.sleep):
    need(str(run_id).isdigit() and int(run_id)>0,"invalid producer run")
    need(name in FLOWS,"unsupported artifact")
    for i in range(13):
        run=fetch(repo,f"actions/runs/{run_id}")
        identity(run,repo,FLOWS[name],day,head)
        if run.get("status")=="completed":
            # A failed sibling stage (e.g. TTS after the carousel) must not
            # discard a completed immutable proof. The exact named artifact,
            # authenticated producer and reconstructed manifest remain mandatory.
            need(run.get("conclusion") in ("success","failure"),"producer cancelled or invalid")
            break
        if i==12:raise TimeoutError("producer still running; existing recovery can retry")
        sleep(5)
    return artifact(fetch(repo,f"actions/runs/{run_id}/artifacts")["artifacts"],name,digest)
def dispatch(repo,flow,**fields):
    need(flow in ("muse-audit.yml","muse-reel.yml","muse-release.yml"),"not an event destination")
    command=["gh","workflow","run",flow,"--repo",repo,"--ref","main"]
    for k,v in fields.items():command+=["-f",f"{k}={v}"]
    subprocess.run(command,check=True,timeout=40)
def notify(repo,run_id,head,day,kind,source="",slug="",fetch=api,send=dispatch):
    need(str(run_id).isdigit() and HEAD.fullmatch(head),"invalid event origin")
    items=fetch(repo,f"actions/runs/{run_id}/artifacts")["artifacts"]
    if kind in ("exact-carousels","exact-reel"):
        digest=artifact(items,kind)
        send(repo,"muse-audit.yml",day=day,proof_run=run_id,proof_type=kind,proof_head=head,proof_digest=digest)
    elif kind=="voice":
        need(HASH.fullmatch(source),"invalid edition hash")
        need(not slug or re.fullmatch(r"[A-Za-z0-9_-]{1,64}",slug),"invalid Reel slug")
        audio=artifact(items,"private-audio");timing=artifact(items,"private-timing")
        send(repo,"muse-reel.yml",proof=run_id,proof_head=head,audio_digest=audio,timing_digest=timing,
             issue_day=day,source_sha256=source,recovery_key=f"event-{run_id}",
             **({"reel_slug":slug} if slug else {}))
    else:raise ValueError("invalid event kind")

if __name__=="__main__":
    command,*args=sys.argv[1:]
    repo=os.environ["GITHUB_REPOSITORY"]
    if command=="verify":print(verify(repo,*args))
    elif command=="notify":notify(repo,*args)
    elif command=="release":dispatch(repo,"muse-release.yml")
    else:raise SystemExit(2)
