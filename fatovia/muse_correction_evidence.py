"""Exact negative evidence permits a correction, never approval or publication."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import json,re
from .muse_proof_index import checked_record
HASH=re.compile(r"[a-f0-9]{64}\Z")
SLUG=re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
TZ=ZoneInfo("America/Sao_Paulo")

def permits_correction(root, row, rejected_manifest):
    """The independent opinion stays immutable; a verified full-video Muse
    rejection can also permit replacing just the affected Reel."""
    try:
        day,slug=row["day"],row["slug"]
        if not SLUG.fullmatch(slug) or not HASH.fullmatch(rejected_manifest):return False
        if datetime.fromisoformat(day).date().isoformat()!=day:return False
        review_path=Path(root,"data/muse_reviews",day,slug+".json")
        try:
            review=json.loads(review_path.read_bytes())
        except FileNotFoundError:
            review=None
        if review is not None:
            if review["manifest_sha256"]!=rejected_manifest:return False
            if review["decision"] in ("rejected","needs_fixes"):return True
            if review["decision"]!="approved" or review["reviewer"] not in ("fatovia_supervisor","independent_media_auditor"):return False
        proof=checked_record(root,row)
        if not proof or proof["manifest_sha256"]!=rejected_manifest:return False
        if review is not None:
            if row["format"]!="reel" or proof["run_id"]!=review["run_id"]:return False
        else:
            # A genuine failed source attempt is not a verdict. An identified
            # documentary failure can reopen only a private carousel; a Reel
            # also needs the exact full-video Muse rejection below.
            retry=json.loads(Path(root,"data/muse_audit_retries",day,slug+".json").read_bytes())
            failed_at=datetime.fromisoformat(retry["recorded_at"])
            if not (retry["schema"]==1 and retry["day"]==day and retry["slug"]==slug
                    and retry["manifest_sha256"]==rejected_manifest
                    and retry["publish_allowed"] is False and type(retry["attempt"]) is int and retry["attempt"]>0
                    and failed_at.tzinfo and failed_at.astimezone(TZ).date().isoformat()==day
                    and failed_at<=datetime.now(TZ)):return False
            if (retry["failure_kind"]=="document" and retry["limit"]=="source_unverified"
                    and retry["reason"] in ("source unavailable","source check","official alternative identity")
                    and retry["source_url"] in [row["source"]]+row.get("additional",[])
                    and type(retry["audit_run"]) is int and retry["audit_run"]>0):
                if row["format"]=="carousel":return True
                # The Reel still needs the full-video Muse critique below.
            elif not (retry["failure_kind"]=="source" and retry["limit"]=="source_unavailable"):
                return False
        if row["format"]!="reel":return False
        critique=json.loads(Path(root,"data/muse_creative_reviews",day,slug+".json").read_bytes())
        when=datetime.fromisoformat(critique["checked_at"])
        blockers=critique["material_blockers"]
        return (critique.get("schema")==1 and critique.get("reviewer")=="Muse"
                and critique.get("scope")=="complete_mp4" and critique.get("decision")=="revise"
                and critique.get("manifest_sha256")==rejected_manifest
                and critique.get("video_sha256")==proof["media_sha256"][0]
                and len(str(critique.get("observations","")).strip())>=40
                and isinstance(blockers,list) and bool(blockers)
                and all(isinstance(b,str) and len(b.strip())>=12 for b in blockers)
                and when.tzinfo is not None and when.astimezone(TZ).date().isoformat()==day
                and when<=datetime.now(TZ))
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return False
