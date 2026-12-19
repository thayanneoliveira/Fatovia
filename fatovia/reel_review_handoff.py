"""Read-only waiter for an exact, already-authored Reel draft.

An Actions artifact remains the source of the manuscript. The published request
contains only provenance and hashes. It can never approve or render a video.
"""
import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

import requests

from .reel_editorial import rejected, load_docket
from .reel_editorial_readiness import assess, bindings, load_reviews
from .reel_review_request import provenance
from .reel_social_caption import REVISION as CAPTION_REVISION

REPO = "thayanneoliveira/Fatovia"
WORKFLOW = "reel-factory.yml"
ROOT = f"https://api.github.com/repos/{REPO}"
ARTIFACT = "reel-v6-draft"
MAX_ZIP = 256 * 1024
MAX_MEMBER = 128 * 1024
WAIT = timedelta(hours=24)
REVISION = "reel-review-handoff-v1"
STATUS = "pending_independent_semantic_review"


def time_at(value):
    out = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if out.tzinfo is None:
        raise ValueError("artifact has no timezone")
    return out


def draft_bytes(raw, digest):
    if len(raw) > MAX_ZIP or digest != "sha256:" + sha256(raw).hexdigest():
        raise ValueError("unverified draft ZIP")
    required = ("plan.json", "editorial_readiness.json", "script.txt", "caption.txt")
    with ZipFile(BytesIO(raw)) as zf:
        if len(zf.infolist()) > 64:
            raise ValueError("unexpected archive size")
        members = {name: [x for x in zf.infolist() if x.filename == name] for name in required}
        if not any(members.values()):
            return None
        if any(len(values) != 1 or values[0].file_size > MAX_MEMBER for values in members.values()):
            # Factory runs with no manuscript still write the readiness report.
            if all(not members[x] for x in ("plan.json", "script.txt", "caption.txt")):
                return None
            raise ValueError("incomplete or ambiguous draft files")
        readiness = json.loads(zf.read("editorial_readiness.json"))
        if readiness.get("status") != STATUS:
            return None
        plan = json.loads(zf.read("plan.json"))
        if any(zf.read(k+".txt") != plan[k].encode() for k in ("script","caption")):
            raise ValueError("draft text does not match plan")
    expected = bindings(plan)
    if any(readiness.get(k) != v for k,v in expected.items()) or readiness.get("render_allowed") is not False \
       or readiness.get("publish_allowed") is not False or plan.get("publish_allowed") is not False:
        raise ValueError("draft review status not bound to this plan")
    if plan.get("caption_revision") != CAPTION_REVISION or plan.get("manuscript_origin") != "adaptive-contextual-v1":
        return None
    if not re.fullmatch(r"reel:editorial-camara-\d+",plan["id"]) or not re.fullmatch(r"[0-9a-f]{14}",plan["version"]):
        raise ValueError("wrong draft identity")
    return plan


def pending(runs, artifacts, download, reviews, docket, published, now, current_id):
    """Select the first still-unreviewed, non-withdrawn draft from a trusted run."""
    considered = set()
    for run in sorted(runs, key=lambda x: (time_at(x["created_at"]), x["id"])):
        if run["id"] == current_id or run["event"] not in ("schedule","workflow_dispatch"):
            continue
        if not timedelta(0) <= now-time_at(run["created_at"]) <= WAIT:
            continue
        if run.get("status") != "completed" or run.get("conclusion") != "success":
            continue
        provenance(run)
        candidates = [x for x in artifacts(run["id"]) if x.get("name") == ARTIFACT and x.get("expired") is False]
        if len(candidates) > 1:
            raise ValueError("ambiguous draft artifact")
        if not candidates:
            continue
        a = candidates[0]
        arun = a.get("workflow_run") or {}
        if arun.get("id") != run["id"] or arun.get("head_sha") != run["head_sha"]:
            raise ValueError("artifact originating run mismatch")
        if a.get("size_in_bytes", MAX_ZIP+1) > MAX_ZIP:
            continue  # A rendered video is not a pending text draft.
        plan = draft_bytes(download(a["id"]), a["digest"])
        if not plan or plan["id"] in considered:
            continue
        considered.add(plan["id"])
        if plan["id"] in published or rejected(plan["id"],run["id"],docket=docket,version=plan["version"]):
            continue
        check = assess(plan,reviews,now)
        if check["status"] == "invalid_independent_review":
            raise ValueError("invalid independent review")
        if check["status"] != STATUS or check["reason"] != "no current matching independent review":
            continue
        return {"revision":REVISION,**bindings(plan),"run_id":run["id"],"artifact_id":a["id"],
                "artifact_digest":a["digest"],"status":STATUS,
                "render_allowed":False,"publish_allowed":False}
    return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    args = p.parse_args()
    from .politizei import exclusive
    if exclusive():
        with open(os.environ["GITHUB_OUTPUT"],"a") as output:
            output.write("waiting=false\n")
        return
    token = os.environ.get("GH_TOKEN","")
    if not token or os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_REF") != "refs/heads/main":
        raise RuntimeError("trusted main workflow only")
    now = datetime.now(timezone.utc)
    with requests.Session() as s:
        s.headers.update({"Authorization": f"Bearer {token}", "Accept":"application/vnd.github+json"})
        def get(path):
            response = s.get(ROOT+path,timeout=(5,12))
            response.raise_for_status()
            return response.json()
        def download(artifact_id):
            if type(artifact_id) is not int or artifact_id <= 0:
                raise ValueError("invalid artifact ID")
            with s.get(ROOT+f"/actions/artifacts/{artifact_id}/zip",stream=True,timeout=(5,12)) as res:
                res.raise_for_status()
                raw=bytearray()
                for chunk in res.iter_content(16384):
                    raw.extend(chunk)
                    if len(raw)>MAX_ZIP:
                        raise ValueError("draft ZIP exceeds its limit")
                return raw
        def artifacts(run_id):
            result = get(f"/actions/runs/{int(run_id)}/artifacts?per_page=20")
            if result["total_count"] > 20:
                raise ValueError("incomplete artifact history")
            return result["artifacts"]
        after = (now-WAIT).strftime("%Y-%m-%dT%H:%M:%SZ")
        result = get(f"/actions/workflows/{WORKFLOW}/runs?branch=main&created=%3E%3D{after}&per_page=30")
        if result["total_count"] > 30:
            raise ValueError("incomplete factory history")
        state=json.loads(Path("data/state.json").read_text())
        excluded={x["id"] for k in ("published","withdrawn_publications","reel_pending") for x in state.get(k,[])}
        pointer=pending(result["workflow_runs"],artifacts,download,load_reviews(),load_docket(),excluded,now,int(os.environ["GITHUB_RUN_ID"]))
    if pointer:
        (args.out/"reel_review_wait.json").write_text(json.dumps(pointer,indent=2)+"\n")
        print("Waiting for independent review of existing artifact:",pointer["artifact_id"])
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as f:
        f.write("waiting="+("true" if pointer else "false")+"\n")


if __name__=="__main__":
    main()
