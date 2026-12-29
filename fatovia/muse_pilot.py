"""Temporary, owner-authorized learning pilot (no scheduling or review authority)."""
from datetime import date
from pathlib import Path
import json, re

DEFAULT = {"reel": 1, "carousel": 4}
PILOT = {"reel": 2, "carousel": 2}
CONFIG = "data/muse_learning_pilot.json"

def pilot_active(day, root="."):
    """Fail closed: exact three days and explicit zero-cost pilot approval."""
    try:
        p = json.loads(Path(root, CONFIG).read_bytes())
        start, end = map(date.fromisoformat, (p["start"], p["end"]))
        day = date.fromisoformat(str(day))
        return (p["status"] == "active" and p["daily_caps"] == PILOT
                and p["max_spend_brl"] == 0 and p["owner_authorized"] is True
                and (end - start).days == 2 and start <= day <= end)
    except (OSError, ValueError, KeyError, TypeError):
        return False

def scene_path(root, day, slug, multi=False):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", slug): raise ValueError("slug")
    folder = Path(root, "production/politizei/scenes")
    return folder / str(day) / (slug + ".json") if multi else folder / (str(day) + ".json")

def reel_row(packet, slug=""):
    reels = [r for r in packet["pieces"] if r["format"] == "reel"]
    selected = [r for r in reels if r["slug"] == slug] if slug else reels
    if len(selected) != 1: raise ValueError("exact Reel slug required")
    return selected[0]

def pilot_edition(day, root="."):
    """Only a deliberately received 2+2 issue changes publication caps."""
    if not pilot_active(day,root): return False
    try:
        packet=json.loads(Path(root,"production/politizei/issues",str(day)+".json").read_bytes())
        rows=packet["pieces"]
        return (packet["date"]==str(day) and packet["author"]=="Muse"
                and packet["publish_allowed"] is False
                and len(rows)==4 and all(r["day"]==str(day) for r in rows)
                and len({r["slug"].casefold() for r in rows})==4
                and sum(r["format"]=="reel" for r in rows)==2
                and sum(r["format"]=="carousel" for r in rows)==2)
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        return False
