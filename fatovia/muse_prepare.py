"""Deterministic private preparation of a structured Muse edition.

Never authors facts, grants approval, or replaces an already prepared edition.
Only the exact initial input is converted; the independent reviewer owns facts.
"""
import argparse
from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import urlparse
from .muse_edition import parse

BLOCK = re.compile(r"(?m)^\*\*Dossiê técnico JSON\*\*\s*\n```json\s*\n(.*?)\n```[ \t]*$", re.S)
FIELDS = {"slug", "section", "reference", "source", "claims", "additional", "problems"}
SLUG = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
# Primary-source hosts already accepted by muse_sources. Additional official
# sources may be read by the independent reviewer, never by this parser.
HOSTS = {"www.camara.leg.br", "www12.senado.leg.br", "www25.senado.leg.br",
         "www.gov.br", "noticias.stf.jus.br", "www.planalto.gov.br",
         "www.agenciabrasilia.df.gov.br", "www.congressonacional.leg.br"}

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
    if not safe_text(v, 2000):
        return False
    u = urlparse(v)
    host = u.hostname or ""
    allowed = host in HOSTS or (host=="agenciagov.ebc.com.br" and u.path.startswith("/noticias/")) or (host=="www.ipea.gov.br" and u.path=="/portal/publicacao-item")
    return u.scheme == "https" and allowed and u.netloc == host and u.path.startswith("/") and not u.fragment

def clean_punctuation(t):
    # Only punctuation and the Markdown formatting already handled by renderer.
    t=re.sub(r"(?<=\d)[—–](?=\d)", "-", t)
    return re.sub(r" *[—–] *", ", ", re.sub(r" +[—–] +(?=(?:e|ou|nem|para)\b)", " ", t))

def issue_for(raw, day, root):
    p = parse(raw, day)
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
                if not all(safe_text(candidate[k],100) for k in ("section","reference")):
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
            planfile=Path(root,"production/politizei/scenes",day.isoformat()+".json")
            try:
                import hashlib
                if planfile.exists():
                    plan=json.loads(planfile.read_bytes())
                elif proposed_visual is not None:
                    from .muse_visual_plan import compile_author_plan
                    plan=compile_author_plan(proposed_visual,row["script"])
                    p["generated_scene_plan"]=plan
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

def prepare(root, day):
    root=Path(root)
    src=root/"intake/politizei"/(day.isoformat()+".md")
    out=root/"production/politizei/issues"/(day.isoformat()+".json")
    if not src.is_file(): return {"status":"missing_intake"}
    if out.exists(): return {"status":"preserved_existing_issue"}
    doc=issue_for(src.read_bytes(),day,root)
    if doc is None: return {"status":"missing_structured_dossier"}
    generated=doc.pop("generated_scene_plan",None)
    if generated is not None:
        scene_file=root/"production/politizei/scenes"/(day.isoformat()+".json")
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
