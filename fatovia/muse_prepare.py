"""Deterministic private preparation of a structured Muse edition.

Never authors facts or grants approval. Initial preparation and authenticated
corrections preserve every unrelated row; the independent reviewer owns facts.
"""
import argparse
import hashlib
import os
import tempfile
from datetime import date
import json
from pathlib import Path
import re
from .muse_edition import parse
from .muse_correction_evidence import permits_correction
from .muse_pilot import scene_path

BLOCK = re.compile(r"(?m)^\*\*Dossiê técnico JSON\*\*\s*\n```json\s*\n(.*?)\n```[ \t]*$", re.S)
FIELDS = {"slug", "section", "reference", "source", "claims", "additional", "problems"}
SLUG = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
from .muse_source_identity import official

def no_duplicates(pairs):
    out = {}
    for k,v in pairs:
        if k in out:
            raise ValueError("duplicate property")
        out[k] = v
    return out

def safe_text(v, limit=300):
    return isinstance(v, str) and 0 < len(v.strip()) <= limit and not any(ord(c)<32 for c in v)

def official_url(v, primary=False):
    return safe_text(v, 2000) and official(v)

def clean_punctuation(t):
    # Only punctuation and the Markdown formatting already handled by renderer.
    t=re.sub(r"(?<=\d)[—–](?=\d)", "-", t)
    return re.sub(r" *[—–] *", ", ", re.sub(r" +[—–] +(?=(?:e|ou|nem|para)\b)", " ", t))

def issue_for(raw, day, root, *, recompile_reel_slug=None):
    p = parse(raw, day)
    multi = sum(r["format"]=="reel" for r in p["pieces"])>1
    seen = set()
    found = False
    for i, row in enumerate(p["pieces"], 1):
        matches = BLOCK.findall(row["notes"])
        found |= bool(matches)
        fallback = f"Peca{i}"
        # Stable, safe identity even for malformed input; affected row only.
        md = dict(slug=fallback, section="Política no cotidiano", reference=day.isoformat(),
                  source="", claims=[], additional=[], problems=[])
        err = None
        proposed_visual = None
        if len(matches) == 1:
            try:
                candidate = json.loads(matches[0], object_pairs_hook=no_duplicates)
                if not isinstance(candidate, dict) or not FIELDS<=set(candidate)<=FIELDS|{"notes","visual_plan"}:
                    raise ValueError("fields")
                if not isinstance(candidate["slug"], str) or not SLUG.fullmatch(candidate["slug"]):
                    raise ValueError("slug")
                if not safe_text(candidate["section"],100) or not safe_text(candidate["reference"],160):
                    raise ValueError("section/reference")
                if not isinstance(candidate["problems"],list) or not all(safe_text(v,1200) for v in candidate["problems"]):
                    raise ValueError("problems")
                if not isinstance(candidate["additional"],list) or not all(official_url(v) for v in candidate["additional"]):
                    raise ValueError("additional sources")
                if not isinstance(candidate["claims"],list) or not all(
                    isinstance(c,list) and len(c)==2 and safe_text(c[0],120) and safe_text(c[1],1000)
                    for c in candidate["claims"]):
                    raise ValueError("claims")
                if not isinstance(candidate["source"],str) or (candidate["source"] and not official_url(candidate["source"],primary=True)):
                    raise ValueError("primary source not supported")
                if (not candidate["source"] or not candidate["claims"]) and not candidate["problems"]:
                    raise ValueError("missing source/claims")
                if "notes" in candidate and (not isinstance(candidate["notes"],list) or not all(safe_text(v,1200) for v in candidate["notes"])):
                    raise ValueError("notes")
                if "visual_plan" in candidate and row["format"]!="reel":
                    raise ValueError("visual plan on non-Reel")
                proposed_visual = candidate.get("visual_plan")
                md = {k:v for k,v in candidate.items() if k not in ("notes","visual_plan")}
                if "notes" in candidate:row["follow_up_notes"]=candidate["notes"]
            except (ValueError, TypeError, KeyError) as exc:
                err = f"dossie_invalido: {exc}"
        else:
            err = "dossie_ausente_ou_duplicado"
        if md["slug"].casefold() in seen:
            md = dict(md, slug=fallback)
            err = "slug_duplicado"
        # A supplied slug may collide with a fallback. Resolve uniquely without
        # allowing the malformed row into the proof pipeline.
        while md["slug"].casefold() in seen:
            md["slug"] += "_"
        seen.add(md["slug"].casefold())
        problems = list(row["problems"]) + list(md["problems"])
        if err:
            problems.append(err)
        row.update({k:v for k,v in md.items() if k!="problems"})
        row.update(origin=p["source_sha256"], day=day.isoformat(), publish_allowed=False, problems=problems)
        row["caption"] = clean_punctuation(row["caption"])
        ident = ("reel:" if row["format"]=="reel" else "")+"politizei-"+row["day"]+"-"+row["slug"].lower()
        if not 50<=len(row["caption"].strip()+"\n\nID editorial: "+ident+"/"+"0"*14)<=2200:
            problems.append("legenda_excede_limite_com_identificador")
        if row["format"]=="carousel":
            row["cards"]=[clean_punctuation(re.sub(r"^\*\*(.*?)\*\*",r"\1",x)) for x in row["cards"]]
            if len(row["cards"])==7 and not re.search(r"(?is)\bSalve para .+?\bCompartilhe com .+",row["cards"][6]):
                problems.append("CTA_final_precisa_ajuste_Muse")
        else:
            row["script"]=clean_punctuation(row["script"])
            # No substitute for an original visual plan. Do not start a paid
            # or quota-consuming voice call for a Reel awaiting its scene plan.
            planfile=scene_path(root,day,row["slug"],multi)
            try:
                import hashlib
                if recompile_reel_slug==row["slug"] and proposed_visual is not None:
                    from .muse_visual_plan import compile_author_plan
                    plan=compile_author_plan(proposed_visual,row["script"])
                    if multi:p.setdefault("generated_scene_plans",{})[row["slug"]]=plan
                    if not multi:p["generated_scene_plan"]=plan
                elif planfile.exists():
                    plan=json.loads(planfile.read_bytes())
                elif proposed_visual is not None:
                    from .muse_visual_plan import compile_author_plan
                    plan=compile_author_plan(proposed_visual,row["script"])
                    if multi:p.setdefault("generated_scene_plans",{})[row["slug"]]=plan
                    if not multi:p["generated_scene_plan"]=plan
                else:
                    raise ValueError("visual plan missing")
                scene=Path(root,"production/politizei","scene_"+day.isoformat().replace("-","_")+".py")
                if plan.get("renderer")=="hybrid-2d":
                    from .muse_visual_plan import validate
                    validate(plan,row["script"])
                elif plan["script_sha256"]!=hashlib.sha256(row["script"].encode()).hexdigest() or plan.get("renderer")!="edition-3d" or not scene.is_file():
                    raise ValueError("plan mismatch")
            except (OSError,ValueError,KeyError,TypeError,ImportError):
                problems.append("plano_visual_pendente_produtor")
    return p if found else None

