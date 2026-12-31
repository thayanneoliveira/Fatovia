"""One-shot assisted publication of the explicitly owner-approved Alerta Pri.
Uses existing Meta client, state, exact-media hosting and budget/identity checks.
Never enqueues other items or grants automated approvals.
"""
from pathlib import Path
import hashlib,json,os,sys,subprocess,time
from datetime import date
import requests
from fatovia import publisher as p, multiformat as mf
from fatovia.engine import load,save,now_local,TZ
from fatovia.muse_video import measure
DAY="2026-12-31"
ID="reel:politizei-2026-12-31-alerta-pri-celular-desaparecidos"
V="5adcd037edc994"
SHA="5adcd037edc9941481bc378c7dfed532da3a7a89972629de9104741520b03625"
CAPTION_SHA="99991044c58ef73253182746b94f2f398ca421ab32e8db0192aac108aeffd58a"
def run(*args):
    subprocess.run(args,check=True)
def require(v,msg):
    if not v: raise p.PublicationError(msg,msg)
def push(label,receipt=False):
    run("git","fetch","origin","main")
    # No automatic merge of changing transaction state; unrelated changes may rebase safely.
    require(subprocess.run(["git","diff","--quiet","HEAD","FETCH_HEAD","--","data/state.json",item["video_path"],"data/multiformat_experiment.json","data/pilot_policy.json"],check=False).returncode==0,"state_or_media_changed")
    run("git","add","data/state.json")
    if receipt:run("git","add","data/manual_publications/2026-12-31-alerta-pri.json")
    run("git","commit","-m",label+" [skip ci]")
    run("git","rebase","origin/main")
    run("git","push","origin","HEAD:main")
def receipt(result):
    path=Path("data/manual_publications/2026-12-31-alerta-pri.json")
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(dict(authorization=approval,manifest_sha256=seal,result=result,run_id=os.environ["GITHUB_RUN_ID"],registered_at=now_local().isoformat()),ensure_ascii=False,indent=2)+"\n")
def check_state(state,now):
    require(now.date().isoformat()==DAY,"authorization_expired")
    require(not state.get("publishing"),"transaction_open")
    require(not mf.blocked_item(state,item,now),"held_identity")
    require((state.get("replacement_request") or {}).get("status") not in ("awaiting_deletion","deletion_verified"),"replacement_pending")
    require(not any(r["id"]==ID for r in state.get("published",[])),"already_published_state")
    require(mf.quota(state,now,"reel",item),"daily_cap")
    require(mf.transition_authorized(state,now,policy) and mf.owner_authorized(item,policy),"policy_not_authorized")
    require(policy["max_spend_brl"]==0 and mf.reel_qualified(item),"exact_inputs_invalid")
def hosted():
    url=mf.reel_url(item)
    for attempt in range(12):
        try:
            r=requests.get(url,timeout=(8,30),allow_redirects=False)
            if r.status_code==200:
                require("video/mp4" in r.headers.get("Content-Type","").lower(),"host_mime")
                require(len(r.content)==4079130 and hashlib.sha256(r.content).hexdigest()==SHA,"host_hash")
                return url
        except requests.RequestException:pass
        if attempt<11:time.sleep(10)
    raise p.PublicationError("hosting_unavailable","hosting_unavailable")
def fail_hold(phase,exc,kind):
    result=p.hold_transaction(state,item,now_local(),kind,phase,exc)
    receipt(result)
    push("FatoVia: registrar impedimento da publicação manual Alerta Pri",True)
    return result
