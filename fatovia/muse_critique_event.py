"""Signal-only transport from the authenticated Reel producer to the review bridge.
No media bytes, editorial approval, source content or credentials are published.
"""
import json, os, subprocess, sys
from .muse_event import api, identity, artifact, need, HEAD

REPO = "thayanneoliveira/Fatovia"
CHANNEL = 60
SCHEMA = "FATOVIA_MUSE_REVIEW_REQUEST_V1"
ACTOR = "github-actions[bot]"

def comments(repo):
    raw = subprocess.check_output(["gh","api","--paginate","--slurp",
          f"repos/{repo}/issues/{CHANNEL}/comments?per_page=100"], timeout=40)
    return [comment for page in json.loads(raw) for comment in page]

def post(repo, body):
    return json.loads(subprocess.check_output(["gh","api","--method","POST",
        f"repos/{repo}/issues/{CHANNEL}/comments","-f","body="+body], timeout=25))

def request(repo,run_id,head,day,fetch=api,read=comments,send=post):
    need(repo.casefold()==REPO.casefold(),"wrong repository")
    need(str(run_id).isdigit() and int(run_id)>0 and HEAD.fullmatch(head),"invalid run/head")
    run=fetch(repo,f"actions/runs/{run_id}")
    identity(run,repo,"muse-reel.yml",day,head)
    need(run.get("status")=="in_progress" or (run.get("status")=="completed" and run.get("conclusion") in ("success","failure")),"invalid producer status")
    items=fetch(repo,f"actions/runs/{run_id}/artifacts")["artifacts"]
    digest=artifact(items,"exact-reel")
    item=next(x for x in items if x.get("name")=="exact-reel" and x.get("expired") is False)
    aid=item.get("id")
    need(type(aid) is int and aid>0,"invalid artifact ID")
    pr=fetch(repo,f"pulls/{CHANNEL}")
    need(pr.get("state")=="open" and pr.get("draft") is True and not pr.get("merged") and
         (pr.get("base") or {}).get("ref")=="main" and (pr.get("head") or {}).get("ref")=="internal/muse-review-events" and
         ((pr.get("head") or {}).get("repo") or {}).get("full_name","").casefold()==repo.casefold(),"wrong event channel")
    payload=dict(schema=SCHEMA,day=day,run_id=int(run_id),head_sha=head,
                 artifact_id=aid,artifact_sha256=digest,mode="signal_only")
    body=json.dumps(payload,sort_keys=True,separators=(",",":"))
    for seen in read(repo):
        if (seen.get("user") or {}).get("login")==ACTOR and seen.get("body")==body:
            return {"status":"already_sent","id":seen["id"]}
    result=send(repo,body)
    need((result.get("user") or {}).get("login")==ACTOR and result.get("body")==body and type(result.get("id")) is int,"notification receipt mismatch")
    return {"status":"sent","id":result["id"]}

if __name__=="__main__":
    print(json.dumps(request(os.environ["GITHUB_REPOSITORY"],*sys.argv[1:])))