def authenticated_corrections(root, day):
    """Only durable, exact receipts written by the trusted intake adapter."""
    for path in Path(root, "data/muse_feedback", str(day)).glob("mail-*.json"):
        try:
            r=json.loads(path.read_bytes())
            key=r["idempotency_key"]
            if (r["schema_version"]!=1 or r["tipo"]!="correcao" or r["state"]!="applied"
                or r["edicao"]!=str(day) or r["transport"] not in ("pull","mail")
                or not isinstance(key,str) or path.stem!="mail-"+hashlib.sha256(key.encode()).hexdigest()
                or not SLUG.fullmatch(r["slug"])
                or not all(re.fullmatch(r"[0-9a-f]{64}",r[k]) for k in
                    ("origem_sha256","result_sha256","conteudo_sha256","manifesto_reprovado_sha256"))
                or not re.fullmatch(r"[0-9a-f]{64}",r.get("applied_to_sha256",r["origem_sha256"]))
                or r.get("applied_to_sha256",r["origem_sha256"])==r["result_sha256"]):
                continue
            yield r
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            continue

def correction_lineage(root, day, slug, origin, current):
    """Return only authenticated intervening corrections to other pieces."""
    if origin==current: return []
    receipts=list(authenticated_corrections(root,day))
    seen=set();chain=[]
    while current!=origin:
        if current in seen: return None
        seen.add(current)
        matches=[r for r in receipts if r["result_sha256"]==current]
        if len(matches)!=1 or matches[0]["slug"]==slug: return None
        receipt=matches[0];chain.append(receipt)
        current=receipt.get("applied_to_sha256",receipt["origem_sha256"])
    return chain

def unchanged_origin(root, day, slug, origin, current):
    return correction_lineage(root,day,slug,origin,current) is not None

