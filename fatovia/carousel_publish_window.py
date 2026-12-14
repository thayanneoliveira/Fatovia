"""Exact, single-use carousel pilot authorization. No network or side effects."""
import hashlib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

ENV = "FATOVIA_CAROUSEL_WINDOW"
STATE = "carousel_pilot_window"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def file_hash(path, root):
    base = Path(root).resolve()
    path = Path(path).resolve(strict=True)
    if not path.is_relative_to(base) or not path.is_file():
        raise ValueError("invalid manifest path")
    return sha(path.read_bytes())


def manifest(item):
    cards = item["cards"]
    if len(cards) != 7 or len(set(cards)) != 7 or any(not p.endswith(".jpg") for p in cards):
        raise ValueError("invalid carousel media")
    pilot = item["pilot_evidence"]
    return {
        "topic_id": item["topic_id"], "id": item["id"],
        "version": item["version"], "format": "carousel",
        "media": [{"path": p, "sha256": file_hash(p, "docs/media")} for p in cards],
        "caption_sha256": sha(item["caption"].encode("utf-8")),
        "dossier_sha256": file_hash(pilot["dossier_path"], "data/carousel-pilot"),
        "claims_sha256": file_hash(pilot["claims_path"], "data/carousel-pilot"),
        "brand_sha256": file_hash(pilot["brand_path"], "assets"),
    }


def live(window, now):
    try:
        start, end = (datetime.fromisoformat(window[k]) for k in ("not_before", "expires_at"))
        return (window["status"] == "open" and start.utcoffset() is not None
                and end.utcoffset() is not None and start <= now < end
                and end - start <= timedelta(minutes=25))
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        return False


def matches(window, item, now):
    try:
        if not live(window, now) or item.get("publication_mode") != "carousel_pilot":
            return False
        for k in ("topic_id", "id", "version"):
            if not isinstance(item[k], str) or not item[k] or window[k] != item[k]:
                return False
        if item.get("format", "carousel") != "carousel":
            return False
        actual = manifest(item)
        manifest_hash = digest(actual)
        if not re.fullmatch(r"[0-9a-f]{64}", window["manifest_sha256"]) or window["manifest_sha256"] != manifest_hash:
            return False
        receipt = window["independent_review"]
        checked = datetime.fromisoformat(receipt["checked_at"])
        author = item["author"]
        reviewer = receipt["reviewer"]
        return (receipt["decision"] == "approved" and receipt["blind_lot_passed"] is True
                and isinstance(author, str) and bool(author.strip())
                and isinstance(reviewer, str) and bool(reviewer.strip())
                and author.strip().casefold() != reviewer.strip().casefold()
                and checked.utcoffset() is not None and checked <= now
                and all(receipt[k] == actual[k] for k in ("dossier_sha256", "claims_sha256"))
                and receipt["manifest_sha256"] == manifest_hash)
    except (OSError, KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return False


def run_key(env):
    key = (env.get("GITHUB_RUN_ID", ""), env.get("GITHUB_RUN_ATTEMPT", ""))
    return ":".join(key) if all(v.isdigit() for v in key) else ""
