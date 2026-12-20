"""Bind the daily Muse handoff to exact draft bytes. No publication authority."""
import hashlib
import json
import re
from zoneinfo import ZoneInfo

BRT = ZoneInfo("America/Sao_Paulo")


def digest(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def bind(row, fmt, date, source_bytes):
    """Call only after checking the original Politizei export and adapting its text."""
    if not source_bytes.strip() or fmt not in ("carousel", "reel") or "politizei" in row:
        raise ValueError("invalid Politizei handoff")
    provenance = dict(editor="Muse", space="Politizei", date=date.isoformat(),
                      format=fmt, source_sha256=hashlib.sha256(source_bytes).hexdigest())
    return {**row, "politizei": {**provenance, "binding": digest([provenance, row])}}


def current(row, fmt, now):
    if not isinstance(row, dict):
        return False
    data = dict(row)
    meta = data.pop("politizei", None)
    if not isinstance(meta, dict):
        return False
    source = meta.get("source_sha256")
    if not isinstance(source, str) or not re.fullmatch("[a-f0-9]{64}", source):
        return False
    expected = dict(editor="Muse", space="Politizei", date=now.astimezone(BRT).date().isoformat(),
                    format=fmt, source_sha256=source)
    if data.get("author") != "Muse" or data.get("publish_allowed") is not False:
        return False
    if fmt == "reel" and data.get("manuscript_origin") != "politizei":
        return False
    return meta == {**expected, "binding": digest([expected, data])}


def accepts(item, now):
    if item.get('muse_slug'):
        from .muse_release import valid
        return valid(item,now)
    if item.get("format") != "reel":
        from .carousel_guided import caption
        draft = item.get("guided_carousel")
        return current(draft, "carousel", now) and item.get("caption") == caption(item, draft)
    from .reel_editorial import build, load_docket
    for row in load_docket()["candidates"]:
        if current(row, "reel", now):
            try:
                plan = build(row, now)
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
            if all(item.get(k) == plan[k] for k in ("id", "version", "caption", "script_sha256")):
                return True
    return False


def exclusive():
    """The daily desk owns both copy and revisions, including on missing days."""
    return True


def intake(row, fmt, day, raw, now):
    """Validate an editorial adaptation; emit a private candidate, never approval."""
    if day != now.astimezone(BRT).date():
        raise ValueError("wrong editorial date")
    if row.get("author") != "Muse" or row.get("publish_allowed") is not False:
        raise ValueError("private Muse draft required")
    draft = bind(row, fmt, day, raw)
    if fmt == "reel":
        from .reel_editorial import build, GENERIC_SHOTS
        from .reel_social_caption import REVISION
        if (row.get("manuscript_origin") != "politizei" or not row["id"].startswith("politizei-")
                or row.get("alternatives") or row.get("caption_revision") != REVISION
                or not set(row["shot_kinds"]) <= GENERIC_SHOTS):
            raise ValueError("expected a single Politizei documentary manuscript")
        build(draft, now)
    else:
        from .engine import load
        from .carousel_guided import validate
        matches = [p for p in load("data/state.json")["pending"]
                   if (p["id"], p["version"]) == (row["id"], row["version"])]
        if len(matches) != 1:
            raise ValueError("missing or ambiguous source in pending")
        validate(matches[0], draft)
    return draft


def main():
    import argparse
    from datetime import date
    from pathlib import Path
    from .engine import now_local
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("format", choices=["reel", "carousel"])
    parser.add_argument("date", type=date.fromisoformat)
    parser.add_argument("export", type=Path)
    parser.add_argument("adaptation", type=Path)
    args = parser.parse_args()
    candidate = intake(json.loads(args.adaptation.read_text(encoding="utf-8")),
                       args.format, args.date, args.export.read_bytes(), now_local())
    print(json.dumps(candidate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