def prepare_correction(root,day,src,out,raw):
    prior_bytes=out.read_bytes()
    old=json.loads(prior_bytes)
    current=hashlib.sha256(raw).hexdigest()
    if old["source_sha256"]==current:
        return {"status":"preserved_existing_issue"}
    matches=[r for r in authenticated_corrections(root,day)
             if r.get("applied_to_sha256",r["origem_sha256"])==old["source_sha256"] and r["result_sha256"]==current]
    if len(matches)!=1:
        return {"status":"stale_issue_without_authenticated_correction"}
    receipt=matches[0]; slug=receipt["slug"]
    prior=[r for r in old["pieces"] if r["slug"]==slug]
    if len(prior)!=1 or not permits_correction(root,prior[0],receipt["manifesto_reprovado_sha256"]):
        return {"status":"correction_review_mismatch","slug":slug}
    scene_file=scene_path(root,day,slug,sum(r["format"]=="reel" for r in old["pieces"])>1)
    prior_scene=scene_file.read_bytes() if scene_file.exists() else None
    fresh=issue_for(raw,day,root,recompile_reel_slug=slug if prior[0]["format"]=="reel" else None)
    if fresh is None: return {"status":"missing_structured_dossier"}
    # The authenticated target slug and format identify the piece, not an
    # editable factual headline. Every sibling retains its exact prior name.
    def identities(doc): return [(r["slug"],None if r["slug"]==slug else r["name"],r["format"]) for r in doc["pieces"]]
    if (old.get("date")!=str(day) or old.get("author")!="Muse" or old.get("publish_allowed") is not False
        or fresh["context"]!=old["context"] or identities(fresh)!=identities(old)
        or sum(r["slug"]==slug for r in old["pieces"])!=1):
        return {"status":"correction_issue_identity_mismatch","slug":slug}
    row=next(r for r in fresh["pieces"] if r["slug"]==slug)
    generated=fresh.pop("generated_scene_plan",None)
    generated=fresh.pop("generated_scene_plans",{}).get(slug,generated)
    # Keep all unrelated row origins, proof hashes, editorial repairs and media.
    # A changed scenario is never promoted from a stale plan.
    old["pieces"]=[row if r["slug"]==slug else r for r in old["pieces"]]
    old["source_sha256"]=current
    data=(json.dumps(old,ensure_ascii=False,indent=2)+"\n").encode()
    with tempfile.NamedTemporaryFile(dir=out.parent,delete=False) as f:
        f.write(data); temp=Path(f.name)
    try:
        if (out.read_bytes()!=prior_bytes or src.read_bytes()!=raw
            or (scene_file.read_bytes() if scene_file.exists() else None)!=prior_scene):
            return {"status":"concurrent_correction_preserved"}
        if generated is not None and row["format"]=="reel" and not row["problems"]:
            scene_file.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=scene_file.parent,delete=False) as f:
                f.write((json.dumps(generated,ensure_ascii=False,indent=2)+"\n").encode()); new_scene=Path(f.name)
            try:os.replace(new_scene,scene_file)
            finally:new_scene.unlink(missing_ok=True)
        os.replace(temp,out)
    finally:
        temp.unlink(missing_ok=True)
    return {"status":"prepared","day":str(day),"source_sha256":current,
            "ready":[] if row["problems"] else [slug],
            "blocked":{slug:row["problems"]} if row["problems"] else {},
            "only_slug":slug if row["format"]=="carousel" else ""}

def parser_placeholder(i,row,current):
    """A parser-only placeholder eligible for deterministic re-preparation."""
    allowed={"dossie_invalido: section/reference","dossie_invalido: primary source not supported",
             "dossie_invalido: additional sources","plano_visual_pendente_produtor"}
    problems=set(row["problems"])
    return (row["slug"]==f"Peca{i}" and not row.get("source") and not row.get("claims")
        and problems and problems<=allowed and any(p.startswith("dossie_invalido:") for p in problems)
        and row.get("origin")==current and row.get("publish_allowed") is False)


