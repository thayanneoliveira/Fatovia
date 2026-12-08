"""Reject any Pages MP4 that isn't exactly the owner's approved source or a
verified stream-identical rewrap of it. No Instagram actions.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from promote_maria_upload import INPUT, ORIGIN_SHA, APPROVED_SHA, check_media, digest

ROOT=Path(__file__).resolve().parents[1]
POLICY=ROOT/"data/multiformat_experiment.json"
VIDEO=ROOT/"docs/media/reels/FatoVia_Maria_Reel_Revisado.mp4"

# Historical sealed remux and its receipt; never a general bypass for new media.
ARCHIVED_MP4_SHA = "f6148c6aef61b768dd28f2f4d35551cf6752e62cc9290a9b15d8d5e786916220"
ARCHIVED_MP4_SIZE = 18725140
ARCHIVED_PROOF_RUN = 44910150851
ARCHIVED_PUBLIC_URL = "https://thayanneoliveira.github.io/Fatovia/media/reels/FatoVia_Maria_Reel_Revisado.mp4"


def can_reuse_historical_proof(override, mp4=VIDEO, source=INPUT, fingerprint=digest):
    try:
        approval=override["owner_approval"]
        hosted=override["hosted_media"]
        receipt=hosted["public_verification"]
        return (approval["decision"]=="approved_for_publication"
                and approval["sha256"]==APPROVED_SHA and approval["filename"]==VIDEO.name
                and hosted["status"]=="verified_stream_identical_remux_hosted"
                and hosted["path"]==VIDEO.relative_to(ROOT).as_posix()
                and hosted["public_url"]==ARCHIVED_PUBLIC_URL
                and hosted["original_approved_sha256"]==APPROVED_SHA
                and hosted["source_mov_sha256"]==ORIGIN_SHA
                and hosted["sha256"]==receipt["downloaded_sha256"]==ARCHIVED_MP4_SHA
                and hosted["bytes"]==receipt["downloaded_size"]==ARCHIVED_MP4_SIZE
                and receipt["run_id"]==ARCHIVED_PROOF_RUN and receipt["http_status"]==200
                and receipt["content_type"]=="video/mp4"
                and mp4.is_file() and not mp4.is_symlink() and mp4.stat().st_size==ARCHIVED_MP4_SIZE
                and fingerprint(mp4)==ARCHIVED_MP4_SHA
                and source.is_file() and not source.is_symlink() and fingerprint(source)==ORIGIN_SHA)
    except (OSError, KeyError, TypeError):
        return False


def run():
    p=json.loads(POLICY.read_text(encoding="utf-8"))
    approval=p["reel_editorial_override"]["owner_approval"]
    if approval["decision"]!="approved_for_publication" or approval["sha256"]!=APPROVED_SHA or VIDEO.name!=approval["filename"]:
        raise RuntimeError("Owner approval mismatch")
    if not VIDEO.exists():
        print("MARIA_REEL_ABSENT: carrossel Pages site unaffected")
        return "not_uploaded"
    if VIDEO.is_symlink() or not VIDEO.is_file():
        raise RuntimeError("Untrusted video path")
    actual=digest(VIDEO)
    size=VIDEO.stat().st_size
    if actual==approval["sha256"] and size==approval["bytes"]:
        check_media(VIDEO,approval)
        state="APPROVED_ORIGINAL_BYTES"
    else:
        hosted=p["reel_editorial_override"]["hosted_media"]
        checks=(
            hosted["status"] in ("verified_stream_identical_remux_pending_http","verified_stream_identical_remux_hosted"),
            hosted["path"]==VIDEO.relative_to(ROOT).as_posix(),
            hosted["sha256"]==actual and hosted["bytes"]==size,
            hosted["source_mov_sha256"]==ORIGIN_SHA,
            hosted["original_approved_sha256"]==APPROVED_SHA,
            INPUT.is_file() and not INPUT.is_symlink() and digest(INPUT)==ORIGIN_SHA,
        )
        if not all(checks):raise RuntimeError("Remux provenance or exact bytes mismatch")
        check_media(INPUT,approval)
        check_media(VIDEO,approval)
        state="STREAM_IDENTICAL_MP4_REWRAP"
    print(json.dumps({"status":state,"sha256":actual,"bytes":size,
      "path":VIDEO.relative_to(ROOT).as_posix(),
      "note":"Pages pre-deployment verification; Instagram publishing is separate"},ensure_ascii=False))
    return "ready"

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--reuse-historical-proof", action="store_true")
    args=parser.parse_args()
    try:
        if args.reuse_historical_proof:
            policy=json.loads(POLICY.read_text(encoding="utf-8"))
            if not can_reuse_historical_proof(policy.get("reel_editorial_override",{})):
                raise SystemExit(3)  # Request the full original verification path.
            print("UNCHANGED_HISTORICAL_MP4_AND_EXACT_RECEIPT")
        else:
            run()
    except Exception as exc:
        print(type(exc).__name__+": "+str(exc),file=sys.stderr)
        raise SystemExit(1)
