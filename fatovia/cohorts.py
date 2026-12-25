"""Collect comparable 24h/72h samples from account-owned media.
Unavailable optional metrics stay null; existing cohort rules are unchanged.
"""
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path
from statistics import median
import json
import os
import re
import requests
from .engine import daily_limit, preferred_hours

BASE = "https://graph.instagram.com/v25.0/"
METRICS = ("reach", "saved", "shares", "views")
# Documented Instagram Media Insights (not Facebook Page Video Insights).
# These are independent optional metrics: a rejection or empty result for one
# does not invalidate the other, or the established reach/save/share cohort.
# https://developers.facebook.com/documentation/instagram-platform/reference/instagram-media/insights
REEL_METRICS = ("ig_reels_avg_watch_time", "reels_skip_rate")
WINDOWS = ((24, 24, 31), (72, 72, 79))


def age_bucket(hours):
    return next((label for label, low, high in WINDOWS if low <= hours < high), None)


def number(value):
    return type(value) in (int, float) and isfinite(value) and value >= 0


def extract(payload, name):
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        return None
    for item in payload["data"]:
        if not isinstance(item, dict) or item.get("name") != name:
            continue
        values = item.get("values")
        if isinstance(values, list) and values and isinstance(values[0], dict):
            value = values[0].get("value")
        else:
            total = item.get("total_value")
            value = total.get("value") if isinstance(total, dict) else None
        if number(value):
            # Preserve fractional percentages and watch time exactly as the API
            # returns them. Counts must be integral, never silently truncated.
            if name in REEL_METRICS:
                return value if name != "reels_skip_rate" or value <= 100 else None
            return int(value) if value == int(value) else None
    return None


def media_format(media, post):
    """Only query Reel-only fields for media whose format can be established."""
    kind = media.get("media_type")
    if kind == "CAROUSEL_ALBUM":
        return "carousel"
    if kind == "REELS" or (kind == "VIDEO" and post.get("format") == "reel"):
        return "reel"
    permalink = media.get("permalink")
    if kind == "VIDEO" and isinstance(permalink, str) and re.fullmatch(
        r"https://(?:www\.)?instagram\.com/reel/[A-Za-z0-9_-]+/?", permalink
    ):
        return "reel"
    return None


def reviewed_duration(post, root=Path(".")):
    """Reuse the exact published manifest's approved measured duration; no new GET."""
    ident = post.get("id")
    if not isinstance(ident, str):
        return None
    match = re.fullmatch(r"reel:politizei-(\d{4}-\d{2}-\d{2})-([a-zA-Z0-9_-]+)", ident or "")
    evidence = post.get("evidence_sha256")
    if not match or not isinstance(evidence, str) or not re.fullmatch(r"[a-f0-9]{64}", evidence):
        return None
    day, slug = match.groups()
    try:
        ready = json.loads((root / "data/muse_ready" / day / (slug+".json")).read_text())
        review = json.loads((root / "data/muse_reviews" / day / (slug+".json")).read_text())
        if ready.get("manifest_sha256") != evidence or ready.get("version") != post.get("version"):
            return None
        if review.get("manifest_sha256") != evidence or review.get("decision") != "approved":
            return None
        duration = review.get("technical", {}).get("video_seconds")
        return duration if number(duration) and duration > 0 else None
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def interaction_rate(sample, metric):
    reach, value = sample.get("reach"), sample.get(metric)
    return round(value / reach, 6) if number(reach) and reach > 0 and number(value) else None


def by_age_and_format(state):
    """Descriptive measured subsets, never a new gate, quota or ranking signal."""
    groups = {}
    for target in (24, 72):
        for fmt, media_types in (("reel", {"REELS", "VIDEO"}), ("carousel", {"CAROUSEL_ALBUM"})):
            rows = [x for x in state.get("metric_cohorts",[]) if isinstance(x, dict)
                    and x.get("target_hours") == target
                    and (x.get("format") == fmt or ("format" not in x and x.get("media_type") in media_types))]
            summary = {"samples": len(rows)}
            fields = ("reach", "views", "shares", "saved", "ig_reels_avg_watch_time", "reels_skip_rate", "duration_seconds", "follows")
            for field in fields:
                values = [x[field] for x in rows if number(x.get(field))]
                summary[field] = {"n":len(values),"median":median(values) if values else None}
            for name in ("shares","saved"):
                values = [v for x in rows if (v := interaction_rate(x,name)) is not None]
                summary[name+"_per_reach"] = {"n":len(values),"median":median(values) if values else None}
            groups[f"{target}h_{fmt}"] = summary
    return groups