def recover_unprepared(root,day,src,out,raw):
    """Retry parser-only placeholders on unchanged authenticated source.

    Never re-open a real prepared row, proof, opinion, or an authored repair.
    The new parser must validate the replacement before it enters the private
    production queue; nothing here grants a factual or publication verdict.
    """
    prior_bytes=out.read_bytes()
    old=json.loads(prior_bytes)
    current=hashlib.sha256(raw).hexdigest()
    if (old.get("source_sha256")!=current or old.get("date")!=str(day)
        or old.get("author")!="Muse" or old.get("publish_allowed") is not False):
        return None
    if not any(parser_placeholder(i,row,current) for i,row in enumerate(old["pieces"],1)):
        return None
    fresh=issue_for(raw,day,root)
    if fresh is None:return None
    generated=fresh.pop("generated_scene_plan",None)
    generated_many=fresh.pop("generated_scene_plans",{})
    if (old.get("context")!=fresh["context"] or
        [(r["name"],r["format"]) for r in old["pieces"]]!=
        [(r["name"],r["format"]) for r in fresh["pieces"]]):
        return None
    candidates=[]; taken={r["slug"] for r in old["pieces"]}
    for i,(previous,new) in enumerate(zip(old["pieces"],fresh["pieces"]),1):
        if (not parser_placeholder(i,previous,current) or new["problems"] or new["slug"] in taken):
            continue
        if any(Path(root,"data",kind,str(day),slug+".json").exists()
               for kind in ("muse_proofs","muse_reviews","muse_ready")
               for slug in (previous["slug"],new["slug"])):
            continue
        if new["format"]=="reel" and generated is None and new["slug"] not in generated_many:
            continue
        candidates.append((i-1,new));taken.add(new["slug"])
    if not candidates:return None
    if out.read_bytes()!=prior_bytes or src.read_bytes()!=raw:
        return {"status":"concurrent_preparation_preserved"}
    for _,new in candidates:
        if new["format"]!="reel":continue
        multi=sum(r["format"]=="reel" for r in old["pieces"])>1
        generated=generated_many.get(new["slug"],generated)
        scene=scene_path(root,day,new["slug"],multi)
        scene.parent.mkdir(parents=True,exist_ok=True)
        try:
            with scene.open("x",encoding="utf-8") as f:
                json.dump(generated,f,ensure_ascii=False,indent=2);f.write("\n")
        except FileExistsError:
            if json.loads(scene.read_text())!=generated:
                return {"status":"concurrent_visual_plan_preserved"}
    for i,new in candidates: old["pieces"][i]=new
    with tempfile.NamedTemporaryFile(dir=out.parent,delete=False) as f:
        f.write((json.dumps(old,ensure_ascii=False,indent=2)+"\n").encode());temp=Path(f.name)
    try:
        if out.read_bytes()!=prior_bytes or src.read_bytes()!=raw:
            return {"status":"concurrent_preparation_preserved"}
        os.replace(temp,out)
    finally:
        temp.unlink(missing_ok=True)
    return {"status":"prepared","day":str(day),"source_sha256":current,
            "ready":[row["slug"] for _,row in candidates],
            "blocked":{row["slug"]:row["problems"] for row in old["pieces"] if row["problems"]}}

def prepare(root, day):
    root=Path(root)
    src=root/"intake/politizei"/(day.isoformat()+".md")
    out=root/"production/politizei/issues"/(day.isoformat()+".json")
    if not src.is_file(): return {"status":"missing_intake"}
    raw=src.read_bytes()
    if out.exists():
        recovered=recover_unprepared(root,day,src,out,raw)
        return recovered if recovered is not None else prepare_correction(root,day,src,out,raw)
    doc=issue_for(raw,day,root)
    if doc is None: return {"status":"missing_structured_dossier"}
    generated=doc.pop("generated_scene_plan",None)
    generated_many=doc.pop("generated_scene_plans",{})
    for slug,generated in ({None:generated} if generated is not None else generated_many).items():
        scene_file=scene_path(root,day,slug or "legacy",slug is not None)
        scene_file.parent.mkdir(parents=True,exist_ok=True)
        try:
            with scene_file.open("x",encoding="utf-8") as f:
                json.dump(generated,f,ensure_ascii=False,indent=2);f.write("\n")
        except FileExistsError:
            if json.loads(scene_file.read_text())!=generated:
                raise ValueError("concurrent different visual plan; preserve existing")
    out.parent.mkdir(parents=True,exist_ok=True)
    # Never overwrite an issue prepared concurrently by the existing author.
    with out.open("x",encoding="utf-8") as f:
        json.dump(doc,f,ensure_ascii=False,indent=2); f.write("\n")
    return {"status":"prepared", "day":day.isoformat(),"source_sha256":doc["source_sha256"],
            "ready":[r["slug"] for r in doc["pieces"] if not r["problems"]],
            "blocked":{r["slug"]:r["problems"] for r in doc["pieces"] if r["problems"]}}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("day",type=date.fromisoformat)
    print(json.dumps(prepare(Path("."),parser.parse_args().day),ensure_ascii=False))
