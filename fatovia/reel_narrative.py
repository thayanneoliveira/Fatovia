"""Reel-specific editorial manuscripts, bound to documentary source revisions.

No carousel renderer, card copy, network service, or approval bypass.
A missing or stale manuscript is not eligible for rendering.
"""
import json
from pathlib import Path
from .reel_strategy import choose
REVISION="oral-story-v1"
MANIFEST=Path(__file__).resolve().parent.parent/"data/reel_narratives.json"
SOURCE_KEYS=("id","version","title","summary","stage","stage_date")
BEAT_COUNT=12

def validate(item,row):
    if not isinstance(row,dict) or any(k not in row or k not in item or row[k]!=item[k] for k in SOURCE_KEYS):
        raise ValueError("reel narrative source changed")
    anchors=row.get("anchors")
    if not isinstance(anchors,list) or not anchors or not all(isinstance(a,str) and a.strip() and a in item["summary"] for a in anchors):
        raise ValueError("reel narrative unanchored")
    for key in ("hook","proposal","conditional"):
        if not isinstance(row.get(key),str) or not row[key].strip() or len(row[key])>500:
            raise ValueError("reel narrative missing "+key)
    qs=row.get("questions")
    if not isinstance(qs,list) or len(qs)>2 or len(set(qs))!=len(qs) or not all(isinstance(q,str) and q.endswith("?") and 8<=len(q)<=200 for q in qs):
        raise ValueError("reel narrative questions")
    beats=row.get("beats")
    if not isinstance(beats,list) or len(beats)!=BEAT_COUNT or not all(isinstance(b,str) and b.strip()==b and 4<=len(b.split())<=45 and "\n" not in b and "\r" not in b for b in beats):
        raise ValueError("reel narrative beats")
    if beats[0]!=row["hook"] or len(set(beats))!=len(beats):
        raise ValueError("reel narrative hook or repetition")
    if not 90<=sum(len(b.split()) for b in beats)<=250:
        raise ValueError("reel narrative length")
    if not any(x in " ".join(beats).casefold() for x in ("ainda é uma proposta","ainda está em discussão","projeto ainda","ainda não é")):
        raise ValueError("reel narrative conditional status")
    banned=("o que está sendo proposto?","onde entra a política?","o que acompanhar?","na câmara dos deputados, o projeto trata deste tema.")
    if any(b.casefold() in banned for b in beats):
        raise ValueError("carousel heading in reel")
    return row

def narrative_for(item,manifest=None):
    bundle=json.loads(MANIFEST.read_text(encoding="utf-8")) if manifest is None else manifest
    if bundle.get("revision")!=REVISION:
        raise ValueError("reel narrative revision")
    rows=[r for r in bundle["items"] if r.get("id")==item.get("id") and r.get("version")==item.get("version")]
    if not rows:
        return None
    if len(rows)!=1:
        raise ValueError("duplicate reel narrative")
    row=rows[0]
    # Validate each authored variant against the exact same source before selection.
    validate(item,row)
    for alt in row.get("alternatives",[]):
        validate(item,{**row,**alt})
    return validate(item,choose(row))
