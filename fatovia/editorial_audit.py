"""Independent documentary review; never imports or invokes the Meta publisher."""
import copy
import hashlib
import json
import re
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from .engine import load, save, now_local, validate_candidate
from .evidence import sealed, fingerprint, verify_live
from .render import render
from .claim_matrix import build, digest

REPORT=Path("data/editorial_audit.json")
PAGE_ROOT="https://thayanneoliveira.github.io/Fatovia"
POLICY="documentary-template-v4-didactic"
MAX_BYTES=8_000_000


def sha(data):
    return hashlib.sha256(data).hexdigest()


def paths_for(item):
    ident=item["id"].replace(":","-")
    version=item["version"]
    from . import cnj_carousel_pilot as cnj
    known=cnj.identity(item) if cnj.is_cnj(item) else bool(re.fullmatch(r"(?:camara-[0-9]+|civic-(?:selic|ipca|emprego|energia))",ident))
    if not known or not re.fullmatch(r"[0-9a-f]{14}",version):
        raise ValueError("invalid_path_identity")
    from .didactic import REVISION
    from .premium_carousel import REVISION as PREMIUM
    revision=item.get("template_revision")
    from .carousel_guided import REVISION as GUIDED
    suffix="/"+revision if revision in (REVISION,PREMIUM,GUIDED) else ""
    return [f"docs/media/{ident}/{version}{suffix}/{i:02}.jpg" for i in range(1,8)]


def inspect_files(item):
    expected=paths_for(item)
    if item.get("cards")!=expected:
        raise ValueError("unexpected_card_paths")
    result=[]
    for path in expected:
        p=Path(path)
        if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX_BYTES:
            raise ValueError("invalid_card_file")
        if not p.resolve().is_relative_to(Path("docs/media").resolve()):
            raise ValueError("card_outside_media")
        data=p.read_bytes()
        if not data.startswith(b"\xff\xd8\xff"):
            raise ValueError("not_jpeg")
        result.append(sha(data))
    return result


def review(item,now,source_check=verify_live):
    row={"id":item.get("id"),"version":item.get("version"),"decision":"rejected",
         "checked_at":now.isoformat(),"policy":POLICY,"issues":[]}
    issues=row["issues"]
    if item.get("status")!="ready" or validate_candidate(item) or not sealed(item,now):
        issues.append("document_or_seal_invalid")
        return row
    if not source_check(item):
        issues.append("source_unavailable_or_changed")
        return row
    from .carousel_guided import REVISION as GUIDED, assessment, media_assessment
    guided=item.get("template_revision")==GUIDED
    if guided:
        try:semantic=assessment(item,item["guided_carousel"],now)
        except (ValueError,KeyError,TypeError):semantic="invalid_independent_review"
        if semantic!="semantic_approved":
            row.update(decision="pending_semantic_review" if semantic=="pending_independent_semantic_review" else "rejected",semantic_status=semantic,content_sha256=fingerprint(item))
            issues.append(semantic)
            return row
    try:
        matrix=build(item)
        actual=inspect_files(item)
        # Reconstruct the approved deterministic template from the verified document.
        # Never use arbitrary LLM narration in this approval path.
        with tempfile.TemporaryDirectory() as tmp:
            reconstructed=render(copy.deepcopy(item),tmp)
            expected=[sha(Path(p).read_bytes()) for p in reconstructed["cards"]]
        if item["caption"]!=reconstructed["caption"]:
            issues.append("caption_differs_from_template")
        if actual!=expected:
            issues.append("cards_differ_from_template")
        if not issues and guided:
            visual=media_assessment(item,actual,now)
            if visual!="visual_approved":
                row.update(decision="pending_visual_review" if visual=="pending_independent_visual_review" else "rejected",semantic_status="semantic_approved",visual_status=visual,content_sha256=fingerprint(item),card_sha256=actual)
                issues.append(visual)
                return row
            row["visual_status"]="visual_approved"
        if not issues:
            row.update(decision="approved_documentary_only",content_sha256=fingerprint(item),card_sha256=actual,
                       claim_matrix=matrix,claim_matrix_sha256=digest(matrix))
            if guided:row["semantic_status"]="semantic_approved"
            from .brand import approved_logo
            logo=approved_logo()
            if logo is not None:
                brand_policy=load("data/multiformat_experiment.json")
                row.update(logo_sha256=brand_policy["approved_logo"]["sha256"],closing_media_sha256=actual[-1])
    except Exception as exc:
        issues.append("render_or_file_check_"+type(exc).__name__)
    return row


def _approved_card_hashes(item,now,report=None):
    """One exact local hash snapshot, bound to both audit and guided visual review."""
    try:
        report=load(REPORT) if report is None else report
        if not isinstance(report,dict) or report.get("policy")!=POLICY:
            return None
        rows=[r for r in report["reviews"] if r.get("id")==item.get("id") and r.get("version")==item.get("version")]
        if len(rows)!=1:
            return None
        row=rows[0]
        checked=datetime.fromisoformat(row["checked_at"])
        if (row["decision"]!="approved_documentary_only" or row.get("policy")!=POLICY
                or row.get("issues") or checked>now or row["content_sha256"]!=fingerprint(item)):
            return None
        from .carousel_guided import REVISION as GUIDED, assessment, media_assessment
        guided=item.get("template_revision")==GUIDED
        if guided and (row.get("semantic_status")!="semantic_approved"
                       or assessment(item,item["guided_carousel"],now)!="semantic_approved"
                       or row.get("visual_status")!="visual_approved"):
            return None
        actual=inspect_files(item)
        if row["card_sha256"]!=actual or (guided and media_assessment(item,actual,now)!="visual_approved"):
            return None
        if row["claim_matrix"]!=build(item) or row["claim_matrix_sha256"]!=digest(row["claim_matrix"]):
            return None
        return actual
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        return None


def approved(item,now,report=None):
    return _approved_card_hashes(item,now,report) is not None


def verify_hosted(item,now,session=None):
    # Fetch the public bytes independently; compare with the same local snapshot
    # that satisfied both approval ledgers, without rehashing local files.
    hashes=_approved_card_hashes(item,now)
    if hashes is None:
        return False
    import requests
    session=session or requests.Session()
    try:
        for path,expected in zip(paths_for(item),hashes):
            url=PAGE_ROOT+"/"+quote(path.removeprefix("docs/"),safe="/")
            with session.get(url,stream=True,timeout=(5,15),allow_redirects=False) as response:
                if response.status_code!=200 or "image/jpeg" not in response.headers.get("content-type","").lower():
                    return False
                digest=hashlib.sha256()
                size=0
                for chunk in response.iter_content(65536):
                    size+=len(chunk)
                    if size>MAX_BYTES:
                        return False
                    digest.update(chunk)
                if digest.hexdigest()!=expected:
                    return False
        return True
    except Exception:
        return False


def main():
    now=now_local()
    state=load("data/state.json")
    rows=[review(item,now) for item in state.get("pending",[])[:8]]
    report={"policy":POLICY,"generated_at":now.isoformat(),"reviews":rows,
            "limitations":"Legacy templates receive documentary-only review. Guided-carousel-v2 additionally requires independently bound semantic and actual visual review; mechanical reconstruction is not semantic approval."}
    save(REPORT,report)
    print(json.dumps({"reviewed":len(rows),"approved":sum(r["decision"]=="approved_documentary_only" for r in rows),
                      "rejected":sum(r["decision"]=="rejected" for r in rows),
                      "reasons":[{"id":r["id"],"issues":r["issues"]} for r in rows if r["issues"]]},ensure_ascii=False))


if __name__=="__main__":
    main()