def main():
    cfg=p.config();now=now_local()
    require(cfg["enabled"] and cfg["token"] and cfg["ig_id"].isdigit(),"credentials_disabled")
    require(os.environ.get("GITHUB_ACTOR")=="thayanneoliveira" and os.environ.get("GITHUB_RUN_ATTEMPT")=="1","actor_or_attempt")
    require(now.date().isoformat()==DAY,"authorization_expired")
    require(approval["day"]==DAY and item["id"]==ID and item["version"]==V and item["video_sha256"]==SHA and approval["cover_frame"]==0,"invalid_authorization")
    expected_caption=item["caption"].removesuffix("\n\n"+p.marker(item))+"\n"
    require(hashlib.sha256(expected_caption.encode()).hexdigest()==CAPTION_SHA,"caption_mismatch")
    path=Path(item["video_path"]);require(path.is_file() and path.stat().st_size==4079130 and mf.sha_file(path)==SHA,"local_mp4_mismatch")
    print("media:",measure(path),flush=True)
    client=p.MetaClient(cfg);client.account()
    recent=client.recent()
    # Marker binds all versions of this identity. Catch historical manual copy without marker too.
    matching=[m for m in recent if ("ID editorial: "+ID+"/") in (m.get("caption") or "") or ("#AlertaPri" in (m.get("caption") or "") and "15.619" in (m.get("caption") or ""))]
    require(len(matching)<=1,"duplicate_meta")
    if matching:
        prior=matching[0]
        require(p.marker(item) in (prior.get("caption") or "").splitlines(),"another_version_published")
        existing=next((r for r in state.get("published",[]) if r.get("id")==ID and r.get("media_id")==str(prior["id"])),None)
        if existing: print(json.dumps(dict(action="already_published",media_id=existing["media_id"],permalink=existing["permalink"])));return
        require(not state.get("publishing") or state["publishing"]["id"]==ID,"transaction_open")
        state["publishing"]=dict(id=ID,version=V,format="reel",protocol=2,status="uncertain",started_at=now.isoformat())
        p.finalize(state,item,str(prior["id"]),prior.get("permalink"),p.observed_time(prior,now))
        result=dict(action="recovered",media_id=str(prior["id"]),permalink=prior.get("permalink"))
        receipt(result);push("FatoVia: conciliar publicação manual já verificada",True);print(json.dumps(result));return
    check_state(state,now)
    url=hosted()
    # Every state change is durable before the associated Meta call.
    state["muse_pending"]=[item]
    state["publishing"]=dict(id=ID,version=V,format="reel",protocol=2,status="checkpointed",started_at=now.isoformat(),manual_owner_approval=True)
    save(p.STATE_PATH,state);push("FatoVia: reservar publicação manual Alerta Pri")
    try:
        cid=client.create({"media_type":"REELS","video_url":url,"caption":item["caption"],"thumb_offset":0,"share_to_feed":"true"})
        client.ready(cid)
    except (requests.RequestException,p.PublicationError) as e:
        result=fail_hold("container",e,"prepublish");print(json.dumps(result));return
    now=now_local()
    state["publishing"].update(status="publish_pending",container_id=cid,staged_at=now.isoformat())
    save(p.STATE_PATH,state);push("FatoVia: reservar contêiner Alerta Pri antes de media_publish")
    # Recheck exact Meta identity and marker before one final POST. No repeated publication.
    found=client.existing(item)
    if found:
        p.finalize(state,item,str(found["id"]),found.get("permalink"),p.observed_time(found,now))
        result=dict(action="recovered",media_id=str(found["id"]),permalink=found.get("permalink"));receipt(result);push("FatoVia: conciliar Alerta Pri",True);print(json.dumps(result));return
    if now.date().isoformat()!=DAY or not mf.quota(state,now,"reel",item):
        result=fail_hold("quota_or_expiry",p.PublicationError("final gate"),"prepublish");print(json.dumps(result));return
    client.ready(cid)
    # Persist uncertainty BEFORE sending. If transport dies, only reconciliation is allowed.
    state["publishing"]["status"]="uncertain"
    save(p.STATE_PATH,state);push("FatoVia: marcar envio único Alerta Pri")
    try:
        mid=client.publish(cid)
    except (requests.RequestException,p.PublicationError) as e:
        result=fail_hold("media_publish",e,"uncertain");print(json.dumps(result));return
    try:url=client.permalink(mid)
    except (requests.RequestException,p.PublicationError):url=None
    p.finalize(state,item,mid,url,now_local())
    result=dict(action="published",media_id=mid,permalink=url,video_sha256=SHA)
    receipt(result);push("FatoVia: confirmar publicação manual do Alerta Pri",True);print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__":
    approval=json.loads(Path(sys.argv[1]).read_bytes())
    seal=hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()
    item=dict(approval["item"],evidence={"content_sha256":seal})
    state=load(p.STATE_PATH);policy=mf.load_policy()
    run("git","config","user.name","github-actions[bot]")
    run("git","config","user.email","41898282+github-actions[bot]@users.noreply.github.com")
    try:main()
    except p.PublicationError as e:
        print(json.dumps(dict(action="blocked",code=e.code)));sys.exit(1)
    except requests.HTTPError as e:
        print(json.dumps(dict(action="blocked",http_status=e.response.status_code if e.response is not None else None)));sys.exit(1)
    except Exception as e:
        print(json.dumps(dict(action="blocked",error_type=type(e).__name__)));sys.exit(1)