def collect(state, now, client=None):
    token = os.getenv("META_ACCESS_TOKEN", "")
    ig = os.getenv("META_IG_USER_ID", "")
    if client is None:
        if not token or not re.fullmatch(r"[0-9]{5,30}", ig):
            raise ValueError("missing configuration")
        session = requests.Session()
        def client(path, params):
            try:
                r = session.get(BASE + path, params=params,
                                headers={"Authorization": "Bearer "+token},
                                timeout=(5, 12), allow_redirects=False)
                return r.json() if r.status_code == 200 else {}
            except (requests.RequestException, ValueError):
                return {}
    me = client("me", {"fields": "user_id,username"})
    if str(me.get("user_id")) != ig or str(me.get("username","")).lower() != "fato.via":
        raise ValueError("account mismatch")
    media = client(ig + "/media", {"fields": "id,media_type,timestamp,permalink", "limit": 50})
    if not isinstance(media, dict) or not isinstance(media.get("data"), list):
        # Permalink is a documented public field. If a version/permission rejects
        # it, the older request remains sufficient for canonical owned posts.
        media = client(ig + "/media", {"fields": "id,media_type,timestamp", "limit": 50})
    if not isinstance(media.get("data"), list):
        raise ValueError("media list unavailable")
    samples = { (row["media_id"], row["target_hours"]): row for row in state.get("metric_cohorts", [])
               if isinstance(row, dict) and "media_id" in row and "target_hours" in row }
    metadata = {str(p.get("media_id")):p for p in state.get("published", [])}
    attempts = 0
    optional = {name: {"observed":0,"unavailable":0} for name in REEL_METRICS}
    reel_samples = 0
    for m in media["data"]:
        if not isinstance(m, dict):
            continue
        mid = str(m.get("id",""))
        if not re.fullmatch(r"[0-9]{5,30}", mid):
            continue
        try:
            dt = datetime.fromisoformat(m["timestamp"].replace("Z","+00:00"))
            age = (now-dt).total_seconds()/3600
        except (ValueError, KeyError, TypeError):
            continue
        target = age_bucket(age)
        if target is None or (mid,target) in samples:
            continue
        values = {}
        for name in METRICS:
            value = extract(client(mid+"/insights", {"metric": name}), name)
            if value is not None:
                values[name] = value
        attempts += 1
        if not all(name in values for name in ("reach","saved","shares")):
            continue
        post = metadata.get(mid,{})
        fmt = media_format(m, post)
        sample = {"media_id":mid,"target_hours":target,"age_hours":round(age,2),
            "observed_at":now.isoformat(),"published_at":dt.isoformat(),"media_type":m.get("media_type"),
            "format":fmt,"topics":post.get("topics", []),**values}
        # Join with existing editorial receipts by immutable media ID + version.
        # Keep the Muse private notes in their current files; do not copy to state.
        if isinstance(post.get("id"), str) and isinstance(post.get("version"), str):
            sample["editorial_id"] = post["id"]
            sample["editorial_version"] = post["version"]
        for count in ("shares", "saved"):
            sample[count+"_per_reach"] = interaction_rate(sample, count)
        if fmt == "reel":
            reel_samples += 1
            sample["metric_support"] = {}
            for name in REEL_METRICS:
                # Requests are separate by metric: no shared failure, no retries,
                # and no query outside the existing 24h/72h sample.
                try:
                    value = extract(client(mid+"/insights", {"metric": name}), name)
                except (requests.RequestException, ValueError, TypeError, AttributeError):
                    value = None
                sample[name] = value
                availability = "observed" if value is not None else "unavailable"
                sample["metric_support"][name] = availability
                optional[name][availability] += 1
            # Current official table documents follows for FEED/STORY, not
            # REELS. Do not probe or substitute account-wide follows.
            sample["follows"] = None
            sample["metric_support"]["follows"] = "not_documented_for_reels"
            duration = reviewed_duration(post)
            sample["duration_seconds"] = duration
            sample["duration_source"] = "exact_approved_published_manifest" if duration is not None else None
            # Watch time is kept in raw API units; do not assume seconds or
            # recompute a true retention curve from averages/views.
        samples[mid,target] = sample
    state["metric_cohorts"] = sorted(samples.values(), key=lambda x:x["observed_at"])[-240:]
    return {"recent_media":len(media["data"]), "attempted":attempts,
            "samples_24h":sum(s["target_hours"]==24 for s in samples.values()),
            "samples_72h":sum(s["target_hours"]==72 for s in samples.values()),
            "new_reel_samples":reel_samples,"reel_optional_metrics":optional,
            "note":"No retroactive reconstruction; base incomplete samples excluded. Optional null is unavailable, not zero; watch time is raw API value. No changes to ranking or quotas."}


def learning_report(state):
    cohort = [x for x in state.get("metric_cohorts",[]) if x.get("target_hours")==72
              and all(type(x.get(k)) in (int,float) for k in ("reach","saved","shares"))
              and x["reach"]>=20]
    if len(cohort)<20:
        return {"status":"insufficient_sample","eligible_72h":len(cohort),"min_samples":20,
                "recommended_daily_limit":daily_limit(state),"recommended_hours":preferred_hours(state),
                "cohort_breakdown":by_age_and_format(state)}
    # Descriptive only; do not treat correlation as causal or override editorial safeguards.
    return {"status":"descriptive_only","eligible_72h":len(cohort),
            "mean_useful_interactions_per_reach":round(sum((x["saved"]+x["shares"])/x["reach"] for x in cohort)/len(cohort),4),
            "recommended_daily_limit":daily_limit(state),"recommended_hours":preferred_hours(state),
            "cohort_breakdown":by_age_and_format(state)}
